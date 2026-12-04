"""Stanza's UPOS tagger on exactly the sentences llm_upos.py tagged (their sent ids are read from its .meta.json), with the
gold tokenisation (tokenize_pretokenized), so the two are compared word for word.

    py stanza_upos.py            # after llm_upos.py; writes out/stanza_upos_<lang>_<package>.csv and adds to out/llm_upos_compare.md

Stanza's taggers are TRAINED on these treebanks' train files (ga: IDT; en: EWT, or 'combined' = EWT + other English
treebanks), and the test sentences are not in train: a supervised in-domain reference, not a like-for-like rival of a
prompted LLM. Models are the locally installed ones (download_method=None), so nothing is fetched.
"""
import csv, json, os, sys
import common
import llm_upos as U

RUNS = [('ga', 'idt'), ('en', 'ewt'), ('en', 'combined')]


def main():
    common.utf8_stdout()
    import stanza
    out = {}
    for lg, pkg in RUNS:
        meta = json.load(open(os.path.join(common.OUT, f'llm_upos_{lg}_0shot.meta.json'), encoding='utf-8'))
        test = dict(U.read_conllu(U.pinned(lg, 'test')))
        sample = [(sid, test[sid]) for sid in meta['sent_ids']]
        nlp = stanza.Pipeline(lg, processors='tokenize,pos', package=pkg, tokenize_pretokenized=True, download_method=None, verbose=False)
        doc = nlp([[w for w, _ in ws] for _, ws in sample])
        rows, per = [], []
        for (sid, ws), s in zip(sample, doc.sentences):
            pred = [w.upos for w in s.words]
            if len(pred) != len(ws): sys.exit(f'{lg} {sid}: Stanza returned {len(pred)} words for {len(ws)}')
            per.append((sum(p == g for p, (_, g) in zip(pred, ws)), len(ws)))
            rows += [dict(sent_id=sid, i=i, word=w, gold=g, stanza=p) for i, ((w, g), p) in enumerate(zip(ws, pred), 1)]
        with open(os.path.join(common.OUT, f'stanza_upos_{lg}_{pkg}.csv'), 'w', encoding='utf-8', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
        out[(lg, pkg)] = per
        C, T = sum(c for c, _ in per), sum(t for _, t in per); lo, hi = U.boot(per)
        print(f'{lg} stanza {pkg}: {C}/{T} = {100 * C / T:.1f}% ({lo:.1f}-{hi:.1f}), sentences all right {sum(c == t for c, t in per)}')
    lo, hi = U.boot_diff(out[('ga', 'idt')], out[('en', 'ewt')])
    acc = lambda p: 100 * sum(c for c, _ in p) / sum(t for _, t in p)
    print(f"Irish - English (stanza idt vs ewt): {acc(out[('ga', 'idt')]) - acc(out[('en', 'ewt')]):+.1f} ({lo:+.1f} to {hi:+.1f})")
    print('stanza', stanza.__version__)


if __name__ == '__main__':
    main()
