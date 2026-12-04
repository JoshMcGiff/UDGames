"""08_irregular_forms / participles: irregular verbs have distinct past (took, broke, hid) and participle (taken, broken, hidden) forms."""
from en_core.sentence import sent, verb_lemma, forms, irr, WH_NP, WH_DET, NEG_PART

AUX_HAVE = {'have', 'has', 'had', "'ve", "'s", "'d", 'having'}
AUX_BE = {'is', 'are', 'was', 'were', 'be', 'been', 'being', 'am', "'s", "'re"}
DET_ATTR = {'the', 'a', 'an', 'this', 'that', 'these', 'those', 'every', 'each', 'some', 'no', 'my', 'your', 'his', 'her', 'its', 'our', 'their',
            'many', 'most', 'all', 'several', 'few', 'both'}


def _forms(T):
    """-> [(kind, message)] (computed once per sentence)"""
    s = sent(T)
    if 'participles' in s.memo: return s.memo['participles']
    out = []
    wh = s.n and (s.w[0] in WH_NP | WH_DET | {'how', 'when', 'where', 'why'} or s.q)
    for i, t in enumerate(T):
        w = s.w[i]
        if len(w) < 3 or t.pos in ('AUX', 'PUNCT', 'PROPN', 'DET', 'PRON', 'ADP') or i > 0 and t.t[:1].isupper(): continue
        L = verb_lemma(t.t, t.l, t.pos)
        if L and irr(L)[0] is None or L == w:                    # Stanza lemma 'woken' for 'woken': ask lemminflect
            L = verb_lemma(t.t, t.l, 'X') or L
        if not L or L in ('be', 'lie', 'beat', 'bid', 'bet'): continue
        d, p = irr(L)
        if not d or d == p or w in ('lied',): continue
        prev = s.w[i - 1] if i > 0 else ''; pprev = s.w[i - 2] if i > 1 else ''
        nxt = T[i + 1] if i + 1 < s.n else None
        D, P = forms(L)
        if w in D and w not in P and w != 'got':                   # 'has got' is standard (British) English
            if prev in AUX_HAVE | AUX_BE or (prev in NEG_PART and (pprev in AUX_HAVE | AUX_BE or pprev.endswith("n't"))) or \
                    (i > 1 and T[i - 1].pos == 'ADV' and (pprev in AUX_HAVE | AUX_BE)):
                if prev == "'s" and t.dep != 'root': continue
                out.append(('past_for_participle', f"'{prev} {t.t}': needs the participle '{p}'"))
            elif prev in DET_ATTR and nxt is not None and nxt.pos in ('NOUN', 'PROPN') and t.pos != 'VERB' or \
                    prev in DET_ATTR and nxt is not None and nxt.pos in ('NOUN',) and t.dep in ('amod', 'compound'):
                out.append(('past_as_adjective', f"'{t.t} {nxt.t}': an adjective from a verb takes the participle '{p}'"))
        elif w in P and w not in D and w != L and t.pos in ('VERB', 'ADJ'):
            if not wh and not any(x in AUX_HAVE | AUX_BE | {'had', 'get', 'got', 'gets', 'getting'} for x in s.w[:i]) and i > 0 and \
                    T[i - 1].pos in ('NOUN', 'PROPN', 'PRON') and T[i - 1].dep in ('nsubj', 'nsubj:pass') and \
                    not any(k.dep in ('aux', 'aux:pass') for k in s.kids[i]) and t.dep in ('root', 'conj', 'ccomp'):
                out.append(('participle_for_past', f"'{T[i - 1].t} {t.t}': needs the past tense '{d}'"))
            elif prev in ('did', 'does', 'do', 'will', 'would', 'can', 'could', 'should', 'must', 'may', 'might', "didn't", "doesn't", "don't", 'to'):
                out.append(('participle_for_base', f"'{prev} {t.t}': needs the base form '{L}'"))
    s.memo['participles'] = out
    return out


def _rule(kind, rid):
    return lambda T, pack: [(rid, m) for k, m in _forms(T) if k == kind]


_META = dict(level='hard', phenomenon='08_irregular_forms', feature='participles', origin='y4', status='new')
RULES = [
    dict(_META, id='morph.past_for_participle', check=_rule('past_for_participle', 'morph.past_for_participle'),
         statement='After have / be, an irregular verb takes its participle (has taken, was broken), not its past (has took).',
         good={'text': 'My dog has thrown up.', 'split': 'constructed'}, bad={'text': 'My dog has threw up.', 'split': 'constructed'},
         blimp=['irregular_past_participle_verbs']),
    dict(_META, id='morph.past_as_adjective', check=_rule('past_as_adjective', 'morph.past_as_adjective'),
         statement='An adjective made from an irregular verb is its participle (the hidden offspring, the broken mirrors), not its past.',
         good={'text': "The hidden offspring aren't confident.", 'split': 'BLiMP dev'}, bad={'text': "The hid offspring aren't confident.", 'split': 'BLiMP dev'},
         blimp=['irregular_past_participle_adjectives']),
    dict(_META, id='morph.participle_for_past', check=_rule('participle_for_past', 'morph.participle_for_past'),
         statement='Without an auxiliary, the simple past of an irregular verb is its past form (Paula broke), not its participle (Paula broken).',
         good={'text': 'Paula broke some plates.', 'split': 'BLiMP dev'}, bad={'text': 'Paula broken some plates.', 'split': 'BLiMP dev'},
         blimp=['irregular_past_participle_verbs']),
    dict(_META, id='morph.participle_for_base', check=_rule('participle_for_base', 'morph.participle_for_base'),
         statement='After do / a modal / to, a verb takes its base form (did take, will go), not its participle.',
         good={'text': 'She did take the bus.', 'split': 'constructed'}, bad={'text': 'She did taken the bus.', 'split': 'constructed'},
         blimp=[]),
]
