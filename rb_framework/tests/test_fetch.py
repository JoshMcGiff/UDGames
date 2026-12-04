"""The data section and fetch-data: spec checks, verification, copying, downloading, unpacking, refusing bad files."""
import functools, hashlib, http.server, io, os, threading, zipfile
import pytest
from conftest import write_pack
from udgames import fetch
from udgames.core import LangPack


def sha(b): return hashlib.sha256(b).hexdigest()


def entry(path, data, source, extra=''):
    return f"    - {{path: {path}, source: '{source}', licence: CC0-1.0, sha256: {sha(data)}{extra}}}\n"


@pytest.fixture
def http_dir(tmp_path):
    """a local HTTP server over a folder: -> (folder, base URL)"""
    d = tmp_path / 'served'; d.mkdir()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(d)))
    srv.RequestHandlerClass.log_message = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield d, f'http://127.0.0.1:{srv.server_address[1]}'
    srv.shutdown()


def test_shipped_data_verifies(toy_pack):
    assert fetch.verify(LangPack(toy_pack, load_code=False)) == []
    fetch.require(LangPack(toy_pack, load_code=False))


@pytest.mark.parametrize('bad, match', [
    ("    - {path: a.txt, source: pack, sha256: " + '0' * 64 + "}\n", 'no licence'),
    ("    - {path: a.txt, source: pack, licence: x}\n", 'sha256'),
    ("    - {path: a.txt, source: ftp://x, licence: x, sha256: " + '0' * 64 + "}\n", 'source'),
    ("    - {path: ../a.txt, source: pack, licence: x, sha256: " + '0' * 64 + "}\n", 'relative'),
    ("    - {path: /abs/a.txt, source: pack, licence: x, sha256: " + '0' * 64 + "}\n", 'relative'),
])
def test_spec_errors(tmp_path, bad, match):
    pk = LangPack(write_pack(str(tmp_path / 'p'), data_files=bad), load_code=False)
    with pytest.raises(fetch.DataError, match=match): fetch.spec(pk)


def test_missing_and_changed_are_reported(toy_pack):
    pk = LangPack(toy_pack, load_code=False); p = os.path.join(toy_pack, 'data', 'tb.conllu')
    open(p, 'ab').write(b'\n')
    assert 'sha256' in fetch.verify(pk)[0]
    with pytest.raises(fetch.DataError, match='fetch-data'): fetch.require(pk)
    os.remove(p)
    assert fetch.verify(pk) == ['tb.conllu: missing']


def test_download_verify_unpack(tmp_path, http_dir):
    served, url = http_dir
    plain = b'one\ttwo\n'; (served / 'plain.txt').write_bytes(plain)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('repo-abc/data/a.jsonl', '{"x": 1}\n'); z.writestr('repo-abc/data/b.jsonl', '{"x": 2}\n')
        z.writestr('repo-abc/README.md', 'not this'); z.writestr('../evil.jsonl', 'kept by its file name only')
    zb = buf.getvalue(); (served / 'repo.zip').write_bytes(zb)
    files = entry('plain.txt', plain, f'{url}/plain.txt') + entry('sub/repo.zip', zb, f'{url}/repo.zip', ", unpack: {members: '*.jsonl', to: bench}")
    d = write_pack(str(tmp_path / 'p'), data_files=files); pk = LangPack(d, load_code=False)
    assert len(fetch.verify(pk)) == 2
    fetch.fetch(pk, log=lambda *a: None)
    assert open(os.path.join(d, 'data', 'plain.txt'), 'rb').read() == plain
    assert sorted(os.listdir(os.path.join(d, 'data', 'bench'))) == ['a.jsonl', 'b.jsonl', 'evil.jsonl']
    assert not os.path.exists(os.path.join(d, 'evil.jsonl'))
    assert fetch.verify(pk) == []


def test_wrong_download_is_not_kept(tmp_path, http_dir):
    served, url = http_dir
    (served / 'f.txt').write_bytes(b'what the server has')
    d = write_pack(str(tmp_path / 'p'), data_files=entry('f.txt', b'what lang.yaml expects', f'{url}/f.txt'))
    with pytest.raises(fetch.DataError, match='nothing kept'): fetch.fetch(LangPack(d, load_code=False), log=lambda *a: None)
    assert os.listdir(os.path.join(d, 'data')) == ['tb.conllu']


def test_from_local_folder(tmp_path):
    src = tmp_path / 'mirror'; src.mkdir(); body = b'local copy'; (src / 'f.txt').write_bytes(body)
    d = write_pack(str(tmp_path / 'p'), data_files=entry('f.txt', body, 'https://example.invalid/f.txt'))
    fetch.fetch(LangPack(d, load_code=False), source_dir=str(src), log=lambda *a: None)
    assert open(os.path.join(d, 'data', 'f.txt'), 'rb').read() == body


def test_pack_file_cannot_be_fetched(toy_pack):
    os.remove(os.path.join(toy_pack, 'data', 'tb.conllu'))
    with pytest.raises(fetch.DataError, match='shipped with the pack'): fetch.fetch(LangPack(toy_pack, load_code=False), log=lambda *a: None)


def test_derived_file_needs_prepare_data(tmp_path):
    d = write_pack(str(tmp_path / 'p'), data_files="    - {path: index.json, derived_from: tb.conllu, licence: CC0-1.0}\n")
    with pytest.raises(fetch.DataError, match='prepare_data'): fetch.fetch(LangPack(d, load_code=False), log=lambda *a: None)
    open(os.path.join(d, 'adapter.py'), 'w').write(
        "import os\ndef prepare_data(pack):\n    open(os.path.join(pack.path, 'data', 'index.json'), 'w').write('{}')\n")
    fetch.fetch(LangPack(d, load_code=False), log=lambda *a: None)
    assert os.path.isfile(os.path.join(d, 'data', 'index.json'))


def test_optional_local_file(tmp_path):
    body = b'distributed separately'
    files = f"    - {{path: bench.tsv, source: local, optional: true, licence: x, sha256: {sha(body)}}}\n"
    d = write_pack(str(tmp_path / 'p'), data_files=files); pk = LangPack(d, load_code=False)
    assert fetch.verify(pk) == [] and fetch.verify(pk, include_optional=True) == ['bench.tsv: missing (optional)']
    fetch.require(pk); fetch.fetch(pk, log=lambda *a: None)                     # absent and optional: fine
    assert not fetch.present(pk, 'bench.tsv')
    src = tmp_path / 'mirror'; src.mkdir(); (src / 'bench.tsv').write_bytes(body)
    fetch.fetch(pk, source_dir=str(src), log=lambda *a: None)
    assert fetch.present(pk, 'bench.tsv') and fetch.verify(pk, include_optional=True) == []
    open(os.path.join(d, 'data', 'bench.tsv'), 'ab').write(b'!')                # present but different: always a problem
    assert 'sha256' in fetch.verify(pk)[0]
