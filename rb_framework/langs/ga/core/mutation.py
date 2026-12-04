"""core / mutation: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _at, _lc, _mut
from ga_helpers.grammar_rules import VOWEL
import ga_helpers.mutation_rules as MR


# from case_rules.py:576 (verbatim)
def hprefix_pairs(s):
    out = []
    for p in s.tokens:
        w = _at(s, p.id + 1)
        if p.upos in ("NOUN", "ADJ") and w is not None and w.upos in ("NOUN", "ADJ") and _mut(w) and _mut(w)[0] == "h-prefix" and w.form[:1].lower() == "h":
            out.append((p, w))
    return out

# from case_rules.py:585 (verbatim)
def hprefix_msg(s, i):
    return f"'{i[1].form}' has an h-prefix, but nothing before it triggers one: 'h' is added only after na, a (her), le, go, ó ... (íocaíocht ollmhór, not íocaíocht hollmhór)."

# from grammar_rules.py:585 (verbatim)
H_TRIG = {"ó", "dé", "cé", "pé", "cibé", "nár", "níor", "fiche", "na", "sna", "a", "le", "lena", "go", "chomh", "ní", "ná", "dá", "óna", "trína", "faoina", "ina", "á", "cá", "gur", "nach", "mura", "ar", "ag", "gan", "dara"}

# from grammar_rules.py:588 (verbatim)
def stray_h_pairs(s):
    out = []
    for p, w in zip(s.tokens, s.tokens[1:]):
        m = _mut(w)
        f = w.form
        if not (m and m[0] == "h-prefix" and f[:1] == "h" and len(f) > 1 and f[1].lower() in VOWEL and f.isalpha()):
            continue                                            # a lowercase h only: Hiúdaí, Hamilton are names
        if w.upos == "PROPN" and not f[1].isupper():
            continue                                            # a name is checked only in the shape hÁine (a lowercase h + a capital)
        if getattr(w, "lex", None) is not None or f.lower() in ("haon", "hocht", "hóg"):
            continue                                            # halla, hata, hocaí: the written form is itself a known word; haon, hocht: numerals
        pl = _lc(p)
        if pl in H_TRIG or pl.endswith("ú") or _re.match(r"^\d", pl) or p.upos == "PUNCT":
            continue
        out.append((p, w))
    return out

# from grammar_rules.py:606 (verbatim)
def stray_h_msg(s, i):
    return f"'{i[1].form}': nothing before '{i[0].form}' puts an h on a vowel (h goes after na, a (her), le, go, ní, ná, chomh ...): '{i[1].form[1:]}'."

# from rulebank.py:616 (verbatim)
def _mut_pairs(s: Sent, hard: bool):
    return MR.pairs(s, hard) if MR else []

# from rulebank.py:621 (verbatim: inline lambda, the find of rule mutation.rule_table)
_mutation_rule_table_find = lambda s: _mut_pairs(s, True)

# from rulebank.py:621 (verbatim: inline lambda, the holds of rule mutation.rule_table)
_mutation_rule_table_holds = lambda s, i: MR.holds(s, i)

# from rulebank.py:621 (verbatim: inline lambda, the message of rule mutation.rule_table)
_mutation_rule_table_message = lambda s, i: MR.explain(s, i)

# from rulebank.py:623 (verbatim: inline lambda, the find of rule mutation.rule_table_soft)
_mutation_rule_table_soft_find = lambda s: _mut_pairs(s, False)

# from rulebank.py:623 (verbatim: inline lambda, the holds of rule mutation.rule_table_soft)
_mutation_rule_table_soft_holds = lambda s, i: MR.holds(s, i)

# from rulebank.py:623 (verbatim: inline lambda, the message of rule mutation.rule_table_soft)
_mutation_rule_table_soft_message = lambda s, i: MR.explain(s, i)


_M = dict(phenomenon='core', status="migrated")
RULES = [
    dict(_M, id='adverb.stray_h', level='soft', feature='mutation', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:588, message=grammar_rules.py:606',
         statement='An h- prefix needs a trigger before it: na, a (her), le, go, ní, ná, chomh, cá, gur, Ó, Dé, nár ... or an ordinal / numeral.',
         good={'text': '[Irish BLiMP dev pair 224]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 224]', 'split': 'dev'},
         check=rule('adverb.stray_h', stray_h_pairs, stray_h_msg)),
    dict(_M, id='mutation.rule_table', level='hard', feature='mutation', placement_confidence='high', origin='v1',
         moved_from='find=rulebank.py:621, holds=rulebank.py:621, message=rulebank.py:621',
         statement='Initial mutations follow the hand-written mutation table (mutation_rules.tsv): rows validated at 99% or more on at least 25 cases.',
         good={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         check=rule('mutation.rule_table', _mutation_rule_table_find, _mutation_rule_table_message, holds=_mutation_rule_table_holds)),
    dict(_M, id='mutation.rule_table_soft', level='soft', feature='mutation', placement_confidence='high', origin='v1',
         moved_from='find=rulebank.py:623, holds=rulebank.py:623, message=rulebank.py:623',
         statement='Initial mutations follow the hand-written mutation table (mutation_rules.tsv): rows with weaker or less evidence (soft).',
         good={'text': '[Irish BLiMP dev pair 41]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 41]', 'split': 'dev'},
         check=rule('mutation.rule_table_soft', _mutation_rule_table_soft_find, _mutation_rule_table_soft_message, holds=_mutation_rule_table_soft_holds)),
    dict(_M, id='noun.hprefix', level='soft', feature='mutation', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:576, message=case_rules.py:585',
         statement='A word does not take an h- prefix right after a noun or adjective with nothing to trigger it (íocaíocht ollmhór).',
         good={'text': '[Irish BLiMP dev pair 224]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 224]', 'split': 'dev'},
         check=rule('noun.hprefix', hprefix_pairs, hprefix_msg)),
]
