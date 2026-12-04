"""6_numbers / ordinals: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc


# from grammar_rules.py:226 (verbatim)
def an_ord_t_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "an" and t.upos == "DET" and n is not None and _lc(n) in ("ochtú", "aonú"):
            out.append((t, n))
    return out

# from grammar_rules.py:235 (verbatim)
def an_ord_t_msg(s, i):
    return f"The article prefixes t- to an ordinal that begins with a vowel: 'an t-{_lc(i[1])}' (an t-ochtú páiste)."

# from grammar_rules.py:239 (verbatim)
def an_cead_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "an" and t.upos == "DET" and n is not None and _lc(n) == "céad" and _at(s, n.id + 1) is not None and _at(s, n.id + 1).upos == "NOUN":
            out.append((t, n))
    return out

# from grammar_rules.py:248 (verbatim)
def an_cead_msg(s, i):
    return "As 'first', 'céad' is lenited after the article: 'an chéad pháiste'."

# from grammar_rules.py:3829 (verbatim)
_ORD_NO_FADA = {"tríu", "séu", "ceathru", "cúigiu", "seachtu", "ochtu", "naoiu", "deichiu", "fichiu"}

# from grammar_rules.py:3832 (verbatim)
def ordinal_no_fada_pairs(s):
    """[Irish BLiMP dev pair 312] / [Irish BLiMP dev pair 648]: the ordinal ending is -ú (tríú, séú, ceathrú, cúigiú ...)."""
    return [(t,) for t in s.tokens if _lc(t) in _ORD_NO_FADA]

# from grammar_rules.py:4528 (verbatim)
_ORD_U = ("dara", "dóú", "tríú", "ceathrú", "cúigiú", "séú", "seachtú", "ochtú", "naoú", "deichiú", "céadú", "fichiú")

# from grammar_rules.py:4531 (verbatim)
def ordinal_h_pairs(s):
    """An céadú n-oiliúnóir: after an ordinal in -ú / dara a vowel-initial noun takes h- (an dara hoíche), never n-."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) in _ORD_U and (_lc(b).startswith("n-") or _lc(b).startswith("t-"))]

# from grammar_rules.py:3837 (verbatim: inline lambda, the message of rule number.ordinal_no_fada)
_number_ordinal_no_fada_message = lambda s, i: f"'{i[0].form}': the ordinal ending is -ú (tríú, séú, ceathrú)."

# from grammar_rules.py:4537 (verbatim: inline lambda, the message of rule number.ordinal_h)
_number_ordinal_h_message = lambda s, i: f"'{i[0].form} {i[1].form}': after an ordinal a vowel-initial noun takes h- (an tríú hurlár), not n-/t-."


_M = dict(phenomenon='6_numbers', status="migrated")
RULES = [
    dict(_M, id='number.an_chead', level='soft', feature='ordinals', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:239, message=grammar_rules.py:248',
         statement="As 'first', céad is lenited after the article (an chéad pháiste).",
         good={'text': 'Seo é an chéad pháiste.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Seo é an céad páiste.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('number.an_chead', an_cead_pairs, an_cead_msg)),
    dict(_M, id='number.an_ordinal_t', level='soft', feature='ordinals', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:226, message=grammar_rules.py:235',
         statement='The article prefixes t- to a vowel-initial ordinal (an t-ochtú, an t-aonú).',
         good={'text': 'Tháinig sé an t-ochtú lá.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tháinig sé an ochtú lá.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('number.an_ordinal_t', an_ord_t_pairs, an_ord_t_msg)),
    dict(_M, id='number.ordinal_h', level='hard', feature='ordinals', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:4531, message=grammar_rules.py:4537',
         statement='After an ordinal a vowel-initial noun takes h-, not n- / t- (an tríú hurlár).',
         good={'text': '[Irish BLiMP dev pair 313]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 313]', 'split': 'dev'},
         check=rule('number.ordinal_h', ordinal_h_pairs, _number_ordinal_h_message)),
    dict(_M, id='number.ordinal_no_fada', level='hard', feature='ordinals', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3832, message=grammar_rules.py:3837',
         statement='Ordinals end in -ú (tríú, séú), not -u.',
         good={'text': '[Irish BLiMP dev pair 312]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 312]', 'split': 'dev'},
         check=rule('number.ordinal_no_fada', ordinal_no_fada_pairs, _number_ordinal_no_fada_message)),
]
