import tempfile
import unittest
import sys
import os
import subprocess
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from workspace_common import WorkspaceError, atomic_write, digest
from workspace_publish import MAX_CONTENT_BYTES, Publisher


class PublisherTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.publisher = Publisher(self.root, self.root / '.frontierlab')
        self.revision = {'task_id': 'task', 'number': 1, 'items': [
            {'id': 'a', 'path': 'papers/a.md', 'content': 'A', 'base_hash': None, 'dependencies': []},
            {'id': 'b', 'path': 'papers/b.md', 'content': 'B', 'base_hash': None, 'dependencies': ['a']},
        ]}

    def test_crash_recover_and_idempotence(self):
        calls = []
        def interrupted(path, content):
            calls.append(path)
            if len(calls) == 2:
                raise OSError('crash')
            atomic_write(path, content)
        with patch('workspace_publish.atomic_write', side_effect=interrupted):
            with self.assertRaises(OSError):
                self.publisher.apply(self.revision, ['a', 'b'], operation_id='op')
        self.publisher.recover()
        self.assertEqual((self.root / 'papers/b.md').read_text(), 'B')
        result = self.publisher.apply(self.revision, ['a', 'b'], operation_id='op')
        self.assertEqual(result['status'], 'complete')
        with self.assertRaises(WorkspaceError):
            self.publisher.apply(self.revision, ['a'], operation_id='op')

    def test_preflight_conflict_and_recovery_conflict(self):
        (self.root / 'papers').mkdir()
        (self.root / 'papers/b.md').write_text('human')
        with self.assertRaises(WorkspaceError):
            self.publisher.apply(self.revision, ['a', 'b'])
        self.assertFalse((self.root / 'papers/a.md').exists())
        (self.root / 'papers/b.md').unlink()
        original_link = os.link
        def interrupted(source, target):
            if Path(target).name == 'b.md':
                raise OSError('crash')
            original_link(source, target)
        with patch('workspace_publish.os.link', side_effect=interrupted):
            with self.assertRaises(OSError):
                self.publisher.apply(self.revision, ['a', 'b'], operation_id='crash')
        (self.root / 'papers/a.md').write_text('human')
        with self.assertRaises(WorkspaceError):
            self.publisher.recover()
        self.assertFalse((self.root / 'papers/b.md').exists())

    def test_dependencies_paths_and_snapshot(self):
        with self.assertRaises(WorkspaceError):
            self.publisher.preview(self.revision, ['b'])
        self.revision['items'][0]['dependencies'] = ['b']
        with self.assertRaises(WorkspaceError):
            self.publisher.preview(self.revision, ['a', 'b'])
        self.revision['items'][0]['dependencies'] = []
        for path in ('../outside.md', 'scripts/x.md', 'papers/config.yaml', 'papers/scan_history.md'):
            self.revision['items'][0]['path'] = path
            with self.assertRaises(WorkspaceError):
                self.publisher.preview(self.revision, ['a'])
        (self.root / 'papers').symlink_to(self.root, target_is_directory=True)
        self.revision['items'][0]['path'] = 'papers/a.md'
        with self.assertRaises(WorkspaceError):
            self.publisher.preview(self.revision, ['a'])

    def test_prior_acceptance_edits_and_links(self):
        self.publisher.apply(self.revision, ['a'], {'a': 'edited'}, 'first')
        self.assertEqual((self.root / 'papers/a.md').read_text(), 'edited')
        self.publisher.apply(self.revision, ['b'], operation_id='second')
        self.revision['items'][0].update(base_hash=digest('edited'), content='[missing](missing.md)')
        with self.assertRaises(WorkspaceError):
            self.publisher.preview(self.revision, ['a'])

    def test_yaml_frontmatter_and_size_validation(self):
        item = self.revision['items'][0]
        for path, content in [('papers/a.yaml', 'key: ['), ('papers/a.yml', 'scalar'),
                              ('papers/a.md', '---\ntitle: [\n---\nbody'),
                              ('papers/a.md', '---\ntitle: ok\nbody')]:
            item.update(path=path, content=content)
            with self.subTest(path=path, content=content), self.assertRaises(WorkspaceError):
                self.publisher.preview(self.revision, ['a'])
        item.update(path='papers/a.yml', content='- one\n- two\n')
        self.assertEqual(self.publisher.preview(self.revision, ['a'])['files'][0]['after'], item['content'])
        item.update(path='papers/a.md', content='x' * (MAX_CONTENT_BYTES + 1))
        with self.assertRaises(WorkspaceError):
            self.publisher.preview(self.revision, ['a'])

    def test_preserve_existing_frontmatter_fields(self):
        path = self.root / 'papers/a.md'
        path.parent.mkdir()
        original = '---\ntitle: Old\ncustom:\n  detail: kept\n---\nOld body\n'
        path.write_text(original)
        item = self.revision['items'][0]
        item.update(base_hash=digest(original), content='---\ntitle: New\ncustom: {}\n---\nNew body\n')
        with self.assertRaises(WorkspaceError):
            self.publisher.preview(self.revision, ['a'])
        item['content'] = '---\ntitle: New\ncustom:\n  detail: kept\n---\nNew body\n'
        self.assertEqual(self.publisher.preview(self.revision, ['a'])['files'][0]['after'], item['content'])

    def test_editor_save_between_check_and_replace_is_preserved(self):
        target = self.root / 'papers/a.md'
        target.parent.mkdir()
        target.write_text('original')
        self.revision['items'][0].update(base_hash=digest('original'), content='candidate')
        import workspace_publish as module
        original = module._exchange
        inserted = False
        def interleave(source, destination):
            nonlocal inserted
            if not inserted:
                target.write_text('human during save')
                inserted = True
            return original(source, destination)
        with patch('workspace_publish._exchange', side_effect=interleave):
            with self.assertRaises(WorkspaceError):
                self.publisher.apply(self.revision, ['a'], operation_id='concurrent-editor')
        self.assertEqual(target.read_text(), 'candidate')
        retained = list((self.root / '.frontierlab/journals').rglob('*'))
        self.assertTrue(any(path.is_file() and path.read_bytes() == b'human during save' for path in retained))

    def test_crash_after_exchange_recovers_or_reports_displaced_conflict(self):
        code = '''
import os, signal, sys
from pathlib import Path
from unittest.mock import patch
import workspace_publish as module
from workspace_common import digest
root = Path(sys.argv[1])
target = root / 'papers/a.md'
target.parent.mkdir(parents=True)
target.write_text('original')
publisher = module.Publisher(root, root / '.frontierlab')
revision = {'task_id':'task','number':1,'items':[{'id':'a','path':'papers/a.md','content':'candidate','base_hash':digest('original'),'dependencies':[]}]}
original = module._exchange
def interrupted(source, destination):
    if sys.argv[2] == 'conflict': target.write_text('human before crash')
    original(source, destination)
    os.kill(os.getpid(), signal.SIGKILL)
with patch('workspace_publish._exchange', side_effect=interrupted):
    publisher.apply(revision, ['a'], operation_id='crash-exchange')
'''
        for scenario in ('normal', 'conflict'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as temporary:
                env = {**os.environ, 'PYTHONPATH': str(Path(__file__).resolve().parents[1] / 'scripts')}
                process = subprocess.run([sys.executable, '-c', code, temporary, scenario], env=env, capture_output=True)
                self.assertEqual(process.returncode, -9, process.stderr.decode())
                root = Path(temporary)
                reopened = Publisher(root, root / '.frontierlab')
                if scenario == 'conflict':
                    with self.assertRaises(WorkspaceError):
                        reopened.recover()
                else:
                    reopened.recover()
                retained = list((root / '.frontierlab/journals').rglob('*.displaced'))
                expected = b'human before crash' if scenario == 'conflict' else b'original'
                self.assertTrue(any(path.read_bytes() == expected for path in retained))
                reopened.recover()

    def test_second_editor_save_does_not_trigger_rollback(self):
        import workspace_publish as module
        target = self.root / 'papers/a.md'
        target.parent.mkdir()
        target.write_text('original')
        self.revision['items'][0].update(base_hash=digest('original'), content='candidate')
        original = module._exchange
        exchanges = []
        def interleave(source, destination):
            exchanges.append(1)
            target.write_text('human first')
            original(source, destination)
            target.write_text('human second')
        with patch('workspace_publish._exchange', side_effect=interleave):
            with self.assertRaises(WorkspaceError):
                self.publisher.apply(self.revision, ['a'], operation_id='second-save')
        self.assertEqual(len(exchanges), 1)
        self.assertEqual(target.read_text(), 'human second')
        retained = list((self.root / '.frontierlab/journals').rglob('*.displaced'))
        self.assertTrue(any(path.read_text() == 'human first' for path in retained))

    def test_open_editor_write_during_retention_is_detected(self):
        import workspace_publish as module
        target = self.root / 'papers/a.md'
        target.parent.mkdir()
        target.write_text('original')
        self.revision['items'][0].update(base_hash=digest('original'), content='candidate')
        original = module.os.replace
        with target.open('r+') as editor:
            def interleave(source, destination):
                result = original(source, destination)
                if str(destination).endswith('.displaced'):
                    editor.seek(0)
                    editor.write('human through descriptor')
                    editor.truncate()
                    editor.flush()
                return result
            with patch('workspace_publish.os.replace', side_effect=interleave):
                with self.assertRaises(WorkspaceError):
                    self.publisher.apply(self.revision, ['a'], operation_id='open-editor')
        self.assertEqual(self.publisher.conflicts()[0]['paths'], ['papers/a.md'])

    @unittest.skipUnless(Path('/dev/shm').is_dir(), 'second filesystem unavailable')
    def test_cross_filesystem_journal_is_rejected_before_mutation(self):
        with tempfile.TemporaryDirectory(dir='/dev/shm') as state:
            if Path(state).stat().st_dev == self.root.stat().st_dev:
                self.skipTest('same filesystem')
            publisher = Publisher(self.root, state)
            with self.assertRaises(WorkspaceError):
                publisher.apply(self.revision, ['a'])
            self.assertFalse((self.root / 'papers/a.md').exists())

    def test_new_target_created_during_save_is_never_overwritten(self):
        import workspace_publish as module
        target = self.root / 'papers/a.md'
        original = module.os.link
        def interleave(source, destination, *args, **kwargs):
            if Path(destination) == target and not target.exists():
                target.write_text('human new file')
            return original(source, destination, *args, **kwargs)
        with patch('workspace_publish.os.link', side_effect=interleave):
            with self.assertRaises(WorkspaceError):
                self.publisher.apply(self.revision, ['a'], operation_id='new-file-race')
        self.assertEqual(target.read_text(), 'human new file')


if __name__ == '__main__':
    unittest.main()
