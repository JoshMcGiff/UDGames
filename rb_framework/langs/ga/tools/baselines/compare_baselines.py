"""Side-by-side error analysis: every system's answer on the same dev pairs, in one TSV.

    py compare_baselines.py                          # 10 pairs per phenomenon (seed 1) -> out/compare_dev.tsv
    py compare_baselines.py --per-phenomenon 0       # every dev pair (755)
    py compare_baselines.py --filter disagree        # only pairs where the systems' pair outcomes differ
    py compare_baselines.py --filter rulebank-wrong --phenomenon 8_clause
    py compare_baselines.py --sample 50 --seed 3     # 50 random pairs instead of a per-phenomenon sample

Nothing is re-run: it joins the per-sentence results CSVs the baselines already wrote to out/ (rulebank_dev.csv,
gramadoir_all_dev.csv, gramadoir_grammar_dev.csv, llm_single_dev.csv, llm_forced_dev.csv; a missing one is skipped), on
the pair id and good / bad. Re-run a baseline script to refresh its CSV.

One row per sentence, the good and the bad sentence of a pair next to each other:
    pair  phenomenon  side (good|bad)  text
    <system>_verdict   fail | uncertain (soft / one order) | pass
    <system>_outcome   OK | MISSED | FALSE ALARM (this sentence)
    <system>_pair      right | wrong (the pair: bad flagged and good not)   ... on both rows of the pair
    pairs_right        how many systems get the pair right, e.g. 2/5
    rulebank_rules     the rules that fired (with tier, when the pack is loadable);  rulebank_messages
    gramadoir_messages every Gramadoir message (rule: message), whatever the mapping
    llm_single_trace   P(Yes) P(No);  llm_forced_trace  the answer and probabilities in both orders
Dev only: val is refused (an error analysis reads sentences, and val sentences are never read).
The TSV holds benchmark sentences: it goes in out/, which git ignores. Never commit it or paste rows from it in public.
"""
import argparse, collections, csv, os, random, sys
import common

SYSTEMS = [('rulebank', 'rulebank'), ('gramadoir_all', 'gramadoir_all'), ('gramadoir_grammar', 'gramadoir_grammar'),
           ('llm_single', 'llm_single'), ('llm_forced', 'llm_forced')]
FLAGGED = common.FLAGGED


def read(path):
    """-> {(pair id, 'good'|'bad'): row}, and the pair order of the file"""
    out, order = {}, []
    for r in csv.DictReader(open(path, encoding='utf-8-sig')):
        pid = (r.get('note') or '').replace('pair=', '').strip()
        if not pid or r.get('expect') not in ('clean', 'flag'): continue
        if pid not in order: order.append(pid)
        out[(pid, 'good' if r['expect'] == 'clean' else 'bad')] = r
    return out, order


def tiers():
    """{rule id: tier} from the pack (udgames.api), or {} if the pack cannot be loaded here"""
    try:
        from udgames.api import load, _info
        pk, _, _ = load(common.GA)
        _, table = _info(pk)
        return {rid: v.get('tier') for rid, v in table.items()}
    except Exception as e:                                                          # the TSV is still useful without tiers
        print(f'(no tiers: the pack could not be loaded: {e})')
        return {}


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--split', default='dev', help='dev only (val is refused)')
    ap.add_argument('--per-phenomenon', type=int, default=10, help='pairs sampled per phenomenon (0 = all); ignored with --sample')
    ap.add_argument('--sample', type=int, help='this many random pairs overall, instead of per phenomenon')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--phenomenon', help='only phenomena whose name contains this text')
    ap.add_argument('--filter', default='all', choices=['all', 'disagree', 'rulebank-wrong', 'rulebank-right', 'all-wrong'],
                    help='which pairs to keep, applied before sampling')
    ap.add_argument('--out', default=os.path.join(common.OUT, 'compare_dev.tsv'))
    a = ap.parse_args()
    if a.split != 'dev': sys.exit('dev only: val sentences are never read, and an error analysis reads them')

    data, order = {}, None
    for name, stem in SYSTEMS:
        p = os.path.join(common.OUT, f'{stem}_{a.split}.csv')
        if not os.path.isfile(p): print(f'skipped {name}: {p} not found (run its baseline script)'); continue
        data[name], o = read(p)
        order = order or o
    if not data: sys.exit(f'no results CSVs in {common.OUT}')
    systems = list(data)
    ref = data[systems[0]]
    pairs = [pid for pid in order if all((pid, s) in d for d in data.values() for s in ('good', 'bad'))]
    if len(pairs) < len(order): print(f'{len(order) - len(pairs)} pairs are not in every CSV: left out')

    def pair_right(name, pid):
        d = data[name]
        return d[(pid, 'good')]['verdict'] not in FLAGGED and d[(pid, 'bad')]['verdict'] in FLAGGED

    right = {pid: {n: pair_right(n, pid) for n in systems} for pid in pairs}
    ph = lambda pid: ref[(pid, 'bad')]['type']
    keep = {'all': lambda r: True, 'disagree': lambda r: len(set(r.values())) > 1,
            'rulebank-wrong': lambda r: not r.get('rulebank', True), 'rulebank-right': lambda r: r.get('rulebank', False),
            'all-wrong': lambda r: not any(r.values())}[a.filter]
    pool = [pid for pid in pairs if keep(right[pid]) and (not a.phenomenon or a.phenomenon in ph(pid))]
    rnd = random.Random(a.seed)
    if a.sample: chosen = set(rnd.sample(pool, min(a.sample, len(pool))))
    elif a.per_phenomenon:
        by = collections.defaultdict(list)
        for pid in pool: by[ph(pid)].append(pid)
        chosen = {pid for v in by.values() for pid in rnd.sample(v, min(a.per_phenomenon, len(v)))}
    else: chosen = set(pool)
    chosen = [pid for pid in pairs if pid in chosen]                                 # file order: phenomena stay together
    if not chosen: sys.exit('no pairs match')

    tier = tiers() if 'rulebank' in data else {}
    cols = ['pair', 'phenomenon', 'side', 'text']
    for n in systems: cols += [f'{n}_verdict', f'{n}_outcome', f'{n}_pair']
    cols += ['pairs_right']
    if 'rulebank' in data: cols += ['rulebank_rules', 'rulebank_messages']
    if 'gramadoir_all' in data: cols += ['gramadoir_messages']
    if 'llm_single' in data: cols += ['llm_single_trace']
    if 'llm_forced' in data: cols += ['llm_forced_trace']
    clean = lambda s: (s or '').replace('\t', ' ').replace('\r', ' ').replace('\n', ' ')
    rows = []
    for pid in chosen:
        for side in ('good', 'bad'):
            r = {'pair': pid, 'phenomenon': ph(pid), 'side': side, 'text': ref[(pid, side)]['text']}
            for n in systems:
                x = data[n][(pid, side)]
                r[f'{n}_verdict'], r[f'{n}_outcome'] = x['verdict'], x['outcome']
                r[f'{n}_pair'] = 'right' if right[pid][n] else 'wrong'
            r['pairs_right'] = f"{sum(right[pid].values())}/{len(systems)}"
            if 'rulebank' in data:
                x = data['rulebank'][(pid, side)]
                fired = [f.strip() for f in (x.get('fired') or '').replace(',', ';').split(';') if f.strip()]
                r['rulebank_rules'] = '; '.join(f + (f' [{tier[f]}]' if tier.get(f) else '') for f in fired)
                r['rulebank_messages'] = x.get('why') or ''
            if 'gramadoir_all' in data: r['gramadoir_messages'] = data['gramadoir_all'][(pid, side)].get('trace') or ''
            if 'llm_single' in data: r['llm_single_trace'] = data['llm_single'][(pid, side)].get('trace') or ''
            if 'llm_forced' in data: r['llm_forced_trace'] = data['llm_forced'][(pid, side)].get('trace') or ''
            rows.append({k: clean(v) for k, v in r.items()})
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8-sig', newline='') as fh:                     # utf-8-sig: Excel reads the accents
        w = csv.DictWriter(fh, fieldnames=cols, delimiter='\t'); w.writeheader(); w.writerows(rows)

    # a summary of the sample, so the run shows something
    print(f'{len(chosen)} pairs ({len(rows)} sentences) from {len(pool)} matching dev pairs; filter {a.filter}, seed {a.seed}\n')
    w0 = max(len(n) for n in systems)
    print(f"{'system':{w0}}  pairs right   good flagged   bad missed")
    for n in systems:
        pr = sum(right[pid][n] for pid in chosen)
        fa = sum(data[n][(pid, 'good')]['verdict'] in FLAGGED for pid in chosen)
        ms = sum(data[n][(pid, 'bad')]['verdict'] not in FLAGGED for pid in chosen)
        print(f'{n:{w0}}  {pr:4}/{len(chosen):<5}   {fa:4}           {ms:4}')
    print(f"\nper phenomenon (pairs right per system: {', '.join(systems)})")
    for p_ in sorted({ph(pid) for pid in chosen}):
        ids = [pid for pid in chosen if ph(pid) == p_]
        print(f"  {p_:32} n={len(ids):3}  " + '  '.join(f'{sum(right[pid][n] for pid in ids):3}' for n in systems))
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
