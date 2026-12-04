"""Shared by the baselines: the benchmark pairs of one split, the per-sentence results CSV, and the score.

The CSV has the columns of test_pairs.py --out (the rule bank's results file), one row per sentence:
    expect   clean (the good sentence) | flag (the bad one)
    type     the phenomenon
    text     the sentence
    verdict  fail (flagged) | uncertain (flagged weakly; counts as flagged, as a soft flag does) | pass
    outcome  OK | MISSED | FALSE ALARM
    fired    what flagged it (e.g. gramadoir.CLAOCHLU; llm.single)
    why      the system's message or answer;  trace: raw detail (probabilities, every message)
    note     pair=<id>
so the same scorer reads the rule bank's CSV and every baseline's CSV.

The score is udgames.validate's: both right (the bad sentence flagged and the good one not), hard-only both right
(verdict fail only), good sentences flagged (false alarms), Wilson 95% intervals (udgames.validate.wilson), per phenomenon
(udgames.validate.report). Outputs hold benchmark sentences: they go in out/, which git ignores. Never commit them.
"""
import collections, csv, hashlib, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
GA = os.path.abspath(os.path.join(HERE, '..', '..'))                 # langs/ga
RB = os.path.abspath(os.path.join(GA, '..', '..'))                   # rb_framework
OUT = os.path.join(HERE, 'out')
if RB not in sys.path: sys.path.insert(0, RB)
from udgames.core import LangPack                                    # noqa: E402
from udgames.data import load_benchmark                              # noqa: E402
from udgames.validate import wilson, report                          # noqa: E402

FIELDS = ['expect', 'type', 'text', 'verdict', 'outcome', 'fired', 'why', 'trace', 'retag', 'note', 'label']
FLAGGED = ('fail', 'uncertain')


def utf8_stdout():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')


def sha256_file(path):
    return hashlib.sha256(open(path, 'rb').read().replace(b'\r\n', b'\n')).hexdigest()


def read_ids(path):
    """pair ids, in order, from a test_pairs.py-style TSV (expect<TAB>phenomenon<TAB>text<TAB>pair=ID): [(id, good, bad)]"""
    pairs = {}
    for line in open(path, encoding='utf-8-sig'):
        c = line.rstrip('\n').split('\t')
        if line.startswith('#') or len(c) < 4 or c[0] not in ('clean', 'flag') or 'pair=' not in c[3]: continue
        pairs.setdefault(c[3].split('pair=')[1].split()[0], {})[c[0]] = c[2]
    return [(k, v['clean'], v['flag']) for k, v in pairs.items() if 'clean' in v and 'flag' in v]


def load_pairs(split, ids=None):
    """-> [dict(id, ph, good, bad)] for one split of the pack's benchmark (langs/ga/data/benchmark.tsv), in file order.
    ids: a test_pairs.py-style TSV of the same split; its pair ids are used if its pairs are exactly the split's, in order
    (blimp_devtest.tsv for dev, blimp_split_val.tsv for val), so the CSV joins the rule bank's CSV and pair_review.tsv.
    Without it a pair's id is <split>:<row number>."""
    pk = LangPack(GA, load_code=False)
    rows = [r for r in load_benchmark(pk.cfg['benchmark'], pk.path) if r['split'] == split]
    if not rows: sys.exit(f'no {split} pairs in the benchmark')
    if ids:
        got = read_ids(ids)
        if [(g, b) for _, g, b in got] != [(r['good'], r['bad']) for r in rows]:
            sys.exit(f'{ids}: its {len(got)} pairs are not the {len(rows)} {split} pairs of the benchmark, in the same order')
        names = [k for k, _, _ in got]
    else: names = [f'{split}:{i}' for i in range(len(rows))]
    return [dict(id=n, ph=r['ph'], good=r['good'], bad=r['bad']) for n, r in zip(names, rows)]


def outcome(expect, verdict):
    flagged = verdict in FLAGGED
    if expect == 'clean': return 'FALSE ALARM' if flagged else 'OK'
    return 'OK' if flagged else 'MISSED'


def row(pair, expect, verdict, fired='', why='', trace=''):
    return dict(expect=expect, type=pair['ph'], text=pair['good' if expect == 'clean' else 'bad'], verdict=verdict,
                outcome=outcome(expect, verdict), fired=fired, why=why, trace=trace, retag='', note=f"pair={pair['id']}", label='')


def write_csv(path, rows, meta):
    """the results CSV, and <path minus .csv>.meta.json: the system, its settings, the split, when (no sentences)"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    meta = dict(meta, csv=os.path.basename(path), rows=len(rows), written=time.strftime('%Y-%m-%d %H:%M:%S'))
    json.dump(meta, open(path[:-4] + '.meta.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def log_val_look(system, res):
    """a baseline run on val is a look at val: logged in langs/ga/looks.log, as udgames validate logs its own"""
    p = os.path.join(GA, 'looks.log')
    n = (sum(1 for _ in open(p, encoding='utf-8')) + 1) if os.path.exists(p) else 1
    open(p, 'a', encoding='utf-8').write(f"look #{n} {time.strftime('%Y-%m-%d %H:%M')} baseline={system} both={res['both']}/{res['pairs']} "
                                         f"({res['both_pct']:.1f}%) FA={res['false_alarms']}\n")
    return n


def score(path, system=None, split=None):
    """read a results CSV (this format, or test_pairs.py --out) -> the result dict udgames.validate.report() prints"""
    by = collections.defaultdict(dict)
    for r in csv.DictReader(open(path, encoding='utf-8-sig')):
        pid = (r.get('note') or '').replace('pair=', '').strip()
        if pid and r.get('expect') in ('clean', 'flag'): by[pid][r['expect']] = r
    per_ph = collections.defaultdict(lambda: dict(n=0, both=0, hard_both=0, fa=0))
    rule = collections.defaultdict(lambda: dict(good_hits=0, bad_hits=0, tb_hits=0, level='hard', family=None, tb_rate=0.0, suggested='untested'))
    hard_fa = 0
    for pid, p in by.items():
        if 'clean' not in p or 'flag' not in p: continue
        g, b = p['clean'], p['flag']
        x = per_ph[b['type']]; x['n'] += 1
        x['both'] += g['verdict'] not in FLAGGED and b['verdict'] in FLAGGED
        x['hard_both'] += g['verdict'] != 'fail' and b['verdict'] == 'fail'
        x['fa'] += g['verdict'] in FLAGGED; hard_fa += g['verdict'] == 'fail'
        for r_, k in ((g, 'good_hits'), (b, 'bad_hits')):
            for f in {f.strip() for f in (r_.get('fired') or '').replace(',', ';').split(';') if f.strip()}:
                rule[f][k] += 1; rule[f]['family'] = f.split('.')[0]
    N = sum(x['n'] for x in per_ph.values())
    if not N: sys.exit(f'{path}: no complete pairs')
    Bt = sum(x['both'] for x in per_ph.values()); Hb = sum(x['hard_both'] for x in per_ph.values()); F = sum(x['fa'] for x in per_ph.values())
    meta_p = path[:-4] + '.meta.json'
    meta = json.load(open(meta_p, encoding='utf-8')) if os.path.exists(meta_p) else {}
    return dict(lang='ga', split=split or meta.get('split', '?'), version=system or meta.get('system', os.path.basename(path)),
                pairs=N, both=Bt, both_pct=100 * Bt / N, ci=list(wilson(Bt, N)), hard_both=Hb, hard_ci=list(wilson(Hb, N)),
                false_alarms=F, fa_ci=list(wilson(F, N)), hard_false_alarms=hard_fa, treebank_sentences=0, treebank_flagged=None,
                treebank_hard=0, per_phenomenon=dict(per_ph), per_rule=dict(rule), meta=meta)


def render(res, extra=()):
    """udgames.validate.report(), up to and including the per-phenomenon table, plus the intervals it does not print"""
    txt = report(res).split('\n## per family')[0]
    lines = txt.split('\n')
    lines[0] = f"# baseline: {res['version']} / {res['split']}" + (f", val look #{res['look']}" if 'look' in res else '')
    N = res['pairs']
    lines[2:3] = [f"both right            {res['both']}/{N} = {res['both_pct']:.1f}%  (95% CI {res['ci'][0]:.1f}-{res['ci'][1]:.1f})",
                  f"hard-only both right  {res['hard_both']}/{N} = {100 * res['hard_both'] / N:.1f}%  (95% CI {res['hard_ci'][0]:.1f}-{res['hard_ci'][1]:.1f})",
                  f"good flagged (FA)     {res['false_alarms']}/{N} = {100 * res['false_alarms'] / N:.1f}%  (95% CI {res['fa_ci'][0]:.1f}-{res['fa_ci'][1]:.1f});"
                  f"  hard only: {res['hard_false_alarms']}"] + list(extra)
    return '\n'.join(lines)


def finish(csv_path, system, split, extra=()):
    """score the CSV just written, log a val look, print the report and save it next to the CSV as .md"""
    res = score(csv_path, system, split)
    if split == 'val': res['look'] = log_val_look(system, res)
    txt = render(res, extra)
    print(txt)
    open(csv_path[:-4] + '.md', 'w', encoding='utf-8').write(txt + '\n')
    return res
