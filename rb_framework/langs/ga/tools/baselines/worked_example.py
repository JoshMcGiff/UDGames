"""A worked example for the paper: a few hand-made minimal pairs run through the Irish pack, An Gramadoir and the LLM judge,
with everything each system says, side by side.

    py worked_example.py                                   # examples/worked_pairs.tsv -> out/worked_example.md
    py worked_example.py --pairs my_pairs.tsv --skip-llm   # no GPU needed
    py worked_example.py --model meta-llama/Meta-Llama-3-8B-Instruct --quant 8bit --device cuda:0

Input: a TSV with the columns  good  bad  phenomenon  note  (a header row; lines starting with # are skipped).

For every sentence of every pair it prints, and saves to out/worked_example.md:
  (a) UDGames (langs/ga, through udgames.api.check): the verdict, and every flag with its rule id, level, tier and explanation
      (and the message about this sentence);
  (b) An Gramadoir 0.70 (the local Perl module, as gramadoir_baseline.py): every raw message, and the outcome under the two
      fixed mappings, all (any message flags) and grammar (only types classed grammar in gramadoir_types.tsv);
  (c) the LLM judge (as llm_baseline.py, with the saved prompt file prompts/llm_judge.yaml): the single-sentence verdict, and,
      per pair, the forced-choice answer in both orders (good sentence as A, then as B).

Benchmark guard. Before anything runs, every sentence is compared with every sentence of Irish BLiMP (the pack's
data/benchmark.tsv, which holds dev and val, plus the test split: --benchmark files, or by default the original bank's
data/blimp_split_test.tsv; the script refuses if it cannot cover test), with the matching of tools/leak_check.py: a whole sentence, or
any run of 5 consecutive words, ignoring case and runs of spaces. If any sentence matches, the script refuses and runs
nothing: a worked example in the paper must not quote the benchmark. The benchmark is only compared against, never
printed, and no system is scored on it, so this is not a look at val and nothing is written to looks.log.

The versions (pack hash, Gramadoir version, model name, revision and quantisation, prompt sha256) are printed and saved
at the top of the report. out/ is ignored by git.
"""
import argparse, csv, os, sys, time

import common                                                        # puts rb_framework on sys.path
sys.path.insert(0, os.path.dirname(common.HERE))                     # tools/, for leak_check
import leak_check                                                    # noqa: E402
from udgames.core import LangPack                                    # noqa: E402
from udgames.data import load_benchmark                              # noqa: E402

PAIRS = os.path.join(common.HERE, 'examples', 'worked_pairs.tsv')
REPORT = os.path.join(common.OUT, 'worked_example.md')
COLUMNS = ('good', 'bad', 'phenomenon', 'note')
# the test split (index mod 4 = 2) is not in the pack's data/benchmark.tsv (dev + val); the guard reads it from
# data/blimp_split_test.tsv (distributed with Irish BLiMP, not versioned) when --benchmark is not given
TEST_SPLIT = os.path.join(common.GA, 'data', 'blimp_split_test.tsv')


# ---------------------------------------------------------------- input
def read_pairs(path):
    if not os.path.isfile(path): sys.exit(f'{path}: not found')
    lines = [l for l in open(path, encoding='utf-8-sig') if l.strip() and not l.startswith('#')]
    header = lines[0].rstrip('\n').split('\t') if lines else []
    if any(c not in header for c in COLUMNS):
        sys.exit(f'{path}: needs a header row with the columns {", ".join(COLUMNS)} (tab-separated)')
    pairs = []
    for i, r in enumerate(csv.DictReader(lines, delimiter='\t'), 1):
        g, b = (r.get('good') or '').strip(), (r.get('bad') or '').strip()
        if not g or not b: sys.exit(f'{path}: pair {i} has an empty good or bad sentence')
        pairs.append(dict(id=f'ex{i}', good=g, bad=b, ph=(r.get('phenomenon') or '').strip(), note=(r.get('note') or '').strip()))
    if not pairs: sys.exit(f'{path}: no pairs (add rows under the header)')
    return pairs


# ---------------------------------------------------------------- the benchmark guard (tools/leak_check.py matching)
def read_extra(path):
    """-> [(good, bad, source)] from a TSV with good / bad columns, or a test_pairs.py-style TSV
    (expect<TAB>phenomenon<TAB>sentence<TAB>pair=ID, # comment lines), such as blimp_split_test.tsv"""
    lines = [l for l in open(path, encoding='utf-8-sig') if l.strip() and not l.startswith('#')]
    name = os.path.basename(path)
    if lines and 'good' in lines[0].rstrip('\n').split('\t'):
        return [(r.get('good') or '', r.get('bad') or '', name) for r in csv.DictReader(lines, delimiter='\t')]
    out = [(c[2], '', name) for c in (l.rstrip('\n').split('\t') for l in lines) if len(c) >= 3 and c[0] in ('clean', 'flag')]
    if not out: sys.exit(f'{path}: neither good / bad columns nor test_pairs.py rows (expect, phenomenon, sentence)')
    return out


def benchmark_index(extra):
    """-> ({normalised sentence: split}, {5-word run: split}) over every split of the benchmark (and any extra TSV with
    good / bad columns). Only the split is kept with each entry, so a refusal never has to show benchmark text."""
    pk = LangPack(common.GA, load_code=False)
    rows = [(r['good'], r['bad'], r.get('split', '?')) for r in load_benchmark(pk.cfg['benchmark'], pk.path)]
    if not rows: sys.exit('the benchmark is empty or missing: the guard cannot run (udgames fetch-data ga --from <folder>)')
    splits = {s for _, _, s in rows}
    if 'test' not in splits and not extra:                          # the pack's benchmark.tsv holds dev and val only
        if os.path.isfile(TEST_SPLIT): extra = [TEST_SPLIT]
        else: sys.exit(f'the pack benchmark has no test split ({", ".join(sorted(splits))}): pass the test split with '
                       f'--benchmark <path>\\blimp_split_test.tsv, so the guard covers every split')
    for f in extra: rows += read_extra(f)
    sents, grams = {}, {}
    for g, b, split in rows:
        for s in (g, b):
            if not s.strip(): continue
            sents.setdefault(leak_check.norm(s), split)
            w = leak_check.words(s)
            for i in range(len(w) - 4): grams.setdefault(' '.join(w[i:i + 5]), split)
    return sents, grams, len(rows)


def guard(pairs, extra):
    sents, grams, n = benchmark_index(extra)
    hits = []
    for p in pairs:
        for side in ('good', 'bad'):
            s = p[side]
            if leak_check.norm(s) in sents:
                hits.append((p['id'], side, s, f'the whole sentence is in the benchmark ({sents[leak_check.norm(s)]})')); continue
            w = leak_check.words(s)
            run = next((' '.join(w[i:i + 5]) for i in range(len(w) - 4) if ' '.join(w[i:i + 5]) in grams), None)
            if run: hits.append((p['id'], side, s, f'the 5-word run {run!r} is in a benchmark sentence ({grams[run]})'))
    print(f'benchmark guard: {2 * len(pairs)} sentences checked against {n} benchmark rows (dev, val, test; compared only, never printed or scored)')
    if hits:
        for pid, side, s, why in hits: print(f'  REFUSED {pid} {side}: {s}\n          {why}')
        sys.exit(f'refused: {len(hits)} sentence(s) overlap Irish BLiMP. Replace them; nothing was run.')
    print('  clean: no sentence or 5-word run of the examples is in the benchmark')


# ---------------------------------------------------------------- (a) UDGames
def run_udgames(pairs):
    from udgames.api import check
    out, version = {}, None
    for p in pairs:
        for side in ('good', 'bad'):
            r = check(common.GA, p[side]); version = r.get('pack_version'); out[(p['id'], side)] = r
    return version, out


# ---------------------------------------------------------------- (b) Gramadoir
def run_gramadoir(pairs, perl):
    import gramadoir_baseline as GB
    sents = [p[side] for p in pairs for side in ('good', 'bad')]
    version, errs = GB.errors_for(GB.find_perl(perl), sents)
    types = GB.read_types()
    out = {}
    for (p, side), es in zip([(p, side) for p in pairs for side in ('good', 'bad')], errs):
        grammar = [e for e in es if types.get(e['type']) == 'grammar']
        out[(p['id'], side)] = dict(errors=es, all='flagged' if es else 'pass', grammar='flagged' if grammar else 'pass',
                                    unmapped=sorted({e['type'] for e in es if e['type'] not in types}))
    return f'Lingua::GA::Gramadoir {version}', common.sha256_file(GB.TYPES), out


# ---------------------------------------------------------------- (c) the LLM judge
def run_llm(pairs, model_name, quant, device, batch):
    import yaml
    import llm_baseline as LB
    cfg = yaml.safe_load(open(LB.PROMPT, encoding='utf-8'))
    tok, model = LB.load_model(model_name, quant, device)
    meta = dict(model=model_name, revision=getattr(model.config, '_commit_hash', None), quant=quant,
                prompt_file=os.path.relpath(LB.PROMPT, common.HERE), prompt_sha256=common.sha256_file(LB.PROMPT), prompt_version=cfg.get('version'))
    s = cfg['single']; sl = [s['correct'], s['error']]
    keys = [(p['id'], side) for p in pairs for side in ('good', 'bad')]
    ans = LB.judge(tok, model, [LB.build(tok, cfg, s['user'].format(sentence=p[side])) for p in pairs for side in ('good', 'bad')], sl, batch)
    single = {k: dict(answer=sl[a[0]], verdict='flagged' if a[0] == 1 else 'pass', trace=LB.trace(*a[1:])) for k, a in zip(keys, ans)}
    f = cfg['forced']; fl = f['labels']
    prompts = []
    for p in pairs:
        prompts.append(LB.build(tok, cfg, f['user'].format(a=p['good'], b=p['bad'])))       # good as A: the right answer is A
        prompts.append(LB.build(tok, cfg, f['user'].format(a=p['bad'], b=p['good'])))       # good as B: the right answer is B
    fa = LB.judge(tok, model, prompts, fl, batch)
    forced = {}
    for i, p in enumerate(pairs):
        a1, a2 = fa[2 * i], fa[2 * i + 1]
        r1, r2 = a1[0] == 0, a2[0] == 1
        forced[p['id']] = dict(good_as_a=dict(answer=fl[a1[0]], right=r1, trace=LB.trace(*a1[1:])),
                               good_as_b=dict(answer=fl[a2[0]], right=r2, trace=LB.trace(*a2[1:])), right_in=r1 + r2)
    return meta, single, forced


# ---------------------------------------------------------------- the report
def report(pairs, versions, ud, gr, llm, skipped):
    L = ['# Worked example: UDGames, An Gramadóir and the LLM judge', '', f'written {time.strftime("%Y-%m-%d %H:%M")}', '', '## Versions', '']
    L += [f'- {k}: {v}' for k, v in versions.items()]
    L += [f'- {k}: not run (--skip-{k.lower().split()[0]})' for k in skipped]
    for p in pairs:
        L += ['', f"## {p['id']}" + (f" — {p['ph']}" if p['ph'] else ''), '']
        if p['note']: L += [f"_{p['note']}_", '']
        for side, label in (('good', 'grammatical'), ('bad', 'ungrammatical')):
            k = (p['id'], side)
            L += [f"### {label}: {p[side]}", '']
            if ud:
                r = ud[k]
                L.append(f"**(a) UDGames**: verdict **{r['verdict']}**" + ('' if r['flags'] else ', no flags'))
                for fl in r['flags']:
                    L.append(f"- `{fl['rule']}` · {fl['level']} · tier {fl.get('tier') or '—'}  ")
                    L.append(f"  message: {fl.get('message') or '—'}  ")
                    L.append(f"  explanation: {fl.get('explanation') or '—'}")
                L.append('')
            if gr:
                g = gr[k]
                L.append(f"**(b) An Gramadóir 0.70**: all → **{g['all']}**, grammar → **{g['grammar']}**" + ('' if g['errors'] else ', no messages'))
                for e in g['errors']:
                    span = e['context'][e['offset']:e['offset'] + e['length']] if e['offset'] >= 0 else ''
                    L.append(f"- `{e['rule']}` ({e['type']}): {e['msg']}" + (f" — «{span}»" if span else ''))
                if g['unmapped']: L.append(f"- unmapped types (counted under all only): {', '.join(g['unmapped'])}")
                L.append('')
            if llm:
                s = llm[1][k]
                L += [f"**(c) LLM, single sentence**: answered **{s['answer']}** → {s['verdict']}  ", f"  `{s['trace']}`", '']
        if llm:
            f = llm[2][p['id']]
            L += ['**(c) LLM, forced choice** (right answer: the grammatical sentence)', '',
                  f"- good as A: answered **{f['good_as_a']['answer']}** ({'right' if f['good_as_a']['right'] else 'wrong'})  `{f['good_as_a']['trace']}`",
                  f"- good as B: answered **{f['good_as_b']['answer']}** ({'right' if f['good_as_b']['right'] else 'wrong'})  `{f['good_as_b']['trace']}`",
                  f"- right in {f['right_in']}/2 orders" + (' (both right)' if f['right_in'] == 2 else ''), '']
        L += ['**Pair outcome** (both right = the bad sentence flagged and the good one not)', '']
        if ud:
            g_, b_ = ud[(p['id'], 'good')], ud[(p['id'], 'bad')]
            hard = lambda r: any(x['level'] == 'hard' for x in r['flags'])
            L.append(f"- UDGames: {'both right' if not g_['flags'] and b_['flags'] else 'wrong'}; hard-only: "
                     f"{'both right' if not hard(g_) and hard(b_) else 'wrong'}")
        if gr:
            for m in ('all', 'grammar'):
                g_, b_ = gr[(p['id'], 'good')][m], gr[(p['id'], 'bad')][m]
                L.append(f"- Gramadóir {m}: {'both right' if g_ == 'pass' and b_ == 'flagged' else 'wrong'}")
        if llm:
            g_, b_ = llm[1][(p['id'], 'good')]['verdict'], llm[1][(p['id'], 'bad')]['verdict']
            L.append(f"- LLM single: {'both right' if g_ == 'pass' and b_ == 'flagged' else 'wrong'}")
            L.append(f"- LLM forced: {'both right' if llm[2][p['id']]['right_in'] == 2 else 'wrong'}")
    return '\n'.join(L) + '\n'


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--pairs', default=PAIRS, help='TSV: good, bad, phenomenon, note (default examples/worked_pairs.tsv)')
    ap.add_argument('--out', default=REPORT, help='the Markdown report (default out/worked_example.md)')
    ap.add_argument('--benchmark', action='append', default=[], help='another Irish BLiMP TSV (good / bad columns) to guard against; repeatable')
    ap.add_argument('--perl', help='perl with Lingua::GA::Gramadoir (default: perl on PATH, then Strawberry Perl)')
    ap.add_argument('--model', default='meta-llama/Meta-Llama-3-8B-Instruct')
    ap.add_argument('--quant', default='8bit', choices=['bf16', 'fp32', '8bit', '4bit'], help='8bit (default): as the reported baseline')
    ap.add_argument('--device', default='cuda:0')
    ap.add_argument('--batch', type=int, default=8)
    ap.add_argument('--skip-udgames', action='store_true'); ap.add_argument('--skip-gramadoir', action='store_true'); ap.add_argument('--skip-llm', action='store_true')
    a = ap.parse_args()

    pairs = read_pairs(a.pairs)
    print(f'{len(pairs)} pairs from {a.pairs}')
    guard(pairs, a.benchmark)                                         # refuses (exit 1) before anything runs

    versions, skipped, ud, gr, llm = {}, [], None, None, None
    if a.skip_udgames: skipped.append('UDGames')
    else:
        v, ud = run_udgames(pairs)
        versions['UDGames pack'] = f'langs/ga, rules version {v}'
    if a.skip_gramadoir: skipped.append('Gramadoir')
    else:
        v, tsha, gr = run_gramadoir(pairs, a.perl)
        versions['An Gramadóir'] = f'{v} (local Perl module; type mapping gramadoir_types.tsv sha256 {tsha[:12]})'
    if a.skip_llm: skipped.append('LLM')
    else:
        meta, single, forced = run_llm(pairs, a.model, a.quant, a.device, a.batch); llm = (meta, single, forced)
        versions['LLM judge'] = (f"{meta['model']} (revision {meta['revision'] or '?'}), quantisation {meta['quant']}, greedy; "
                                 f"prompt {meta['prompt_file']} v{meta['prompt_version']} sha256 {meta['prompt_sha256'][:12]}")
    txt = report(pairs, versions, ud, gr, llm, skipped)
    print('\n' + txt)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'w', encoding='utf-8').write(txt)
    print(f'wrote {a.out}')


if __name__ == '__main__':
    main()
