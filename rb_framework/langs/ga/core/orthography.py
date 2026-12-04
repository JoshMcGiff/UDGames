"""core / orthography: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _lc
import ga_helpers.mutation_rules as MR


# from grammar_rules.py:896 (verbatim)
def triple_pairs(s):
    return [(t,) for t in s.tokens if t.form.isalpha() and t.form.islower() and len(t.form) > 4 and _re.search(r"([a-záéíóú])\1\1", t.form)]

# from grammar_rules.py:900 (verbatim)
def triple_msg(s, i):
    return f"'{i[0].form}' has three identical letters in a row, which Irish does not have: a prefix such as 'barr-' takes a hyphen (barr-ramhar)."

# from grammar_rules.py:4420 (verbatim)
def vh_lenition_pairs(s):
    """do vheidhlín: v is not lenited (veidhlín, not vheidhlín)."""
    return [(t,) for t in s.tokens if t.form.isalpha() and t.form.lower().startswith("vh") and t.upos in ("NOUN", "PROPN", "ADJ", "X")]

# from grammar_rules.py:4446 (verbatim)
def g_apostrophe_pairs(s):
    """g'ansin: not a word (g' is not a form); the word is ansin."""
    return [(t,) for t in s.tokens if _lc(t).startswith(("g'", "g’"))]

# from grammar_rules.py:4425 (verbatim: inline lambda, the message of rule orthography.vh_lenition)
_orthography_vh_lenition_message = lambda s, i: f"'{i[0].form}': v does not lenite: '{i[0].form[0]}{i[0].form[2:]}'."

# from grammar_rules.py:4451 (verbatim: inline lambda, the message of rule orthography.g_apostrophe)
_orthography_g_apostrophe_message = lambda s, i: f"'{i[0].form}' is not a word; the word is '{i[0].form[2:]}'."

# from rulebank.py:817 (verbatim: inline lambda, the find of rule orthography.impossible_mutation)
_orthography_impossible_mutation_find = lambda s: [(w, w) for w in s.tokens if MR.orth_violation(w)]

# from rulebank.py:817 (verbatim: inline lambda, the message of rule orthography.impossible_mutation)
_orthography_impossible_mutation_message = lambda s, i: MR.orth_msg(i[0])


_M = dict(phenomenon='core', status="migrated")
RULES = [
    dict(_M, id='orthography.g_apostrophe', level='hard', feature='orthography', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:4446, message=grammar_rules.py:4451',
         statement="g' is not a word prefix (ansin, not g'ansin).",
         good={'text': '[Irish BLiMP dev pair 480]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 480]', 'split': 'dev'},
         check=rule('orthography.g_apostrophe', g_apostrophe_pairs, _orthography_g_apostrophe_message)),
    dict(_M, id='orthography.impossible_mutation', level='hard', feature='orthography', placement_confidence='high', origin='v1',
         moved_from='find=rulebank.py:817, message=rulebank.py:817',
         statement='L / n / r are never lenited; eclipsis never combines with lenition; sc / sm / sp / st take no t-.',
         good={'text': '[Irish BLiMP dev pair 17]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 17]', 'split': 'dev'},
         check=rule('orthography.impossible_mutation', _orthography_impossible_mutation_find, _orthography_impossible_mutation_message)),
    dict(_M, id='orthography.triple_letter', level='hard', feature='orthography', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:896, message=grammar_rules.py:900',
         statement='Irish spelling has no three identical letters in a row (barramhar, not barrramhar).',
         good={'text': '[Irish BLiMP dev pair 494]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 494]', 'split': 'dev'},
         check=rule('orthography.triple_letter', triple_pairs, triple_msg)),
    dict(_M, id='orthography.vh_lenition', level='hard', feature='orthography', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:4420, message=grammar_rules.py:4425',
         statement='V is not lenited (no vh: veidhlín).',
         good={'text': '[Irish BLiMP dev pair 611]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 611]', 'split': 'dev'},
         check=rule('orthography.vh_lenition', vh_lenition_pairs, _orthography_vh_lenition_message)),
]
