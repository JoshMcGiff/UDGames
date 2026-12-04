"""Score results CSVs (the baselines', rulebank_csv.py's, or test_pairs.py --out) with the same code, and compare them.

    py score.py out\\rulebank_dev.csv out\\gramadoir_all_dev.csv out\\llm_single_dev.csv ...
Prints each one's report (udgames.validate.report, plus Wilson 95% intervals), then one summary table.
Scoring a file does not log a val look: the run that wrote it did.
"""
import argparse
import common


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('csv', nargs='+'); ap.add_argument('--brief', action='store_true', help='only the summary table')
    a = ap.parse_args()
    res = [common.score(p) for p in a.csv]
    if not a.brief:
        for r in res: print(common.render(r) + '\n')
    print('| system | split | pairs | both right (95% CI) | hard-only both right (95% CI) | good flagged (95% CI) |')
    print('|---|---|---|---|---|---|')
    for r in res:
        N = r['pairs']; f = lambda k, ci: f"{r[k]} = {100 * r[k] / N:.1f}% ({r[ci][0]:.1f}-{r[ci][1]:.1f})"
        print(f"| {r['version']} | {r['split']} | {N} | {f('both', 'ci')} | {f('hard_both', 'hard_ci')} | {f('false_alarms', 'fa_ci')} |")


if __name__ == '__main__':
    main()
