"""Portable backups of workspace data and its durable runtime state."""
import fcntl
import json
import sqlite3
import tempfile
import uuid
import zipfile
from pathlib import Path, PurePosixPath

try:
    from .workspace_common import FORMAL_DIRS, WorkspaceError, digest, safe_path
except ImportError:
    from workspace_common import FORMAL_DIRS, WorkspaceError, digest, safe_path

MAX_FILE = 512 * 1024 * 1024
MAX_TOTAL = 2 * 1024 * 1024 * 1024
MAX_FILES = 100000
STATE_DIRS = ('imports', 'jobs', 'journals', 'sources')
METADATA = ('README.md', 'ROADMAP.md', 'KB-MEMORY.md', 'DESIGN.md', 'CONTRIBUTING.md')


def _allowed(name):
    if not isinstance(name, str) or not name or '\\' in name or '\x00' in name or name != str(PurePosixPath(name)):
        return False
    parts = PurePosixPath(name).parts
    if any(part.lower() in ('auth.json', 'credentials.json', 'credentials', 'token', 'token.json', '.env', '.netrc', 'id_rsa', 'id_ed25519') for part in parts):
        return False
    if not parts or name.startswith('/') or any(part in ('.', '..') or part.startswith('.') and part != '.frontierlab' for part in parts):
        return False
    if parts[0] in (*FORMAL_DIRS, 'assets', 'skills'):
        return len(parts) > 1
    if parts[0] in METADATA:
        return len(parts) == 1
    return parts[0] == '.frontierlab' and (len(parts) == 2 and parts[1] == 'runtime.sqlite3' or len(parts) > 2 and parts[1] in STATE_DIRS)


def _walk(base, prefix):
    if base.is_symlink():
        raise WorkspaceError('Backup does not allow symlinks: ' + str(base))
    if not base.exists():
        return
    if base.is_file():
        yield prefix, base
        return
    if not base.is_dir():
        raise WorkspaceError('Unsupported backup entry: ' + str(base))
    for entry in sorted(base.iterdir()):
        if entry.is_symlink():
            raise WorkspaceError('Backup does not allow symlinks: ' + str(entry))
        if entry.name.startswith('.') or entry.name.lower() in ('auth.json', 'credentials.json', 'credentials', 'token', 'token.json', 'id_rsa', 'id_ed25519'):
            continue
        yield from _walk(entry, prefix + '/' + entry.name)


def create_backup(root, state_dir):
    root, state_dir = Path(root).resolve(), Path(state_dir).resolve()
    state_dir.mkdir(parents=True, exist_ok=True)
    with open(state_dir / 'publish.lock', 'a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _create_backup(root, state_dir)


def _create_backup(root, state_dir):
    backup_dir = state_dir / 'backups'
    backup_dir.mkdir(exist_ok=True)
    backup_id = uuid.uuid4().hex
    archive = backup_dir / (backup_id + '.zip')
    entries = []
    for name in (*FORMAL_DIRS, 'assets', 'skills', *METADATA):
        entries.extend(_walk(root / name, name))
    for name in STATE_DIRS:
        entries.extend(_walk(state_dir / name, '.frontierlab/' + name))
    db_path = state_dir / 'runtime.sqlite3'
    if db_path.is_symlink():
        raise WorkspaceError('Backup does not allow symlinks')
    try:
        with tempfile.TemporaryDirectory() as temporary:
            if db_path.exists():
                snapshot = Path(temporary) / 'runtime.sqlite3'
                with sqlite3.connect(f'file:{db_path}?mode=ro', uri=True) as source, sqlite3.connect(snapshot) as target:
                    source.backup(target)
                with sqlite3.connect(snapshot) as database:
                    tables = {row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                    if 'attempts' in tables and 'status' in {row[1] for row in database.execute('PRAGMA table_info(attempts)')} and database.execute("SELECT 1 FROM attempts WHERE status IN ('starting','running','cancelling') LIMIT 1").fetchone():
                        raise WorkspaceError('Cannot back up while tasks are active', 409)
                    if 'tasks' in tables and 'status' in {row[1] for row in database.execute('PRAGMA table_info(tasks)')} and database.execute("SELECT 1 FROM tasks WHERE status IN ('starting','running','cancelling') LIMIT 1").fetchone():
                        raise WorkspaceError('Cannot back up while tasks are active', 409)
                    has_operations = database.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='publish_operations'").fetchone()
                    if has_operations and database.execute("SELECT 1 FROM publish_operations WHERE status='pending' LIMIT 1").fetchone():
                        raise WorkspaceError('Recover pending publications before backup')
                entries.append(('.frontierlab/runtime.sqlite3', snapshot))
            if len(entries) > MAX_FILES:
                raise WorkspaceError('Backup contains too many files')
            manifest = {'version': 1, 'files': []}
            total = 0
            with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, allowZip64=True) as output:
                for name, path in entries:
                    if not _allowed(name) or path.is_symlink() or not path.is_file():
                        raise WorkspaceError('Invalid backup file: ' + name)
                    if path.stat().st_size > MAX_FILE:
                        raise WorkspaceError('Backup file too large')
                    data = path.read_bytes()
                    total += len(data)
                    if len(data) > MAX_FILE or total > MAX_TOTAL:
                        raise WorkspaceError('Backup exceeds size limit')
                    manifest['files'].append({'path': name, 'size': len(data), 'sha256': digest(data)})
                    output.writestr(name, data)
                output.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, sort_keys=True))
        return {'id': backup_id, 'path': str(archive), 'manifest': manifest}
    except BaseException:
        archive.unlink(missing_ok=True)
        raise


def restore_backup(archive, target):
    target = Path(target)
    archive_path = Path(archive).resolve()
    if archive_path.parent.name == 'backups' and archive_path.parent.parent.name == '.frontierlab':
        source_root = archive_path.parent.parent.parent
        resolved_target = target.resolve()
        if resolved_target.is_relative_to(source_root) or source_root.is_relative_to(resolved_target):
            raise WorkspaceError('Restore target must be independent of source workspace')
    if target.is_symlink() or target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise WorkspaceError('Restore target must be an empty directory')
    target = target.absolute()
    if any(parent.is_symlink() for parent in (target, *target.parents)):
        raise WorkspaceError('Restore target cannot contain symlinks')
    try:
        with zipfile.ZipFile(archive) as source:
            infos = source.infolist()
            if len(infos) > MAX_FILES + 1 or sum(info.file_size for info in infos) > MAX_TOTAL or any(info.file_size > MAX_FILE or info.is_dir() or (info.external_attr >> 16) & 0o170000 == 0o120000 for info in infos):
                raise WorkspaceError('Invalid or oversized backup')
            names = [info.filename for info in infos]
            if len(names) != len(set(names)) or names.count('manifest.json') != 1:
                raise WorkspaceError('Invalid backup entries')
            manifest = json.loads(source.read('manifest.json'))
            if not isinstance(manifest, dict) or manifest.get('version') != 1 or not isinstance(manifest.get('files'), list):
                raise WorkspaceError('Invalid backup manifest')
            records = manifest['files']
            if any(not isinstance(record, dict) or not _allowed(record.get('path')) for record in records):
                raise WorkspaceError('Invalid backup path')
            paths = [record['path'] for record in records]
            if len(paths) != len(set(paths)) or set(paths) != set(names) - {'manifest.json'}:
                raise WorkspaceError('Backup manifest does not match archive')
            path_set = set(paths)
            if any(str(parent) in path_set for path in paths for parent in PurePosixPath(path).parents):
                raise WorkspaceError('Conflicting backup paths')
            for record in records:
                data = source.read(record['path'])
                if len(data) != record.get('size') or digest(data) != record.get('sha256'):
                    raise WorkspaceError('Backup integrity check failed')
            if '.frontierlab/runtime.sqlite3' in path_set:
                with tempfile.TemporaryDirectory() as temporary:
                    snapshot = Path(temporary) / 'runtime.sqlite3'
                    snapshot.write_bytes(source.read('.frontierlab/runtime.sqlite3'))
                    try:
                        with sqlite3.connect(snapshot) as database:
                            if database.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                                raise WorkspaceError('Invalid backup database')
                    except sqlite3.DatabaseError as exc:
                        raise WorkspaceError('Invalid backup database') from exc
            target.mkdir(parents=True, exist_ok=True)
            for record in records:
                path = safe_path(target, record['path'])
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read(record['path']))
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise WorkspaceError('Invalid backup archive') from exc
    db_path = target / '.frontierlab' / 'runtime.sqlite3'
    if db_path.exists():
        with sqlite3.connect(db_path) as db:
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table in ('tasks', 'attempts'):
                if table in tables and 'status' in {row[1] for row in db.execute('PRAGMA table_info(' + table + ')')}:
                    db.execute("UPDATE " + table + " SET status='interrupted' WHERE status IN ('queued','starting','running','cancelling')")
    return {'manifest': manifest}
