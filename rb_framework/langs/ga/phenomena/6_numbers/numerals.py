"""6_numbers / numerals: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _at, _lc


# from grammar_rules.py:176 (verbatim)
NUM_PL = ("uaire", "bliana", "uibhe", "cinn", "seachtainí", "galúin", "clocha", "slata", "scóir", "ceathrúna", "orlaí", "troithe", "fichid", "míle")

# from grammar_rules.py:177 (verbatim)
NUM_2_10 = {"dhá", "trí", "ceithre", "cúig", "sé", "seacht", "ocht", "naoi", "deich"}

# from grammar_rules.py:180 (verbatim)
def num_pl_pairs(s):
    """trí bhád, not *trí báid: the noun stays singular after a number (a few numerical plurals excepted)."""
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) in NUM_2_10 and t.upos == "NUM" and n is not None and n.upos == "NOUN" and getattr(n, "nslots", None) and not getattr(n, "isvn", False) \
                and "plNom" in n.nslots and "sgNom" not in n.nslots and not any(_lc(n).endswith(x) for x in NUM_PL):
            out.append((t, n))
    return out

# from grammar_rules.py:191 (verbatim)
def num_pl_msg(s, i):
    return f"After a number the noun is singular: '{i[0].form} + singular' (trí bhád, not trí báid); '{i[1].form}' is a plural form."

# from grammar_rules.py:195 (verbatim)
def num_adj_pairs(s):
    """trí chapall mhóra: after 2-10 the adjective is plural (and lenited)."""
    out = []
    for t in s.tokens:
        n, a = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) in NUM_2_10 and t.upos == "NUM" and n is not None and a is not None and n.upos == "NOUN" and a.upos == "ADJ" and a.deprel.split(":")[0] == "amod" and getattr(a, "adjslots", None) \
                and all(x.startswith("sg") for x in a.adjslots):
            out.append((t, n, a))
    return out

# from grammar_rules.py:206 (verbatim)
def num_adj_msg(s, i):
    return f"After '{i[0].form}' an adjective is plural and lenited, even though the noun is singular: '{i[0].form} {i[1].form} + plural adjective' (trí chapall mhóra), not '{i[2].form}'."

# from grammar_rules.py:252 (verbatim)
def ceathair_pairs(s):
    return [(t, _at(s, t.id + 1)) for t in s.tokens if _lc(t) == "ceathair" and t.upos == "NUM" and _at(s, t.id + 1) is not None and _at(s, t.id + 1).upos == "NOUN"]

# from grammar_rules.py:256 (verbatim)
def ceathair_msg(s, i):
    return "Before a noun the number four is 'ceithre' (ceithre bhád), not 'ceathair' (a ceathair is the counting form)."

# from grammar_rules.py:821 (verbatim)
def scor_pairs(s):
    return [(t, n) for t, n in zip(s.tokens, s.tokens[1:]) if _lc(t) == "scór" and n.upos == "NOUN" and getattr(n, "nslots", None) and "sgNom" in n.nslots and "plNom" not in n.nslots and not getattr(n, "isvn", False)]

# from grammar_rules.py:825 (verbatim)
def scor_msg(s, i):
    return f"After 'scór' the noun is plural: 'scór {i[1].form}' needs a plural (scór daoine)."

# from grammar_rules.py:3984 (verbatim)
_DECADES = {"fiche", "tríocha", "daichead", "caoga", "seasca", "seachtó", "ochtó", "nócha"}

# from grammar_rules.py:3987 (verbatim)
def bliana_after_decade_pairs(s):
    """fiche bliana / tríocha bliana: after fiche, tríocha ... the noun is singular (fiche bliain)."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) in _DECADES and _lc(b) == "bliana"]

# from grammar_rules.py:4189 (verbatim)
_AON_LEN = _re.compile(r"^[bcfgmp][aeiouáéíóúlnr]", _re.I)

# from grammar_rules.py:4192 (verbatim)
def aon_lenition_pairs(s):
    """aon Múnla / aon cat: aon lenites a following b, c, f, g, m, p (aon Mhúnla, aon chat); d, t, s are not lenited after a word ending in n."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "aon" and b.form.isalpha() and _AON_LEN.match(b.form) and not _lc(b).startswith(("bh", "ch", "fh", "gh", "mh", "ph")) and b.upos in ("NOUN", "PROPN")]

# from grammar_rules.py:4267 (verbatim)
def cead_lenited_pairs(s):
    """céad bhosca: the cardinal céad does not lenite (céad bosca); only the ordinal 'an chéad' does."""
    T = s.tokens
    return [(b, c) for a, b, c in zip([None] + T, T, T[1:]) if _lc(b) == "céad" and (a is None or _lc(a) not in ("an", "na", "chéad", "ar")) and c.upos == "NOUN" and c.form.isalpha() and _lc(c).startswith(("bh", "ch", "dh", "fh", "gh", "mh", "ph", "th")) and not _lc(c).startswith(("bhf",))]

# from grammar_rules.py:4540 (verbatim)
def dha_duine_dheag_pairs(s):
    T = s.tokens
    return [(a, c) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "dhá" and _lc(b) == "dhuine" and _lc(c) == "dhéag"]

# from grammar_rules.py:4729 (verbatim)
def num_wrong_mutation_pairs(s):
    """cúig n-albam / cúig mbád: numbers 1-6 lenite (cúig albam, cúig bhád); 7-10 eclipse."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if _lc(a) in ("trí", "ceithre", "cúig", "sé") and b.form.isalpha() is False and b.form.lower().startswith("n-"):
            out.append((a, b))
        elif _lc(a) in ("trí", "ceithre", "cúig", "sé") and getattr(b, "mutstate", None) and b.mutstate[0] == "eclipsis" and b.upos == "NOUN" and b.form.isalpha() and b.form.lower()[:2] in ("mb", "gc", "nd", "bp", "dt", "ng"):
            out.append((a, b))
    return out

# from grammar_rules.py:3993 (verbatim: inline lambda, the message of rule numbers.bliana_after_decade)
_numbers_bliana_after_decade_message = lambda s, i: f"After '{i[0].form}' the noun is singular: '{i[0].form} bliain' (fiche bliain, not fiche bliana)."

# from grammar_rules.py:4198 (verbatim: inline lambda, the message of rule numbers.aon_lenition)
_numbers_aon_lenition_message = lambda s, i: f"'aon {i[1].form}': aon lenites the next word: 'aon {i[1].form[0]}h{i[1].form[1:]}' (aon chat, aon bhean)."

# from grammar_rules.py:4273 (verbatim: inline lambda, the message of rule numbers.cead_lenited)
_numbers_cead_lenited_message = lambda s, i: f"'céad {i[1].form}': the number céad does not lenite the next word (céad bosca)."

# from grammar_rules.py:4545 (verbatim: inline lambda, the message of rule number.dha_duine_dheag)
_number_dha_duine_dheag_message = lambda s, i: "Twelve people is 'dháréag' (or 'dhá dhuine dhéag' is not used): use the personal number 'dháréag'."

# from grammar_rules.py:4741 (verbatim: inline lambda, the message of rule v2.num_wrong_mutation)
_v2_num_wrong_mutation_message = lambda s, i: f"'{i[0].form} {i[1].form}': after '{i[0].form}' (1-6) the noun is lenited, not eclipsed."


_M = dict(phenomenon='6_numbers', status="migrated")
RULES = [
    dict(_M, id='number.ceathair_noun', level='soft', feature='numerals', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:252, message=grammar_rules.py:256',
         statement='Before a noun the number four is ceithre (ceithre bhád); ceathair is the counting form.',
         good={'text': 'Tá ceithre bhád ann.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá ceathair bád ann.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('number.ceathair_noun', ceathair_pairs, ceathair_msg)),
    dict(_M, id='number.dha_duine_dheag', level='hard', feature='numerals', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4540, message=grammar_rules.py:4545',
         statement='Twelve people is the personal numeral dháréag, not a numeral phrase built from dhá, duine and déag.',
         good={'text': '[Irish BLiMP dev pair 651]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 651]', 'split': 'dev'},
         check=rule('number.dha_duine_dheag', dha_duine_dheag_pairs, _number_dha_duine_dheag_message)),
    dict(_M, id='number.numeral_adjective', level='soft', feature='numerals', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:195, message=grammar_rules.py:206',
         statement='After 2-10 an adjective is plural and lenited, though the noun is singular (trí chapall mhóra).',
         good={'text': 'Chonaic mé trí chapall mhóra.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Chonaic mé trí chapall mhór.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('number.numeral_adjective', num_adj_pairs, num_adj_msg)),
    dict(_M, id='number.numeral_noun_number', level='soft', feature='numerals', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:180, message=grammar_rules.py:191',
         statement='The noun stays singular after a number (trí bhád); numerical plurals excepted.',
         good={'text': 'Tá trí bhád sa chuan.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Tá trí báid sa chuan.', 'split': 'rule docstring (no dev pair)'},
         check=rule('number.numeral_noun_number', num_pl_pairs, num_pl_msg)),
    dict(_M, id='number.scor_plural', level='soft', feature='numerals', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:821, message=grammar_rules.py:825',
         statement='Scór takes a plural noun (scór daoine).',
         good={'text': '[Irish BLiMP dev pair 321]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 321]', 'split': 'dev'},
         check=rule('number.scor_plural', scor_pairs, scor_msg)),
    dict(_M, id='numbers.aon_lenition', level='hard', feature='numerals', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4192, message=grammar_rules.py:4198',
         statement='Aon lenites b, c, f, g, m, p (aon mhúnla).',
         good={'text': '[Irish BLiMP dev pair 305]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 305]', 'split': 'dev'},
         check=rule('numbers.aon_lenition', aon_lenition_pairs, _numbers_aon_lenition_message)),
    dict(_M, id='numbers.bliana_after_decade', level='hard', feature='numerals', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3987, message=grammar_rules.py:3993',
         statement='After fiche, tríocha ... the noun is singular (fiche bliain, not fiche bliana).',
         good={'text': "Tá sé fiche bliain d'aois.", 'split': 'rule docstring (no dev pair)'},
         bad={'text': "Tá sé fiche bliana d'aois.", 'split': 'rule docstring (no dev pair)'},
         check=rule('numbers.bliana_after_decade', bliana_after_decade_pairs, _numbers_bliana_after_decade_message)),
    dict(_M, id='numbers.cead_lenited', level='soft', feature='numerals', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4267, message=grammar_rules.py:4273',
         statement='Céad (hundred) does not lenite the noun (céad bosca); only the ordinal an chéad lenites.',
         good={'text': '[Irish BLiMP dev pair 647]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 647]', 'split': 'dev'},
         check=rule('numbers.cead_lenited', cead_lenited_pairs, _numbers_cead_lenited_message)),
    dict(_M, id='v2.num_wrong_mutation', level='hard', feature='numerals', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4729, message=grammar_rules.py:4741',
         statement='After trí / ceithre / cúig / sé the noun is lenited, not eclipsed (cúig bhád, not cúig mbád).',
         good={'text': 'Tá cúig bhád sa chuan.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Tá cúig mbád sa chuan.', 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.num_wrong_mutation', num_wrong_mutation_pairs, _v2_num_wrong_mutation_message)),
]
