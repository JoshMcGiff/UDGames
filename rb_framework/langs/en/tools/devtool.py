"""Error analysis on the DEV split only (never test / val): misses and false alarms per BLiMP paradigm, treebank hits per rule.

  py langs/en/tools/devtool.py score                         per-paradigm dev table
  py langs/en/tools/devtool.py show PARADIGM [-n 8] [--parse] misses (bad not flagged) and false alarms (good flagged), with the flags
  py langs/en/tools/devtool.py tb RULE_ID [-n 15]            gate treebank sentences a rule fires on
  py langs/en/tools/devtool.py try "sentence" ...            parse + flags for any text
(from rb_framework/; needs the pack's data: udgames fetch-data en)"""
import argparse, collections, os, sys, warnings
warnings.filterwarnings('ignore')
RB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, RB)
from udgames.core import LangPack, check
from udgames.data import Parser, load_benchmark, load_treebank

pack = LangPack(os.path.join(RB, 'langs', 'en')); parser = Parser(pack.cfg['parser'], pack.path)


def dev():
    return [r for r in load_benchmark(pack.cfg['benchmark'], pack.path) if r['split'] == 'dev']


def fmt(T):
    return '  '.join(f"{t.i}:{t.t}/{t.tag}/{t.dep}>{t.h}" for t in T)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['score', 'show', 'tb', 'try']); ap.add_argument('arg', nargs='*')
    ap.add_argument('-n', type=int, default=8); ap.add_argument('--parse', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'score':
        B = dev(); G = parser.parse([r['good'] for r in B]); Bd = parser.parse([r['bad'] for r in B])
        per = collections.defaultdict(lambda: [0, 0, 0])
        for r, g, b in zip(B, G, Bd):
            fg, fb = check(pack, g), check(pack, b); x = per[r['ph']]
            x[0] += 1; x[1] += (not fg) and bool(fb); x[2] += bool(fg)
        tot = [sum(x[i] for x in per.values()) for i in range(3)]
        for ph, x in sorted(per.items(), key=lambda kv: kv[1][1] / kv[1][0]): print(f"{100 * x[1] / x[0]:5.1f}%  FA {x[2]:3}  {ph}")
        print(f"TOTAL {100 * tot[1] / tot[0]:.2f}%  ({tot[1]}/{tot[0]})  FA {tot[2]}")
    elif a.cmd == 'show':
        B = [r for r in dev() if r['ph'] == a.arg[0]]
        G = parser.parse([r['good'] for r in B]); Bd = parser.parse([r['bad'] for r in B])
        miss, fa = [], []
        for r, g, b in zip(B, G, Bd):
            fg, fb = check(pack, g), check(pack, b)
            if fg: fa.append((r, g, fg))
            if not fb: miss.append((r, b))
        print(f"{a.arg[0]}: {len(B)} pairs, {len(miss)} misses, {len(fa)} false alarms")
        print('--- MISSES (bad sentence not flagged)')
        for r, b in miss[:a.n]:
            print('  -', r['bad'])
            if a.parse: print('      ', fmt(b))
        print('--- FALSE ALARMS (good sentence flagged)')
        for r, g, f in fa[:a.n]:
            print('  +', r['good'], '  =>', [x[0] + ': ' + x[2] for x in f])
            if a.parse: print('      ', fmt(g))
    elif a.cmd == 'tb':
        TB = load_treebank(pack.cfg['treebank'], pack.path, parser); k = 0
        for T in TB:
            fl = [f for f in check(pack, T) if f[3] == a.arg[0] or f[0].startswith(a.arg[0])]
            if fl:
                k += 1
                if k <= a.n:
                    print('*', ' '.join(t.t for t in T), '  =>', [f[0] + ': ' + f[2] for f in fl])
                    if a.parse: print('      ', fmt(T))
        print(f'{k}/{len(TB)} treebank sentences')
    elif a.cmd == 'try':
        for s, T in zip(a.arg, parser.parse(a.arg)):
            print(s, '=>', [f[0] + ': ' + f[2] for f in check(pack, T)]); print('      ', fmt(T))


if __name__ == '__main__':
    main()
