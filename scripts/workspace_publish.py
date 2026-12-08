"""Review and recover durable, serialized workspace publications."""
import base64
import ctypes
import difflib
import fcntl
import json
import os
import re
import uuid
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

import yaml

try:
    from .workspace_common import FORMAL_DIRS, WorkspaceError, atomic_write, connect, digest, safe_path
except ImportError:
    from workspace_common import FORMAL_DIRS, WorkspaceError, atomic_write, connect, digest, safe_path

MAX_CONTENT_BYTES = 10 * 1024 * 1024


def _exchange(source, destination):
    """Keep the displaced inode so an editor's concurrent save cannot disappear."""
    library = ctypes.CDLL(None, use_errno=True)
    function = getattr(library, 'renameat2', None)
    if function is None:
        raise WorkspaceError('Atomic exchange unavailable; refusing to overwrite an existing file', 409)
    result = function(-100, os.fsencode(source), -100, os.fsencode(destination), 2)
    if result:
        number = ctypes.get_errno()
        raise OSError(number, os.strerror(number), str(destination))


def _metadata(content, name):
    if Path(name).suffix.lower() in ('.yaml', '.yml'):
        source = content
        allowed = (dict, list)
    else:
        lines = content.splitlines(keepends=True)
        if not lines or lines[0].strip() != '---':
            return None
        end = next((index for index in range(1, len(lines)) if lines[index].strip() in ('---', '...')), None)
        if end is None:
            raise WorkspaceError('Unterminated Markdown frontmatter: ' + name)
        source = ''.join(lines[1:end])
        allowed = (dict,)
    try:
        result = yaml.safe_load(source)
    except (yaml.YAMLError, RecursionError) as exc:
        raise WorkspaceError('Invalid YAML: ' + name) from exc
    if not isinstance(result, allowed):
        raise WorkspaceError('Invalid YAML document type: ' + name)
    return result


def _preserves_fields(old, new):
    if not isinstance(old, dict):
        return True
    return isinstance(new, dict) and all(key in new and _preserves_fields(value, new[key]) for key, value in old.items())


class Publisher:
    def __init__(self, root, state_dir):
        self.root = Path(root).resolve()
        self.state_dir = Path(state_dir).resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        with connect(self.state_dir / 'runtime.sqlite3') as db:
            db.execute('CREATE TABLE IF NOT EXISTS publish_operations (id TEXT PRIMARY KEY, payload_hash TEXT NOT NULL, journal TEXT NOT NULL, status TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS publish_accepted (task_id TEXT NOT NULL, revision TEXT NOT NULL, item_id TEXT NOT NULL, PRIMARY KEY(task_id, revision, item_id))')

    @contextmanager
    def _lock(self):
        with open(self.state_dir / 'publish.lock', 'a+b') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _path(self, name):
        if not isinstance(name, str) or not name or name != str(PurePosixPath(name)):
            raise WorkspaceError('Invalid publication path')
        parts = PurePosixPath(name).parts
        if len(parts) < 2 or parts[0] not in FORMAL_DIRS or Path(name).suffix.lower() not in ('.md', '.yaml', '.yml'):
            raise WorkspaceError('Publication path is not a formal Markdown or YAML file')
        if any(part.startswith('.') for part in parts) or any(part.lower() in ('config', 'configs', 'scripts', 'history', 'scan_history', 'cursors') for part in parts[1:-1]):
            raise WorkspaceError('Publication path is reserved')
        if any(word in Path(name).stem.lower() for word in ('cursor', 'scan_history', 'scan-history', 'config')):
            raise WorkspaceError('Publication path is reserved')
        return safe_path(self.root, name)

    def _build(self, revision, selected, edits, db):
        if not isinstance(revision, dict) or not isinstance(selected, list) or not selected or len(selected) != len(set(selected)) or not all(isinstance(item, str) for item in selected):
            raise WorkspaceError('Invalid selected items')
        edits = edits or {}
        if not isinstance(edits, dict) or set(edits) - set(selected) or any(not isinstance(value, str) for value in edits.values()):
            raise WorkspaceError('Invalid edits')
        items = revision.get('items', [])
        if not isinstance(items, list) or any(not isinstance(item, dict) or not isinstance(item.get('id'), str) for item in items):
            raise WorkspaceError('Invalid revision items')
        by_id = {item['id']: item for item in items}
        if len(by_id) != len(items) or set(selected) - by_id.keys():
            raise WorkspaceError('Unknown or duplicate item')
        task, number = revision.get('task_id'), revision.get('number')
        if not isinstance(task, str) or not task or number is None:
            raise WorkspaceError('Invalid revision identity')
        accepted = {row['item_id'] for row in db.execute('SELECT item_id FROM publish_accepted WHERE task_id=? AND revision=?', (task, str(number)))}
        visiting, visited = set(), set()
        def visit(item_id):
            if item_id in visiting:
                raise WorkspaceError('Cyclic dependencies')
            if item_id in visited or item_id in accepted and item_id not in selected:
                return
            if item_id not in by_id or item_id not in selected:
                raise WorkspaceError('Missing dependency')
            visiting.add(item_id)
            deps = by_id[item_id].get('dependencies', [])
            if not isinstance(deps, list) or any(not isinstance(dep, str) for dep in deps):
                raise WorkspaceError('Invalid dependencies')
            for dep in deps:
                visit(dep)
            visiting.remove(item_id)
            visited.add(item_id)
        for item_id in selected:
            visit(item_id)
        files, paths = [], set()
        for item_id in selected:
            item = by_id[item_id]
            path = self._path(item.get('path'))
            parent = path.parent
            while not parent.exists():
                parent = parent.parent
            if parent.stat().st_dev != self.state_dir.stat().st_dev:
                raise WorkspaceError('Publication and private journals must share a filesystem', 409)
            name = item['path']
            if name in paths:
                raise WorkspaceError('Multiple items target the same path')
            paths.add(name)
            if 'base_hash' not in item or item['base_hash'] is not None and not re.fullmatch(r'[0-9a-f]{64}', str(item['base_hash'])):
                raise WorkspaceError('Missing or invalid base hash')
            if path.exists() and not path.is_file():
                raise WorkspaceError('Target is not a file')
            if path.exists() and path.stat().st_size > MAX_CONTENT_BYTES:
                raise WorkspaceError('Publication file exceeds size limit')
            before = path.read_bytes() if path.exists() else None
            if (digest(before) if before is not None else None) != item['base_hash']:
                raise WorkspaceError('Publication conflict: ' + name, 409)
            after = edits.get(item_id, item.get('content'))
            if not isinstance(after, str):
                raise WorkspaceError('Invalid item content')
            if len(after.encode('utf-8')) > MAX_CONTENT_BYTES or before is not None and len(before) > MAX_CONTENT_BYTES:
                raise WorkspaceError('Publication file exceeds size limit')
            try:
                before_text = before.decode('utf-8') if before is not None else ''
            except UnicodeDecodeError as exc:
                raise WorkspaceError('Target is not UTF-8') from exc
            old_metadata = _metadata(before_text, name) if before is not None else None
            new_metadata = _metadata(after, name)
            if not _preserves_fields(old_metadata, new_metadata):
                raise WorkspaceError('Publication would delete metadata fields: ' + name)
            sources = item.get('sources', [])
            if not isinstance(sources, list) or any(not isinstance(source, str) for source in sources):
                raise WorkspaceError('Invalid sources')
            files.append({'path': name, 'before': before_text, 'after': after, 'base_hash': item['base_hash'], 'diff': ''.join(difflib.unified_diff(before_text.splitlines(keepends=True), after.splitlines(keepends=True), fromfile='a/' + name, tofile='b/' + name))})
        for file in files:
            for link in re.findall(r'\[[^\]]*\]\(([^\s)]+)', file['after']):
                url = urlsplit(link.strip('<>'))
                if url.scheme or url.netloc or not url.path:
                    continue
                relative = unquote(url.path)
                candidate = os.path.normpath(os.path.join(os.path.dirname(file['path']), relative))
                target = safe_path(self.root, candidate)
                if not target.is_file() and candidate not in paths:
                    raise WorkspaceError('Missing local link: ' + link)
        return files

    def preview(self, revision, selected, edits=None):
        with self._lock(), connect(self.state_dir / 'runtime.sqlite3') as db:
            self._recover(db)
            return {'files': self._build(revision, selected, edits, db), 'commit_enabled': False}

    def _recover(self, db):
        def sync(directory):
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)

        def conflict(row, name, retained=None):
            with db:
                db.execute("UPDATE publish_operations SET status='conflict' WHERE id=?", (row['id'],))
            message = 'Publication conflict; review again: ' + name
            if retained:
                message += '; displaced version preserved at ' + str(retained)
            raise WorkspaceError(message, 409)

        def settle(row, file, path, temporary, slot):
            before = base64.b64decode(file['before'])
            after = base64.b64decode(file['after'])
            slot.parent.mkdir(parents=True, exist_ok=True)
            if slot.exists():
                slot = slot.with_name(slot.name + '-' + uuid.uuid4().hex)
            # Never exchange back: a second editor save could race with rollback.
            # Retain the inode itself, including writes through open descriptors.
            os.replace(temporary, slot)
            sync(slot.parent)
            sync(path.parent)
            displaced = slot.read_bytes()
            if displaced != before or not path.is_file() or path.read_bytes() != after:
                conflict(row, file['path'], slot)

        for row in db.execute("SELECT * FROM publish_operations WHERE status='pending' ORDER BY rowid").fetchall():
            journal = json.loads(row['journal'])
            # Reconcile an exchange interrupted before its displaced inode was
            # retained. Target bytes alone cannot prove that publication was safe.
            for file in journal['files']:
                if file['before'] is None:
                    continue
                path = self._path(file['path'])
                temporary = path.parent / ('.frontierlab-' + digest(row['id'] + file['path']))
                slot = self.state_dir / 'journals' / digest(row['id']) / (digest(file['path']) + '.displaced')
                before, after = base64.b64decode(file['before']), base64.b64decode(file['after'])
                current = path.read_bytes() if path.is_file() else None
                if temporary.exists():
                    if current == before and temporary.read_bytes() == after:
                        temporary.unlink()
                        sync(path.parent)
                    else:
                        settle(row, file, path, temporary, slot)
                elif current == after and before != after and (not slot.is_file() or slot.read_bytes() != before):
                    conflict(row, file['path'], slot if slot.exists() else None)
            for file in journal['files']:
                path = self._path(file['path'])
                current = path.read_bytes() if path.exists() and path.is_file() else None
                before = base64.b64decode(file['before']) if file['before'] is not None else None
                after = base64.b64decode(file['after'])
                if current != before and current != after:
                    conflict(row, file['path'])
            for file in journal['files']:
                path = self._path(file['path'])
                after = base64.b64decode(file['after'])
                before = base64.b64decode(file['before']) if file['before'] is not None else None
                current = path.read_bytes() if path.exists() and path.is_file() else None
                if current != before and current != after:
                    conflict(row, file['path'])
                if current != after:
                    # Preserve both sides of replacement until the user resolves
                    # any concurrent edit; private journals also survive restart.
                    slot = self.state_dir / 'journals' / digest(row['id']) / (digest(file['path']) + '.displaced')
                    if before is None:
                        if not slot.exists():
                            atomic_write(slot, after)
                        path.parent.mkdir(parents=True, exist_ok=True)
                        try:
                            os.link(slot, path)
                        except FileExistsError:
                            if path.read_bytes() != after:
                                conflict(row, file['path'])
                    else:
                        # The exchange temporary must share a filesystem with the
                        # target. Retain the displaced inode inside the journal.
                        temporary = path.parent / ('.frontierlab-' + digest(row['id'] + file['path']))
                        if temporary.exists():
                            conflict(row, file['path'], temporary)
                        atomic_write(temporary, after)
                        _exchange(temporary, path)
                        sync(path.parent)
                        settle(row, file, path, temporary, slot)
                    sync(path.parent)
            with db:
                db.executemany('INSERT OR IGNORE INTO publish_accepted VALUES (?, ?, ?)', [(journal['task'], journal['revision'], item) for item in journal['selected']])
                db.execute("UPDATE publish_operations SET status='complete' WHERE id=?", (row['id'],))

    def recover(self):
        with self._lock(), connect(self.state_dir / 'runtime.sqlite3') as db:
            self._recover(db)

    def conflicts(self):
        with connect(self.state_dir / 'runtime.sqlite3') as db:
            return [{'operation_id': row['id'], 'paths': [file['path'] for file in json.loads(row['journal'])['files']],
                     'retained_path': str(self.state_dir / 'journals' / digest(row['id']))}
                    for row in db.execute("SELECT id,journal FROM publish_operations WHERE status='conflict'")]

    def apply(self, revision, selected, edits=None, operation_id=''):
        operation_id = operation_id or uuid.uuid4().hex
        if not isinstance(operation_id, str) or len(operation_id) > 256:
            raise WorkspaceError('Invalid operation id')
        payload = json.dumps({'revision': revision, 'selected': selected, 'edits': edits or {}}, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
        payload_hash = digest(payload)
        with self._lock(), connect(self.state_dir / 'runtime.sqlite3') as db:
            row = db.execute('SELECT * FROM publish_operations WHERE id=?', (operation_id,)).fetchone()
            if row and row['payload_hash'] != payload_hash:
                raise WorkspaceError('Operation id already used with different content', 409)
            if row and row['status'] == 'conflict':
                raise WorkspaceError('This operation conflicted with an editor; review a new revision', 409)
            self._recover(db)
            if not row:
                files = self._build(revision, selected, edits, db)
                journal = {'task': revision['task_id'], 'revision': str(revision['number']), 'selected': selected, 'files': [{'path': file['path'], 'before': base64.b64encode(file['before'].encode()).decode() if file['base_hash'] is not None else None, 'after': base64.b64encode(file['after'].encode()).decode()} for file in files]}
                with db:
                    db.execute('INSERT INTO publish_operations VALUES (?, ?, ?, ?)', (operation_id, payload_hash, json.dumps(journal, ensure_ascii=False), 'pending'))
                self._recover(db)
            else:
                journal = json.loads(row['journal'])
            return {'operation_id': operation_id, 'paths': [file['path'] for file in journal['files']], 'status': 'complete'}
