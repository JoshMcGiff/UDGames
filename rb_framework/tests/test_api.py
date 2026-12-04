"""The public check(pack, text) and the HTTP server: results and errors match docs/api/*.schema.json."""
import json, threading, urllib.error, urllib.request
import pytest
jsonschema = pytest.importorskip('jsonschema')
from udgames import API_VERSION, check
from udgames.serve import make_server


def test_check_result(toy_pack, schemas):
    r = check(toy_pack, 'these dog barks')
    jsonschema.validate(r, schemas['check-response'])
    assert json.loads(json.dumps(r)) == r
    assert (r['api_version'], r['pack'], r['verdict']) == (API_VERSION, 'toy', 'error')
    assert r['flags'] == [{'rule': 'agreement.det_noun', 'level': 'hard', 'message': "'these dog': a plural determiner before a singular noun",
                           'tier': None, 'explanation': None}]          # the toy pack has no tiers file and no statements


@pytest.mark.parametrize('text, verdict', [('these dog barks', 'error'), ('very very good', 'hint'), ('these dogs bark', 'ok'), ('', 'ok'), ('   ', 'ok')])
def test_verdicts(toy_pack, schemas, text, verdict):
    r = check(toy_pack, text); jsonschema.validate(r, schemas['check-response'])
    assert r['verdict'] == verdict and r['text'] == text


def test_check_refuses_non_text(toy_pack):
    with pytest.raises(TypeError): check(toy_pack, b'these dog barks')


@pytest.fixture
def server(toy_pack):
    srv = make_server(toy_pack, port=0, max_chars=40, log=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{srv.server_address[1]}'
    srv.shutdown(); srv.server_close()


def call(url, method='GET', body=None, ctype='application/json', raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method, headers={'Content-Type': ctype} if data is not None else {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())


def test_serve_check_and_health(server, toy_pack, schemas):
    st, body = call(server + '/check', 'POST', {'text': 'these dog barks'})
    assert st == 200; jsonschema.validate(body, schemas['check-response'])
    assert body == check(toy_pack, 'these dog barks')
    st, body = call(server + '/check', 'POST', {'text': 'very very good', 'pack': 'toy'})
    assert st == 200 and body['verdict'] == 'hint'
    st, body = call(server + '/health'); jsonschema.validate(body, schemas['health-response'])
    assert st == 200 and body['pack'] == 'toy' and body['max_chars'] == 40
    jsonschema.validate({'text': 'x', 'pack': 'toy'}, schemas['check-request'])


@pytest.mark.parametrize('method, path, kw, status, code', [
    ('POST', '/check', {'body': {'text': 'x' * 41}}, 413, 'too_large'),
    ('POST', '/check', {'body': {'txt': 'a'}}, 400, 'bad_request'),
    ('POST', '/check', {'body': {'text': 1}}, 400, 'bad_request'),
    ('POST', '/check', {'body': {'text': 'a', 'pack': 'xx'}}, 400, 'wrong_pack'),
    ('POST', '/check', {'raw': b'{nope'}, 400, 'bad_request'),
    ('POST', '/check', {'raw': b'[1]'}, 400, 'bad_request'),
    ('POST', '/check', {'body': {'text': 'a'}, 'ctype': 'text/plain'}, 415, 'unsupported_media_type'),
    ('GET', '/check', {}, 405, 'method_not_allowed'),
    ('POST', '/health', {'body': {}}, 405, 'method_not_allowed'),
    ('GET', '/other', {}, 404, 'not_found'),
    ('POST', '/check', {'body': {'text': 'not in the parse cache'}}, 500, 'internal'),     # backend cache cannot parse it
])
def test_serve_errors(server, schemas, method, path, kw, status, code):
    st, body = call(server + path, method, **kw)
    jsonschema.validate(body, schemas['error'])
    assert (st, body['error']['code']) == (status, code)
    assert 'Traceback' not in body['error']['message']
