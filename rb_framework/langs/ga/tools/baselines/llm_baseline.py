"""An LLM as a judge: a Hugging Face Llama-3-8B with a fixed prompt (prompts/llm_judge.yaml), on two tasks, at temperature 0.

    py llm_baseline.py                                   # dev, both tasks, meta-llama/Meta-Llama-3-8B-Instruct, 8-bit
    py llm_baseline.py --ids <folder>\\blimp_devtest.tsv     # the original pair ids
    py llm_baseline.py --model meta-llama/Meta-Llama-3-8B --quant bf16   # the base model (completion prompt), unquantised
    py llm_baseline.py --split val                       # only when asked; logged in langs/ga/looks.log

Tasks (out/llm_<task>_<split>.csv, the columns of common.py):
    single   each sentence alone: "Is it grammatically correct? Yes or No". A sentence is flagged (verdict fail) on No.
             Scored like the checker and Gramadoir: a pair is right when the bad sentence is flagged and the good one is not.
    forced   the two sentences of a pair: "Which one is correct? A or B", asked twice, once with the good sentence as A and
             once as B (counterbalanced). In each order the sentence not chosen is flagged; a sentence flagged in both orders
             gets verdict fail, in one order uncertain, in neither pass. So a pair is 'both right' only when the model picks
             the good sentence in both orders. The report adds the usual BLiMP figure: accuracy over all 2N presentations.

Decoding is greedy (temperature 0, nothing is sampled): one forward pass per prompt, and the answer is whichever label has
the highest next-token logit (a label's first token, with or without a leading space). The report says how often the
unconstrained greedy token is itself a label, so a model that would have answered something else is visible.
A model with a chat template gets system + user as chat messages; a base model gets the plain completion prompt.
Every setting that could change an answer (model and revision, quantisation, the prompt's sha256, batch size, library
versions) goes into the run's .meta.json.
"""
import argparse, collections, os, sys, time
import yaml
import common

PROMPT = os.path.join(common.HERE, 'prompts', 'llm_judge.yaml')


def load_model(name, quant, device):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    tok = AutoTokenizer.from_pretrained(name)
    tok.padding_side = 'left'
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    kw = dict(dtype=torch.bfloat16 if quant != 'fp32' else torch.float32)
    if quant == '8bit': kw['quantization_config'] = BitsAndBytesConfig(load_in_8bit=True)
    elif quant == '4bit': kw['quantization_config'] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.bfloat16)
    kw['device_map'] = {'': device} if device != 'auto' else 'auto'
    model = AutoModelForCausalLM.from_pretrained(name, **kw).eval()
    return tok, model


def label_ids(tok, label):
    """the first-token ids a label can start with (with and without a leading space); each must be a single token"""
    ids = set()
    for v in (label, ' ' + label):
        t = tok.encode(v, add_special_tokens=False)
        if len(t) == 1: ids.add(t[0])
    if not ids: sys.exit(f'label {label!r} is not a single token for this tokenizer: change the labels in {PROMPT}')
    return sorted(ids)


def build(tok, cfg, user):
    if tok.chat_template:
        msgs = [{'role': 'system', 'content': cfg['system']}, {'role': 'user', 'content': user}]
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    return cfg['system'] + '\n\n' + user + cfg['completion_suffix']


def judge(tok, model, prompts, labels, batch):
    """-> per prompt: (index of the chosen label, {label: probability}, greedy token, greedy token is a label)"""
    import torch
    lids = [label_ids(tok, l) for l in labels]
    allowed = {i for ids in lids for i in ids}
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))          # less padding; the result does not depend on it
    out = [None] * len(prompts); t0 = time.time()
    for k in range(0, len(order), batch):
        idx = order[k:k + batch]
        enc = tok([prompts[i] for i in idx], return_tensors='pt', padding=True, add_special_tokens=not tok.chat_template).to(model.device)
        with torch.no_grad():
            logits = model(**enc).logits[:, -1, :].float()
        logp = torch.log_softmax(logits, dim=-1)
        for j, i in enumerate(idx):
            score = [max(logits[j, t].item() for t in ids) for ids in lids]
            probs = {l: sum(logp[j, t].exp().item() for t in ids) for l, ids in zip(labels, lids)}
            g = int(logits[j].argmax())
            out[i] = (max(range(len(labels)), key=lambda c: score[c]), probs, tok.decode([g]), g in allowed)
        print(f'  {min(k + batch, len(order))}/{len(order)} prompts, {time.time() - t0:.0f}s', end='\r', flush=True)
    print()
    return out


def trace(probs, greedy, ok):
    return ' '.join(f'P({l})={p:.3f}' for l, p in probs.items()) + f' greedy={greedy!r}' + ('' if ok else ' (not a label)')


def run_single(tok, model, cfg, pairs, batch):
    c = cfg['single']; labels = [c['correct'], c['error']]
    sents = [(p, e, p['good' if e == 'clean' else 'bad']) for p in pairs for e in ('clean', 'flag')]
    ans = judge(tok, model, [build(tok, cfg, c['user'].format(sentence=s)) for _, _, s in sents], labels, batch)
    rows = [common.row(p, e, 'fail' if a[0] == 1 else 'pass', fired='llm.single' if a[0] == 1 else '', why=labels[a[0]], trace=trace(*a[1:]))
            for (p, e, _), a in zip(sents, ans)]
    n = len(ans); no = sum(a[0] == 1 for a in ans); valid = sum(a[3] for a in ans)
    return rows, [f"answered {labels[1]} (flagged) to {no}/{n} sentences ({100 * no / n:.1f}%)",
                  f"unconstrained greedy token was a label: {valid}/{n} ({100 * valid / n:.1f}%)"]


def run_forced(tok, model, cfg, pairs, batch):
    c = cfg['forced']; labels = c['labels']
    prompts = []
    for p in pairs:
        prompts.append(build(tok, cfg, c['user'].format(a=p['good'], b=p['bad'])))         # good first: right answer A
        prompts.append(build(tok, cfg, c['user'].format(a=p['bad'], b=p['good'])))         # good second: right answer B
    ans = judge(tok, model, prompts, labels, batch)
    rows = []; right = collections.Counter(); chose_a = 0
    for i, p in enumerate(pairs):
        a1, a2 = ans[2 * i], ans[2 * i + 1]
        r1, r2 = a1[0] == 0, a2[0] == 1                                                   # picked the good sentence
        right['good_first'] += r1; right['good_second'] += r2; chose_a += (a1[0] == 0) + (a2[0] == 0)
        k = r1 + r2                                                                       # orders in which the bad one was flagged
        v = {2: 'fail', 1: 'uncertain', 0: 'pass'}
        t = f"good first: {labels[a1[0]]} [{trace(*a1[1:])}]; good second: {labels[a2[0]]} [{trace(*a2[1:])}]"
        rows.append(common.row(p, 'clean', v[2 - k], fired='llm.forced' if k < 2 else '', why=f'right in {k}/2 orders', trace=t))
        rows.append(common.row(p, 'flag', v[k], fired='llm.forced' if k else '', why=f'right in {k}/2 orders', trace=t))
    N = len(pairs); acc = right['good_first'] + right['good_second']; lo, hi = common.wilson(acc, 2 * N); valid = sum(a[3] for a in ans)
    return rows, [f"BLiMP accuracy over all 2N presentations: {acc}/{2 * N} = {100 * acc / (2 * N):.1f}% (95% CI {lo:.1f}-{hi:.1f}; "
                  f"good sentence as A {right['good_first']}/{N}, as B {right['good_second']}/{N})",
                  f"order bias: chose {labels[0]} in {chose_a}/{2 * N} presentations ({100 * chose_a / (2 * N):.1f}%)",
                  f"unconstrained greedy token was a label: {valid}/{2 * N} ({100 * valid / (2 * N):.1f}%)"]


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--split', default='dev', choices=['dev', 'val'])
    ap.add_argument('--ids', help='test_pairs.py-style TSV of the split, for the original pair ids (see common.load_pairs)')
    ap.add_argument('--model', default='meta-llama/Meta-Llama-3-8B-Instruct')
    ap.add_argument('--quant', default='8bit', choices=['bf16', 'fp32', '8bit', '4bit'], help='8bit (default) fits a 16 GB GPU')
    ap.add_argument('--device', default='cuda:0', help="cuda:0, cpu, or auto (spread over the devices)")
    ap.add_argument('--batch', type=int, default=8)
    ap.add_argument('--tasks', default='single,forced')
    ap.add_argument('--limit', type=int, help='only the first N pairs (a smoke test: its report is not a result)')
    ap.add_argument('--out-dir', default=common.OUT)
    a = ap.parse_args()
    if a.limit and a.split == 'val': sys.exit('--limit on val is still a look at val: not allowed')
    import torch, transformers
    cfg = yaml.safe_load(open(PROMPT, encoding='utf-8'))
    pairs = common.load_pairs(a.split, a.ids)[:a.limit]
    torch.manual_seed(0)
    tok, model = load_model(a.model, a.quant, a.device)
    tag = a.model.split('/')[-1] + ('' if a.quant in ('bf16', 'fp32') else '-' + a.quant)
    meta = dict(split=a.split, model=a.model, revision=getattr(model.config, '_commit_hash', None), quant=a.quant, batch=a.batch,
                chat_template=bool(tok.chat_template), decoding='greedy, temperature 0: the label with the highest next-token logit',
                prompt_file=os.path.relpath(PROMPT, common.HERE), prompt_sha256=common.sha256_file(PROMPT), prompt_version=cfg.get('version'),
                torch=torch.__version__, transformers=transformers.__version__,
                device=torch.cuda.get_device_name(0) if torch.cuda.is_available() and a.device != 'cpu' else 'cpu',
                ids=os.path.basename(a.ids) if a.ids else None, limit=a.limit)
    for task in a.tasks.split(','):
        print(f'{task}: {len(pairs)} pairs')
        rows, extra = (run_single if task == 'single' else run_forced)(tok, model, cfg, pairs, a.batch)
        system = f'llm-{tag}-{task}' + (f'-limit{a.limit}' if a.limit else '')
        path = os.path.join(a.out_dir, f"llm_{task}_{a.split}{f'_limit{a.limit}' if a.limit else ''}.csv")
        common.write_csv(path, rows, dict(meta, system=system, task=task))
        common.finish(path, system, a.split, extra)
        print(f'\nwrote {path}\n')


if __name__ == '__main__':
    main()
