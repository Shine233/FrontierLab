import json
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from workspace_backup import create_backup, restore_backup
from workspace_common import WorkspaceError


class BackupTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'source'
        self.root.mkdir()
        self.state = self.root / '.frontierlab'
        (self.root / 'papers').mkdir()
        (self.root / 'papers/a.md').write_text('paper')
        (self.root / 'papers/.gitkeep').touch()
        (self.root / 'papers/.private').mkdir()
        (self.root / 'papers/.private/secret').write_text('secret')
        (self.root / 'assets').mkdir()
        (self.root / 'assets/.gitkeep').touch()
        (self.root / 'assets/a.bin').write_bytes(b'asset')
        (self.state / 'imports').mkdir(parents=True)
        (self.state / 'imports/original').write_bytes(b'original')
        (self.state / 'imports/auth.json').write_text('secret')
        with sqlite3.connect(self.state / 'runtime.sqlite3') as db:
            db.execute('CREATE TABLE tasks (status TEXT)')
            db.execute("INSERT INTO tasks VALUES ('queued')")
        (self.root / 'skills').mkdir()
        (self.root / 'skills/read.md').write_text('skill')

    def test_roundtrip(self):
        result = create_backup(self.root, self.state)
        target = Path(self.tmp.name) / 'restored'
        restore_backup(result['path'], target)
        self.assertEqual((target / 'papers/a.md').read_text(), 'paper')
        self.assertFalse((target / 'papers/.gitkeep').exists())
        self.assertFalse((target / 'papers/.private').exists())
        self.assertFalse((target / 'assets/.gitkeep').exists())
        self.assertEqual((target / 'skills/read.md').read_text(), 'skill')
        self.assertEqual((target / '.frontierlab/imports/original').read_bytes(), b'original')
        self.assertFalse((target / '.frontierlab/imports/auth.json').exists())
        with self.assertRaises(WorkspaceError):
            restore_backup(result['path'], self.root / 'empty')
        with sqlite3.connect(target / '.frontierlab/runtime.sqlite3') as db:
            self.assertEqual(db.execute('SELECT status FROM tasks').fetchone()[0], 'interrupted')
        with self.assertRaises(WorkspaceError):
            restore_backup(result['path'], target)

    def test_symlink_and_corrupt_archive(self):
        (self.root / 'papers/link').symlink_to(self.root / 'papers/a.md')
        with self.assertRaises(WorkspaceError):
            create_backup(self.root, self.state)
        (self.root / 'papers/link').unlink()
        archive = Path(self.tmp.name) / 'bad.zip'
        manifest = {'version': 1, 'files': [{'path': '../escape', 'size': 1, 'sha256': 'x'}]}
        with zipfile.ZipFile(archive, 'w') as output:
            output.writestr('manifest.json', json.dumps(manifest))
            output.writestr('../escape', 'x')
        target = Path(self.tmp.name) / 'target'
        with self.assertRaises(WorkspaceError):
            restore_backup(archive, target)
        self.assertFalse(target.exists())

    def test_active_and_hash_conflict(self):
        with sqlite3.connect(self.state / 'runtime.sqlite3') as db:
            db.execute("UPDATE tasks SET status='running'")
        with self.assertRaises(WorkspaceError) as error:
            create_backup(self.root, self.state)
        self.assertEqual(error.exception.status, 409)
        with sqlite3.connect(self.state / 'runtime.sqlite3') as db:
            db.execute("UPDATE tasks SET status='queued'")
        archive = Path(self.tmp.name) / 'corrupt.zip'
        with zipfile.ZipFile(archive, 'w') as output:
            output.writestr('manifest.json', json.dumps({'version': 1, 'files': [{'path': 'papers/a.md', 'size': 1, 'sha256': 'bad'}]}))
            output.writestr('papers/a.md', 'x')
        target = Path(self.tmp.name) / 'corrupt-target'
        with self.assertRaises(WorkspaceError):
            restore_backup(archive, target)
        self.assertFalse(target.exists())

    def test_reading_sources_and_annotations_roundtrip(self):
        from test_workspace_reading import Library
        from workspace_reading import ReadingStore
        store = ReadingStore(self.root, self.state, Library())
        attachment = store.upload('materials/note.md', 'paper.pdf', b'%PDF-1.4\nsource')
        note = store.save_annotation({'asset_id': 'materials/note.md', 'body': 'retained'})
        backup = create_backup(self.root, self.state)
        target = Path(self.tmp.name) / 'reading-restored'
        restore_backup(backup['path'], target)
        restored = ReadingStore(target, target / '.frontierlab', Library())
        self.assertEqual(restored.file(attachment['id']).read_bytes(), b'%PDF-1.4\nsource')
        self.assertEqual(restored.document('materials/note.md')['annotations'][0], note)


if __name__ == '__main__':
    unittest.main()
