"""11_adverbs_modifiers / go_adverbs: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import _fin


# from grammar_rules.py:626 (verbatim)
NO_GO_OK = {"go", "is", "ní", "an", "ba", "b'", "mba", "nach", "chomh", "ná", "i", "ar", "cén", "gach", "den", "don", "sa", "ó"}

# from grammar_rules.py:629 (verbatim)
def adv_needs_go_pairs(s):
    out = []
    for a in s.tokens:
        if _lc(a) in ("moch", "minic", "annamh") and a.upos in ("ADJ", "ADV", "NOUN"):
            p = _at(s, a.id - 1)
            if p is not None and _lc(p) not in NO_GO_OK and p.upos not in ("PUNCT", "NOUN") and not (_lc(p) in ("is", "ní") or p.upos == "AUX"):
                out.append((p, a))
    return out

# from grammar_rules.py:639 (verbatim)
def adv_needs_go_msg(s, i):
    return f"'{i[1].form}' as an adverb takes 'go': 'go {i[1].form if _lc(i[1]) != 'annamh' else 'hannamh'}' (D'éirigh mé go moch; Ní thagann tusa go minic)."

# from grammar_rules.py:643 (verbatim)
BECOME = {"éirigh", "fan", "braith", "mothaigh", "bí", "feic", "cuir", "fág", "bain", "gearr"}

# from grammar_rules.py:644 (verbatim)
_TIME_ADJ = {"luath", "moch", "déanach", "mall"}

# from grammar_rules.py:645 (verbatim)
_MANNER_NOUNTAG = {"binn", "tapa", "crua", "fial", "cúramach", "ciúin", "dona", "íseal", "ard", "láidir", "réidh"}

# from grammar_rules.py:646 (verbatim)
MANNER_OK = {"díreach", "slán", "beo", "marbh", "amach", "isteach", "suas", "síos", "uile", "ar", "fad", "féin", "amháin", "eile", "cheana"}

# from grammar_rules.py:649 (verbatim)
def manner_no_go_pairs(s):
    """Labhair siad go ciúin, not Labhair siad ciúin: a manner adverb is go + the adjective."""
    out = []
    for t in s.tokens:
        p, a = _at(s, t.id + 1), _at(s, t.id + 2)
        if (_fin(t) and (t.lemma.lower() not in BECOME or _lc(a or t) in _TIME_ADJ) and "bí" not in getattr(t, "vlemmas", ()) and p is not None and a is not None and p.upos == "PRON" and _lc(p) in ("mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad")
                and (a.upos == "ADJ" or (a.upos == "NOUN" and _lc(a) in _MANNER_NOUNTAG)) and _lc(a) not in MANNER_OK and not _lc(a).startswith("ró") and not _lc(a).startswith("an-")):
            out.append((t, a))
        if getattr(t, "isvn", False) and t.upos == "NOUN" and _lc(_at(s, t.id - 1) or t) in ("ag", "á") and p is not None and p.upos == "ADJ" and _lc(p) not in MANNER_OK \
                and _lc(t) not in ("mothú", "braistint", "fanacht", "éirí", "bheith", "dul") and p.deprel.split(":")[0] in ("advmod", "xcomp", "amod"):
            out.append((t, p))
    return out

# from grammar_rules.py:663 (verbatim)
def manner_no_go_msg(s, i):
    return f"A manner adverb is 'go' + the adjective: 'go {i[1].form}' (Tá siad ag obair go crua; Labhair siad go ciúin)."

# from grammar_rules.py:3813 (verbatim)
_GO_BAD_ADV = {"gheit", "gnáth", "conaí", "hamárach", "amárach", "minicí"}

# from grammar_rules.py:3816 (verbatim)
def go_bad_adverb_pairs(s):
    """go gheit / go gnáth / go conaí / go minicí / go hamárach: these adverbs do not take 'go' (go hobann, de ghnáth, i gcónaí, go minic, amárach)."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "go" and _lc(b) in _GO_BAD_ADV]

# from grammar_rules.py:3937 (verbatim)
_GO_NOT_ADV = {"anois", "inné", "inniu", "anocht", "amárach", "aréir", "ansin", "anseo", "abhaile", "isteach", "amach", "thuas", "thíos", "suas", "síos", "riamh", "fós", "arís", "cheana"}

# from grammar_rules.py:3940 (verbatim)
def go_before_adverb_pairs(s):
    """go anois / go inné: 'go' makes an adverb out of an adjective; it is not used before words that already are adverbs of time or place."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "go" and a.upos in ("PART", "ADP", "SCONJ") and _lc(b) in _GO_NOT_ADV]

# from grammar_rules.py:4246 (verbatim)
def ag_bare_adverb_pairs(s):
    """ag cúlcaint annamh / ag cócaireacht moch: after ag + a verbal noun the adverb is go hannamh, go moch (annamh and moch are adjectives)."""
    T = s.tokens
    return [(c,) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "ag" and b.upos == "NOUN" and _lc(c) in ("annamh", "moch")]

# from grammar_rules.py:4370 (verbatim)
def prep_luath_pairs(s):
    """le luath / go déanaí: luath is 'go luath' or 'chomh luath', déanaí is 'níos déanaí' / 'is déanaí' / 'le déanaí'."""
    T = s.tokens
    out = [(a, b) for a, b in zip(T, T[1:]) if _lc(b) == "luath" and _lc(a) in ("le", "de", "do", "faoi", "ó", "as", "in", "i")]
    out += [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "go" and _lc(b) == "déanaí"]
    return out

# from grammar_rules.py:4589 (verbatim)
def bare_adj_noun_pairs(s):
    """Bhí sé déanach rang: after a predicate adjective a noun needs a preposition/article (déanach don rang); a bare noun cannot follow."""
    T = s.tokens
    out = []
    for k, (a, b) in enumerate(zip(T, T[1:])):
        if k < 2 or a.upos != "ADJ" or getattr(a, "lex", None) == "NOUN" or not getattr(a, "adjslots", None) or not a.form.isalpha():
            continue
        if b.upos == "NOUN" and getattr(b, "lex", None) == "NOUN" and b.form.isalpha() and b.form.islower() and set(getattr(b, "nslots", ()) or ()) == {"sgNom"} and not getattr(b, "isvn", False) and _lc(b) not in ("aimsir", "am", "lá", "oíche", "uair", "bliain", "seachtain", "mí", "maidin", "tráthnóna", "tráthnona", "samhradh", "geimhreadh", "earrach", "fómhar", "inniu", "anocht", "arú", "ceann") \
                and any(_lc(x) in ("tá", "bhí", "beidh", "bhíonn", "bíonn", "táim", "tá") for x in T[max(0, k - 4):k]) and any(x.upos == "PRON" for x in T[max(0, k - 4):k]) \
                and (b.mutstate is None or b.mutstate[0] == "none"):
            out.append((a, b))
    return out

# from grammar_rules.py:4882 (verbatim)
def go_adverb_missing_pairs(s):
    """Bhí orm dul tapa: after a verbal noun an adverb from an adjective needs 'go' (dul go tapa)."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if getattr(a, "isvn", False) and a.form.isalpha() and _lc(a) in ("dul", "teacht", "imeacht", "siúl", "rith", "obair", "labhairt", "caint") and b.upos == "ADJ" and not (getattr(b, "nprof", None) or {}).get("gender") and _lc(b) in ("tapa", "mall", "luath", "maith", "deas", "fada", "gasta", "ciúin", "tapaidh", "sciobtha"):
            out.append((a, b))
    return out

# from grammar_rules.py:4895 (verbatim)
def deanai_pairs(s):
    """déanaí (late, recent) as an adverb is níos déanaí / le déanaí / is déanaí; not bare."""
    T = s.tokens
    out = []
    for k, t in enumerate(T):
        if _lc(t) == "déanaí" and k >= 1 and T[k - 1].upos in ("NOUN", "PRON", "ADP") and _lc(T[k - 1]) not in ("níos", "le", "is", "go", "ar", "ó"):
            out.append((T[k - 1], t))
    return out

# from grammar_rules.py:3822 (verbatim: inline lambda, the message of rule adverb.go_bad_adverb)
_adverb_go_bad_adverb_message = lambda s, i: f"'go {i[1].form}' is not used: check the adverb (go hobann, de ghnáth, i gcónaí, go minic, amárach)."

# from grammar_rules.py:3946 (verbatim: inline lambda, the message of rule adverb.go_before_adverb)
_adverb_go_before_adverb_message = lambda s, i: f"'go {i[1].form}': '{i[1].form}' is already an adverb, so it takes no 'go' (Is féidir leat é a dhéanamh anois)."

# from grammar_rules.py:4252 (verbatim: inline lambda, the message of rule adverb.ag_bare_adverb)
_adverb_ag_bare_adverb_message = lambda s, i: f"'{i[0].form}' is an adjective: the adverb is 'go {'hannamh' if _lc(i[0]) == 'annamh' else 'moch'}'."

# from grammar_rules.py:4378 (verbatim: inline lambda, the message of rule adverb.prep_luath)
_adverb_prep_luath_message = lambda s, i: f"'{i[0].form} {i[1].form}': use 'go luath' / 'chomh luath', and 'níos déanaí' / 'le déanaí'."

# from grammar_rules.py:4603 (verbatim: inline lambda, the message of rule clause.bare_adj_noun)
_clause_bare_adj_noun_message = lambda s, i: f"'{i[0].form} {i[1].form}': a noun cannot follow a predicate adjective directly; add a preposition or article ('{i[0].form} don {i[1].form}')."

# from grammar_rules.py:4892 (verbatim: inline lambda, the message of rule v2.go_adverb_missing)
_v2_go_adverb_missing_message = lambda s, i: f"'{i[0].form} {i[1].form}': an adverb made from an adjective needs 'go': '{i[0].form} go {i[1].form}'."

# from grammar_rules.py:4905 (verbatim: inline lambda, the message of rule v2.deanai_bare)
_v2_deanai_bare_message = lambda s, i: "'déanaí' as an adverb is 'níos déanaí' or 'le déanaí'."


_M = dict(phenomenon='11_adverbs_modifiers', status="migrated")
RULES = [
    dict(_M, id='adverb.adverb_needs_go', level='hard', feature='go_adverbs', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:629, message=grammar_rules.py:639',
         statement='Moch / minic / annamh as adverbs take go (go moch, go minic, go hannamh).',
         good={'text': '[Irish BLiMP dev pair 471]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 471]', 'split': 'dev'},
         check=rule('adverb.adverb_needs_go', adv_needs_go_pairs, adv_needs_go_msg)),
    dict(_M, id='adverb.ag_bare_adverb', level='soft', feature='go_adverbs', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4246, message=grammar_rules.py:4252',
         statement='After ag + a verbal noun, annamh / moch as adverbs take go (ag cúlcaint go hannamh).',
         good={'text': '[Irish BLiMP dev pair 473]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 473]', 'split': 'dev'},
         check=rule('adverb.ag_bare_adverb', ag_bare_adverb_pairs, _adverb_ag_bare_adverb_message)),
    dict(_M, id='adverb.go_bad_adverb', level='hard', feature='go_adverbs', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:3816, message=grammar_rules.py:3822',
         statement='Go does not combine with gheit / gnáth / conaí / hamárach / minicí (de ghnáth, i gcónaí, go minic).',
         good={'text': '[Irish BLiMP dev pair 476]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 476]', 'split': 'dev'},
         check=rule('adverb.go_bad_adverb', go_bad_adverb_pairs, _adverb_go_bad_adverb_message)),
    dict(_M, id='adverb.go_before_adverb', level='hard', feature='go_adverbs', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3940, message=grammar_rules.py:3946',
         statement='Go is not used before words that are already adverbs of time or place (anois, inné, amárach, ansin).',
         good={'text': 'Tiocfaidh sé anois.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tiocfaidh sé go anois.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('adverb.go_before_adverb', go_before_adverb_pairs, _adverb_go_before_adverb_message)),
    dict(_M, id='adverb.manner_needs_go', level='hard', feature='go_adverbs', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:649, message=grammar_rules.py:663',
         statement='A manner adverb is go + adjective (go ciúin); becoming verbs and díreach / slán / ró- exempt.',
         good={'text': '[Irish BLiMP dev pair 467]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 467]', 'split': 'dev'},
         check=rule('adverb.manner_needs_go', manner_no_go_pairs, manner_no_go_msg)),
    dict(_M, id='adverb.prep_luath', level='hard', feature='go_adverbs', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4370, message=grammar_rules.py:4378',
         statement='Luath / déanaí as adverbs: go luath, le déanaí (not le luath, go déanaí).',
         good={'text': '[Irish BLiMP dev pair 739]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 739]', 'split': 'dev'},
         check=rule('adverb.prep_luath', prep_luath_pairs, _adverb_prep_luath_message)),
    dict(_M, id='clause.bare_adj_noun', level='hard', feature='go_adverbs', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4589, message=grammar_rules.py:4603',
         statement='A predicate adjective is not followed by a bare noun (déanach don rang, not déanach rang).',
         good={'text': '[Irish BLiMP dev pair 479]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 479]', 'split': 'dev'},
         check=rule('clause.bare_adj_noun', bare_adj_noun_pairs, _clause_bare_adj_noun_message)),
    dict(_M, id='v2.deanai_bare', level='hard', feature='go_adverbs', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4895, message=grammar_rules.py:4905',
         statement='Déanaí as an adverb is níos déanaí / le déanaí, not bare.',
         good={'text': 'Bhí sé ann le déanaí.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Bhí sé ann an tseachtain déanaí.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('v2.deanai_bare', deanai_pairs, _v2_deanai_bare_message)),
    dict(_M, id='v2.go_adverb_missing', level='hard', feature='go_adverbs', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4882, message=grammar_rules.py:4892',
         statement='After a verbal noun of motion or speech an adverb from an adjective needs go (dul go tapa).',
         good={'text': '[Irish BLiMP val pair 241]', 'split': 'rule docstring (no dev pair)'},
         bad={'text': '[Irish BLiMP val pair 241]', 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.go_adverb_missing', go_adverb_missing_pairs, _v2_go_adverb_missing_message)),
]
