"""udgames validate <langpack> --split dev|test|val  [--gate] [--report out.md]"""
import argparse, collections, hashlib, json, math, os, sys, time
from .core import LangPack, check
from .data import Parser, load_benchmark, load_treebank, treebank_files

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z*z/n; c = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return 100*(c-h), 100*(c+h)

def _text(path):
    return open(path, 'rb').read().replace(b'\r\n', b'\n')     # the same version on Windows (CRLF checkout) and Linux (LF)

def rules_hash(pack):
    """the rules version: the rules, plugins.py / adapter.py / lang.yaml, and the .py / .yaml / .yml / .tsv files under each
    rule_dirs entry (or the file it names); paths in POSIX form, sorted, line endings normalised, so it does not depend on the OS"""
    h = hashlib.sha1()
    for r in pack.rules: h.update(json.dumps({k: v for k, v in r.items() if k != '_file'}, sort_keys=True, default=str).encode())
    for fn in ('plugins.py', 'adapter.py', 'lang.yaml'):
        p = os.path.join(pack.path, fn)
        if os.path.exists(p): h.update(_text(p))
    for d in pack.cfg.get('rule_dirs', []):                     # packs that keep rules outside rules/ (e.g. ga: phenomena/, core/, mined/, data/)
        top = os.path.join(pack.path, d)
        if os.path.isfile(top):                                 # a single file (ga: sentence.py, rule_order.txt)
            h.update(d.encode()); h.update(_text(top)); continue
        rel = sorted(os.path.relpath(os.path.join(root, fn), pack.path).replace(os.sep, '/')
                     for root, _, files in os.walk(top) for fn in files if fn.endswith(('.py', '.yaml', '.yml', '.tsv')))
        for r in rel: h.update(r.encode()); h.update(_text(os.path.join(pack.path, r)))
    return h.hexdigest()[:10]

def run(packdir, split, gate=True, quiet=False, families=None, phenomena=None):
    pack = LangPack(packdir); cfg = pack.cfg
    fams = families or cfg.get('families')
    if fams: pack.enabled_families = set(fams)
    phs = phenomena or cfg.get('phenomena')
    if phs: pack.enabled_phenomena = set(phs)
    parser = Parser(cfg.get('parser'), pack.path)
    bench = [r for r in load_benchmark(cfg['benchmark'], pack.path) if r['split'] == split]
    G = parser.parse([r['good'] for r in bench]); B = parser.parse([r['bad'] for r in bench])
    per_ph = collections.defaultdict(lambda: dict(n=0, both=0, hard_both=0, fa=0))
    rule = collections.defaultdict(lambda: dict(good_hits=0, bad_hits=0, tb_hits=0, level=None, family=None))
    for r in pack.rules: rule[r['id']].update(level=r['level'], family=r['family'])
    for r, g, b in zip(bench, G, B):
        fg, fb = check(pack, g), check(pack, b)
        x = per_ph[r['ph']]; x['n'] += 1; x['both'] += (not fg) and bool(fb); x['fa'] += bool(fg)
        x['hard_both'] += (not [f for f in fg if f[1] == 'hard']) and any(f[1] == 'hard' for f in fb)
        for f in fg + fb:
            if rule[f[3]]['level'] is None: rule[f[3]].update(level=f[1], family=f[3].split('.')[0])
        for f in {f[3] for f in fg}: rule[f]['good_hits'] += 1
        for f in {f[3] for f in fb}: rule[f]['bad_hits'] += 1
    tb = None; nT = 0; tb_hard = 0
    if 'treebank' in cfg:
        if cfg['treebank'].get('mode') == 'gold' and pack.adapter and hasattr(pack.adapter, 'load_gold'):
            TB = pack.adapter.load_gold(pack, treebank_files(cfg['treebank'], pack.path))          # native pack + gold parses: exactly the idt_sent.py check
        else: TB = load_treebank(cfg['treebank'], pack.path, parser)
        nT = len(TB); tb_flag = 0; tb_hard = 0
        for T in TB:
            fl = check(pack, T)
            if fl: tb_flag += 1
            if any(f[1] == 'hard' for f in fl): tb_hard += 1
            for f in fl:
                if rule[f[3]]['level'] is None: rule[f[3]].update(level=f[1], family=f[3].split('.')[0])
            for f in {f[3] for f in fl}: rule[f]['tb_hits'] += 1
        tb = tb_flag
    N = sum(x['n'] for x in per_ph.values()); Bt = sum(x['both'] for x in per_ph.values())
    Hb = sum(x['hard_both'] for x in per_ph.values()); F = sum(x['fa'] for x in per_ph.values())
    lo, hi = wilson(Bt, N)
    gcfg = cfg.get('gate', {}); tb_max = gcfg.get('treebank_max_rate', 0.001); good_max = gcfg.get('good_max_hits', 0)
    for rid, s in rule.items():
        rate = s['tb_hits'] / nT if nT else 0
        s['tb_rate'] = rate
        min_bad = gcfg.get('min_bad_hits', 2)
        if s['good_hits'] > good_max or rate > tb_max: s['suggested'] = 'soft'          # demote: hits good sentences or too frequent on the treebank
        elif s['bad_hits'] >= min_bad: s['suggested'] = 'hard'                          # promote: clean on both and actually catches bad sentences
        else: s['suggested'] = 'untested'                                               # no evidence either way: keep current level
    res = dict(lang=pack.code, split=split, version=rules_hash(pack), pairs=N, both=Bt, both_pct=100*Bt/max(N, 1), ci=[lo, hi],
               hard_both=Hb, false_alarms=F, treebank_sentences=nT, treebank_flagged=tb, treebank_hard=tb_hard, per_phenomenon=per_ph, per_rule=rule)
    if split == 'val':                         # every val look is logged, like the Irish validation_runs.log
        lp = os.path.join(pack.path, 'looks.log')                    # count only 'look #' lines: a pack may keep notes in its log
        n = sum(1 for l in open(lp, encoding='utf-8') if l.startswith('look #')) + 1 if os.path.exists(lp) else 1
        open(os.path.join(pack.path, 'looks.log'), 'a', encoding='utf-8').write(f"look #{n} {time.strftime('%Y-%m-%d %H:%M')} version={res['version']} both={Bt}/{N} ({res['both_pct']:.1f}%) FA={F}\n")
        res['look'] = n
    return res

def report(res):
    L = [f"# udgames validate: {res['lang']} / {res['split']}  (rules version {res['version']}" + (f", val look #{res['look']}" if 'look' in res else '') + ')', '',
         f"both right: {res['both']}/{res['pairs']} = {res['both_pct']:.1f}% (95% CI {res['ci'][0]:.1f}-{res['ci'][1]:.1f}); hard-only both: {res['hard_both']}; good sentences flagged: {res['false_alarms']} ({100*res['false_alarms']/max(res['pairs'],1):.1f}%)"]
    if res['treebank_sentences']: L.append(f"treebank: {res['treebank_flagged']}/{res['treebank_sentences']} sentences flagged at all ({100*res['treebank_flagged']/res['treebank_sentences']:.2f}%); HARD (fail) only: {res['treebank_hard']} ({100*res['treebank_hard']/res['treebank_sentences']:.2f}%)")
    L += ['', '## per phenomenon', '| phenomenon | pairs | both right | good flagged |', '|---|---|---|---|']
    for ph, x in sorted(res['per_phenomenon'].items()): L.append(f"| {ph} | {x['n']} | {100*x['both']/x['n']:.1f}% | {x['fa']} |")
    fam = collections.defaultdict(lambda: dict(rules=0, active=0, good=0, bad=0, tb=0))
    for rid, s_ in res['per_rule'].items():
        x = fam[s_['family']]; x['rules'] += 1; x['good'] += s_['good_hits']; x['bad'] += s_['bad_hits']; x['tb'] += s_['tb_hits']; x['active'] += (s_['bad_hits'] + s_['good_hits'] + s_['tb_hits'] > 0)
    L += ['', '## per family', '| family | rules | rules that fired | bad-sentence hits | good-sentence hits | treebank hits |', '|---|---|---|---|---|---|']
    for f_, x in sorted(fam.items(), key=lambda kv: -kv[1]['bad']): L.append(f"| {f_} | {x['rules']} | {x['active']} | {x['bad']} | {x['good']} | {x['tb']} |")
    L += ['', '## per rule (gate)', '| rule | family | level | suggested | good hits | bad hits | treebank hits (rate) |', '|---|---|---|---|---|---|---|']
    for rid, s in sorted(res['per_rule'].items(), key=lambda kv: -kv[1]['tb_hits']):
        flag = ' (!)' if s['suggested'] not in (s['level'], 'untested') else ''
        L.append(f"| {rid} | {s['family']} | {s['level']} | {s['suggested']}{flag} | {s['good_hits']} | {s['bad_hits']} | {s['tb_hits']} ({100*s['tb_rate']:.2f}%) |")
    return '\n'.join(L)

SCAFFOLD_LANG = '''pack_api: 1           # the pack format (docs/language-pack-spec.md)
code: {c}
name: {c}
parser: {{backend: stanza, lang: {c}, cache: "cache/*.pkl"}}   # or spacy (model:) / cache only
benchmark: {{format: blimp_jsonl, path: data/BENCHMARK}}        # or {{format: tsv, path: x.tsv, good: good, bad: bad, phenomenon: phenomenon}}
treebank: {{path: data/{c}-ud-*.conllu, mode: gold}}            # gold = use annotation; predicted = re-parse text
data:                 # every data file: where it comes from, its licence, its sha256 (udgames fetch-data {c})
  dir: data
  files: []           # - {{path: {c}-ud-train.conllu, source: https://..., licence: CC BY-SA 4.0, sha256: ...}}
gate: {{treebank_max_rate: 0.001, good_max_hits: 0}}
tag_number: {{}}      # optional: xpos -> sg/pl if the parser's UD Number feature is unreliable
lists: {{}}           # word lists referenced by rules (form_in / lemma_in) and value maps
'''
SCAFFOLD_RULE = '''# QUOTE any word that YAML would read as a boolean: 'no', 'yes', 'on', 'off'.
- id: example_rule
  family: example
  level: hard                      # hard | soft  (the gate will suggest a level)
  kind: sequence                   # relation | sequence | sentence | (or: plugin: fn_name)
  seq: [{form: foo}, {form: bar}]
  msg: "'{self} {target}': explain the error"
  source: {benchmark: PHENOMENON, split: dev}   # provenance
'''
def scaffold(code, d):
    p = os.path.join(d, code); os.makedirs(os.path.join(p, 'rules'), exist_ok=True); os.makedirs(os.path.join(p, 'cache'), exist_ok=True)
    open(os.path.join(p, 'lang.yaml'), 'w', encoding='utf-8').write(SCAFFOLD_LANG.format(c=code))
    open(os.path.join(p, 'rules', 'example.yaml'), 'w', encoding='utf-8').write(SCAFFOLD_RULE)
    print('created', p)
def convert_pairs(inputs, out):
    import csv, re
    rows = []; seen = {}
    for spec in inputs:
        f, _, sp = spec.rpartition(':')
        if sp not in ('dev', 'test', 'val'): f, sp = spec, 'dev'      # no :split suffix (or the colon was a drive letter)
        for l in open(f, encoding='utf-8-sig'):
            if l.startswith('#') or not l.strip(): continue
            c = l.rstrip('\n').split('\t')
            if len(c) < 4 or c[0] not in ('clean', 'flag'): continue
            m = re.search(r'pair=(\S+)', c[3]); pid = m.group(1) if m else None
            if not pid: continue
            d = seen.setdefault((sp, pid), {'ph': c[1], 'sp': sp}); d[c[0]] = c[2]
    w = csv.writer(open(out, 'w', newline='', encoding='utf8'), delimiter='\t'); w.writerow(['phenomenon', 'good', 'bad', 'split'])
    n = 0
    for d in seen.values():
        if 'clean' in d and 'flag' in d: w.writerow([d['ph'], d['clean'], d['flag'], d['sp']]); n += 1
    print(f'{n} pairs written to {out}')
def main(argv=None):
    ap = argparse.ArgumentParser(prog='udgames'); sub = ap.add_subparsers(dest='cmd', required=True)
    v = sub.add_parser('validate'); v.add_argument('pack'); v.add_argument('--split', default='dev', choices=['dev', 'test', 'val']); v.add_argument('--report'); v.add_argument('--json'); v.add_argument('--families', help='comma-separated: run only these rule families (native packs)'); v.add_argument('--phenomena', help='comma-separated: run only rules filed under these phenomena (e.g. 6_numbers,core)')
    n = sub.add_parser('new', help='scaffold a language pack'); n.add_argument('code'); n.add_argument('--dir', default='langs')
    l = sub.add_parser('lint', help='load a pack and check every rule parses'); l.add_argument('pack')
    m = sub.add_parser('split-manifest', help='native pack: write one rules/<family>.yaml manifest per family'); m.add_argument('pack')
    c = sub.add_parser('convert-pairs', help="convert test_pairs.py-style TSVs (expect<TAB>type<TAB>text<TAB>note pair=ID) to good/bad/phenomenon/split TSV")
    c.add_argument('inputs', nargs='+', help='file[:split] e.g. blimp_devtest.tsv:dev blimp_split_val.tsv:val'); c.add_argument('--out', required=True)
    e = sub.add_parser('equiv', help='diff the flags of two packs sentence by sentence; exit 1 if any differ')
    e.add_argument('packA'); e.add_argument('packB'); e.add_argument('--split', default='dev', choices=['dev', 'test', 'val', 'idt', 'all'], help='all = dev + idt (val is never implied)')
    e.add_argument('--families', help='comma-separated: compare only these families'); e.add_argument('--phenomena', help='comma-separated: compare only these phenomena'); e.add_argument('--messages', action='store_true', help='also compare messages')
    e.add_argument('--limit', type=int, default=50, help='max differing sentences to print'); e.add_argument('--out', help='write every difference to this TSV')
    fl = sub.add_parser('flags', help='dump every flag of one pack on a split as JSON (used by equiv)'); fl.add_argument('pack'); fl.add_argument('--split', default='dev', choices=['dev', 'test', 'val', 'idt'])
    fl.add_argument('--families'); fl.add_argument('--phenomena'); fl.add_argument('--out', required=True)
    fl.add_argument('--hash', action='store_true', help='store each text and message as its sha256 (a reference that holds none of the data)')
    fd = sub.add_parser('fetch-data', help="download a pack's data (lang.yaml data:) into langs/<pack>/data and verify every sha256")
    fd.add_argument('pack', help='pack code (ga) or folder'); fd.add_argument('--from', dest='source_dir', help='copy from this local folder instead of downloading (same relative paths)')
    fd.add_argument('--check', action='store_true', help='only verify what is there; exit 1 if anything is missing or different')
    ck = sub.add_parser('check', help='check a text with a pack; prints the JSON result (docs/api/check-response.schema.json)')
    ck.add_argument('pack'); ck.add_argument('text', nargs='?', help='the text; omit it to read the text from stdin')
    sv = sub.add_parser('serve', help='serve check() over HTTP: POST /check, GET /health (docs/api/README.md)')
    sv.add_argument('pack'); sv.add_argument('--host', default='127.0.0.1'); sv.add_argument('--port', type=int, default=8000)
    sv.add_argument('--max-chars', type=int, default=10000, help='longest text accepted (413 above it)')
    a = ap.parse_args(argv)
    if a.cmd == 'check':
        from .api import check as api_check
        text = a.text if a.text is not None else sys.stdin.read()
        sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None
        print(json.dumps(api_check(a.pack, text), ensure_ascii=False, indent=1)); return
    if a.cmd == 'serve':
        from .serve import main as serve_main; return serve_main(a.pack, a.host, a.port, a.max_chars)
    if a.cmd == 'fetch-data':
        from . import fetch
        pk = LangPack(a.pack, load_code=False)
        if a.check:
            bad = fetch.verify(pk)
            for b in bad: print('BAD', b)
            for b in sorted(set(fetch.verify(pk, include_optional=True)) - set(bad)): print('absent', b)
            print(f"{pk.code}: {'data OK' if not bad else f'{len(bad)} problems'}"); sys.exit(1 if bad else 0)
        try: fetch.fetch(pk, a.source_dir)
        except fetch.DataError as e: print(f'fetch-data: {e}', file=sys.stderr); sys.exit(1)
        return
    if a.cmd == 'equiv':
        from .equiv import main as equiv_main; return equiv_main(a)
    if a.cmd == 'flags':
        from .equiv import collect
        from .equiv import hash_dump
        D = collect(a.pack, a.split, a.families.split(',') if a.families else None, a.phenomena.split(',') if a.phenomena else None)
        json.dump(hash_dump(D) if a.hash else D, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False); return
    if a.cmd == 'split-manifest':
        pk = LangPack(a.pack); return pk.adapter.dump_manifest(pk)
    if a.cmd == 'convert-pairs': return convert_pairs(a.inputs, a.out)
    if a.cmd == 'new': return scaffold(a.code, a.dir)
    if a.cmd == 'lint':
        pk = LangPack(a.pack)
        if pk.adapter and hasattr(pk.adapter, 'lint'): return pk.adapter.lint(pk)     # packs whose adapter runs the rules (native / hybrid) check themselves
        print(f'{pk.code}: {len(pk.rules)} rules OK, families: ' + ', '.join(sorted({r["family"] for r in pk.rules}))); return
    res = run(a.pack, a.split, families=a.families.split(',') if a.families else None, phenomena=a.phenomena.split(',') if a.phenomena else None); txt = report(res)
    print(txt if not a.report else txt.split('\n## per phenomenon')[0])
    if a.report: open(a.report, 'w', encoding='utf-8').write(txt)
    if a.json: json.dump(res, open(a.json, 'w', encoding='utf-8'), indent=1, default=str)
if __name__ == '__main__': main()