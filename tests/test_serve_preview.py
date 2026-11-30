import functools
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from serve_preview import PreviewHandler, PREVIEW


def test_preview_serves_public_files_and_rejects_private_paths(tmp_path):
    preview = tmp_path / PREVIEW.lstrip('/')
    preview.parent.mkdir(parents=True)
    preview.write_text('preview', encoding='utf-8')
    paper = tmp_path / 'papers/a.md'
    paper.parent.mkdir()
    paper.write_text('paper', encoding='utf-8')
    secret = tmp_path / '.git/config'
    secret.parent.mkdir()
    secret.write_text('secret', encoding='utf-8')
    (tmp_path / 'papers/secret.md').symlink_to(secret)
    handler = functools.partial(PreviewHandler, directory=str(tmp_path))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            assert urllib.request.urlopen(base).read() == b'preview'
            assert urllib.request.urlopen(base + '/papers/a.md').read() == b'paper'
            for path in ('/.git/config', '/papers/', '/%2e%2e/.git/config', '/papers/secret.md'):
                try:
                    urllib.request.urlopen(base + path)
                except urllib.error.HTTPError as exc:
                    assert exc.code == 404
                else:
                    raise AssertionError(f'Private path exposed: {path}')
        finally:
            server.shutdown()
            thread.join()
