import sys
import socket
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from workspace_common import WorkspaceError, digest
from workspace_reading import ReadingStore


class Library:
    def __init__(self):
        self.item = {'id': 'materials/note.md', 'title': 'Note', 'markdown': '# 原文', 'metadata': {'arxiv': '2410.12345v2'}}

    def asset(self, identifier):
        if identifier != self.item['id']:
            raise WorkspaceError('missing', 404)
        return self.item

    def search(self, **kwargs):
        return {'results': [self.item]}


@pytest.fixture
def store(tmp_path):
    return ReadingStore(tmp_path, tmp_path / '.frontierlab', Library())


def test_document_attachments_positions_and_desk(store):
    asset = 'materials/note.md'
    pdf = b'%PDF-1.4\nexample'
    attachment = store.upload(asset, 'paper.pdf', pdf, version='v1')
    assert store.upload(asset, 'paper.pdf', pdf, version='v1')['id'] == attachment['id']
    assert store.file(attachment['id']).read_bytes() == pdf
    with pytest.raises(WorkspaceError):
        store.upload(asset, 'bad.pdf', b'bad')
    markdown = store.save_position({'asset_id': asset, 'type': 'markdown', 'heading': 'one', 'reading_state': 'reading'})
    store.save_position({'asset_id': asset, 'type': 'pdf', 'attachment_id': attachment['id'], 'page_index': 3})
    doc = store.document(asset)
    assert doc['source_hash'] == digest('# 原文')
    assert len(doc['positions']) == 2 and markdown['heading'] == 'one'
    assert doc['source_candidates'][0]['url'].endswith('2410.12345v2.pdf')
    assert store.desk()['items'][0]['reading_state'] == 'reading'
    store.file(attachment['id']).unlink()
    assert not store.document(asset)['attachments'][0]['available']


def test_saved_download_link_survives_missing_pdf_and_restart(store, monkeypatch):
    asset = 'materials/note.md'
    url = 'https://arxiv.org/pdf/2410.12345v2.pdf'
    pdf = b'%PDF-1.4\nexample'
    attachment = store.upload(asset, 'paper.pdf', pdf, source_url=url, version='v2')
    assert len(store.document(asset)['source_candidates']) == 1
    store.file(attachment['id']).unlink()
    store.library.item['metadata'] = {}
    restarted = ReadingStore(store.root, store.state_dir, store.library)
    doc = restarted.document(asset)
    assert not doc['attachments'][0]['available']
    assert doc['source_candidates'] == [{'url': url, 'version': 'v2', 'label': '已记录的下载来源'}]
    fetched = []
    monkeypatch.setattr(restarted, '_fetch', lambda source: fetched.append(source) or pdf)
    job = restarted.start_download(asset)
    for _ in range(100):
        result = restarted.download_status(job['id'])
        if result['status'] in ('complete', 'failed'):
            break
        threading.Event().wait(.01)
    assert result['status'] == 'complete' and fetched == [url]
    assert restarted.file(attachment['id']).read_bytes() == pdf


def test_annotations_conflicts_idempotency_and_restart(store):
    asset = 'materials/note.md'
    data = {'asset_id': asset, 'body': 'hello', 'anchor': {'type': 'document'}, 'operation_id': 'one'}
    note = store.save_annotation(data)
    assert store.save_annotation(data) == note
    with pytest.raises(WorkspaceError) as error:
        store.save_annotation({**data, 'body': 'other'})
    assert error.value.status == 409
    note = store.reply({'id': note['id'], 'body': 'reply', 'task_id': 'task', 'expected_revision': 1})
    assert note['replies'][0]['role'] == 'user' and note['revision'] == 2
    with pytest.raises(WorkspaceError) as error:
        store.update_annotation({'id': note['id'], 'expected_revision': 1, 'body': 'stale'})
    assert error.value.status == 409
    note = store.update_annotation({'id': note['id'], 'expected_revision': 2, 'deleted': True})
    restarted = ReadingStore(store.root, store.state_dir, store.library)
    assert restarted.document(asset)['annotations'][0] == note
    bookmark = store.bookmark({'asset_id': asset, 'anchor': {'type': 'document'}})
    store.bookmark({'asset_id': asset, 'id': bookmark['id'], 'action': 'delete'})
    assert not store.document(asset)['bookmarks']


def test_download_rejects_internal_and_preserves_failure(store, monkeypatch):
    with pytest.raises(WorkspaceError):
        store.start_download('materials/note.md', 'http://127.0.0.1/file.pdf')
    monkeypatch.setattr(store, '_fetch', lambda url: (_ for _ in ()).throw(WorkspaceError('network unavailable')))
    job = store.start_download('materials/note.md', 'https://arxiv.org/pdf/2410.12345.pdf')
    for _ in range(1000):
        result = store.download_status(job['id'])
        if result['status'] in ('failed', 'complete'):
            break
        threading.Event().wait(.005)
    assert result['status'] == 'failed' and result['error'] == 'network unavailable'


def test_dns_rebinding_and_redirect_hosts_are_rejected(store, monkeypatch):
    monkeypatch.setattr(socket, 'getaddrinfo', lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', 443))])
    with pytest.raises(WorkspaceError, match='not public'):
        store._fetch('https://arxiv.org/pdf/a.pdf')
    with pytest.raises(WorkspaceError):
        store._url('https://arxiv.org.evil.example/a.pdf')
    with pytest.raises(WorkspaceError):
        store._url('https://arxiv.org@127.0.0.1/a.pdf')


def test_download_pins_address_and_rechecks_redirect(store, monkeypatch):
    import workspace_reading as reading
    calls = []
    monkeypatch.setattr(socket, 'getaddrinfo', lambda *args, **kwargs: [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('8.8.8.8', 80))])
    class Socket:
        def close(self):
            pass
    monkeypatch.setattr(socket, 'create_connection', lambda address, timeout: calls.append(address) or Socket())
    class Response:
        status = 302
        def getheader(self, name, default=None):
            return 'http://127.0.0.1/private' if name == 'Location' else default
    class Connection:
        def __init__(self, *args, **kwargs):
            pass
        def request(self, *args, **kwargs):
            pass
        def getresponse(self):
            return Response()
    monkeypatch.setattr(reading.http.client, 'HTTPConnection', Connection)
    with pytest.raises(WorkspaceError, match='host not allowed'):
        store._fetch('http://arxiv.org/pdf/a.pdf')
    assert calls == [('8.8.8.8', 80)]


def test_imported_pdf_is_reused(store):
    ident = 'a' * 32
    pdf = b'%PDF-1.4\nimported'
    original = store.state_dir / 'imports' / ident / 'original'
    original.parent.mkdir(parents=True)
    original.write_bytes(pdf)
    store.library.item = {'id': ident, 'scope': 'inbox', 'path': f'imports/{ident}/original', 'markdown': '', 'metadata': {}}
    attachment = store.upload(ident, 'import.pdf', pdf)
    assert attachment['path'] == f'imports/{ident}/original'
    assert store.file(attachment['id']) == original
    assert not list(store.sources.rglob('*.pdf'))


def test_anchor_shapes_and_pdf_rectangles(store):
    asset = 'materials/note.md'
    attachment = store.upload(asset, 'paper.pdf', b'%PDF-1.4\ncontent', version='v2')
    pdf = {'type': 'pdf', 'attachment_id': attachment['id'], 'source_hash': attachment['sha256'], 'page_index': 2}
    note = store.save_annotation({'asset_id': asset, 'anchor': {**pdf, 'quads': [[90, 80, 10, 20]]}})
    assert note['anchor']['quads'] == [[90, 80, 10, 20]]
    invalid = [
        {**pdf, 'page_index': -1}, {**pdf, 'page_index': True}, {**pdf, 'page_index': 1000001},
        {**pdf, 'quads': [[0, 0, float('nan'), 1]]}, {**pdf, 'quads': [[0, 0, 0, 1]]},
        {**pdf, 'quads': [[0, 0, 10000001, 1]]}, {**pdf, 'quads': [[0, 0, True, 1]]},
        {**pdf, 'quads': 'bad'}, {**pdf, 'source_hash': 'a' * 64},
        {'type': 'markdown', 'start': 3, 'end': 2}, {'type': 'markdown', 'start': -1, 'end': 2},
        {'type': 'markdown', 'start': 1}, {'type': 'markdown', 'heading': []},
        {'type': 'document', 'quads': [[0, 0, 1, 1]]},
    ]
    for anchor in invalid:
        with pytest.raises(WorkspaceError):
            store.save_annotation({'asset_id': asset, 'anchor': anchor, 'body': 'body'})
    store.bookmark({'asset_id': asset, 'anchor': pdf})
    store.save_position({'asset_id': asset, **pdf})
    with pytest.raises(WorkspaceError):
        store.save_annotation({'asset_id': asset, 'anchor': {**pdf, 'quads': []}})


def test_annotation_boundary_checks(store):
    asset = 'materials/note.md'
    for data in ({}, {'body': '   '}, {'body': 'x', 'tags': ['x'] * 51},
                 {'body': 'x', 'kind': 'x' * 65}, {'body': 'x', 'color': 'x' * 65}):
        with pytest.raises(WorkspaceError):
            store.save_annotation({'asset_id': asset, **data})
    note = store.save_annotation({'asset_id': asset, 'quote': 'quoted'})
    for method in (store.reply, store.update_annotation):
        with pytest.raises(WorkspaceError):
            method({'id': note['id'], 'asset_id': 'other', 'expected_revision': 1, 'body': 'x'})
    with pytest.raises(WorkspaceError):
        store.update_annotation({'id': note['id'], 'expected_revision': 1, 'quote': ''})
    with pytest.raises(WorkspaceError):
        store.update_annotation({'id': note['id'], 'expected_revision': 1, 'tags': ['x'] * 51})


def test_markdown_export_full_thread_and_missing_sources(store):
    asset = 'materials/note.md'
    attachment = store.upload(asset, 'paper.pdf', b'%PDF-1.4\ncontent', version='v3')
    anchor = {'type': 'pdf', 'attachment_id': attachment['id'], 'source_hash': attachment['sha256'], 'page_index': 1}
    note = store.save_annotation({'asset_id': asset, 'anchor': anchor, 'quote': 'quoted text', 'body': 'note text'})
    store.reply({'id': note['id'], 'expected_revision': 1, 'body': 'reply text', 'task_id': 'task-1'})
    exported = store.export(asset, 'markdown')
    for value in ('quoted text', 'note text', 'reply text', 'task-1', 'v3', attachment['sha256'], attachment['id'], 'resolved', 'page_index'):
        assert value in exported
    assert store.desk()['items'][0]['attachment_count'] == 1
    store.file(attachment['id']).unlink()
    item = store.desk()['items'][0]
    assert item['attachment_count'] == 0
    assert item['source_status'] != 'local'
