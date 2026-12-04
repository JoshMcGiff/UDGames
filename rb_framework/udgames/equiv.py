"""udgames equiv <packA> <packB> --split dev|val|idt : do two packs flag the same rules on the same sentences?

Each pack runs in its OWN Python process (`udgames flags`), so module-level state (a native adapter's os.chdir / sys.path /
`import rulebank`) cannot leak from one pack into the other and hide a difference. The two flag dumps are then diffed
sentence by sentence. Compared per sentence: the multiset of (rule id, level), plus the message with --messages.
Exit status: 0 = identical, 1 = differences, 2 = the packs were not run on the same inputs (or a run failed).

Splits: dev / val = every benchmark pair of that split, good and bad sentence both; idt = every treebank sentence
(gold parses through the adapter's load_gold when the pack has one, as `udgames validate` does).
A val run of `udgames flags` is appended to that pack's looks.log (it is a look at val even though no score is printed).
Either pack may instead be a saved dump (`udgames flags <pack> --split S --out F.json`): `udgames equiv F_dev.json <pack> --split dev`
compares a pack with flags saved earlier (e.g. by a rule bank that is no longer available). A dump holds one split;
'{split}' in the name is replaced by each split, so `udgames equiv F_{split}.json <pack> --split all` reads F_dev and F_idt."""
import collections, hashlib, json, os, subprocess, sys, tempfile, time
from .core import LangPack, check
from .data import Parser, load_benchmark, load_treebank, treebank_files

def collect(packdir, split, families=None, phenomena=None):
    """-> dict(pack, version, split, items=[{key, text, flags: [[rule_id, level, message], ...]}])"""
    from .validate import rules_hash
    pack = LangPack(packdir); cfg = pack.cfg
    fams = families or cfg.get('families')
    if fams: pack.enabled_families = set(fams)
    phs = phenomena or cfg.get('phenomena')
    if phs: pack.enabled_phenomena = set(phs)
    items = []
    if split in ('dev', 'test', 'val'):
        parser = Parser(cfg.get('parser'), pack.path)
        bench = [r for r in load_benchmark(cfg['benchmark'], pack.path) if r['split'] == split]
        G = parser.parse([r['good'] for r in bench]); B = parser.parse([r['bad'] for r in bench])
        for k, (r, g, b) in enumerate(zip(bench, G, B)):
            for side, text, T in (('good', r['good'], g), ('bad', r['bad'], b)):
                items.append(dict(key=f'{split}:{k}:{side}', ph=r['ph'], text=text, flags=_flags(pack, T)))
    elif split == 'idt':
        tcfg = cfg['treebank']
        if tcfg.get('mode') == 'gold' and pack.adapter and hasattr(pack.adapter, 'load_gold'):
            TB = pack.adapter.load_gold(pack, treebank_files(tcfg, pack.path))
        else: TB = load_treebank(tcfg, pack.path, Parser(cfg.get('parser'), pack.path))
        for k, T in enumerate(TB):
            sid = getattr(T, 'sent_id', None); text = getattr(T, 'text', None)
            if text is None and isinstance(T, list): text = ' '.join(t.t for t in T)
            items.append(dict(key=f'idt:{k}' + (f':{sid}' if sid and sid != '?' else ''), text=text, flags=_flags(pack, T)))
    else: raise ValueError(f'unknown split {split!r}')
    res = dict(pack=pack.code, version=rules_hash(pack), split=split, families=sorted(fams) if fams else None, phenomena=sorted(phs) if phs else None, items=items)
    if split == 'val':
        lp = os.path.join(pack.path, 'looks.log')
        n = sum(1 for _ in open(lp, encoding='utf-8')) + 1 if os.path.exists(lp) else 1
        open(lp, 'a', encoding='utf-8').write(f"look #{n} {time.strftime('%Y-%m-%d %H:%M')} version={res['version']} equiv flags dump ({len(items)} sentences, no score)\n")
    return res

def _flags(pack, T):
    return sorted([rid, lvl, msg] for rid, lvl, msg, _ in check(pack, T))

def _run_child(packdir, split, families, out, phenomena=None):
    if packdir.endswith('.json'):                                   # a saved `udgames flags --out` dump instead of a pack (a frozen reference)
        packdir = packdir.replace('{split}', split)
        if not os.path.isfile(packdir): raise RuntimeError(f'{packdir}: no such flags dump')
        D = json.load(open(packdir, encoding='utf-8'))
        if D.get('split') != split: raise RuntimeError(f'{packdir} is a dump of split {D.get("split")!r}, not {split!r}')
        if (D.get('families'), D.get('phenomena')) != (sorted(families) if families else None, sorted(phenomena) if phenomena else None):
            raise RuntimeError(f'{packdir} was dumped with families={D.get("families")} phenomena={D.get("phenomena")}: give the same filters')
        return D
    cmd =[sys.executable, '-m', 'udgames', 'flags', os.path.abspath(packdir), '--split', split, '--out', out]
    if families: cmd += ['--families', ','.join(families)]
    if phenomena: cmd += ['--phenomena', ','.join(phenomena)]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))            # the folder that contains udgames/
    p = subprocess.run(cmd, cwd=root, stdout=subprocess.DEVNULL)
    if p.returncode != 0: raise RuntimeError(f'`{" ".join(cmd)}` failed (exit {p.returncode})')
    return json.load(open(out, encoding='utf-8'))

def _sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()

def hash_dump(D):
    """a dump with the sentences and messages replaced by their sha256 (rule ids and levels stay readable): a reference
    that can be published without the benchmark or treebank text it was made on. compare() still checks every text and
    every message exactly, by hash. Idempotent."""
    if D.get('hashed'): return D
    items = [{'key': x['key'], 'text_sha256': _sha(x['text'] or ''), 'flags': sorted([f[0], f[1], _sha(f[2])] for f in x['flags'])} for x in D['items']]
    return dict({k: v for k, v in D.items() if k != 'items'}, hashed=True, items=items)

def compare(A, B, messages=False):
    """-> (input_problems, diffs). diffs: [(key, text, only_in_A Counter, only_in_B Counter)]. If either dump is hashed
    (hash_dump), both are compared by hash: the text, and with messages=True each message, by its sha256."""
    if A.get('hashed') or B.get('hashed'):
        text = {x['key']: x.get('text') for D in (A, B) if not D.get('hashed') for x in D['items']}
        problems, diffs = compare(_unhashed_view(hash_dump(A)), _unhashed_view(hash_dump(B)), messages)
        return problems, [(k, text.get(k) or f'(text sha256 {t[:12]})', oa, ob) for k, t, oa, ob in diffs]
    key = (lambda f: (f[0], f[1], f[2])) if messages else (lambda f: (f[0], f[1]))
    ia = {x['key']: x for x in A['items']}; ib = {x['key']: x for x in B['items']}
    problems = []
    if len(ia) != len(A['items']) or len(ib) != len(B['items']): problems.append('duplicate sentence keys')
    if set(ia) != set(ib):
        problems.append(f'different sentence sets: {len(set(ia) - set(ib))} only in A, {len(set(ib) - set(ia))} only in B')
    diffs = []
    for k, xa in ia.items():
        xb = ib.get(k)
        if xb is None: continue
        if xa['text'] != xb['text']: problems.append(f'{k}: different text: {xa["text"]!r} vs {xb["text"]!r}'); continue
        ca = collections.Counter(key(f) for f in xa['flags']); cb = collections.Counter(key(f) for f in xb['flags'])
        if ca != cb: diffs.append((k, xa['text'], ca - cb, cb - ca))
    return problems, diffs

def _unhashed_view(H):
    """a hashed dump in the shape compare() reads: its text is the text's sha256, each message the message's sha256"""
    return dict(H, hashed=False, items=[{'key': x['key'], 'text': x['text_sha256'], 'flags': x['flags']} for x in H['items']])

def _fmt(c):
    return ', '.join(f"{f[0]}[{f[1]}]" + (f' "{f[2]}"' if len(f) > 2 else '') + (f' x{n}' if n > 1 else '') for f, n in sorted(c.items())) or '-'

def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(errors="replace")      # Irish text on a cp1252 console
    splits = ['dev', 'idt'] if a.split == 'all' else [a.split]       # 'all' deliberately leaves val out (val looks are logged)
    fams = a.families.split(',') if a.families else None
    phs = a.phenomena.split(',') if getattr(a, 'phenomena', None) else None
    worst = 0
    with tempfile.TemporaryDirectory(prefix='rb_equiv_') as tmp:
        for sp in splits:
            t0 = time.time()
            try:
                A = _run_child(a.packA, sp, fams, os.path.join(tmp, f'A_{sp}.json'), phs)
                B = _run_child(a.packB, sp, fams, os.path.join(tmp, f'B_{sp}.json'), phs)
            except RuntimeError as e:
                print(f'[{sp}] ERROR: {e}'); worst = 2; continue
            problems, diffs = compare(A, B, a.messages)
            nflag_a = sum(bool(x['flags']) for x in A['items']); nflag_b = sum(bool(x['flags']) for x in B['items'])
            print(f"[{sp}] A={A['pack']} ({A['version']})  B={B['pack']} ({B['version']})  sentences={len(A['items'])}  "
                  f"flagged A={nflag_a} B={nflag_b}  compared: rule id + level{' + message' if a.messages else ''}  ({time.time()-t0:.0f}s)")
            for p in problems[:20]: print(f'  INPUT MISMATCH: {p}')
            if problems: worst = 2; continue
            for k, text, oa, ob in diffs[:a.limit]:
                print(f'  {k}  {text}\n      only A: {_fmt(oa)}\n      only B: {_fmt(ob)}')
            if len(diffs) > a.limit: print(f'  ... {len(diffs) - a.limit} more (raise --limit or use --out)')
            print(f'[{sp}] {len(diffs)} sentence(s) differ')
            if a.out:
                with open(a.out if len(splits) == 1 else f'{os.path.splitext(a.out)[0]}_{sp}{os.path.splitext(a.out)[1]}', 'w', encoding='utf-8') as fh:
                    fh.write('key\ttext\tonly_A\tonly_B\n')
                    for k, text, oa, ob in diffs: fh.write(f'{k}\t{text}\t{_fmt(oa)}\t{_fmt(ob)}\n')
            if diffs: worst = max(worst, 1)
    sys.exit(worst)
