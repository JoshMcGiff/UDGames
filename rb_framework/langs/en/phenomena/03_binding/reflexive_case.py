"""03_binding / reflexive_case: a reflexive is never the subject of a finite clause (it needs a c-commanding antecedent in its clause)."""
from en_core.sentence import sent, verb_lemma, irr, REFL


def _cases(T):
    """-> [(kind, message)] for the three ways a reflexive ends up as a finite subject (computed once per sentence)"""
    s = sent(T)
    if 'refl_case' in s.memo: return s.memo['refl_case']
    out = []
    for t in T:
        w = s.w[t.i]
        if w not in REFL: continue
        if t.dep in ('nsubj', 'nsubj:pass'):
            h = s.T[t.h]
            fin = h.tag in ('VBZ', 'VBP', 'VBD') or any(k.dep in ('aux', 'aux:pass', 'cop') and k.tag in ('VBZ', 'VBP', 'VBD', 'MD') for k in s.kids[h.i])
            if fin: out.append(('subject', f"'{t.t}' cannot be the subject of a finite verb"))
            continue
        i = t.i
        if i + 1 >= s.n or i == 0: continue
        nx = s.T[i + 1]; L = verb_lemma(nx.t, nx.l, nx.pos) if nx.pos == 'VERB' or nx.tag.startswith('VB') else None
        if not L: continue
        if s.T[i - 1].pos == 'ADP' and nx.tag in ('VB', 'VBP', 'VBZ', 'VBD', 'VBN'):          # 'think about herself cured George'
            out.append(('after_preposition', f"'{s.T[i - 1].t} {t.t} {nx.t}': after a preposition the verb must be -ing"))
        elif s.T[i - 1].pos == 'VERB' and (nx.tag in ('VBZ',) or nx.tag in ('VBD', 'VBN') and irr(L)[0] == s.w[i + 1] != irr(L)[1]):
            out.append(('finite_complement', f"'{t.t} {nx.t}': reflexive as subject of a finite verb"))
    s.memo['refl_case'] = out
    return out


def _rule(kind, rid):
    return lambda T, pack: [(rid, m) for k, m in _cases(T) if k == kind]


RULES = [
    dict(id='binding.reflexive_subject', level='soft', phenomenon='03_binding', feature='reflexive_case', origin='y4', status='new',
         statement='A reflexive cannot be the subject of a finite verb (himself took): it needs an antecedent inside its own clause.',
         good={'text': 'Eric imagines himself taking every rug.', 'split': 'BLiMP dev'}, bad={'text': 'Eric imagines himself took every rug.', 'split': 'BLiMP dev'},
         blimp=['principle_A_case_1', 'principle_A_case_2'], check=_rule('subject', 'binding.reflexive_subject')),
    dict(id='binding.reflexive_after_preposition', level='soft', phenomenon='03_binding', feature='reflexive_case', origin='y4', status='new',
         statement='After preposition + reflexive, a following verb must be the -ing form (think about herself curing George).',
         good={'text': 'These patients think about themselves concealing that girl.', 'split': 'BLiMP dev'},
         bad={'text': 'These patients think about themselves concealed that girl.', 'split': 'BLiMP dev'},
         blimp=['principle_A_case_2'], check=_rule('after_preposition', 'binding.reflexive_after_preposition')),
    dict(id='binding.reflexive_finite_complement', level='soft', phenomenon='03_binding', feature='reflexive_case', origin='y4', status='new',
         statement='Verb + reflexive cannot be followed by a finite verb with the reflexive as its subject (imagined himself insults X).',
         good={'text': 'Theresa has imagined herself escaping from every grocery store.', 'split': 'BLiMP dev'},
         bad={'text': 'Theresa has imagined herself escapes from every grocery store.', 'split': 'BLiMP dev'},
         blimp=['principle_A_case_2'], check=_rule('finite_complement', 'binding.reflexive_finite_complement')),
]
