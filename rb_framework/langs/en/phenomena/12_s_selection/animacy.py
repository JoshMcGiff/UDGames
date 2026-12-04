"""12_s_selection / animacy: a verb that wants a human agent (reveal, visit, hate) cannot have an inanimate thing as its subject or by-agent.
Animals and organisations can be agents; an unknown noun or verb never fires (en_core.lexicon: VerbNet, OEWN, GUM entity types)."""
from en_core.sentence import sent, subject_head
from en_core import lexicon as lex


def inanimate_agent(T, pack):
    """*The horse revealed Margaret.  *Amanda was respected by some picture.  (verb wants a human agent)"""
    s = sent(T); out = []
    for t in T:
        if t.pos != 'VERB': continue
        L = t.l.lower()
        if s.passive(t.i):
            ag = [k for k in s.kids[t.i] if k.dep == 'obl:agent' or (k.dep == 'obl' and any(c.t.lower() == 'by' and c.dep == 'case' for c in s.kids[k.i]))]
            if not ag: continue
            a = ag[0]
        else:
            ss = [k for k in s.kids[t.i] if k.dep == 'nsubj']
            if not ss: continue
            a = s.T[subject_head(s, ss[0].i)]
        if a.pos != 'NOUN': continue
        an = lex.noun_animacy(a.l.lower())
        if an != 'n': continue                                   # animals and organisations can be agents
        if lex.human_subject_only(L):
            out.append(('sselect.inanimate_agent', f"'{a.t} … {t.t}': '{L}' needs a human {'agent' if s.passive(t.i) else 'subject'}"))
    return out


RULES = [
    dict(id='sselect.inanimate_agent', level='soft', phenomenon='12_s_selection', feature='animacy', origin='y4', status='new',
         statement='A verb that needs a human agent (reveal, visit, hate, hire) cannot have an inanimate thing as its subject or by-phrase.',
         good={'text': 'Amanda was respected by some waitresses.', 'split': 'BLiMP dev'}, bad={'text': 'Amanda was respected by some picture.', 'split': 'BLiMP dev'},
         blimp=['animate_subject_passive', 'animate_subject_trans'], check=inanimate_agent),
]
