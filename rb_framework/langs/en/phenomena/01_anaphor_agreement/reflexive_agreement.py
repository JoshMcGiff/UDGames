"""01_anaphor_agreement / reflexive_agreement: a reflexive agrees in gender and number with its local antecedent."""
from en_core.sentence import sent, subject_head, name_gender, REFL
from en_core import lexicon as lex

PRON_FEAT = {'he': 'm', 'him': 'm', 'she': 'f', 'her': 'f', 'it': 'n', 'they': 'p', 'them': 'p', 'we': 'p', 'us': 'p'}
GENDERED = {'m': {'man', 'boy', 'guy', 'gentleman', 'father', 'dad', 'son', 'brother', 'uncle', 'nephew', 'husband', 'boyfriend', 'king',
                  'prince', 'grandfather', 'grandson', 'grandpa', 'waiter', 'actor', 'monk', 'priest', 'sir', 'lord', 'ex-husband', 'stepfather',
                  'bachelor', 'groom', 'emperor', 'duke', 'count', 'businessman', 'policeman', 'fireman', 'sportsman', 'salesman', 'spokesman'},
            'f': {'woman', 'girl', 'lady', 'mother', 'mom', 'mum', 'daughter', 'sister', 'aunt', 'niece', 'wife', 'girlfriend', 'queen',
                  'princess', 'grandmother', 'granddaughter', 'grandma', 'waitress', 'actress', 'nun', 'madam', 'ex-wife', 'stepmother', 'bride',
                  'empress', 'duchess', 'countess', 'businesswoman', 'policewoman', 'spokeswoman', 'hostess', 'heroine', 'widow', 'mistress'}}


def antecedent_feat(s, x):
    t = s.T[x]; w = t.t.lower()
    if w in PRON_FEAT: return PRON_FEAT[w]
    if any(k.dep == 'conj' for k in s.kids[x]): return 'p'
    if t.tag in ('NNS', 'NNPS'): return 'p'
    if t.pos == 'PROPN': return name_gender(w)
    if t.pos == 'NOUN':
        L = t.l.lower()
        for g in ('m', 'f'):
            if L in GENDERED[g] or w in GENDERED[g]: return g
        a = lex.noun_animacy(L)
        if a == 'n': return 'n'
        if a == 'h': return 'h'                                   # a person, gender unknown: not 'itself', not 'themselves'
    return None


def local_subject(s, r):
    j = s.T[r].h; seen = 0
    while seen < 20:
        subs = [k for k in s.kids[j] if k.dep in ('nsubj', 'nsubj:pass') and k.i != r]
        if subs: return subs[0].i
        if s.T[j].h == j: return None
        j = s.T[j].h; seen += 1
    return None


def reflexive_agreement(T, pack):
    s = sent(T); out = []
    for t in T:
        w = s.w[t.i]
        if w not in REFL or w in ('myself', 'yourself', 'yourselves', 'ourselves'): continue
        if t.dep in ('nsubj', 'nsubj:pass'): continue                     # 03_binding (case)
        x = local_subject(s, t.i)
        if x is None: continue
        x = subject_head(s, x)
        if s.w[x] in ('it', 'there', 'that', 'this', 'what', 'which'): continue
        f = antecedent_feat(s, x); r = REFL[w]
        if f is None: continue
        bad = (f == 'h' and r in ('n', 'p')) or (f in ('m', 'f', 'n', 'p') and r != f)
        if bad: out.append(('anaphor.reflexive_agreement', f"'{s.T[x].t} … {t.t}': the reflexive does not match its local antecedent"))
    return out


RULES = [
    dict(id='anaphor.reflexive_agreement', level='soft', phenomenon='01_anaphor_agreement', feature='reflexive_agreement', origin='y4', status='new',
         statement='A reflexive matches the gender and number of its local antecedent (the boy … himself, the cup … itself, the patients … themselves).',
         good={'text': 'That actress who admired the cup praises herself.', 'split': 'BLiMP dev'},
         bad={'text': 'That actress who admired the cup praises itself.', 'split': 'BLiMP dev'},
         blimp=['anaphor_gender_agreement', 'anaphor_number_agreement', 'principle_A_c_command', 'principle_A_domain_1', 'principle_A_domain_2',
                'principle_A_domain_3'],
         check=reflexive_agreement),
]
