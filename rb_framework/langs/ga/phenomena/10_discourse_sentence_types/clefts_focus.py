"""10_discourse_sentence_types / clefts_focus: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import _fin


# from grammar_rules.py:96 (verbatim)
def cleft_pron_cop_pairs(s):
    out = []
    for t in s.tokens:
        p, a = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) in ("is", "ba", "ní", "níor", "an", "nach") and p is not None and a is not None and _lc(p) in ("mé", "tú", "thú", "sinn", "muid", "sibh") and _lc(a) in ("a", "ar") and a.upos in ("PART", "SCONJ"):
            out.append((t, p))
    return out

# from grammar_rules.py:105 (verbatim)
def cleft_pron_cop_msg(s, i):
    return f"A pronoun in the focus of a cleft is augmented: '{i[0].form} {i[1].form}...' is 'Is mise / tusa / sinne / sibhse a ...' (Is tusa a bhí ann)."

# from grammar_rules.py:355 (verbatim)
def cleft_no_a_pairs(s):
    out = []
    for t in s.tokens:
        f, v = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) in ("is", "ba", "ní", "níor") and f is not None and v is not None and f.upos in ("NOUN", "PRON", "PROPN") and _lc(f) not in ("ea",) and _fin(v) \
                and v.lemma.lower() not in ("bí", "is") and _lc(v) not in ("a",) and not getattr(v, "isvn", False):
            out.append((t, f, v))
    return out

# from grammar_rules.py:365 (verbatim)
def cleft_no_a_msg(s, i):
    return f"A cleft puts the relative particle 'a' after the focus: 'Is {i[1].form} a {i[2].form} ...' (Is toirneach a chloiseann tú)."

# from grammar_rules.py:4575 (verbatim)
def go_h_noun_pairs(s):
    """[Irish BLiMP dev pair 734]: 'go h-' + a word is an adverb from an adjective (go hálainn); a noun-only word (oifigeach) has no adverb."""
    T = s.tokens
    out = []
    for a, b, c in zip(T, T[1:], T[2:]):
        if _lc(a) == "go" and c.upos == "ADJ" and re.match(r"^h[aeiouáéíóú]", b.form) and b.form.islower() and b.form.isalpha() and b.upos != "PROPN" \
                and getattr(b, "mutstate", None) and b.mutstate[0] == "h-prefix" and not getattr(b, "adjslots", None) and getattr(b, "nslots", None) and not getattr(b, "vslots_any", None):
            out.append((a, b))
    return out

# from grammar_rules.py:4586 (verbatim: inline lambda, the message of rule adverb.go_h_noun)
_adverb_go_h_noun_message = lambda s, i: f"'go {i[1].form}': 'go h-' makes an adverb from an adjective (go hálainn); '{i[1].form[1:]}' is a noun, so use gur / a different construction."


_M = dict(phenomenon='10_discourse_sentence_types', status="migrated")
RULES = [
    dict(_M, id='adverb.go_h_noun', level='hard', feature='clefts_focus', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4575, message=grammar_rules.py:4586',
         statement='go h- makes an adverb from an adjective (go hálainn); before a word that is only a noun, the clause needs gur.',
         good={'text': '[Irish BLiMP dev pair 734]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 734]', 'split': 'dev'},
         check=rule('adverb.go_h_noun', go_h_noun_pairs, _adverb_go_h_noun_message)),
    dict(_M, id='discourse.cleft_needs_a', level='soft', feature='clefts_focus', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:355, message=grammar_rules.py:365',
         statement='A cleft puts the relative particle a after its focus (Is toirneach a chloiseann tú).',
         good={'text': 'Is toirneach a chloiseann tú.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Is toirneach chloiseann tú.', 'split': 'constructed from the rule note (no dev pair)'},
         check=rule('discourse.cleft_needs_a', cleft_no_a_pairs, cleft_no_a_msg)),
    dict(_M, id='pron.cleft_pronoun_copula', level='soft', feature='clefts_focus', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:96, message=grammar_rules.py:105',
         statement='A pronoun in the focus of a cleft is augmented (Is tusa a bhí ann, not Is tú a bhí ann).',
         good={'text': 'Is tusa a bhí ann.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Is tú a bhí ann.', 'split': 'constructed from the rule note (no dev pair)'},
         check=rule('pron.cleft_pronoun_copula', cleft_pron_cop_pairs, cleft_pron_cop_msg)),
]
