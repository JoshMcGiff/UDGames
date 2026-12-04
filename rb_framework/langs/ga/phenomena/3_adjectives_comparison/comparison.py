"""3_adjectives_comparison / comparison: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc


# from grammar_rules.py:261 (verbatim)
def nios_pos_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if p is not None and _lc(p) == "níos" and getattr(t, "pos_gradable", False):
            out.append((p, t))
    return out

# from grammar_rules.py:270 (verbatim)
def nios_pos_msg(s, i):
    return f"After 'níos' the adjective has its comparative form, not the positive '{i[1].form}' (níos mó, níos fearr, níos lú)."

# from grammar_rules.py:274 (verbatim)
def chomh_noun_pairs(s):
    out = []
    for t in s.tokens:
        a, n = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) == "chomh" and a is not None and n is not None and a.upos == "ADJ" and _lc(a) != "maith" and n.upos in ("NOUN", "PROPN"):      # chomh maith = as well
            out.append((t, a, n))
    return out

# from grammar_rules.py:283 (verbatim)
def chomh_noun_msg(s, i):
    return f"'chomh' + adjective is followed by 'le' before the thing compared: 'chomh {i[1].form} le {i[2].form}' (Tá Seán chomh hard le Brian)."

# from grammar_rules.py:772 (verbatim)
def cop_order_pairs(s):
    out = []
    for t in s.tokens:
        a, b, c = _at(s, t.id + 1), _at(s, t.id + 2), _at(s, t.id + 3)
        if _lc(t) in ("is", "ba") and a is not None and b is not None and _lc(a) in ("mé", "tú", "thú", "sé", "é", "sí", "í", "sinn", "muid", "sibh", "iad", "siad") and a.upos == "PRON" \
                and b.upos == "ADJ" and b.deprel.split(":")[0] in ("xcomp", "root", "amod", "advmod", "acl"):
            out.append((t, b))                                  # Is thú maith: an adjective predicate comes first (Is maith thú)
        if _lc(t) == "an" and t.upos == "DET" and a is not None and a.upos == "ADJ" and _at(s, t.id - 1) is not None and _at(s, t.id - 1).upos == "NOUN" and (b is None or b.upos != "NOUN"):
            out.append((t, a))                                  # Is áit an fánach: the article does not come between a noun and an adjective
        if _lc(t) in ("is", "ba") and a is not None and b is not None and c is not None and a.upos == "ADJ" and b.upos == "NOUN" and _lc(c) in ("é", "í") \
                and not any(x.deprel.split(":")[0] in ("det", "det:poss", "nmod:poss") for x in s.children(b)):
            out.append((t, b))                                  # Is maith duine é: the article is needed ([Irish BLiMP dev pair 242])
    return out

# from grammar_rules.py:787 (verbatim)
def cop_order_msg(s, i):
    return f"With the copula an adjective predicate comes first and the noun has its article: 'Is maith thú', 'Is maith an duine é', 'Is fánach an áit a ...' ('{i[1].form}' is out of place)."

# from grammar_rules.py:875 (verbatim)
def riamh_pairs(s):
    out = []
    for n, r_, a in zip(s.tokens, s.tokens[1:], s.tokens[2:]):
        nx = _at(s, a.id + 1)
        if n.upos == "NOUN" and _lc(r_) == "is" and a.upos in ("ADJ", "NOUN") and nx is not None and _lc(nx) == "riamh" and getattr(a, "pos_gradable_any", False):
            out.append((r_, a))
    return out

# from grammar_rules.py:884 (verbatim)
def riamh_msg(s, i):
    return f"'is ... riamh' (the most ... ever) needs the superlative form, not the positive '{i[1].form}' (An t-éadach is báine riamh)."

# from grammar_rules.py:3228 (verbatim)
_SUP_EXPERIENCER = {"maith", "olc", "mór", "beag", "fada", "annamh", "cuma", "fiú", "deacair", "furasta", "dócha", "dóigh", "oth", "leor", "fearr"}

# from grammar_rules.py:3229 (verbatim)
_SUP_PRONADP = {"liom", "leat", "leis", "léi", "linn", "libh", "leo", "dom", "duit", "dó", "di", "dúinn", "daoibh", "dóibh", "orm", "ort", "air", "uirthi", "orainn", "oraibh", "orthu",
                "agam", "agat", "aige", "aici", "againn", "agaibh", "acu", "uainn", "uaim", "uaidh", "uaithi", "uathu"}

# from grammar_rules.py:3233 (verbatim)
def superlative_positive_pairs(s):
    T = s.tokens
    out = []
    for t in T:
        if not getattr(t, "pos_gradable_any", False) or _lc(t) == "nua":
            continue
        p = _at(s, t.id - 1)
        if p is None or _lc(p) != "is":
            continue
        pp = _at(s, t.id - 2)
        ppp = _at(s, t.id - 3)
        nx = _at(s, t.id + 1)
        if nx is not None and _lc(t) in _SUP_EXPERIENCER and _lc(nx) in _SUP_PRONADP:
            if any(_lc(x) == "ná" for x in T[t.id + 1:t.id + 8]) and (pp is None or pp.upos == "PUNCT" or _lc(pp) in ("agus", "ach")):
                out.append((p, t))                                    # Is maith liom úlla ná oráistí: 'than' needs fearr
            continue                                                  # is maith liom / is mór orm
        if nx is not None and (_lc(nx) in ("gur", "go", "nach") or (_lc(nx) in ("den", "de", "don") and _lc(t) in ("beag", "mór", "maith") and False) or (_lc(nx) in ("den", "de", "don") and _lc(t) in ("beag", "mór"))):
            continue
        coord = pp is not None and pp.upos == "ADJ" and (ppp is None or ppp.upos == "PUNCT" or _lc(ppp) in ("agus", "ach", "nó", "is"))
        if coord:
            continue
        if pp is not None and _lc(pp) in ("agus", "nó") and ppp is not None and ppp.upos == "ADJ" and _lc(ppp) not in ("buí", "bán", "dubh", "donn"):
            out.append((p, t))                                        # is fearr agus is éifeachtach: a second superlative
            continue
        if t.upos == "ADJ" and pp is not None and (pp.upos in ("NOUN", "PROPN", "ADJ", "PRON", "NUM") or _lc(pp) in ("seo", "sin", "úd", "amhlaidh")) and _lc(pp) not in ("é", "í", "iad", "sé", "sí", "siad", "mé", "tú"):
            out.append((p, t))
            continue
        if pp is not None and _lc(pp) in ("ní", "ba", "ar") and pp.upos in ("PART", "AUX", "ADP", "PRON"):
            if _lc(pp) == "ní":
                out.append((p, t))                                    # ní is spéisiúla fós
            continue
        if (pp is None or pp.upos == "PUNCT" or _lc(pp) in ("agus", "ach")) and any(_lc(x) == "ná" for x in T[t.id:t.id + 14]) and not any(_lc(x) in ("go", "gur") for x in T[t.id:t.id + 2]):
            out.append((p, t))
    return out

# from grammar_rules.py:3283 (verbatim)
def _posg(t):
    return bool(getattr(t, "pos_gradable_any", False)) and _lc(t) != "nua"

# from grammar_rules.py:3287 (verbatim)
def comp_correlative_pairs(s):
    """Is airde iad, is báine ('the taller, the whiter'): both halves are comparatives; a positive in either is wrong."""
    T = s.tokens
    out = []
    for t in T:
        if _lc(t) != "is":
            continue
        pv = _at(s, t.id - 1)
        if not (t.id == 1 or (pv is not None and (pv.upos == "PUNCT" or _lc(pv) == "agus"))):
            continue
        x = _at(s, t.id + 1)
        if x is None:
            continue
        for c in T[t.id + 1:t.id + 7]:
            if c.form == ",":
                is2, y = _at(s, c.id + 1), _at(s, c.id + 2)
                if is2 is not None and y is not None and _lc(is2) == "is" and y.upos in ("ADJ", "NOUN") and x.upos in ("ADJ", "NOUN"):
                    xpos, ypos = _posg(x), _posg(y)
                    xgr, ygr = (not xpos) and getattr(x, "isgraded", False), (not ypos) and getattr(y, "isgraded", False)
                    if (xpos and (ygr or ypos)) or (ypos and xgr):
                        out.append((t, x if xpos else y))
                break
    return out

# from grammar_rules.py:3312 (verbatim)
def comp_cleft_positive_pairs(s):
    """Is maith a bheidh an rochtain (Is fearr a bheidh ...); Is beag é Hydnum refuscens a fhásann (Is lú é ...): a clefted comparative needs the graded form."""
    out = []
    for t in s.tokens:
        if not _posg(t):
            continue
        p, a, b = _at(s, t.id - 1), _at(s, t.id + 1), _at(s, t.id + 2)
        if p is None or _lc(p) != "is" or a is None or b is None:
            continue
        if _lc(a) == "a" and _lc(b) in ("bheidh", "bhí", "bhíonn", "bheadh", "bhíodh", "raibh", "mbeidh"):
            out.append((p, t))
        elif _lc(a) in ("é", "í", "iad") and b.upos == "PROPN" and any(_lc(x) == "a" for x in s.tokens[b.id:b.id + 4]):
            out.append((p, t))
    return out

# from grammar_rules.py:3328 (verbatim)
def is_maith_e_a_pairs(s):
    out = []
    for t in s.tokens:
        if _lc(t) == "maith" and getattr(t, "pos_gradable_any", False):
            p, e, a = _at(s, t.id - 1), _at(s, t.id + 1), _at(s, t.id + 2)
            if p is not None and _lc(p) == "is" and e is not None and _lc(e) in ("é", "í") and a is not None and _lc(a) == "a":
                out.append((p, t))
    return out

# from grammar_rules.py:3338 (verbatim)
def _comp_msg(s, i):
    g = getattr(i[1], "gradedform", None)
    return f"'is {i[1].form}' here is a comparative: it needs the graded form" + (f" 'is {g}'" if g else "") + " (Is airde iad, is báine; Is fearr a bheidh an rochtain)."

# from grammar_rules.py:4288 (verbatim)
def nonword_graded_pairs(s):
    """níos fluiche, níos fúsa: níos / is + an adjective that has no graded form (and no entry) in BuNaMo."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "níos" and b.upos == "ADJ" and getattr(b, "unknown_word", False) and b.form.isalpha() and not getattr(b, "adjslots", None)]

# from grammar_rules.py:4500 (verbatim)
def nios_subj_only_pairs(s):
    """Tá tusa níos láidrí: after níos / is a comparative form is needed; láidrí is only a subjunctive verb form."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        sl = set(getattr(b, "vslots", ()) or ()) or set(getattr(b, "vslots_any", ()) or ())
        if _lc(a) == "níos" and _lc(b) not in ("minicí",) and b.form.isalpha() and sl and all(x.startswith("Subj") for x in sl) and not getattr(b, "adjslots", None) and not (getattr(b, "nprof", None) or {}).get("gender") and not getattr(b, "isvn", False):
            out.append((a, b))
    return out

# from grammar_rules.py:4664 (verbatim)
def unknown_graded_pairs(s):
    """An scrúdú is deacara / An peann is tibhe: after 'is' following a noun, an unknown ADJ-looking word with a near match is a made-up superlative."""
    T = s.tokens
    out = []
    for k, t in enumerate(T):
        if k >= 2 and _lc(T[k - 1]) == "is" and T[k - 2].upos in ("NOUN", "PROPN") and t.upos in ("ADJ", "NOUN") and getattr(t, "unknown_word", False) and t.form.isalpha() and len(t.form) >= 5 and getattr(t, "did_you_mean", None):
            out.append((T[k - 1], t))
    return out

# from grammar_rules.py:3270 (verbatim: inline lambda, the message of rule compare.superlative_positive)
_compare_superlative_positive_message = lambda s, i: f"'is {i[1].form}': a superlative / comparative needs the graded form of '{i[1].form}'" + (f" ('is {i[1].gradedform}')" if getattr(i[1], "gradedform", None) else "") + " (an duine is sine, an teach is gaire; Is fearr liom tae ná caife), not the positive."

# from grammar_rules.py:4294 (verbatim: inline lambda, the message of rule compare.nonword_graded)
_compare_nonword_graded_message = lambda s, i: f"'{i[1].form}' is not a word BuNaMo knows as an adjective; check the comparative (níos {i[1].form})."

# from grammar_rules.py:4511 (verbatim: inline lambda, the message of rule adjective.nios_subj_only)
_adjective_nios_subj_only_message = lambda s, i: f"'{i[0].form} {i[1].form}': '{i[1].form}' is only a subjunctive verb form (used after 'go' / 'nár'); a comparative adjective is needed here."

# from grammar_rules.py:4674 (verbatim: inline lambda, the message of rule v2.unknown_superlative)
_v2_unknown_superlative_message = lambda s, i: f"'{i[1].form}' is not a word; after 'is' a graded form is needed (did you mean '{getattr(i[1], 'did_you_mean', '')}'?)."


_M = dict(phenomenon='3_adjectives_comparison', status="migrated")
RULES = [
    dict(_M, id='compare.copula_order', level='soft', feature='adjective_predicates', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:772, message=grammar_rules.py:787',
         statement='An adjective predicate comes first after the copula, with the article on the noun (Is maith thú; Is fánach an áit).',
         good={'text': '[Irish BLiMP dev pair 240]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 240]', 'split': 'dev'},
         check=rule('compare.copula_order', cop_order_pairs, cop_order_msg)),
    dict(_M, id='adjective.nios_subj_only', level='hard', feature='comparison', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4500, message=grammar_rules.py:4511',
         statement='Níos takes the comparative form, not a subjunctive-only form (níos láidre, not níos láidrí).',
         good={'text': '[Irish BLiMP dev pair 233]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 233]', 'split': 'dev'},
         check=rule('adjective.nios_subj_only', nios_subj_only_pairs, _adjective_nios_subj_only_message)),
    dict(_M, id='compare.chomh_le', level='soft', feature='comparison', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:274, message=grammar_rules.py:283',
         statement='Chomh + adjective + le + the comparison (chomh hard le Brian); chomh maith = as well is exempt.',
         good={'text': 'Tá Seán chomh hard le Brian.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá Seán chomh hard Brian.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('compare.chomh_le', chomh_noun_pairs, chomh_noun_msg)),
    dict(_M, id='compare.comp_cleft_positive', level='hard', feature='comparison', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3312, message=grammar_rules.py:3338',
         statement='A clefted comparative needs the graded form: Is fearr a bheidh an rochtain, Is lú é Hydnum a fhásann (not Is maith a bheidh, Is beag é ...).',
         good={'text': '[Irish BLiMP dev pair 604]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 604]', 'split': 'dev'},
         check=rule('compare.comp_cleft_positive', comp_cleft_positive_pairs, _comp_msg)),
    dict(_M, id='compare.comp_correlative', level='hard', feature='comparison', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3287, message=grammar_rules.py:3338',
         statement='Is airde iad, is báine: the two halves of a correlative comparative are both graded; a positive (Is ard iad, is bán) is wrong.',
         good={'text': 'Is airde iad, is báine iad.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Is ard iad, is báine iad.', 'split': 'rule note (no dev pair)'},
         check=rule('compare.comp_correlative', comp_correlative_pairs, _comp_msg)),
    dict(_M, id='compare.is_maith_e_a', level='soft', feature='comparison', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3328, message=grammar_rules.py:3338',
         statement='Is maith é a + VN: with a comparative sense this is Is fearr é a choinneáil.',
         good={'text': 'Is fearr é a choinneáil.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Is maith é a choinneáil.', 'split': 'rule note (no dev pair)'},
         check=rule('compare.is_maith_e_a', is_maith_e_a_pairs, _comp_msg)),
    dict(_M, id='compare.nios_positive', level='soft', feature='comparison', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:261, message=grammar_rules.py:270',
         statement='Níos + the comparative form (níos mó, níos fearr), not the positive.',
         good={'text': '[Irish BLiMP dev pair 230]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 230]', 'split': 'dev'},
         check=rule('compare.nios_positive', nios_pos_pairs, nios_pos_msg)),
    dict(_M, id='compare.nonword_graded', level='hard', feature='comparison', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4288, message=grammar_rules.py:4294',
         statement='After níos / is the graded adjective must be a real word (níos fliche, not níos fluiche).',
         good={'text': '[Irish BLiMP dev pair 603]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 603]', 'split': 'dev'},
         check=rule('compare.nonword_graded', nonword_graded_pairs, _compare_nonword_graded_message)),
    dict(_M, id='compare.riamh_superlative', level='hard', feature='comparison', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:875, message=grammar_rules.py:884',
         statement='Is ... riamh needs the superlative form of the adjective.',
         good={'text': '[Irish BLiMP dev pair 229]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 229]', 'split': 'dev'},
         check=rule('compare.riamh_superlative', riamh_pairs, riamh_msg)),
    dict(_M, id='compare.superlative_positive', level='hard', feature='comparison', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:3233, message=grammar_rules.py:3270',
         statement='Noun / adjective + is + the POSITIVE of a gradable adjective (an duine is sean) instead of the comparative form (is sine); also clause-initial Is + positive ... ná (Is ard sliabh ná cnoc).',
         good={'text': '[Irish BLiMP dev pair 229]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 229]', 'split': 'dev'},
         check=rule('compare.superlative_positive', superlative_positive_pairs, _compare_superlative_positive_message)),
    dict(_M, id='v2.unknown_superlative', level='hard', feature='comparison', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4664, message=grammar_rules.py:4674',
         statement='After a noun + is, an unknown adjective-like word with a near match in the lexicon is a made-up superlative (An scrúdú is deacra, not is deacara).',
         good={'text': '[Irish BLiMP val pair 102]', 'split': 'rule docstring (no dev pair)'},
         bad={'text': '[Irish BLiMP val pair 102]', 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.unknown_superlative', unknown_graded_pairs, _v2_unknown_superlative_message)),
]
