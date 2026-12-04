"""04_control_raising / tough_raising: a tough adjective (easy, fun) takes an infinitive with an object gap; a raising or control
adjective (likely, apt, eager) takes one without."""
from en_core.sentence import sent, slots, SUBORD, WH_NP, WH_DET
from en_core import lexicon as lex

TOUGH_STRICT = {'easy', 'hard', 'difficult', 'tough', 'impossible', 'pleasant', 'unpleasant', 'fun', 'boring', 'tiresome', 'tedious', 'annoying',
                'irritating', 'exciting', 'amusing', 'interesting', 'delightful', 'painful', 'enjoyable', 'frustrating', 'challenging',
                'depressing', 'embarrassing', 'upsetting', 'entertaining', 'fascinating', 'exhausting', 'relaxing', 'satisfying'}
AMBIG_CONTROL = {'ready', 'available', 'free', 'fit', 'unfit', 'good', 'safe', 'fine', 'nice', 'bad', 'lucky', 'fortunate', 'set'}


def _tough(T):
    """-> [(kind, message)] (computed once per sentence)"""
    s = sent(T)
    if 'tough' in s.memo: return s.memo['tough']
    out = []
    for t in T:
        if not (t.pos == 'ADJ' or t.tag.startswith('JJ')): continue
        if t.i + 2 >= s.n or s.w[t.i + 1] != 'to' or not s.verbal(t.i + 2): continue
        if t.i > 0 and s.w[t.i - 1] in ('too', 'so', 'as', 'how') or t.i + 1 < s.n and s.w[t.i + 1] == 'enough': continue
        if not any(s.T[k].l.lower() == 'be' for k in range(max(0, t.i - 3), t.i)): continue
        subj = [k for k in s.kids[t.i] if k.dep in ('nsubj', 'expl')]
        sw = s.w[subj[0].i] if subj else (s.w[0] if s.n else '')
        if sw in ('it', 'this', 'that', 'what', 'there', 'which', 'who'): continue
        if any(s.w[k] in WH_NP | WH_DET | {'that'} and s.T[k].tag in ('WP', 'WDT') for k in range(0, t.i)): continue
        L = t.l.lower(); cls = lex.adj_class(L)
        end = t.i + 2
        while end < s.n and s.T[end].pos != 'PUNCT' and s.w[end] not in SUBORD and s.T[end].pos != 'CCONJ': end += 1
        definite = slots(s, t.i + 2, end, strict=True)
        possible = [g for g in slots(s, t.i + 2, end, strict=False) if g[1] != 'obj' or (lex.p_object(s.vlemma(g[0]) or '') or 0.5) >= 0.2]
        definite = [g for g in definite if not (g[0] + 1 < s.n and s.T[g[0] + 1].pos == 'CCONJ')]     # 'unlikely to forgive or forget'
        if cls in ('raising', 'control') and definite and L not in AMBIG_CONTROL:
            out.append(('raising_gap', f"'{t.t} to … {definite[0][2]}': '{L}' is not a tough adjective, so its infinitive cannot have a gap"))
        elif L in TOUGH_STRICT and not possible:
            out.append(('tough_no_gap', f"'{t.t} to {s.T[t.i + 2].t} …': a tough adjective with a referential subject needs a gap in its infinitive"))
    s.memo['tough'] = out
    return out


def _rule(kind, rid):
    return lambda T, pack: [(rid, m) for k, m in _tough(T) if k == kind]


RULES = [
    dict(id='raising.raising_adjective_gap', level='soft', phenomenon='04_control_raising', feature='tough_raising', origin='y4', status='new',
         statement='Only a tough adjective (easy, pleasant) lets its infinitive have an object gap; a raising or control adjective (apt, certain, eager) does not.',
         good={'text': 'James is pleasant to flee from.', 'split': 'BLiMP dev'}, bad={'text': 'James is apt to flee from.', 'split': 'BLiMP dev'},
         blimp=['tough_vs_raising_1'], check=_rule('raising_gap', 'raising.raising_adjective_gap')),
    dict(id='raising.tough_adjective_no_gap', level='soft', phenomenon='04_control_raising', feature='tough_raising', origin='y4', status='new',
         statement='A tough adjective with a referential subject (X is fun to ...) needs an object gap in its infinitive that refers back to X.',
         good={'text': 'Rachel was apt to talk to Alicia.', 'split': 'BLiMP dev'}, bad={'text': 'Rachel was exciting to talk to Alicia.', 'split': 'BLiMP dev'},
         blimp=['tough_vs_raising_2'], check=_rule('tough_no_gap', 'raising.tough_adjective_no_gap')),
]
