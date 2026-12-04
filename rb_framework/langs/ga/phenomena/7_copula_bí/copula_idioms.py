"""7_copula_bí / copula_idioms: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _lc
from ga_helpers.clause_rules import maith_le_pairs


# from clause_rules.py:500 (verbatim)
def maith_le_ok(s, i):
    return i[3]

# from clause_rules.py:504 (verbatim)
def maith_le_msg(s, i):
    return f"'{i[0].form} {i[1].form}' takes its le-form straight away (Ba mhaith liom é), with nothing between them: not '{i[1].form} {i[2].form} ...liom'."

# from grammar_rules.py:4236 (verbatim)
_PP_PRON = {"liom", "leat", "leis", "léi", "linn", "libh", "leo"}

# from grammar_rules.py:4276 (verbatim)
def ta_fiu_pairs(s):
    """Tá fiú duit é a dhéanamh: fiú takes the copula (Is fiú duit é a dhéanamh)."""
    T = s.tokens
    return [(a, b) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) in ("tá", "bhí", "beidh") and _lc(b) == "fiú" and (_lc(c) in ("dom", "duit", "dhuit", "dó", "di", "dúinn", "daoibh", "dóibh") or _lc(c) == "a")]

# from grammar_rules.py:4320 (verbatim)
def is_maithe_pairs(s):
    """[Irish BLiMP dev pair 754] / [Irish BLiMP dev pair 634]: after is the adjective is maith (is maith liom, ba mhaith liom): not maithe, not mhaith."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "is" and _lc(b) in ("maithe", "mhaith")]

# from grammar_rules.py:4437 (verbatim)
def go_maith_liom_pairs(s):
    """[Irish BLiMP dev pair 658]: 'I like' is the copula ([Irish BLiMP dev pair 658])."""
    T = s.tokens
    return [(a, b) for p, a, b, c in zip([None] + T, T, T[1:], T[2:]) if _lc(a) == "go" and _lc(b) == "maith" and _lc(c) in _PP_PRON and p is not None and p.upos in ("NOUN", "PROPN")]

# from grammar_rules.py:4282 (verbatim: inline lambda, the message of rule copula.ta_fiu)
_copula_ta_fiu_message = lambda s, i: f"'{i[0].form} fiú ...': fiú takes the copula: 'Is fiú duit é a dhéanamh'."

# from grammar_rules.py:4326 (verbatim: inline lambda, the message of rule copula.is_maithe)
_copula_is_maithe_message = lambda s, i: f"'is {i[1].form}': 'is' does not lenite and takes 'maith' (is maith liom; ba mhaith liom)."

# from grammar_rules.py:4443 (verbatim: inline lambda, the message of rule copula.go_maith_liom)
_copula_go_maith_liom_message = lambda s, i: "'go maith liom': 'I like' is 'is maith liom' (the copula), not 'go maith'."


_M = dict(phenomenon='7_copula_bí', status="migrated")
RULES = [
    dict(_M, id='clause.maith_le', level='hard', feature='copula_idioms', placement_confidence='low', origin='v1',
         moved_from='find=clause_rules.py:485, holds=clause_rules.py:500, message=clause_rules.py:504',
         statement='Copula idioms keep the le-form straight after the adjective (is maith liom é, is fearr leat é).',
         good={'text': '[Irish BLiMP dev pair 373]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 373]', 'split': 'dev'},
         check=rule('clause.maith_le', maith_le_pairs, maith_le_msg, holds=maith_le_ok)),
    dict(_M, id='copula.go_maith_liom', level='hard', feature='copula_idioms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4437, message=grammar_rules.py:4443',
         statement="'I like' is is maith liom (the copula), not go maith liom.",
         good={'text': '[Irish BLiMP dev pair 658]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 658]', 'split': 'dev'},
         check=rule('copula.go_maith_liom', go_maith_liom_pairs, _copula_go_maith_liom_message)),
    dict(_M, id='copula.is_maithe', level='hard', feature='copula_idioms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4320, message=grammar_rules.py:4326',
         statement='The copula idiom is is maith (le), not is maithe / is mhaith.',
         good={'text': '[Irish BLiMP dev pair 634]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 634]', 'split': 'dev'},
         check=rule('copula.is_maithe', is_maithe_pairs, _copula_is_maithe_message)),
    dict(_M, id='copula.ta_fiu', level='hard', feature='copula_idioms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4276, message=grammar_rules.py:4282',
         statement='Fiú takes the copula: is fiú, not tá fiú.',
         good={'text': '[Irish BLiMP dev pair 652]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 652]', 'split': 'dev'},
         check=rule('copula.ta_fiu', ta_fiu_pairs, _copula_ta_fiu_message)),
]
