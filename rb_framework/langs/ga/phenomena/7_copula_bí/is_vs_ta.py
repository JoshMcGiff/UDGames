"""7_copula_bí / is_vs_ta: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re
from ga_helpers.case_rules import _lc
from ga_helpers.clause_rules import bi_noun_pairs, is_pron_noun_pairs
from ga_helpers.copula_rules import copula_definite_pairs
from ga_helpers.grammar_rules import _BI_FORMS, bi_name_pairs


# from clause_rules.py:532 (verbatim)
def bi_noun_msg(s, i):
    return f"To say what someone IS use the copula: 'Is {i[2].form} {i[1].form}' (or tá + ina / ag), not '{i[0].form} {i[1].form} {i[2].form}'."

# from clause_rules.py:546 (verbatim)
def is_pron_noun_msg(s, i):
    return f"With an indefinite predicate the order is copula + noun + pronoun: '{i[0].form} {i[2].form} {i[1].form}', not '{i[0].form} {i[1].form} {i[2].form}'."

# from copula_rules.py:43 (verbatim)
def copula_definite_msg(s, i):
    return f"After '{i[0].form}' a definite noun phrase ('{i[1].form} ...') needs a pronoun first: 'Is é Tomás mo dheartháir', 'Is mise Áine'."

# from copula_rules.py:114 (verbatim)
HAB = {"bím", "bíonn", "bímid", "bhíonn", "mbíonn", "bhím", "mbím", "bhímid", "mbímid"}

# from copula_rules.py:115 (verbatim)
PRES = {"tá", "táim", "táimid", "níl", "nílim", "nílimid", "bhfuil", "tánn"}

# from copula_rules.py:118 (verbatim)
def hab_now_pairs(s):
    out = []
    T = s.tokens
    for t in T:
        if _lc(t) in HAB:
            span = [_lc(x) for x in T[t.id:t.id + 8]]
            if "anois" in span or "inniu" in span:
                out.append((t,))
    return out

# from copula_rules.py:129 (verbatim)
def hab_now_msg(s, i):
    return f"'{i[0].form}' is the habitual: a single action now ('anois', 'inniu') takes the present 'tá' (Táim ag dul go dtí an siopa anois)."

# from copula_rules.py:133 (verbatim)
def pres_hab_pairs(s):
    out = []
    T = s.tokens
    for t in T:
        if _lc(t) in PRES:
            span = [_lc(x) for x in T[t.id:t.id + 7]]
            if ("de" in span and "ghnáth" in span) or ("go" in span and "minic" in span):
                out.append((t,))
    return out

# from copula_rules.py:144 (verbatim)
def pres_hab_msg(s, i):
    return f"'{i[0].form}' is the present: a habit ('de ghnáth', 'go minic') takes 'bíonn' (Bíonn sí ann romham de ghnáth)."

# from grammar_rules.py:1015 (verbatim)
def bi_name_msg(s, i):
    return f"'{i[0].form} ... {i[1].form}': bí does not link a pronoun to a name; an identity uses the copula and the emphatic pronoun (Is mise {i[1].form})."

# from grammar_rules.py:3969 (verbatim)
def bi_noun_pronoun_pairs(s):
    """Tá múinteoir é / Níl múinteoir mé: 'bí' does not link a noun to a pronoun; the copula does (Is múinteoir é; Tá sé ina mhúinteoir)."""
    T = s.tokens
    out = []
    for k in range(len(T) - 2):
        a, b, c = T[k], T[k + 1], T[k + 2]
        if _lc(a) in _BI_FORMS and b.upos == "NOUN" and not getattr(b, "isvn", False) and _lc(c) in ("é", "í", "iad", "mé", "tú", "sinn", "sibh") and c.upos == "PRON" \
                and (k == 0 or T[k - 1].upos in ("PART", "PUNCT", "CCONJ") or _lc(T[k - 1]) in ("an", "ní", "nach", "go")):
            out.append((a, b))
    return out

# from grammar_rules.py:4061 (verbatim)
_EMPH_PP = {"liomsa", "leatsa", "leisean", "léise", "léisean", "linne", "libhse", "leosan", "agamsa", "agatsa", "aigesean", "aicise"}

# from grammar_rules.py:4064 (verbatim)
def bi_emph_pp_possession_pairs(s):
    """Tá leatsa an leabhar: ownership 'is mine' uses the copula (Is leatsa an leabhar), not 'tá'."""
    T = s.tokens
    return [(a, b) for k, (a, b) in enumerate(zip(T, T[1:])) if _lc(a) in _BI_FORMS and _lc(b) in _EMPH_PP and k + 2 < len(T) and T[k + 2].upos in ("DET", "NOUN") and (k == 0 or T[k - 1].upos == "PUNCT")]

# from grammar_rules.py:4473 (verbatim)
def is_e_go_maith_pairs(s):
    """Is é go maith: 'go maith' is an adverb and cannot be a copula predicate (Is maith é)."""
    T = s.tokens
    return [(b, c) for a, b, c, d in zip(T, T[1:], T[2:], T[3:]) if _lc(a) == "is" and _lc(b) in ("é", "í", "iad") and _lc(c) == "go" and _lc(d) in ("maith", "hiontach", "breá")]

# from grammar_rules.py:4561 (verbatim)
def ta_pron_noun_pairs(s):
    """Tá tú fóiréinseolaí: with 'tá' a noun predicate needs 'ina' / 'i' ; copula 'is' takes the bare noun (Is fóiréinseolaí thú)."""
    T = s.tokens
    out = []
    for k, (a, b, c) in enumerate(zip(T, T[1:], T[2:])):
        if _lc(a) in ("tá", "bhí", "beidh", "bhíonn", "bíonn") and b.upos == "PRON" and _lc(b) in ("sé", "sí", "tú", "mé", "siad", "sibh", "muid", "sinn") and (getattr(c, "lex", None) == "NOUN" or (getattr(c, "unknown_word", False) and c.upos in ("NOUN", "ADJ") and re.search(r"(óir|eoir|aire|ire|aí)$", c.form.lower()))) and c.form.isalpha() and not c.form[:1].isupper() and (k + 3 >= len(T) or T[k + 3].upos == "PUNCT"):
            out.append((a, c))
    return out

# from grammar_rules.py:4950 (verbatim)
def is_pron_adverb_pairs(s):
    T = s.tokens
    return [(a, c) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "is" and _lc(b) in ("tú", "mé", "sé", "sí", "muid", "siad") and _lc(c) in ("anseo", "ansin", "ansúd", "thall", "thuas")]

# from grammar_rules.py:3981 (verbatim: inline lambda, the message of rule copula.bi_noun_pronoun)
_copula_bi_noun_pronoun_message = lambda s, i: f"'{i[0].form} {i[1].form} ...': to say what someone is, use the copula: 'Is {i[1].form} é' or 'Tá sé ina {i[1].form}'."

# from grammar_rules.py:4070 (verbatim: inline lambda, the message of rule copula.bi_emph_pp_possession)
_copula_bi_emph_pp_possession_message = lambda s, i: f"'{i[0].form} {i[1].form} ...': to say something belongs to someone use the copula: 'Is {i[1].form} an leabhar'."

# from grammar_rules.py:4479 (verbatim: inline lambda, the message of rule copula.is_e_go_maith)
_copula_is_e_go_maith_message = lambda s, i: "'Is é go maith': go + adjective is an adverb; the copula needs a noun or adjective (Is maith é)."

# from grammar_rules.py:4571 (verbatim: inline lambda, the message of rule copula.ta_pron_noun)
_copula_ta_pron_noun_message = lambda s, i: f"'{i[0].form} ... {i[1].form}': 'tá' cannot link a pronoun to a noun directly; use the copula (Is {i[1].form} é) or 'ina' (Tá sé ina {i[1].form})."

# from grammar_rules.py:4955 (verbatim: inline lambda, the message of rule v2.copula_pron_adverb)
_v2_copula_pron_adverb_message = lambda s, i: "The copula 'is' does not link a pronoun to a place adverb; use 'tá' (Tá tú ansin)."


_M = dict(phenomenon='7_copula_bí', status="migrated")
RULES = [
    dict(_M, id='clause.bi_noun_predicate', level='hard', feature='is_vs_ta', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:518, message=clause_rules.py:532',
         statement='Classification takes the copula (Is cailín mé), not tá / níl + pronoun + a bare noun (níl mé cailín).',
         good={'text': '[Irish BLiMP dev pair 323]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 323]', 'split': 'dev'},
         check=rule('clause.bi_noun_predicate', bi_noun_pairs, bi_noun_msg)),
    dict(_M, id='clause.is_pron_noun', level='hard', feature='is_vs_ta', placement_confidence='low', origin='v1',
         moved_from='find=clause_rules.py:536, message=clause_rules.py:546',
         statement='With an indefinite predicate the noun comes before the pronoun (Is cailliúnaí é), not after it.',
         good={'text': '[Irish BLiMP dev pair 376]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 376]', 'split': 'dev'},
         check=rule('clause.is_pron_noun', is_pron_noun_pairs, is_pron_noun_msg)),
    dict(_M, id='copula.bi_emph_pp_possession', level='hard', feature='is_vs_ta', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4064, message=grammar_rules.py:4070',
         statement='Ownership with an emphatic prepositional pronoun takes the copula (Is leatsa an leabhar), not tá.',
         good={'text': 'Is leatsa an leabhar.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá leatsa an leabhar.', 'split': 'rule docstring (no dev pair)'},
         check=rule('copula.bi_emph_pp_possession', bi_emph_pp_possession_pairs, _copula_bi_emph_pp_possession_message)),
    dict(_M, id='copula.bi_noun_pronoun', level='hard', feature='is_vs_ta', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3969, message=grammar_rules.py:3981',
         statement='Bí does not link a noun to a pronoun; the copula does (Is múinteoir é).',
         good={'text': 'Is múinteoir é.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Tá múinteoir é.', 'split': 'rule docstring (no dev pair)'},
         check=rule('copula.bi_noun_pronoun', bi_noun_pronoun_pairs, _copula_bi_noun_pronoun_message)),
    dict(_M, id='copula.definite_pronoun', level='soft', feature='is_vs_ta', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:24, message=copula_rules.py:43',
         statement='After is, a definite noun phrase needs a pronoun first (Is é Tomás mo dheartháir).',
         good={'text': '[Irish BLiMP dev pair 343]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 343]', 'split': 'dev'},
         check=rule('copula.definite_pronoun', copula_definite_pairs, copula_definite_msg)),
    dict(_M, id='copula.habitual_now', level='soft', feature='is_vs_ta', placement_confidence='high', origin='v1',
         moved_from='find=copula_rules.py:118, message=copula_rules.py:129',
         statement='The habitual bíonn / bím does not go with anois / inniu (tá mé ag dul ... anois).',
         good={'text': '[Irish BLiMP dev pair 345]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 345]', 'split': 'dev'},
         check=rule('copula.habitual_now', hab_now_pairs, hab_now_msg)),
    dict(_M, id='copula.is_e_go_maith', level='hard', feature='is_vs_ta', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4473, message=grammar_rules.py:4479',
         statement='Is é go maith (go + adjective is an adverb).',
         good={'text': '[Irish BLiMP dev pair 662]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 662]', 'split': 'dev'},
         check=rule('copula.is_e_go_maith', is_e_go_maith_pairs, _copula_is_e_go_maith_message)),
    dict(_M, id='copula.present_habitual', level='hard', feature='is_vs_ta', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:133, message=copula_rules.py:144',
         statement='Tá with de ghnáth / go minic takes the habitual bíonn.',
         good={'text': '[Irish BLiMP dev pair 344]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 344]', 'split': 'dev'},
         check=rule('copula.present_habitual', pres_hab_pairs, pres_hab_msg)),
    dict(_M, id='copula.ta_pron_noun', level='hard', feature='is_vs_ta', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4561, message=grammar_rules.py:4571',
         statement='Tá + a pronoun + a bare noun needs the copula (Is fóiréinseolaí thú).',
         good={'text': '[Irish BLiMP dev pair 325]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 325]', 'split': 'dev'},
         check=rule('copula.ta_pron_noun', ta_pron_noun_pairs, _copula_ta_pron_noun_message)),
    dict(_M, id='pron.bi_name_predicate', level='soft', feature='is_vs_ta', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1004, message=grammar_rules.py:1015',
         statement='Bí does not link a pronoun to a name; an identity uses the copula and the emphatic pronoun (Is mise Josh).',
         good={'text': 'Is mise Josh.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá mé Josh.', 'split': 'rule note (no dev pair)'},
         check=rule('pron.bi_name_predicate', bi_name_pairs, bi_name_msg)),
    dict(_M, id='v2.copula_pron_adverb', level='hard', feature='is_vs_ta', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4950, message=grammar_rules.py:4955',
         statement='The copula does not link a pronoun to a place adverb; bí does (Tá tú ansin).',
         good={'text': 'Tá tú ansin.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Is tú ansin.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.copula_pron_adverb', is_pron_adverb_pairs, _v2_copula_pron_adverb_message)),
]
