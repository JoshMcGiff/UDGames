"""Check every rule's documented example pair: the bad example must be flagged by that rule, the good one must not.

    py langs/en/tools/check_examples.py          (from rb_framework/; needs the pack's data: udgames fetch-data en)
Exits non-zero if any example does not behave as documented (tests/test_en_pack.py runs it when the data is there)."""
import os, sys, warnings
warnings.filterwarnings('ignore')
RB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, RB)
from udgames.core import LangPack, check
from udgames.data import Parser


def problems():
    pk = LangPack(os.path.join(RB, 'langs', 'en')); pr = Parser(pk.cfg['parser'], pk.path)
    specs = pk.adapter.load_rule_files(pk)
    texts = sorted({s[k]['text'] for s in specs for k in ('good', 'bad')})
    flags = {t: {f[3] for f in check(pk, T)} for t, T in zip(texts, pr.parse(texts))}
    out = []
    for s in specs:
        if s['id'] not in flags[s['bad']['text']]: out.append(f"{s['id']}: bad example not flagged: {s['bad']['text']!r}")
        if s['id'] in flags[s['good']['text']]: out.append(f"{s['id']}: good example flagged: {s['good']['text']!r}")
    return out, len(specs)


if __name__ == '__main__':
    bad, n = problems()
    for b in bad: print(b)
    print(f'{n} rules, {n - len({b.split(":")[0] for b in bad})} with both examples as documented')
    sys.exit(1 if bad else 0)
