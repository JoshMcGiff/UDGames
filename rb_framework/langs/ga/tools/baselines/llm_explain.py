"""Can the LLM judge say WHY a sentence is wrong? Llama-3-8B-Instruct (by default) is asked, for the dev pairs of
out/compare_dev.tsv (compare_baselines.py's sample: 10 pairs per phenomenon, seed 1), to give its verdict together with
the wrong word(s), the rule broken and a correction (prompts/llm_explain.yaml).

    py compare_baselines.py      # first, if out/compare_dev.tsv is missing
    py llm_explain.py            # -> out/llm_explain_dev.csv, .meta.json, .md, and out/llm_explain_sample.tsv to read by hand

Two tasks, as the judge: single (each sentence alone) and forced (the pair, in both orders: which one is wrong, and why).
Decoding is greedy. The answer is parsed from its four "Field: value" lines.

Scored automatically against the minimal pair. The gold error is located from the pair itself: the words of the bad
sentence in a non-matching block of a word alignment with the good sentence (difflib), so word-order pairs are covered;
when a word is missing from the bad sentence, the words either side of the gap.
  located    the Error field shares a word with the gold error (case-folded)
  fixed      the Correction is the good sentence (case, spaces and punctuation ignored)
An explanation given for a good sentence (single task, verdict Incorrect) describes an error that is not there.
The rule bank's own explanation is scored the same way: whether a message of a rule that fired on the bad sentence
quotes a word of the gold error.

Dev only: an error analysis reads sentences, and val sentences are never read. out/ is ignored by git: the CSV and the
sample hold benchmark sentences. Never commit them or quote them in public.
"""
import argparse, csv, difflib, json, os, random, re, sys, time
import yaml
import common
from llm_baseline import load_model
from llm_upos import generate

PROMPT = os.path.join(common.HERE, 'prompts', 'llm_explain.yaml')
COMPARE = os.path.join(common.OUT, 'compare_dev.tsv')
WORD = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*", re.UNICODE)
FIELDS = ('verdict', 'incorrect', 'error', 'rule', 'correction')


def words(s):
    return [w.casefold() for w in WORD.findall(s or '')]


def gold_error(good, bad):
    """-> (bad words in the changed blocks, good words in the changed blocks)"""
    g, b = words(good), words(bad)
    sm = difflib.SequenceMatcher(a=b, b=g, autojunk=False)
    bw, gw = set(), set()
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal': bw.update(b[i1:i2]); gw.update(g[j1:j2])
        if op == 'insert': bw.update(b[max(i1 - 1, 0):i1 + 1])   # a word missing from the bad sentence: the words either side of the gap
    return bw, gw


def norm(s):
    return ' '.join(words(s))


def parse(text):
    out = {}
    for line in text.splitlines():
        m = re.match(r'^\s*\**\s*(Verdict|Incorrect|Error|Rule|Correction)\s*\**\s*:\s*\**\s*(.*?)\s*$', line, re.I)
        if m and m.group(1).lower() not in out: out[m.group(1).lower()] = m.group(2).strip().strip('"“”')
    return {f: out.get(f, '') for f in FIELDS}


def load_pairs():
    if not os.path.exists(COMPARE): sys.exit(f'{COMPARE} not found: run compare_baselines.py first')
    pairs = {}
    with open(COMPARE, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            p = pairs.setdefault(r['pair'], dict(pair=r['pair'], phenomenon=r['phenomenon']))
            p[r['side']] = r['text']
            p[r['side'] + '_rb'] = dict(verdict=r['rulebank_verdict'], rules=r['rulebank_rules'], messages=r['rulebank_messages'],
                                        llm_single=r['llm_single_verdict'])
    return [p for p in pairs.values() if 'good' in p and 'bad' in p]


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--model', default='meta-llama/Meta-Llama-3-8B-Instruct')
    ap.add_argument('--quant', default='8bit', choices=['bf16', 'fp32', '8bit', '4bit']); ap.add_argument('--device', default='cuda:0')
    ap.add_argument('--batch', type=int, default=8); ap.add_argument('--max-new', type=int, default=160)
    ap.add_argument('--sample', type=int, default=20, help='explanations per group drawn for reading by hand')
    ap.add_argument('--seed', type=int, default=0); ap.add_argument('--out-dir', default=common.OUT)
    a = ap.parse_args()
    import torch, transformers
    cfg = yaml.safe_load(open(PROMPT, encoding='utf-8'))
    pairs = load_pairs()
    print(f'{len(pairs)} dev pairs from {os.path.basename(COMPARE)}')
    tok, model = load_model(a.model, a.quant, a.device)

    def chat(user):
        return tok.apply_chat_template([{'role': 'system', 'content': cfg['system']}, {'role': 'user', 'content': user}],
                                       tokenize=False, add_generation_prompt=True)
    jobs = []                                             # (task, pair index, side or order, prompt)
    for i, p in enumerate(pairs):
        for side in ('good', 'bad'): jobs.append(('single', i, side, chat(cfg['single']['user'].format(sentence=p[side]))))
        jobs.append(('forced', i, 'good=A', chat(cfg['forced']['user'].format(a=p['good'], b=p['bad']))))
        jobs.append(('forced', i, 'good=B', chat(cfg['forced']['user'].format(a=p['bad'], b=p['good']))))
    outs = generate(tok, model, [j[3] for j in jobs], [a.max_new] * len(jobs), a.batch)

    rows = []
    for (task, i, how, _), raw in zip(jobs, outs):
        p = pairs[i]; f = parse(raw); bw, gw = gold_error(p['good'], p['bad'])
        if task == 'single':
            flagged = f['verdict'].lower().startswith('incorrect')
            target = p[how]
        else:
            bad_letter = 'B' if how == 'good=A' else 'A'
            pick = f['incorrect'][:1].upper()
            flagged = pick == bad_letter                   # 'flagged' = picked the bad sentence as the wrong one
            target = p['bad'] if flagged else p['good']
        about_bad = (task == 'single' and how == 'bad' and flagged) or (task == 'forced' and flagged)
        rows.append(dict(
            pair=p['pair'], phenomenon=p['phenomenon'], task=task, how=how, sentence=target if task == 'single' else '',
            good=p['good'], bad=p['bad'], gold_bad_words=' '.join(sorted(bw)), gold_good_words=' '.join(sorted(gw)),
            verdict_ok=int((task == 'single' and flagged == (how == 'bad')) or (task == 'forced' and flagged)),
            explains_bad=int(about_bad),
            located=int(about_bad and bool(set(words(f['error'])) & bw)) if bw else '',
            fixed=int(about_bad and norm(f['correction']) == norm(p['good'])),
            error=f['error'], rule=f['rule'], correction=f['correction'], answer=f['verdict'] or f['incorrect'],
            parsed=int(bool((f['verdict'] or f['incorrect']) and f['error'] and f['rule'])), raw=raw))

    os.makedirs(a.out_dir, exist_ok=True)
    path = os.path.join(a.out_dir, 'llm_explain_dev.csv')
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    json.dump(dict(pairs=len(pairs), source=os.path.basename(COMPARE), model=a.model, revision=getattr(model.config, '_commit_hash', None),
                   quant=a.quant, batch=a.batch, max_new=a.max_new, decoding='greedy', prompt_sha256=common.sha256_file(PROMPT),
                   prompt_version=cfg.get('version'), torch=torch.__version__, transformers=transformers.__version__),
              open(path.replace('.csv', '.meta.json'), 'w', encoding='utf-8'), indent=1)

    # rule bank on the same bad sentences: does a message of a rule that fired quote a gold error word?
    rb_flag = rb_loc = 0
    for p in pairs:
        bw, _ = gold_error(p['good'], p['bad'])
        if p['bad_rb']['verdict'] in common.FLAGGED:
            rb_flag += 1
            quoted = set(words(' '.join(re.findall(r"'([^']+)'", p['bad_rb']['messages']))))
            rb_loc += bool(quoted & bw)

    def pct(k, n): return f'{k}/{n} ({100 * k / n:.0f}%)' if n else f'{k}/0'
    S = [r for r in rows if r['task'] == 'single']; F = [r for r in rows if r['task'] == 'forced']
    sb = [r for r in S if r['how'] == 'bad']; sg = [r for r in S if r['how'] == 'good']
    sbf = [r for r in sb if r['explains_bad']]; ff = [r for r in F if r['explains_bad']]
    both = sum(all(r['explains_bad'] for r in F if r['pair'] == p['pair']) for p in pairs)
    bothloc = sum(all(r['explains_bad'] and r['located'] == 1 for r in F if r['pair'] == p['pair']) for p in pairs)
    L = [f'# LLM judge explanations: {a.model} ({a.quant}), greedy; {len(pairs)} dev pairs ({os.path.basename(COMPARE)})', '',
         f'answers in the four-line format: {pct(sum(r["parsed"] for r in rows), len(rows))}', '',
         '## Single sentence', f'bad flagged: {pct(len(sbf), len(sb))}; good flagged (false alarms): {pct(sum(r["answer"].lower().startswith("incorrect") for r in sg), len(sg))}',
         f'of the bad sentences flagged, the Error names a changed word: {pct(sum(r["located"] == 1 for r in sbf), len(sbf))}; '
         f'the Correction is the good sentence: {pct(sum(r["fixed"] for r in sbf), len(sbf))}',
         f'bad sentences flagged AND the error located: {pct(sum(r["located"] == 1 for r in sbf), len(sb))} of all bad sentences', '',
         '## Forced choice (both orders)', f'bad sentence picked: {pct(len(ff), len(F))}; in both orders: {pct(both, len(pairs))}',
         f'of the picks of the bad sentence, the Error names a changed word: {pct(sum(r["located"] == 1 for r in ff), len(ff))}; '
         f'the Correction is the good sentence: {pct(sum(r["fixed"] for r in ff), len(ff))}',
         f'pairs right in both orders AND the error located both times: {pct(bothloc, len(pairs))}', '',
         '## Rule bank, same bad sentences', f'flagged: {pct(rb_flag, len(pairs))}; a fired rule\'s message quotes a changed word: {pct(rb_loc, rb_flag)}', '',
         '## By phenomenon (single: bad flagged / located; forced: picks of bad / located)']
    for ph in sorted({p['phenomenon'] for p in pairs}, key=lambda s: int(s.split('_')[0])):
        a1 = [r for r in sbf if r['phenomenon'] == ph]; a2 = [r for r in ff if r['phenomenon'] == ph]
        L.append(f"- {ph}: single {len(a1)}/10 flagged, {sum(r['located'] == 1 for r in a1)} located; forced {len(a2)}/20, {sum(r['located'] == 1 for r in a2)} located")
    rep = '\n'.join(L); print('\n' + rep)
    open(path.replace('.csv', '.md'), 'w', encoding='utf-8').write(rep + '\n')

    # a sample to read by hand: explanations given for bad sentences the judge got right, single task, plus false alarms
    rnd = random.Random(a.seed)
    samp = rnd.sample(sbf, min(a.sample, len(sbf))) + rnd.sample([r for r in sg if r['answer'].lower().startswith('incorrect')],
                                                                    min(a.sample // 2, sum(r['answer'].lower().startswith('incorrect') for r in sg)))
    with open(os.path.join(a.out_dir, 'llm_explain_sample.tsv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, delimiter='\t')
        w.writerow(['pair', 'phenomenon', 'how', 'sentence', 'good', 'gold_bad_words', 'gold_good_words', 'error', 'rule', 'correction',
                    'located', 'fixed', 'rb_rules', 'my_label', 'my_note'])
        for r in samp:
            p = next(q for q in pairs if q['pair'] == r['pair'])
            w.writerow([r['pair'], r['phenomenon'], r['how'], r['sentence'], r['good'], r['gold_bad_words'], r['gold_good_words'], r['error'],
                        r['rule'], r['correction'], r['located'], r['fixed'], p['bad_rb']['rules'], '', ''])


if __name__ == '__main__':
    main()
