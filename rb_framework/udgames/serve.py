"""udgames serve <pack>: the public check() over HTTP (standard library only). Endpoints and schemas: docs/api/README.md.

    POST /check    {"text": "..."}         -> 200 check-response.schema.json
    GET  /health                           -> 200 health-response.schema.json
    anything wrong                         -> 4xx / 500 error.schema.json  {"api_version": "1", "error": {"code", "message"}}

One pack per server: a pack's adapter may keep process-wide state, so two packs do not share a process. Requests are
handled one at a time per pack (udgames.api's lock). Binds to 127.0.0.1 unless --host says otherwise."""
import json, sys, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import api

MAX_BODY = 1 << 20               # bytes


def make_server(pack, host='127.0.0.1', port=8000, max_chars=10000, log=True):
    pk, _, version = api.load(pack)
    health = {'status': 'ok', 'api_version': api.API_VERSION, 'pack': pk.code, 'pack_version': version, 'max_chars': max_chars,
              'tiers': api.info(pk)['tiers']}                    # the pack's difficulty tiers, easiest first (or null)

    class Handler(BaseHTTPRequestHandler):
        server_version = 'udgames-serve/' + api.API_VERSION

        def _send(self, status, obj):
            body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(body)))
            self.end_headers(); self.wfile.write(body)

        def _error(self, status, code, message):
            self._send(status, {'api_version': api.API_VERSION, 'error': {'code': code, 'message': message}})

        def do_GET(self):
            if self.path.split('?')[0] == '/health': return self._send(200, health)
            if self.path.split('?')[0] == '/check': return self._error(405, 'method_not_allowed', 'use POST /check with a JSON body {"text": "..."}')
            self._error(404, 'not_found', f'no endpoint {self.path.split("?")[0]}: POST /check, GET /health')

        def do_POST(self):
            if self.path.split('?')[0] != '/check':
                if self.path.split('?')[0] == '/health': return self._error(405, 'method_not_allowed', 'use GET /health')
                return self._error(404, 'not_found', f'no endpoint {self.path.split("?")[0]}: POST /check, GET /health')
            ctype = (self.headers.get('Content-Type') or '').split(';')[0].strip().lower()
            if ctype != 'application/json': return self._error(415, 'unsupported_media_type', 'send Content-Type: application/json')
            try: n = int(self.headers.get('Content-Length') or 0)
            except ValueError: return self._error(400, 'bad_request', 'Content-Length is not a number')
            if n > MAX_BODY: return self._error(413, 'too_large', f'the body is over {MAX_BODY} bytes')
            try: req = json.loads(self.rfile.read(n).decode('utf-8'))
            except (UnicodeDecodeError, ValueError): return self._error(400, 'bad_request', 'the body is not UTF-8 JSON')
            if not isinstance(req, dict): return self._error(400, 'bad_request', 'the body must be a JSON object {"text": "..."}')
            extra = sorted(set(req) - {'text', 'pack'})
            if extra: return self._error(400, 'bad_request', f'unknown field(s): {", ".join(extra)}')
            if not isinstance(req.get('text'), str): return self._error(400, 'bad_request', '"text" must be a string')
            if 'pack' in req and req['pack'] != pk.code: return self._error(400, 'wrong_pack', f'this server checks pack {pk.code!r}, not {req["pack"]!r}')
            if len(req['text']) > max_chars: return self._error(413, 'too_large', f'"text" is over {max_chars} characters')
            try: return self._send(200, api.check(pk, req['text']))
            except Exception as e:                           # never a traceback to the client; the server log has it
                traceback.print_exc(file=sys.stderr)
                return self._error(500, 'internal', f'the check failed ({type(e).__name__})')

        def log_message(self, fmt, *args):
            if log: sys.stderr.write('%s - %s\n' % (self.address_string(), fmt % args))

    return ThreadingHTTPServer((host, port), Handler)


def main(pack, host, port, max_chars):
    srv = make_server(pack, host, port, max_chars)
    h, p = srv.server_address[:2]
    print(f'udgames serve: pack {api.load(pack)[0].code} on http://{h}:{p}  (POST /check, GET /health; Ctrl+C stops)', file=sys.stderr)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()
