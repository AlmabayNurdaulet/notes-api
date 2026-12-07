#!/usr/bin/env python3
import json
import os
import re
import time
from http.server import HTTPServer, BaseHTTPRequestHandler

from metrics_setup import instrument

notes = {}
NOTES_LIMIT = int(os.environ.get('NOTES_LIMIT', 100))


def _route_label(path):
    path = path.split('?', 1)[0]
    if path in ('/', '/healthz', '/metrics', '/notes'):
        return path
    if path.startswith('/notes/'):
        return '/notes/<id>'
    return 'unmatched'


class Handler(BaseHTTPRequestHandler):
    def handle_one_request(self):
        self._metrics_started = time.perf_counter()
        super().handle_one_request()

    def send_response(self, code, message=None):
        super().send_response(code, message)
        if getattr(self, 'path', None) != '/metrics':
            route = _route_label(getattr(self, 'path', ''))
            instrument.observe(
                getattr(self, 'command', 'UNKNOWN'),
                route,
                code,
                time.perf_counter() - getattr(self, '_metrics_started', time.perf_counter()),
            )

    def _send_json(self, code, data):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        if self.path == '/metrics':
            body = instrument.registry()
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain; version=0.0.4; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == '/healthz':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'OK')
            return

        if self.path == '/':
            self._send_json(200, {'notes': list(notes.values())})
            return

        if self.path.startswith('/notes/'):
            note_id = self.path.split('/')[-1]
            if note_id in notes:
                self._send_json(200, notes[note_id])
                return
            self._send_json(404, {'error': 'not found'})
            return

        self._send_json(404, {'error': 'not found'})

    def do_POST(self):
        if self.path == '/notes':
            if len(notes) >= NOTES_LIMIT:
                self._send_json(400, {'error': 'note limit reached'})
                return

            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length) if length else b'{}'
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                self._send_json(400, {'error': 'invalid json'})
                return

            note_id = str(len(notes) + 1)
            notes[note_id] = {'id': note_id, 'text': data.get('text', '')}
            self._send_json(201, notes[note_id])
            return

        self._send_json(404, {'error': 'not found'})

    def log_message(self, format, *args):
        pass


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    server = HTTPServer(('0.0.0.0', port), Handler)
    print(f'Starting on port {port}')
    server.serve_forever()
