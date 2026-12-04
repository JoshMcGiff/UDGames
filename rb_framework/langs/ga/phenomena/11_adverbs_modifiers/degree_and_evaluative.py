"""11_adverbs_modifiers / degree_and_evaluative: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _at, _lc, _mut
from ga_helpers.grammar_rules import _PRON_SUBJ


# from grammar_rules.py:610 (verbatim)
DEGREE = {"sách", "réasúnta", "measartha", "cuibheasach", "iontach"}

# from grammar_rules.py:613 (verbatim)
def stray_len_pairs(s):
    out = []
    for p, w in zip(s.tokens, s.tokens[1:]):
        m = _mut(w)
        if w.upos in ("ADJ", "NOUN") and m and m[0] == "lenition" and (p.upos in ("ADV", "PRON") or _lc(p) in DEGREE) and w.form.isalpha() and _lc(p) not in ("a", "do", "mo", "é", "í", "iad", "cé", "cén", "cad", "céard", "cá", "cár", "ar", "mar", "ní", "níor", "nár") and not _re.match(r"^ró", _lc(p)):
            out.append((p, w))
    return out

# from grammar_rules.py:622 (verbatim)
def stray_len_msg(s, i):
    return f"'{i[1].form}' is lenited but '{i[0].form}' before it does not lenite: an adverb or a pronoun is followed by the plain form (réasúnta ciúin, tá sé ciúin)."

# from grammar_rules.py:888 (verbatim)
def go_iontach_pairs(s):
    return [(g, i_) for g, i_, a in zip(s.tokens, s.tokens[1:], s.tokens[2:]) if _lc(g) == "go" and _lc(i_) in ("hiontach", "iontach") and a.upos == "ADJ"]

# from grammar_rules.py:892 (verbatim)
def go_iontach_msg(s, i):
    return f"'iontach' before another adjective is an intensifier on its own: 'iontach ciúin', not 'go {i[1].form} ciúin'."

# from grammar_rules.py:904 (verbatim)
def graded_deg_pairs(s):
    return [(p, a) for p, a in zip(s.tokens, s.tokens[1:]) if _lc(p) in ("sách", "réasúnta", "measartha", "cuibheasach") and a.upos in ("ADJ", "NOUN") and "graded" in getattr(a, "adjslots", ()) and _lc(a) not in ("sásta", "fásta", "cumasach")]

# from grammar_rules.py:908 (verbatim)
def graded_deg_msg(s, i):
    return f"After '{i[0].form}' the adjective is in its positive form, not the comparative '{i[1].form}' (sách ard)."

# from grammar_rules.py:961 (verbatim)
def an_adj_pairs(s):
    out = []
    for p, a in zip(s.tokens, s.tokens[1:]):
        nx = _at(s, a.id + 1)
        m = _mut(a)
        if _lc(p) == "an" and p.upos == "DET" and (a.upos == "ADJ" or (a.upos == "NOUN" and getattr(a, "lex", None) == "ADJ")) and m and m[0] == "lenition" and (nx is None or nx.upos != "NOUN") and a.form.isalpha():
            out.append((p, a))
    return out

# from grammar_rules.py:971 (verbatim)
def an_adj_msg(s, i):
    return f"'an {i[1].form}' is the article + a lenited adjective, which needs a noun; the intensifier is 'an-' with a hyphen (an-chiúin)."

# from grammar_rules.py:3949 (verbatim)
def ro_separate_pairs(s):
    """ró mhór: the prefix ró- is written onto the adjective (rómhór, róthe)."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if a.form == "ró" and b.upos in ("ADJ", "ADV", "NOUN") and b.form.isalpha()]

# from grammar_rules.py:3958 (verbatim)
def adverb_hyphen_pairs(s):
    """réasúnta-ciúin / sách-mór: these degree adverbs are separate words, not hyphenated (an- is the one that takes a hyphen)."""
    return [(t,) for t in s.tokens if _re.match(r"^(réasúnta|sách|measartha|cuíosach)-\w", _lc(t))]

# from grammar_rules.py:4329 (verbatim)
def an_adj_after_pron_pairs(s):
    """Bhí mé an chiúin: an + adjective after a pronoun is an-chiúin (very quiet) with a hyphen, not 'an chiúin'."""
    T = s.tokens
    return [(b, c) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) in _PRON_SUBJ and _lc(b) == "an" and b.upos == "DET" and c.upos in ("ADJ", "NOUN") and c.form.isalpha() and _lc(c).startswith(("ch", "bh", "mh", "ph", "th", "sh", "fh", "gh", "dh"))
            and getattr(c, "adjslots", None)]

# from grammar_rules.py:3955 (verbatim: inline lambda, the message of rule adverb.ro_separate)
_adverb_ro_separate_message = lambda s, i: f"'ró {i[1].form}': ró- is a prefix and is written together with the adjective (ró{i[1].form.lower()}: rómhór, róthe)."

# from grammar_rules.py:3963 (verbatim: inline lambda, the message of rule adverb.adverb_hyphen)
_adverb_adverb_hyphen_message = lambda s, i: f"'{i[0].form}': only an- takes a hyphen (an-mhór); réasúnta, sách, measartha and cuíosach are separate words (réasúnta ciúin)."

# from grammar_rules.py:4336 (verbatim: inline lambda, the message of rule adverb.an_adj_after_pron)
_adverb_an_adj_after_pron_message = lambda s, i: f"'an {i[1].form}': 'very' + adjective is 'an-{i[1].form}' (hyphen), e.g. Bhí mé an-chiúin."


_M = dict(phenomenon='11_adverbs_modifiers', status="migrated")
RULES = [
    dict(_M, id='adverb.adverb_hyphen', level='hard', feature='degree_and_evaluative', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3958, message=grammar_rules.py:3963',
         statement='Réasúnta / sách / measartha / cuíosach are written apart from the adjective (réasúnta deas).',
         good={'text': '[Irish BLiMP dev pair 492]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 492]', 'split': 'dev'},
         check=rule('adverb.adverb_hyphen', adverb_hyphen_pairs, _adverb_adverb_hyphen_message)),
    dict(_M, id='adverb.an_adj_after_pron', level='soft', feature='degree_and_evaluative', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4329, message=grammar_rules.py:4336',
         statement='Intensifying an- is a prefix on the adjective (Bhí mé an-chiúin), not the article an.',
         good={'text': '[Irish BLiMP dev pair 493]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 493]', 'split': 'dev'},
         check=rule('adverb.an_adj_after_pron', an_adj_after_pron_pairs, _adverb_an_adj_after_pron_message)),
    dict(_M, id='adverb.an_lenited_adjective', level='soft', feature='degree_and_evaluative', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:961, message=grammar_rules.py:971',
         statement='An + a lenited adjective with no noun is an- + the adjective (an-chiúin).',
         good={'text': 'Bhí an lá an-chiúin.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Bhí an lá an chiúin.', 'split': 'constructed on the rule note (no dev pair)'},
         no_example='no sentence found that this rule flags: after an the parser tags the adjective NOUN, and the retagger leaves lex unset on such adjectives (the rule needs lex == ADJ for a NOUN); it fires on no dev or IDT sentence',
         check=rule('adverb.an_lenited_adjective', an_adj_pairs, an_adj_msg)),
    dict(_M, id='adverb.go_iontach_adjective', level='hard', feature='degree_and_evaluative', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:888, message=grammar_rules.py:892',
         statement='Iontach is an intensifier before an adjective, without go (iontach ciúin).',
         good={'text': '[Irish BLiMP dev pair 490]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 490]', 'split': 'dev'},
         check=rule('adverb.go_iontach_adjective', go_iontach_pairs, go_iontach_msg)),
    dict(_M, id='adverb.graded_after_degree', level='soft', feature='degree_and_evaluative', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:904, message=grammar_rules.py:908',
         statement='After sách / réasúnta the positive form (sách ard, not sách airde).',
         good={'text': '[Irish BLiMP dev pair 495]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 495]', 'split': 'dev'},
         check=rule('adverb.graded_after_degree', graded_deg_pairs, graded_deg_msg)),
    dict(_M, id='adverb.ro_separate', level='hard', feature='degree_and_evaluative', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3949, message=grammar_rules.py:3955',
         statement='Ró- is a prefix written onto its adjective (rómhór, not ró mhór).',
         good={'text': 'Tá sé rómhór.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Tá sé ró mhór.', 'split': 'rule note (no dev pair)'},
         check=rule('adverb.ro_separate', ro_separate_pairs, _adverb_ro_separate_message)),
    dict(_M, id='adverb.stray_lenition', level='soft', feature='degree_and_evaluative', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:613, message=grammar_rules.py:622',
         statement='An adverb or pronoun is followed by the unlenited adjective (réasúnta ciúin, tá sé ciúin); cé / cén / cad lenite.',
         good={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         check=rule('adverb.stray_lenition', stray_len_pairs, stray_len_msg)),
]
