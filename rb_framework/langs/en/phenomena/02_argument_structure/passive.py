"""02_argument_structure / passive: only a verb with a direct object has a passive, and its passive subject is that object."""
from en_core.sentence import sent, subject_head, verb_lemma, all_names
from en_core import lexicon as lex


def _passives(T):
    """-> [(participle, lemma, 'passive_intrans' | 'passive_obj_human', subject)] (computed once per sentence)"""
    s = sent(T)
    if 'passive' in s.memo: return s.memo['passive']
    out = []
    for t in T:
        if t.tag != 'VBN': continue
        be = [k for k in s.kids[t.i] if k.dep in ('aux', 'aux:pass', 'cop') and k.l.lower() == 'be']
        if not be or any(k.dep == 'aux' and k.l.lower() == 'have' and k.i > be[0].i for k in s.kids[t.i]): continue
        L = verb_lemma(t.t, t.l, 'VERB') or t.l.lower()
        if L in ('go', 'do', 'finish', 'get', 'be', 'come', 'bear', 'suppose', 'use'): continue        # 'is gone', 'are done', 'was born'
        if s.T[t.i].dep == 'amod' or any(k.dep == 'obj' for k in s.kids[t.i]): continue
        nxt = t.i + 1
        if nxt < s.n and s.T[nxt].pos == 'ADP' and s.w[nxt] != 'by' or nxt < s.n and s.T[nxt].tag == 'RP': continue     # prepositional passive: 'was talked to'
        if lex.no_passive(L):
            out.append((t, L, 'passive_intrans', None)); continue
        subj = [k for k in s.kids[t.i] if k.dep in ('nsubj:pass', 'nsubj')]
        if subj:
            x = subject_head(s, subj[0].i); sx = s.T[x]
            human = sx.pos == 'PROPN' and s.w[x] in all_names() or sx.pos == 'NOUN' and lex.noun_animacy(sx.l.lower()) == 'h' or s.w[x] in ('he', 'she', 'him', 'her')
            if human and lex.object_human_ok(L) is False: out.append((t, L, 'passive_obj_human', sx))
    s.memo['passive'] = out
    return out


def passive_of_intransitive(T, pack):
    return [('argstr.passive_of_intransitive', f"'{t.t}': '{L}' has no passive (it takes no object)") for t, L, k, _ in _passives(T) if k == 'passive_intrans']


def passive_subject_not_object(T, pack):
    return [('argstr.passive_subject_not_object', f"'{sx.t} … {t.t}': '{L}' does not take a person as its object")
            for t, L, k, sx in _passives(T) if k == 'passive_obj_human']


RULES = [
    dict(id='argstr.passive_of_intransitive', level='soft', phenomenon='02_argument_structure', feature='passive', origin='y4', status='new',
         statement='A verb that takes no direct object (weep, concur, laugh at) has no passive (a prepositional passive, was laughed at, is fine).',
         good={'text': 'Kristen wasn\'t visited.', 'split': 'BLiMP dev'}, bad={'text': 'Mitchell\'s grandfathers are concurred.', 'split': 'BLiMP dev'},
         blimp=['passive_1', 'passive_2'], check=passive_of_intransitive),
    dict(id='argstr.passive_subject_not_object', level='soft', phenomenon='02_argument_structure', feature='passive', origin='y4', status='new',
         statement="The subject of a passive is the verb's object, so a person cannot be the passive subject of a verb whose object is never a person.",
         good={'text': "Lucille's sisters are confused by Amy.", 'split': 'BLiMP dev'}, bad={'text': "Lucille's sisters are communicated by Amy.", 'split': 'BLiMP dev'},
         blimp=['passive_1', 'passive_2'], check=passive_subject_not_object),
]
