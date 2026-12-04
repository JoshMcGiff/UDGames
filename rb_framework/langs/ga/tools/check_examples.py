"""Check the documented examples of every rule.

    py langs/ga/tools/check_examples.py [--phenomena 9_questions_negations,...]      (from rb_framework/)

Each rule's bad example must be flagged by that rule and its good example must not be (in langs/ga); a rule with a
no_example reason (no sentence found that it flags) is listed as GAP instead. This exercises rules that never fire on
dev / IDT. Sentences not in the parse cache are parsed live with Stanza (pip install ".[stanza]"). Exit 1 on any problem.

An example taken from Irish BLiMP is stored as a placeholder, [Irish BLiMP dev pair N] (N = the pair's index in the dev
split, the key dev:N of the flag dumps; ", good sentence" / ", bad sentence" when it is the other side of that pair;
"val pair N" for val). The benchmark is distributed separately (langs/ga/data/benchmark.tsv): with it the placeholder
is replaced by the sentence; without it those rules are listed as SKIP (not a problem)."""
import argparse, collections, json, os, re, subprocess, sys, tempfile
RB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
GA = os.path.join(RB, 'langs', 'ga')


def _flags_child(pack, texts_file, out):
    sys.path.insert(0, RB)
    from udgames.core import LangPack, check
    pk = LangPack(pack); texts = json.load(open(texts_file, encoding='utf-8'))
    json.dump({t: sorted([rid, lvl, msg] for rid, lvl, msg, _ in check(pk, t)) for t in texts}, open(out, 'w', encoding='utf-8'), ensure_ascii=False)


def _run(pack, texts_file, out):
    # Stanza / torch FutureWarnings off; live parsing on the CPU, so the check does not depend on free GPU memory
    env = dict(os.environ, PYTHONWARNINGS='ignore', CUDA_VISIBLE_DEVICES='')
    subprocess.run([sys.executable, os.path.abspath(__file__), '--child', pack, texts_file, out], cwd=RB, check=True, stdout=subprocess.DEVNULL, env=env)
    return json.load(open(out, encoding='utf-8'))


PLACEHOLDER = re.compile(r'^\[Irish BLiMP (dev|val) pair (\d+)(?:, (good|bad) sentence)?\]$')


def resolver(pk):
    """-> fn(text, field) giving the sentence a placeholder names (None if the benchmark is absent); other text as it is"""
    from udgames.data import load_benchmark
    try: rows = load_benchmark(pk.cfg['benchmark'], pk.path)
    except FileNotFoundError: rows = None
    by = collections.defaultdict(list)
    for r in rows or []: by[r['split']].append(r)
    def text(t, field):
        m = PLACEHOLDER.match(t)
        if not m: return t
        if rows is None: return None
        return by[m.group(1)][int(m.group(2))][m.group(3) or field]
    return text


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--phenomena'); ap.add_argument('--child', nargs=3)
    a = ap.parse_args()
    if a.child: return _flags_child(*a.child)
    sys.path.insert(0, RB)
    from udgames.core import LangPack
    pk = LangPack(GA); S = pk.adapter._init(pk); os.chdir(RB)
    phs = set(a.phenomena.split(',')) if a.phenomena else None
    rules = {rid: s for rid, s in S['migrated'].items() if (phs is None or s['phenomenon'] in phs) and s.get('good') and s.get('bad')}   # mined rules carry no examples
    R = resolver(pk); ex = {}
    for rid, s in rules.items():
        ex[rid] = {k: R(s[k]['text'], k) for k in ('good', 'bad')}
    skipped = sorted(rid for rid, e in ex.items() if None in e.values())
    for rid in skipped: print(f"SKIP {rid:40} its example is an Irish BLiMP pair ({rules[rid]['bad']['text']}); the benchmark is not in langs/ga/data")
    rules = {rid: s for rid, s in rules.items() if rid not in skipped}
    texts = sorted({ex[rid][k] for rid in rules for k in ('good', 'bad')})
    tmp = tempfile.mkdtemp(prefix='ga_examples_'); tf = os.path.join(tmp, 'texts.json'); json.dump(texts, open(tf, 'w', encoding='utf-8'), ensure_ascii=False)
    F = _run(GA, tf, os.path.join(tmp, 'ga.json'))
    bad = gaps = 0
    for rid, s in sorted(rules.items()):
        on_bad = any(f[0] == rid for f in F[ex[rid]['bad']]); on_good = any(f[0] == rid for f in F[ex[rid]['good']])
        ok = on_bad and not on_good
        if not ok and s.get('no_example') and not on_good:
            gaps += 1; print(f"GAP {rid:40} {s['no_example']}"); continue
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {rid:40} bad example flagged: {on_bad}  good example flagged: {on_good}  ({s['bad']['split']})")
    print(f'{len(rules)} rules, {len(texts)} example sentences: {bad} example problems, {gaps} documented gaps (no_example)'
          + (f'; {len(skipped)} rules skipped (Irish BLiMP examples, benchmark absent)' if skipped else ''))
    sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
