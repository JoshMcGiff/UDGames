"""How useful is each system's FEEDBACK, not just its verdict? On the dev pairs of out/compare_dev.tsv (10 per phenomenon,
seed 1), the rule bank, An Gramadoir and (when out/llm_explain_dev.csv exists) the LLM judge's explanation are scored the
same way against the minimal pair.

    py feedback_quality.py      # -> out/feedback_quality_dev.md and out/feedback_side_by_side.tsv (to read by hand)

Nothing is re-run except the rule bank (udgames.api.check, CPU, for every flag rather than the first message only).
Gramadoir's messages and spans come from gramadoir_baseline.py's cache (out/gramadoir_cache.json).

The gold error is located from the pair (llm_explain.gold_error): the bad sentence's words in a changed block of a word
alignment with the good sentence. Per bad sentence, for each system:
  flagged      any feedback at all
  located      a feedback item points at a gold error word: Gramadoir its span; the rule bank a word it quotes ('...');
               the LLM its Error field
  fix          a feedback item contains the correct form: a word of the good sentence that the bad one lacks
  grammatical  a feedback item is about grammar in context, not a word on its own: Gramadoir's type is 'grammar' in
               gramadoir_types.tsv (the fixed mapping); every rule bank flag is a grammar rule; the LLM gives a Rule
  same on good the same feedback (Gramadoir type + span, rule bank rule id) is also given on the good sentence, so it is
               not about the error
and, per good sentence, any feedback at all (feedback about an error that is not there).
Dev only. out/ is ignored by git: never commit it or quote its sentences in public.
"""
import collections, csv, json, os, re, statistics, sys
import common
from gramadoir_baseline import QUOTES
from llm_explain import COMPARE, gold_error, load_pairs, words

CACHE = os.path.join(common.OUT, 'gramadoir_cache.json')
TYPES = os.path.join(common.HERE, 'gramadoir_types.tsv')
LLM = os.path.join(common.OUT, 'llm_explain_dev.csv')
QUOTE = re.compile(r"['‘’]([^'‘’]+)['‘’]")


def gramadoir(cache, text):
    text = text.translate(QUOTES)                     # as gramadoir_baseline.errors_for sends them
    if text in cache['sentences']: return cache['sentences'][text]
    sys.exit(f'not in {CACHE}: run gramadoir_baseline.py --split dev')


def gtype(rule):
    return rule.split('{')[0]


def main():
    common.utf8_stdout()
    from udgames.api import check
    pairs = load_pairs()
    cache = json.load(open(CACHE, encoding='utf-8'))
    types = {r[0]: r[1] for r in csv.reader(open(TYPES, encoding='utf-8'), delimiter='\t') if r and not r[0].startswith('#') and r[0] != 'type'}
    llm = {}
    if os.path.exists(LLM):
        for r in csv.DictReader(open(LLM, encoding='utf-8')):
            if r['task'] == 'single': llm[(r['pair'], r['how'])] = r

    S = {s: collections.Counter() for s in ('rulebank', 'gramadoir', 'llm')}
    msg_len = collections.defaultdict(list); templates = collections.defaultdict(set); side = []
    for p in pairs:
        bw, gw = gold_error(p['good'], p['bad'])
        fixw = gw - set(words(p['bad']))
        fb = {}
        for sd in ('good', 'bad'):
            rb = check(common.GA, p[sd])['flags']
            gr = gramadoir(cache, p[sd])
            fb[sd] = dict(rulebank=[dict(key=f['rule'], text=f['message'], point=set(words(' '.join(QUOTE.findall(f['message'])))),
                                         gram=True) for f in rb],
                          gramadoir=[dict(key=(gtype(e['rule']), e['context'][e['offset']:e['offset'] + e['length']]),
                                          text=f"{e['rule']}: {e['msg']}", point=set(words(e['context'][e['offset']:e['offset'] + e['length']])),
                                          gram=types.get(gtype(e['rule'])) == 'grammar') for e in gr])
            L = llm.get((p['pair'], sd))
            if L is not None:
                flagged = L['answer'].lower().startswith('incorrect')
                fb[sd]['llm'] = [dict(key=None, text=f"Error: {L['error']} | Rule: {L['rule']} | Correction: {L['correction']}",
                                      point=set(words(L['error'])), gram=bool(L['rule'].strip()) and L['rule'].strip().lower() != 'none',
                                      fix=L['correction'])] if flagged else []
        for s in [s for s in S if s in fb['bad']]:
            B, G = fb['bad'][s], fb['good'][s]
            c = S[s]; c['pairs'] += 1
            c['good_flagged'] += bool(G); c['good_items'] += len(G); c['fix_possible'] += bool(fixw)
            if not B: continue
            c['flagged'] += 1; c['items'] += len(B)
            c['located'] += any(f['point'] & bw for f in B)
            fixtext = ' '.join(f.get('fix') or f['text'] for f in B)
            c['fix'] += bool(fixw and set(words(fixtext)) & fixw)
            c['grammatical'] += any(f['gram'] for f in B)
            if s != 'llm':
                gkeys = {f['key'] for f in G}
                same = [f for f in B if f['key'] in gkeys]
                c['items_same_on_good'] += len(same)
                c['only_same_on_good'] += len(same) == len(B)
            c['useful'] += any(f['point'] & bw for f in B) and any(f['gram'] for f in B)
            for f in B:
                msg_len[s].append(len(f['text'].split()))
                templates[s].add(re.sub(r"['‘/][^'’/]*['’/]", "'X'", f['text']))
        side.append(dict(pair=p['pair'], phenomenon=p['phenomenon'], good=p['good'], bad=p['bad'], gold_bad_words=' '.join(sorted(bw)),
                         **{f'{s}_{sd}': ' || '.join(f['text'] for f in fb[sd].get(s, [])) for s in S for sd in ('bad', 'good')}))

    def pct(k, n): return f'{k}/{n} ({100 * k / n:.0f}%)' if n else '-'
    names = dict(rulebank='Rule bank (udgames)', gramadoir='An Gramadóir 0.70 (all messages)', llm='Llama-3-8B judge, explanation')
    L = [f'# Feedback quality on {len(pairs)} dev pairs ({os.path.basename(COMPARE)})', '',
         '| | ' + ' | '.join(names[s] for s in S if S[s]['pairs']) + ' |', '|---' * (1 + sum(bool(S[s]['pairs']) for s in S)) + '|']
    act = [s for s in S if S[s]['pairs']]
    def row(label, f): L.append(f'| {label} | ' + ' | '.join(f(S[s], s) for s in act) + ' |')
    row('bad sentence: any feedback', lambda c, s: pct(c['flagged'], c['pairs']))
    row('... points at the changed word', lambda c, s: pct(c['located'], c['pairs']))
    row('... gives the correct form', lambda c, s: pct(c['fix'], c['fix_possible']))
    row('... a grammar message (not a word on its own)', lambda c, s: pct(c['grammatical'], c['pairs']))
    row('... grammar message AND at the changed word', lambda c, s: pct(c['useful'], c['pairs']))
    row('... ALL its feedback is also given on the good sentence', lambda c, s: pct(c['only_same_on_good'], c['flagged']) if s != 'llm' else 'n/a')
    row('good sentence: any feedback (an error that is not there)', lambda c, s: pct(c['good_flagged'], c['pairs']))
    row('feedback items per flagged bad sentence', lambda c, s: f"{c['items'] / c['flagged']:.2f}" if c['flagged'] else '-')
    row('words per message (median)', lambda c, s: f"{statistics.median(msg_len[s]):.0f}" if msg_len[s] else '-')
    row('distinct message templates', lambda c, s: str(len(templates[s])))
    rep = '\n'.join(L); print(rep)
    open(os.path.join(common.OUT, 'feedback_quality_dev.md'), 'w', encoding='utf-8').write(rep + '\n')
    with open(os.path.join(common.OUT, 'feedback_side_by_side.tsv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(side[0]), delimiter='\t'); w.writeheader(); w.writerows(side)


if __name__ == '__main__':
    main()
