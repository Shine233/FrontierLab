"""Durable reading data and explicitly acquired PDF sources."""
import base64
import fcntl
import http.client
import ipaddress
import json
import math
import re
import socket
import ssl
import threading
import uuid
from pathlib import Path
from urllib.parse import urljoin, urlsplit

try:
    from .workspace_common import WorkspaceError, atomic_write, connect, digest, now, safe_path
except ImportError:
    from workspace_common import WorkspaceError, atomic_write, connect, digest, now, safe_path

LIMIT = 20 * 1024 * 1024
TOTAL_LIMIT = 1024 * 1024 * 1024
HOSTS = {'arxiv.org', 'export.arxiv.org', 'openaccess.thecvf.com', 'proceedings.neurips.cc', 'proceedings.mlr.press', 'aclanthology.org'}
HEX = re.compile(r'^[0-9a-f]{32}$')
SHA = re.compile(r'^[0-9a-f]{64}$')


def text(value, name, limit=4096, required=False):
    if not isinstance(value, str) or len(value) > limit or '\x00' in value or (required and not value.strip()):
        raise WorkspaceError('Invalid ' + name)
    return value


def identifier(value, name='id'):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise WorkspaceError('Invalid ' + name)
    return value


def asset_id(value):
    text(value, 'asset_id', 512, True)
    if '\\' in value or value.startswith('/') or any(part in ('', '.', '..') for part in value.split('/')):
        raise WorkspaceError('Invalid asset_id')
    return value


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


class ReadingStore:
    def __init__(self, root, state_dir, library):
        self.root, self.state_dir, self.library = Path(root).resolve(), Path(state_dir).resolve(), library
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.sources = self.state_dir / 'sources'
        self.sources.mkdir(exist_ok=True)
        self.db = self.state_dir / 'runtime.sqlite3'
        with connect(self.db) as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS reading_attachments(id TEXT PRIMARY KEY, asset_id TEXT NOT NULL, sha256 TEXT NOT NULL, data TEXT NOT NULL, UNIQUE(asset_id,sha256));
            CREATE TABLE IF NOT EXISTS reading_positions(asset_id TEXT NOT NULL, slot TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(asset_id,slot));
            CREATE TABLE IF NOT EXISTS reading_annotations(id TEXT PRIMARY KEY, asset_id TEXT NOT NULL, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reading_bookmarks(id TEXT PRIMARY KEY, asset_id TEXT NOT NULL, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reading_operations(id TEXT PRIMARY KEY, hash TEXT NOT NULL, result TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reading_downloads(id TEXT PRIMARY KEY, data TEXT NOT NULL);
            ''')
            for row in db.execute('SELECT id,data FROM reading_downloads').fetchall():
                job = json.loads(row['data'])
                if job['status'] in ('queued', 'downloading'):
                    job.update(status='failed', error='Download interrupted by restart')
                    db.execute('UPDATE reading_downloads SET data=? WHERE id=?', (encode(job), row['id']))

    def _asset(self, value):
        return self.library.asset(asset_id(value))

    def _items(self, db, table, asset):
        return [json.loads(row[0]) for row in db.execute('SELECT data FROM ' + table + ' WHERE asset_id=? ORDER BY rowid', (asset,))]

    def _attachment(self, db, attachment, asset=None):
        identifier(attachment, 'attachment_id')
        row = db.execute('SELECT data FROM reading_attachments WHERE id=?', (attachment,)).fetchone()
        if not row:
            raise WorkspaceError('Attachment not found', 404)
        result = json.loads(row[0])
        if asset is not None and result['asset_id'] != asset:
            raise WorkspaceError('Attachment does not belong to asset')
        if not SHA.fullmatch(result['sha256']):
            raise WorkspaceError('Invalid attachment hash')
        return result

    def _path(self, attachment):
        return safe_path(self.state_dir, attachment['path'])

    def file(self, attachment_id):
        with connect(self.db) as db:
            item = self._attachment(db, attachment_id)
        path = self._path(item)
        if not path.is_file() or digest(path.read_bytes()) != item['sha256']:
            raise WorkspaceError('Attachment missing or changed', 404)
        return path

    def _available(self, item):
        try:
            return self.file(item['id']).is_file()
        except (WorkspaceError, OSError):
            return False

    def document(self, asset_id):
        asset = self._asset(asset_id)
        with connect(self.db) as db:
            attachments = self._items(db, 'reading_attachments', asset_id)
            annotations = self._items(db, 'reading_annotations', asset_id)
            bookmarks = self._items(db, 'reading_bookmarks', asset_id)
            positions = self._items(db, 'reading_positions', asset_id)
        for item in attachments:
            item['available'] = self._available(item)
        meta = asset.get('metadata') or {}
        candidates = []
        url = meta.get('pdf_url') or asset.get('pdf_url')
        arxiv = meta.get('arxiv') or asset.get('arxiv')
        if isinstance(url, str) and url:
            candidates.append({'url': url, 'version': '', 'label': 'PDF'})
        if isinstance(arxiv, str):
            match = re.search(r'(\d{4}\.\d{4,5}(?:v\d+)?)', arxiv)
            if match:
                value = match.group(1)
                candidate = 'https://arxiv.org/pdf/' + value + '.pdf'
                if not any(item['url'] == candidate for item in candidates):
                    candidates.append({'url': candidate, 'version': re.search(r'v\d+$', value).group() if re.search(r'v\d+$', value) else '', 'label': 'arXiv'})
        for item in attachments:
            url = item.get('source_url')
            if isinstance(url, str) and url and not any(candidate['url'] == url for candidate in candidates):
                candidates.append({'url': url, 'version': item.get('version', ''), 'label': '已记录的下载来源'})
        positions.sort(key=lambda item: item.get('updated_at', ''), reverse=True)
        return dict(asset=asset, source_hash=digest(asset.get('markdown') or ''), attachments=attachments, source_candidates=candidates,
                    position=positions[0] if positions else None, positions=positions, annotations=annotations, bookmarks=bookmarks)

    def desk(self, q='', state=''):
        text(q, 'q', 512)
        if state not in ('', 'queued', 'reading', 'read', 'paused'):
            raise WorkspaceError('Invalid reading state')
        items, annotations = [], []
        for asset in self.library.search(scope='all')['results']:
            doc = self.document(asset['id'])
            notes = [note for note in doc['annotations'] if not note['deleted']]
            reading_state = next((pos['reading_state'] for pos in doc['positions'] if pos.get('reading_state')), 'queued')
            matched_notes = [note for note in notes if q.casefold() in encode(note).casefold()]
            if state and reading_state != state or q and q.casefold() not in encode(asset).casefold() and not matched_notes:
                continue
            annotations.extend(matched_notes if q else notes)
            available = sum(item['available'] for item in doc['attachments'])
            summary = {key: asset[key] for key in ('id', 'title', 'kind', 'status', 'path', 'direction', 'scope') if key in asset}
            items.append(dict(asset=summary, source_status='local' if available else 'online' if doc['source_candidates'] else 'missing',
                              attachment_count=available, missing_attachment_count=len(doc['attachments']) - available, annotation_count=len(notes), unresolved_count=sum(not note['resolved'] for note in notes),
                              position=doc['position'], reading_state=reading_state, updated_at=(doc['position'] or {}).get('updated_at', '')))
        return {'items': items, 'annotations': annotations, 'stats': {'total': len(items), 'annotations': len(annotations), 'unresolved': sum(not item['resolved'] for item in annotations)}}

    def upload(self, asset_id, name, data, source_url='', version=''):
        asset = self._asset(asset_id)
        text(name, 'name', 255, True)
        text(source_url, 'source_url', 2048)
        text(version, 'version', 128)
        if Path(name).name != name or '\\' in name or not name.lower().endswith('.pdf'):
            raise WorkspaceError('PDF name required')
        if isinstance(data, str):
            try:
                data = base64.b64decode(data, validate=True)
            except (ValueError, TypeError) as exc:
                raise WorkspaceError('Invalid base64') from exc
        if not isinstance(data, bytes) or len(data) > LIMIT or not data.startswith(b'%PDF-'):
            raise WorkspaceError('Invalid or oversized PDF')
        checksum = digest(data)
        with open(self.state_dir / 'publish.lock', 'a+b') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with connect(self.db) as db:
                db.execute('BEGIN IMMEDIATE')
                row = db.execute('SELECT data FROM reading_attachments WHERE asset_id=? AND sha256=?', (asset_id, checksum)).fetchone()
                if row:
                    item = json.loads(row[0])
                    if not self._path(item).exists() and item['path'].startswith('sources/'):
                        atomic_write(self._path(item), data)
                    return {**item, 'available': self._available(item)}
                original = asset.get('path', '')
                imported = asset.get('scope') == 'inbox' and original == 'imports/' + asset_id + '/original' and re.fullmatch(r'[0-9a-f]{32}', asset_id)
                if imported:
                    path = safe_path(self.state_dir, original)
                    imported = path.is_file() and digest(path.read_bytes()) == checksum
                if not imported:
                    total = sum(path.stat().st_size for path in self.sources.rglob('*.pdf') if path.is_file() and not path.is_symlink())
                    if total + len(data) > TOTAL_LIMIT:
                        raise WorkspaceError('Source storage budget exceeded')
                    original = 'sources/' + digest(asset_id) + '/' + checksum + '.pdf'
                    path = safe_path(self.state_dir, original)
                    if path.exists() and digest(path.read_bytes()) != checksum:
                        raise WorkspaceError('Source hash collision', 409)
                    if not path.exists():
                        atomic_write(path, data)
                item = dict(id=uuid.uuid4().hex, asset_id=asset_id, name=name, sha256=checksum, path=original,
                            source_url=source_url, version=version, size=len(data), created_at=now())
                db.execute('INSERT INTO reading_attachments VALUES (?,?,?,?)', (item['id'], asset_id, checksum, encode(item)))
                return {**item, 'available': True}

    def _write(self, data, operation, callback):
        if not isinstance(data, dict):
            raise WorkspaceError('Invalid request')
        op = data.get('operation_id', '')
        text(op, 'operation_id', 256)
        fingerprint = digest(encode({'operation': operation, 'data': data}))
        with connect(self.db) as db:
            db.execute('BEGIN IMMEDIATE')
            if op:
                row = db.execute('SELECT hash,result FROM reading_operations WHERE id=?', (op,)).fetchone()
                if row:
                    if row['hash'] != fingerprint:
                        raise WorkspaceError('Operation conflict', 409)
                    return json.loads(row['result'])
            result = callback(db)
            if op:
                db.execute('INSERT INTO reading_operations VALUES (?,?,?)', (op, fingerprint, encode(result)))
            return result

    def _anchor(self, db, asset, value):
        if not isinstance(value, dict) or value.get('type') not in ('markdown', 'analysis', 'pdf', 'document'):
            raise WorkspaceError('Invalid anchor')
        value = dict(value)
        if value['type'] == 'analysis':
            value['type'] = 'markdown'
        if 'source_hash' in value and (not isinstance(value['source_hash'], str) or not SHA.fullmatch(value['source_hash'])):
            raise WorkspaceError('Invalid source hash')
        for key in ('heading', 'exact', 'prefix', 'suffix', 'page_label'):
            if key in value:
                text(value[key], key, 100000 if key == 'exact' else 4096)
        if value['type'] != 'pdf' and any(key in value for key in ('page_index', 'quads', 'attachment_id', 'page_label')):
            raise WorkspaceError('Invalid anchor fields')
        if value['type'] != 'markdown' and any(key in value for key in ('start', 'end', 'exact', 'prefix', 'suffix')):
            raise WorkspaceError('Invalid anchor fields')
        if 'start' in value or 'end' in value:
            start, end = value.get('start'), value.get('end')
            if type(start) is not int or type(end) is not int or not 0 <= start <= end <= 100000000:
                raise WorkspaceError('Invalid markdown offsets')
        if value['type'] == 'pdf':
            attachment = self._attachment(db, value.get('attachment_id'), asset)
            if value.get('source_hash') and value['source_hash'] != attachment['sha256']:
                raise WorkspaceError('Attachment hash mismatch')
            value['source_hash'] = attachment['sha256']
            page = value.get('page_index')
            if type(page) is not int or not 0 <= page <= 1000000:
                raise WorkspaceError('Invalid PDF page index')
            if 'quads' in value:
                quads = value['quads']
                if not isinstance(quads, list) or len(quads) > 1000:
                    raise WorkspaceError('Invalid PDF rectangles')
                for quad in quads:
                    if (not isinstance(quad, list) or len(quad) != 4 or
                        any(type(coord) not in (int, float) or abs(coord) > 10000000 or not math.isfinite(coord) for coord in quad) or
                        quad[0] == quad[2] or quad[1] == quad[3]):
                        raise WorkspaceError('Invalid PDF rectangle')
        return value

    @staticmethod
    def _validate_note(item):
        tags = item['tags']
        if not isinstance(tags, list) or len(tags) > 50 or any(not isinstance(tag, str) or len(tag) > 128 or '\x00' in tag for tag in tags):
            raise WorkspaceError('Invalid tags')
        if not item['body'].strip() and not item['quote'].strip() and not item['anchor'].get('quads'):
            raise WorkspaceError('Empty annotation')

    def save_position(self, data):
        def save(db):
            asset = data.get('asset_id')
            self._asset(asset)
            value = self._anchor(db, asset, {key: val for key, val in data.items() if key != 'operation_id'})
            state = value.get('reading_state')
            if state is not None and state not in ('queued', 'reading', 'read', 'paused'):
                raise WorkspaceError('Invalid reading state')
            value['updated_at'] = now()
            slot = value['type'] + ':' + value.get('attachment_id', '')
            db.execute('INSERT OR REPLACE INTO reading_positions VALUES (?,?,?)', (asset, slot, encode(value)))
            return value
        return self._write(data, 'position', save)

    def save_annotation(self, data):
        def save(db):
            asset = data.get('asset_id')
            self._asset(asset)
            anchor = self._anchor(db, asset, data.get('anchor', {'type': 'document'}))
            attachment = data.get('attachment_id') or anchor.get('attachment_id') or ''
            if attachment:
                self._attachment(db, attachment, asset)
            if anchor.get('attachment_id') and attachment != anchor['attachment_id']:
                raise WorkspaceError('Attachment mismatch')
            timestamp = now()
            item = dict(id=uuid.uuid4().hex, asset_id=asset, attachment_id=attachment, anchor=anchor,
                        quote=text(data.get('quote', ''), 'quote', 100000), body=text(data.get('body', ''), 'body', 100000),
                        color=text(data.get('color', ''), 'color', 64), kind=text(data.get('kind', ''), 'kind', 64),
                        tags=data.get('tags', []), resolved=False, deleted=False, revision=1, replies=[], created_at=timestamp, updated_at=timestamp)
            self._validate_note(item)
            db.execute('INSERT INTO reading_annotations VALUES (?,?,?)', (item['id'], asset, encode(item)))
            return item
        return self._write(data, 'annotation', save)

    def _change_annotation(self, data, is_reply):
        def change(db):
            ident = identifier(data.get('id') or data.get('annotation_id'), 'annotation_id')
            row = db.execute('SELECT data FROM reading_annotations WHERE id=?', (ident,)).fetchone()
            if not row:
                raise WorkspaceError('Annotation not found', 404)
            item = json.loads(row[0])
            if 'asset_id' in data and data['asset_id'] != item['asset_id']:
                raise WorkspaceError('Annotation asset mismatch', 409)
            if type(data.get('expected_revision')) is not int or data['expected_revision'] != item['revision']:
                raise WorkspaceError('Annotation revision conflict', 409)
            if is_reply:
                item['replies'].append(dict(id=uuid.uuid4().hex, role='user', body=text(data.get('body'), 'body', 100000, True),
                                            task_id=text(data.get('task_id', ''), 'task_id', 256), created_at=now()))
            else:
                for key in ('body', 'quote', 'color', 'kind'):
                    if key in data:
                        item[key] = text(data[key], key, 100000 if key in ('body', 'quote') else 64)
                for key in ('resolved', 'deleted'):
                    if key in data:
                        if type(data[key]) is not bool:
                            raise WorkspaceError('Invalid ' + key)
                        item[key] = data[key]
                if 'tags' in data:
                    item['tags'] = data['tags']
                if 'anchor' in data:
                    item['anchor'] = self._anchor(db, item['asset_id'], data['anchor'])
                    item['attachment_id'] = item['anchor'].get('attachment_id', '')
                self._validate_note(item)
            item['revision'] += 1
            item['updated_at'] = now()
            db.execute('UPDATE reading_annotations SET data=? WHERE id=?', (encode(item), ident))
            return item
        return self._write(data, 'reply' if is_reply else 'update_annotation', change)

    def update_annotation(self, data):
        return self._change_annotation(data, False)

    def reply(self, data):
        return self._change_annotation(data, True)

    def bookmark(self, data):
        def save(db):
            asset = data.get('asset_id')
            self._asset(asset)
            if data.get('action') == 'delete':
                ident = identifier(data.get('id'))
                if not db.execute('DELETE FROM reading_bookmarks WHERE id=? AND asset_id=?', (ident, asset)).rowcount:
                    raise WorkspaceError('Bookmark not found', 404)
                return {'id': ident, 'deleted': True}
            item = {'id': uuid.uuid4().hex, 'asset_id': asset, 'anchor': self._anchor(db, asset, data.get('anchor', {'type': 'document'})),
                    'title': text(data.get('title', ''), 'title', 512), 'created_at': now()}
            db.execute('INSERT INTO reading_bookmarks VALUES (?,?,?)', (item['id'], asset, encode(item)))
            return item
        return self._write(data, 'bookmark', save)

    def export(self, asset_id, format='json'):
        doc = self.document(asset_id)
        if format == 'json':
            return encode(doc)
        if format == 'markdown':
            attachments = {item['id']: item for item in doc['attachments']}
            sections = ['# ' + doc['asset'].get('title', asset_id)]
            for note in doc['annotations']:
                metadata = {key: value for key, value in note.items() if key not in ('body', 'quote', 'replies')}
                metadata['attachment'] = attachments.get(note['attachment_id'])
                sections.append('## Annotation ' + note['id'] + '\n\n' +
                                'Metadata: `' + encode(metadata).replace('`', '\\u0060') + '`\n\n' +
                                'Quote:\n\n' + '\n'.join('> ' + line for line in note['quote'].split('\n')) + '\n\n' +
                                'Body:\n\n' + note['body'] + '\n\n' +
                                '\n\n'.join('Reply ' + encode({key: value for key, value in reply.items() if key != 'body'}) + '\n\n' + reply['body'] for reply in note['replies']))
            return '\n\n'.join(sections)
        raise WorkspaceError('Invalid export format')

    def _url(self, url):
        text(url, 'url', 2048, True)
        try:
            parsed = urlsplit(url)
            port = parsed.port
        except ValueError as exc:
            raise WorkspaceError('Invalid URL') from exc
        if parsed.scheme not in ('http', 'https') or parsed.hostname not in HOSTS or parsed.username or parsed.password or port not in (None, 80, 443):
            raise WorkspaceError('Download host not allowed')
        return parsed

    def _fetch(self, url):
        for _ in range(6):
            parsed = self._url(url)
            addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == 'https' else 80), type=socket.SOCK_STREAM)
            if not addresses or any(not ipaddress.ip_address(entry[4][0]).is_global for entry in addresses):
                raise WorkspaceError('Download address is not public')
            address = addresses[0][4]
            sock = socket.create_connection(address, timeout=15)
            try:
                if parsed.scheme == 'https':
                    sock = ssl.create_default_context().wrap_socket(sock, server_hostname=parsed.hostname)
                connection = http.client.HTTPConnection(parsed.hostname, timeout=15)
                connection.sock = sock
                path = parsed.path or '/'
                if parsed.query:
                    path += '?' + parsed.query
                connection.request('GET', path, headers={'Host': parsed.netloc, 'Accept': 'application/pdf', 'User-Agent': 'FrontierLab/1'})
                response = connection.getresponse()
                if response.status in (301, 302, 303, 307, 308):
                    location = response.getheader('Location')
                    if not location:
                        raise WorkspaceError('Redirect missing location')
                    url = urljoin(url, location)
                    continue
                if response.status != 200 or response.getheader('Content-Type', '').split(';')[0].strip().lower() != 'application/pdf':
                    raise WorkspaceError('Download did not return a PDF')
                length = response.getheader('Content-Length')
                if length and (not length.isdigit() or int(length) > LIMIT):
                    raise WorkspaceError('Download exceeds size limit')
                data = response.read(LIMIT + 1)
                if len(data) > LIMIT or not data.startswith(b'%PDF-') or length and len(data) != int(length):
                    raise WorkspaceError('Invalid or incomplete PDF')
                return data
            finally:
                sock.close()
        raise WorkspaceError('Too many redirects')

    def _job(self, job):
        with connect(self.db) as db:
            db.execute('INSERT OR REPLACE INTO reading_downloads VALUES (?,?)', (job['id'], encode(job)))

    def start_download(self, asset_id, url='', version=''):
        self._asset(asset_id)
        text(version, 'version', 128)
        if not url:
            candidates = self.document(asset_id)['source_candidates']
            if not candidates:
                raise WorkspaceError('No PDF source')
            url = candidates[0]['url']
            version = version or candidates[0]['version']
        self._url(url)
        job = {'id': uuid.uuid4().hex, 'status': 'queued', 'error': ''}
        self._job(job)
        def run():
            job['status'] = 'downloading'
            self._job(job)
            try:
                data = self._fetch(url)
                job['attachment'] = self.upload(asset_id, 'source.pdf', data, source_url=url, version=version)
                job['status'] = 'complete'
            except Exception as exc:
                job.update(status='failed', error=str(exc) or type(exc).__name__)
            self._job(job)
        threading.Thread(target=run, daemon=True).start()
        return dict(job)

    def download_status(self, id):
        identifier(id)
        with connect(self.db) as db:
            row = db.execute('SELECT data FROM reading_downloads WHERE id=?', (id,)).fetchone()
        if not row:
            raise WorkspaceError('Download not found', 404)
        return json.loads(row[0])
