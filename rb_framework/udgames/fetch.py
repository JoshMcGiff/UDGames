"""The data a pack needs (lang.yaml `data:`), and `fetch-data`: download it into the pack's data folder and verify it.

Every file is listed with where it comes from, its licence and its sha256 (docs/language-pack-spec.md, "Data"):

    data:
      dir: data                                  # the pack's data folder (relative to the pack); the pack reads data only from here
      files:
        - path: ga_idt-ud-train.conllu           # relative to dir
          source: https://...                    # a URL (fetch-data downloads it) | pack (shipped with the pack) | local (put there by hand)
          licence: CC BY-SA 3.0
          sha256: 4d3b...
          unpack: {members: 'blimp-*/data/*.jsonl', to: blimp}     # optional, zip files: extract these members (by file name) into dir/to
          optional: true                         # optional: the pack runs without it (a file present must still match its sha256)
        - path: bunamo_data/bunamo_index.json
          derived_from: bunamo_data/BuNaMo-master.zip               # built by the pack's adapter.prepare_data(pack); no sha256
          licence: ODbL 1.0
"""
import fnmatch, hashlib, os, shutil, tempfile, urllib.request, zipfile

USER_AGENT = 'udgames-fetch-data/1'
SOURCES = ('pack', 'local')


class DataError(Exception):
    pass


def spec(pack):
    """-> (data dir, [file entries]) from lang.yaml, checked for the required keys"""
    d = pack.cfg.get('data')
    if not isinstance(d, dict) or 'files' not in d: raise DataError(f'{pack.code}: lang.yaml has no data: section with files: (docs/language-pack-spec.md)')
    files = d['files'] or []
    for f in files:
        where = f"{pack.code}: data file {f.get('path')!r}"
        if not f.get('path') or os.path.isabs(f['path']) or '..' in f['path'].replace('\\', '/').split('/'):
            raise DataError(f'{where}: path must be relative to the data dir, without ..')
        if not f.get('licence'): raise DataError(f'{where}: no licence')
        if 'derived_from' in f: continue
        if not f.get('source'): raise DataError(f'{where}: no source (a URL, pack or local)')
        if not (f['source'] in SOURCES or f['source'].startswith(('https://', 'http://'))): raise DataError(f'{where}: source must be a URL, pack or local')
        if not f.get('sha256') or len(f['sha256']) != 64: raise DataError(f'{where}: sha256 missing or not 64 hex digits')
    return data_dir(pack), files


def data_dir(pack):
    d = (pack.cfg.get('data') or {}).get('dir', 'data')
    if os.path.isabs(d): raise DataError(f'{pack.code}: data dir must be relative to the pack, not {d!r}')
    return os.path.normpath(os.path.join(pack.path, d))


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()


def verify(pack, include_optional=False):
    """-> list of problems (empty = every file with a sha256 is present and matches, every derived file is present).
    An optional file that is absent is a problem only with include_optional; one that is present must always match."""
    d, files = spec(pack); out = []
    for f in files:
        p = os.path.join(d, f['path'])
        if not os.path.isfile(p):
            if include_optional or not f.get('optional'): out.append(f"{f['path']}: missing" + (' (optional)' if f.get('optional') else ''))
            continue
        if 'derived_from' in f: continue
        got = sha256(p)
        if got != f['sha256']: out.append(f"{f['path']}: sha256 {got[:12]}..., lang.yaml says {f['sha256'][:12]}...")
        for m in _unpack_targets(d, f):
            if not os.path.isfile(m): out.append(f"{os.path.relpath(m, d)}: missing (unpacked from {f['path']})")
    return out


def require(pack):
    """raise unless the pack's data is complete and verified (for adapters / loaders)"""
    bad = verify(pack)
    if bad: raise DataError(f'{pack.code}: the data in {os.path.relpath(data_dir(pack))} is not complete or does not match lang.yaml '
                            f'({len(bad)} problems, e.g. {bad[0]}). Run: udgames fetch-data {pack.code}')


def _unpack_targets(d, f):
    u = f.get('unpack')
    if not u: return []
    with zipfile.ZipFile(os.path.join(d, f['path'])) as z:
        return [os.path.join(d, u.get('to', ''), os.path.basename(n)) for n in z.namelist() if fnmatch.fnmatch(n, u['members']) and not n.endswith('/')]


def _download(url, dest):
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, 'wb') as fh: shutil.copyfileobj(r, fh, 1 << 20)


def present(pack, path):
    """is this data file (lang.yaml data: files path) there? (for a pack that uses an optional file when it has it)"""
    return os.path.isfile(os.path.join(data_dir(pack), path))


def fetch(pack, source_dir=None, log=print):
    """download (or, with source_dir, copy from a local folder holding the same relative paths) every file that is missing
    or does not match its sha256; unpack; then let the adapter build derived files. Nothing is kept that fails its sha256."""
    d, files = spec(pack); os.makedirs(d, exist_ok=True)
    for f in files:
        if 'derived_from' in f: continue
        p = os.path.join(d, f['path'])
        if os.path.isfile(p) and sha256(p) == f['sha256']:
            log(f"ok        {f['path']}")
        elif f.get('optional') and not os.path.isfile(p) and (f['source'] in SOURCES and not (source_dir and os.path.isfile(os.path.join(source_dir, f['path'])))):
            log(f"absent    {f['path']}  (optional, {'shipped separately' if f['source'] == 'local' else 'not in the pack'}: --from a folder that has it)")
            continue
        else:
            if source_dir: src = os.path.join(source_dir, f['path'])
            elif f['source'] in SOURCES:
                raise DataError(f"{f['path']}: {'shipped with the pack' if f['source'] == 'pack' else 'must be put there by hand'}, "
                                f"but it is {'missing' if not os.path.isfile(p) else 'different (sha256)'}")
            else: src = f['source']
            os.makedirs(os.path.dirname(p), exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix='.fetch-'); os.close(fd)
            try:
                if source_dir:
                    if not os.path.isfile(src): raise DataError(f"{f['path']}: not in {source_dir}")
                    shutil.copyfile(src, tmp)
                else: log(f"download  {f['path']}  <- {src}"); _download(src, tmp)
                got = sha256(tmp)
                if got != f['sha256']: raise DataError(f"{f['path']}: sha256 of what was fetched is {got}, lang.yaml says {f['sha256']} (nothing kept)")
                os.replace(tmp, p); log(f"fetched   {f['path']}")
            finally:
                if os.path.exists(tmp): os.remove(tmp)
        u = f.get('unpack')
        if u:
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if n.endswith('/') or not fnmatch.fnmatch(n, u['members']): continue
                    out = os.path.join(d, u.get('to', ''), os.path.basename(n))        # by file name only: no path from the archive
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    with z.open(n) as a, open(out, 'wb') as b: shutil.copyfileobj(a, b)
            log(f"unpacked  {f['path']} -> {u.get('to', '.')}/")
    if any('derived_from' in f for f in files):                    # built by the pack's own code
        if pack.adapter is None: pack.load_code()
        if not (pack.adapter and hasattr(pack.adapter, 'prepare_data')): raise DataError(f'{pack.code}: lang.yaml lists derived files, but adapter.py has no prepare_data(pack)')
        pack.adapter.prepare_data(pack)
    bad = verify(pack)
    if bad: raise DataError('after fetching, still: ' + '; '.join(bad))
    log(f'{pack.code}: data complete and verified in {os.path.relpath(d)}')
