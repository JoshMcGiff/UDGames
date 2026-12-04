"""How well does an LLM tag UPOS in Irish compared with English? Llama-3-8B-Instruct (by default) tags gold-tokenised
sentences from the UD test files, and its tags are scored against the gold UPOS.

    py llm_upos.py                          # 100 sentences each of ga (IDT test) and en (EWT test), 0- and 3-shot
    py llm_upos.py --n 20 --shots 0         # a quicker run

Setup (fixed before any run; everything goes into out/llm_upos_<lang>_<k>shot.meta.json):
  * data: UD r2.17 test files, checked against the sha256 pins in each pack's lang.yaml. Gold tokenisation (syntactic
    words: multiword-token ranges and empty nodes are left out, as in UPOS scoring).
  * sample: --n sentences per language, drawn at random (seed --seed) from the test sentences of 5-40 words, so that
    one-word English lines ("Thanks!") do not inflate English.
  * prompt: prompts/llm_upos.yaml, the same for both languages ({language} and the examples change). k-shot examples
    are k random train sentences of 8-20 words of the same language (seed --seed), given as earlier chat turns.
  * decoding: greedy (temperature 0). The answer is asked as one line per word, "n<TAB>word<TAB>TAG"; any whitespace
    between the fields is accepted. A word with no valid line (missing, a tag outside the 17) counts as wrong, and the
    report gives how many there were.
  * reference point: the most-frequent-tag-per-word baseline trained on the same language's train file, on the same
    words, so the gap between the languages can be read against how hard each test sample is.
Scores: token accuracy, with a 95% interval from a bootstrap over sentences (tokens of one sentence are not
independent), and the Irish - English difference with its own bootstrap interval. Per-tag recall and the top confusions.
"""
import argparse, collections, csv, hashlib, json, os, random, re, sys, time
import yaml
import common
from llm_baseline import load_model

PROMPT = os.path.join(common.HERE, 'prompts', 'llm_upos.yaml')
UPOS = ['ADJ', 'ADP', 'ADV', 'AUX', 'CCONJ', 'DET', 'INTJ', 'NOUN', 'NUM', 'PART', 'PRON', 'PROPN', 'PUNCT', 'SCONJ', 'SYM', 'VERB', 'X']
LANGS = {
    'ga': dict(language='Irish', pack=common.GA, treebank='ga_idt-ud-{}.conllu'),
    'en': dict(language='English', pack=os.path.join(common.RB, 'langs', 'en'), treebank='en_ewt-ud-{}.conllu'),
}


def pinned(lang, split):
    """the treebank file, checked against its sha256 in the pack's lang.yaml"""
    L = LANGS[lang]; name = L['treebank'].format(split); path = os.path.join(L['pack'], 'data', name)
    if not os.path.exists(path): sys.exit(f'{path} not found: udgames fetch-data {lang}')
    pins = {f['path']: f.get('sha256') for f in yaml.safe_load(open(os.path.join(L['pack'], 'lang.yaml'), encoding='utf-8'))['data']['files']}
    if pins.get(name) != common.sha256_file(path): sys.exit(f'{path}: sha256 does not match the pin in lang.yaml')
    return path


def read_conllu(path):
    """-> [(sent_id, [(form, upos)])], syntactic words only"""
    out, sid, words = [], None, []
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line:
            if words: out.append((sid, words))
            sid, words = None, []
        elif line.startswith('# sent_id'): sid = line.split('=', 1)[1].strip()
        elif not line.startswith('#'):
            c = line.split('\t')
            if '-' in c[0] or '.' in c[0]: continue
            words.append((c[1], c[3]))
    if words: out.append((sid, words))
    return out


def user_msg(cfg, language, forms):
    return cfg['user'].format(language=language, words='\n'.join(f'{i}\t{w}' for i, w in enumerate(forms, 1)))


def answer(words):
    return '\n'.join(f'{i}\t{w}\t{t}' for i, (w, t) in enumerate(words, 1))


LINE = re.compile(r'^\s*(\d+)[.):]?\s+.*?\s<?([A-Za-z]+)>?\s*$')


def parse(text, n):
    """-> [tag or None] * n: the tag of each word's line (by its number); None if missing or not one of the 17 tags.
    Only the tags are scored, not the layout: a line is <number> <word> <TAG> with any whitespace between the fields
    (a literal '<TAB>', which the model sometimes writes, counts as whitespace; a tag written as <PUNCT> is PUNCT)."""
    tags = [None] * n
    for line in text.replace('<TAB>', '\t').splitlines():
        m = LINE.match(line)
        if not m: continue
        i, t = int(m.group(1)), m.group(2).upper()
        if 1 <= i <= n and tags[i - 1] is None and t in UPOS: tags[i - 1] = t
    return tags


def unigram(train):
    by_form, by_lower, allc = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.Counter()
    for _, ws in train:
        for w, t in ws: by_form[w][t] += 1; by_lower[w.lower()][t] += 1; allc[t] += 1
    top = allc.most_common(1)[0][0]
    return lambda w: (by_form.get(w) or by_lower.get(w.lower()) or collections.Counter({top: 1})).most_common(1)[0][0]


def generate(tok, model, prompts, budgets, batch):
    import torch
    eos = [tok.eos_token_id] + [i for i in [tok.convert_tokens_to_ids('<|eot_id|>')] if isinstance(i, int) and i >= 0]
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i])); out = [None] * len(prompts); t0 = time.time()
    for k in range(0, len(order), batch):
        idx = order[k:k + batch]
        enc = tok([prompts[i] for i in idx], return_tensors='pt', padding=True, add_special_tokens=False).to(model.device)
        with torch.no_grad():
            g = model.generate(**enc, do_sample=False, temperature=None, top_p=None, max_new_tokens=max(budgets[i] for i in idx),
                               eos_token_id=eos, pad_token_id=tok.pad_token_id)
        for j, i in enumerate(idx): out[i] = tok.decode(g[j, enc['input_ids'].shape[1]:], skip_special_tokens=True)
        print(f'  {min(k + batch, len(order))}/{len(order)} sentences, {time.time() - t0:.0f}s', end='\r', flush=True)
    print()
    return out


def boot(per_sent, reps=2000, seed=0):
    """95% interval of token accuracy, resampling sentences; per_sent = [(correct, tokens)]"""
    r = random.Random(seed); n = len(per_sent); accs = []
    for _ in range(reps):
        s = [per_sent[r.randrange(n)] for _ in range(n)]
        accs.append(100 * sum(c for c, _ in s) / sum(t for _, t in s))
    accs.sort(); return accs[int(0.025 * reps)], accs[int(0.975 * reps) - 1]


def boot_diff(a, b, reps=2000, seed=0):
    r = random.Random(seed); d = []
    for _ in range(reps):
        sa = [a[r.randrange(len(a))] for _ in a]; sb = [b[r.randrange(len(b))] for _ in b]
        d.append(100 * sum(c for c, _ in sa) / sum(t for _, t in sa) - 100 * sum(c for c, _ in sb) / sum(t for _, t in sb))
    d.sort(); return d[int(0.025 * reps)], d[int(0.975 * reps) - 1]


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--langs', default='ga,en'); ap.add_argument('--n', type=int, default=100); ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--shots', default='0,3', help='comma-separated k values')
    ap.add_argument('--model', default='meta-llama/Meta-Llama-3-8B-Instruct')
    ap.add_argument('--quant', default='8bit', choices=['bf16', 'fp32', '8bit', '4bit']); ap.add_argument('--device', default='cuda:0')
    ap.add_argument('--batch', type=int, default=4); ap.add_argument('--out-dir', default=common.OUT)
    a = ap.parse_args()
    import torch, transformers
    cfg = yaml.safe_load(open(PROMPT, encoding='utf-8'))
    langs = a.langs.split(','); shots = [int(k) for k in a.shots.split(',')]
    data = {}
    for lg in langs:
        test, train = read_conllu(pinned(lg, 'test')), read_conllu(pinned(lg, 'train'))
        sample = random.Random(a.seed).sample([s for s in test if 5 <= len(s[1]) <= 40], a.n)
        pool = [s for s in train if 8 <= len(s[1]) <= 20]
        data[lg] = dict(sample=sample, examples=random.Random(a.seed + 1).sample(pool, max(shots)), unigram=unigram(train))
    tok, model = load_model(a.model, a.quant, a.device)
    os.makedirs(a.out_dir, exist_ok=True)
    results, summary = {}, []
    for k in shots:
        for lg in langs:
            D, L = data[lg], LANGS[lg]
            prompts, budgets = [], []
            for _, ws in D['sample']:
                msgs = [{'role': 'system', 'content': cfg['system']}]
                for _, ex in D['examples'][:k]:
                    msgs += [{'role': 'user', 'content': user_msg(cfg, L['language'], [w for w, _ in ex])}, {'role': 'assistant', 'content': answer(ex)}]
                msgs.append({'role': 'user', 'content': user_msg(cfg, L['language'], [w for w, _ in ws])})
                prompts.append(tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True))
                budgets.append(int(1.5 * len(tok.encode(answer(ws), add_special_tokens=False))) + 32)
            print(f'{lg} {k}-shot: {len(prompts)} sentences')
            outs = generate(tok, model, prompts, budgets, a.batch)
            rows, per_sent, base_sent, invalid = [], [], [], 0
            conf = collections.Counter(); gold_c = collections.Counter(); right_c = collections.Counter()
            for (sid, ws), text in zip(D['sample'], outs):
                tags = parse(text, len(ws)); c = cb = 0
                for i, ((w, g), p) in enumerate(zip(ws, tags), 1):
                    b = D['unigram'](w); invalid += p is None; c += p == g; cb += b == g
                    gold_c[g] += 1; right_c[g] += p == g
                    if p != g: conf[(g, p or 'INVALID')] += 1
                    rows.append(dict(sent_id=sid, i=i, word=w, gold=g, llm=p or '', unigram=b))
                per_sent.append((c, len(ws))); base_sent.append((cb, len(ws)))
            tag = f'{lg}_{k}shot'; path = os.path.join(a.out_dir, f'llm_upos_{tag}.csv')
            with open(path, 'w', encoding='utf-8', newline='') as f:
                wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
            json.dump(dict(lang=lg, treebank=L['treebank'].format('test'), shots=k, n=a.n, seed=a.seed, model=a.model,
                           revision=getattr(model.config, '_commit_hash', None), quant=a.quant, batch=a.batch, decoding='greedy',
                           prompt_sha256=common.sha256_file(PROMPT), prompt_version=cfg.get('version'), torch=torch.__version__,
                           transformers=transformers.__version__, sent_ids=[s for s, _ in D['sample']],
                           example_ids=[s for s, _ in D['examples'][:k]], raw_outputs=outs),
                      open(path.replace('.csv', '.meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            T = sum(t for _, t in per_sent); C = sum(c for c, _ in per_sent); B = sum(c for c, _ in base_sent)
            results[(lg, k)] = per_sent
            summary.append(dict(lang=lg, k=k, sents=len(per_sent), tokens=T, acc=100 * C / T, ci=boot(per_sent), base=100 * B / T,
                                base_ci=boot(base_sent), invalid=invalid, exact=sum(c == t for c, t in per_sent),
                                recall={g: (right_c[g], gold_c[g]) for g in UPOS if gold_c[g]}, conf=conf.most_common(8)))
    lines = [f'# LLM UPOS tagging: {a.model} ({a.quant}), greedy; {a.n} test sentences per language (5-40 words, seed {a.seed})', '',
             '| language | shots | sentences | tokens | LLM accuracy (95% CI) | sentences all right | no valid tag | most-frequent-tag baseline (95% CI) |',
             '|---|---|---|---|---|---|---|---|']
    for s in summary:
        lines.append(f"| {LANGS[s['lang']]['language']} | {s['k']} | {s['sents']} | {s['tokens']} | {s['acc']:.1f} ({s['ci'][0]:.1f}-{s['ci'][1]:.1f}) | "
                     f"{s['exact']} | {s['invalid']} ({100 * s['invalid'] / s['tokens']:.1f}%) | {s['base']:.1f} ({s['base_ci'][0]:.1f}-{s['base_ci'][1]:.1f}) |")
    if 'ga' in langs and 'en' in langs:
        lines += ['', '| shots | Irish - English, LLM (95% CI) |', '|---|---|']
        for k in shots:
            lo, hi = boot_diff(results[('ga', k)], results[('en', k)])
            d = next(s['acc'] for s in summary if s['lang'] == 'ga' and s['k'] == k) - next(s['acc'] for s in summary if s['lang'] == 'en' and s['k'] == k)
            lines.append(f'| {k} | {d:+.1f} ({lo:+.1f} to {hi:+.1f}) |')
    for s in summary:
        lines += ['', f"## {LANGS[s['lang']]['language']}, {s['k']}-shot", 'recall per gold tag: ' +
                  ', '.join(f"{g} {r}/{n} ({100 * r / n:.0f}%)" for g, (r, n) in sorted(s['recall'].items(), key=lambda kv: -kv[1][1])),
                  'top confusions (gold -> LLM): ' + ', '.join(f'{g}->{p} {c}' for (g, p), c in s['conf'])]
    rep = '\n'.join(lines); print('\n' + rep)
    open(os.path.join(a.out_dir, 'llm_upos_report.md'), 'w', encoding='utf-8').write(rep + '\n')


if __name__ == '__main__':
    main()
