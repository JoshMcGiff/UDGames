"""10_npi_licensing / npi: a negative polarity item ('ever') needs a licensor (negation, a question, 'only', few, if ...) that scopes
over it: not one buried inside a relative clause or a subject."""
from en_core.sentence import sent, verb_lemma

NEG = {'not', "n't", 'never', 'no', 'nobody', 'nothing', 'none', 'neither', 'nor', 'hardly', 'barely', 'scarcely', 'nowhere', 'without', 'seldom', 'rarely'}
LIC = {'if', 'whether', 'only', 'before', 'doubt', 'deny', 'denied', 'refuse', 'refused', 'fail', 'failed', 'few', 'little', 'unless', 'lest', 'than'}


def _cut_off(s, x, e):
    """licensor x is inside a relative clause / modifier clause / subject clause that does not contain 'ever' (e)"""
    for a in [x] + s.ancestors(x):
        if s.under(e, a): return False
        if s.T[a].dep in ('acl:relcl', 'acl', 'advcl', 'csubj'): return True
    return False


def _in_relative_surface(s, x, e):
    """licensor x sits between a relative pronoun (after a noun) and that relative clause's verb, and 'ever' comes after the verb:
    'Many people who only George likes ever clashed' -- the parse often folds the matrix verb into the relative clause"""
    for k in range(x - 1, max(-1, x - 4), -1):
        if s.w[k] in ('who', 'that', 'which', 'whom') and k > 0 and s.T[k - 1].pos in ('NOUN', 'PROPN'):
            v = next((j for j in range(x + 1, e) if s.T[j].pos in ('VERB',) or s.T[j].tag in ('VBZ', 'VBP', 'VBD')
                      or s.T[j].tag == 'NNS' and verb_lemma(s.T[j].t, s.T[j].l, 'X')), None)
            return v is not None
    return False


def _ever_ok(s, e):
    ws = s.w
    if any(t.tag in ('JJS', 'RBS') for t in s.T) or any(w in ('first', 'last', 'best', 'worst', 'most', 'least', 'than', 'as') for w in ws[:e]): return True
    if e + 1 < s.n and ws[e + 1] in ('-', '–', 'since', 'more', 'so', 'after', 'increasing', 'growing', 'greater', 'closer', 'again', 'before'): return True
    if e > 0 and ws[e - 1] in ('hardly', 'if', 'than', 'as', 'forever', 'whatsoever'): return True
    if s.q: return True
    if any(w in ('every', 'everyone', 'everybody', 'everything', 'all', 'anyone', 'anybody', 'any') for w in ws[:e]) and \
            any(s.T[a].dep in ('acl:relcl', 'acl') for a in s.ancestors(e)): return True       # 'everyone who has ever ...'
    for x in s.T:
        if x.i == e: continue
        w = ws[x.i]
        if w in NEG or w in LIC or w.endswith("n't"):
            if _cut_off(s, x.i, e): continue
            if w == 'only' and _in_relative_surface(s, x.i, e): continue
            if w == 'only' and x.i > e: continue
            if w in ('no', 'few', 'little') and x.i > e: continue
            return True
    return False


def ever_unlicensed(T, pack):
    s = sent(T); out = []
    for t in T:
        if s.w[t.i] != 'ever' or t.dep == 'compound': continue
        if _ever_ok(s, t.i): continue
        out.append(('npi.ever_unlicensed', "'ever' needs a licensor (negation, a question, 'only', ...) that scopes over it"))
    return out


RULES = [
    dict(id='npi.ever_unlicensed', level='hard', phenomenon='10_npi_licensing', feature='npi', origin='y4', status='new',
         statement="'Ever' needs a licensor that scopes over it: negation, a question, 'only', few, if, a superlative (not one inside a relative clause).",
         good={'text': 'Had Bruce ever played?', 'split': 'BLiMP dev'}, bad={'text': 'Bruce had ever played.', 'split': 'BLiMP dev'},
         blimp=['matrix_question_npi_licensor_present', 'npi_present_1', 'npi_present_2', 'only_npi_licensor_present', 'only_npi_scope',
                'sentential_negation_npi_licensor_present', 'sentential_negation_npi_scope'], check=ever_unlicensed),
]
