#!/usr/bin/env python3
"""Serve the read-only design preview and published knowledge files."""
import argparse
import functools
import subprocess
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = '/.planning/sketches/001-knowledge-workspace/index.html'
PUBLIC = {'papers', 'assets', 'comparisons', 'learning', 'reports', 'reproductions', 'indices', 'docs'}


class PreviewHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        path = unquote(urlsplit(self.path).path)
        if path == '/':
            self.send_response(302)
            self.send_header('Location', PREVIEW)
            self.end_headers()
            return None
        target = (Path(self.directory) / path.lstrip('/')).resolve()
        root = Path(self.directory).resolve()
        if not target.is_relative_to(root):
            self.send_error(404)
            return None
        parts = target.relative_to(root).parts
        visible = (parts and parts[0] in PUBLIC) or parts[:2] == ('.planning', 'sketches')
        if not visible or not target.is_file() or any(p.startswith('.') for p in parts[1:]):
            self.send_error(404)
            return None
        return super().send_head()

    def list_directory(self, path):
        self.send_error(404)
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', default=8765, type=int)
    args = parser.parse_args()
    subprocess.run([sys.executable, str(ROOT / 'scripts/export_knowledge_preview.py')], check=True)
    handler = functools.partial(PreviewHandler, directory=str(ROOT))
    with ThreadingHTTPServer((args.host, args.port), handler) as server:
        print(f'FrontierLab preview: http://{args.host}:{args.port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
