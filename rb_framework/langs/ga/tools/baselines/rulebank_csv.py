"""The rule bank itself in the baselines' CSV format, so all systems are scored by the same code (common.score).

    py rulebank_csv.py [--ids ...]          # dev -> out/rulebank_dev.csv
verdict: fail if any hard flag, uncertain if only soft flags, pass if none (as test_pairs.py). Its score must equal
udgames validate's on the same split (both right, hard-only both right, good flagged): a check on the scorer.
"""
import argparse, os
import common
from udgames.core import LangPack, check
from udgames.data import Parser
from udgames.validate import rules_hash


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--split', default='dev', choices=['dev', 'val']); ap.add_argument('--ids'); ap.add_argument('--out-dir', default=common.OUT)
    a = ap.parse_args()
    pairs = common.load_pairs(a.split, a.ids)
    pk = LangPack(common.GA); parser = Parser(pk.cfg.get('parser'), pk.path)
    G = parser.parse([p['good'] for p in pairs]); B = parser.parse([p['bad'] for p in pairs])
    rows = []
    for p, g, b in zip(pairs, G, B):
        for expect, toks in (('clean', g), ('flag', b)):
            fl = check(pk, toks)
            v = 'fail' if any(f[1] == 'hard' for f in fl) else ('uncertain' if fl else 'pass')
            hard = [f for f in fl if f[1] == 'hard']
            rows.append(common.row(p, expect, v, fired='; '.join(dict.fromkeys(f[3] for f in hard + [f for f in fl if f[1] != 'hard'])),
                                   why=str((hard or fl)[0][2]) if fl else ''))
    version = rules_hash(pk); system = f'rulebank-{version}'
    path = os.path.join(a.out_dir, f'rulebank_{a.split}.csv')
    common.write_csv(path, rows, dict(system=system, split=a.split, rules_version=version, ids=os.path.basename(a.ids) if a.ids else None))
    common.finish(path, system, a.split)
    print(f'\nwrote {path}')


if __name__ == '__main__':
    main()
