"""10_discourse_sentence_types / reported_speech: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import _PRON_SUBJ, _fin, _is_aut
from ga_helpers.verb_rules import check_say_ni, violations
import ga_helpers.verb_rules as VR


# from grammar_rules.py:336 (verbatim)
SAY = {"deir", "dúirt", "deirim", "sílim", "síleann", "shíl", "creidim", "creideann", "chreid", "ceapaim", "ceapann", "cheap", "deirimid", "tuigim", "thuig"}

# from grammar_rules.py:339 (verbatim)
def say_no_go_pairs(s):
    out = []
    for t in s.tokens:
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) in SAY and _fin(t) and n is not None:
            if _fin(n) and _lc(n) not in ("is", "ba"):
                out.append((t, n))                               # Sílim buann siad
            elif n.upos == "PRON" and m is not None and _fin(m):
                out.append((t, m))                               # Deir sé tá sé
    return out

# from grammar_rules.py:351 (verbatim)
def say_no_go_msg(s, i):
    return f"After '{i[0].form}' the reported clause is introduced by 'go' (or 'nach'): 'Sílim go mbuann siad go minic'."

# from grammar_rules.py:1177 (verbatim)
WH_WORDS = {"cad", "cé", "céard", "cén", "cá", "conas", "cathain", "cár", "cérb", "cér", "cí", "cérbh", "cad é"}

# from grammar_rules.py:1178 (verbatim)
SAY_LEMMAS = {"abair", "síl", "ceap", "creid", "meas", "admhaigh", "geall", "mionnaigh", "tuig"}

# from grammar_rules.py:1240 (verbatim)
def say_np_verb_pairs(s):
    """Dúirt Seán tá Úna tuirseach / Dúirt Seán ní thuigeann ...: after dúirt + a subject a reported clause needs go / gur / nach / nár. IDT: 1 (a wh-word)."""
    out = []
    for t in s.tokens:
        if t.upos == "VERB" and getattr(t, "vlemmas", frozenset()) & SAY_LEMMAS and not _is_aut(t):
            n1, n2 = _at(s, t.id + 1), _at(s, t.id + 2)
            if n1 is not None and n2 is not None and n1.upos in ("PROPN", "PRON") and _lc(n1) not in WH_WORDS and n1.form.isalpha() and not n1.form.isupper():
                if _lc(n2) in ("d'", "d’"):
                    n2 = _at(s, t.id + 3) or n2
                if (n2.upos == "VERB" and _fin(n2) and not getattr(n2, "isvn", False) and _lc(n2) != "a") or _lc(n2) in ("ní", "níor"):
                    out.append((t, n1, n2))
    return out

# from grammar_rules.py:1254 (verbatim)
def say_np_verb_msg(s, i):
    return f"After '{i[0].form} {i[1].form}' a reported clause is introduced by go / gur / nach / nár: '{i[0].form} {i[1].form} go ...' (Dúirt Seán go bhfuil Úna tuirseach; ... nach dtuigeann ...)."

# from grammar_rules.py:4837 (verbatim)
def say_verb_no_particle_pairs(s):
    """Dúirt sí móthaigh sí / Samhlóidh mé básóidh sé: a verb + subject followed by a second finite verb and subject with no go / gur / a between them."""
    T = s.tokens
    out = []
    for a, b, c, d in zip(T, T[1:], T[2:], T[3:]):
        if a.upos == "VERB" and b.upos == "PRON" and _lc(b) in _PRON_SUBJ and c.upos == "VERB" and d.upos == "PRON" and _lc(d) in _PRON_SUBJ:
            sc = set(getattr(c, "vslots", ()) or ())
            sa = set(getattr(a, "vslots", ()) or ())
            if sc and sa and not any(x.startswith("Imper") for x in sc) and not getattr(c, "isvn", False) and not any(x.startswith("Imper") for x in sa) and c.form.isalpha():
                out.append((a, c))
    return out

# from grammar_rules.py:4850 (verbatim: inline lambda, the message of rule v2.complement_no_particle)
_v2_complement_no_particle_message = lambda s, i: f"'{i[0].form} ... {i[1].form}': a second clause after '{i[0].form}' needs 'go' / 'gur' before '{i[1].form}'."

# from rulebank.py:650 (verbatim: inline lambda, the message of rule verb.say_ni)
_verb_say_ni_message = lambda s, i: VR.say_ni_msg(s, i[0])

# re-created: the find of rule verb.say_ni is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_say_ni_find = violations(check_say_ni, None)


_M = dict(phenomenon='10_discourse_sentence_types', status="migrated")
RULES = [
    dict(_M, id='clause.say_np_verb', level='hard', feature='reported_speech', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1240, message=grammar_rules.py:1254',
         statement='After a verb of saying + its subject, a reported clause needs go / gur / nach / nár (Dúirt Seán go bhfuil Úna tuirseach).',
         good={'text': '[Irish BLiMP dev pair 157]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 157]', 'split': 'dev'},
         check=rule('clause.say_np_verb', say_np_verb_pairs, say_np_verb_msg)),
    dict(_M, id='discourse.say_needs_go', level='hard', feature='reported_speech', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:339, message=grammar_rules.py:351',
         statement='After deir / sílim / creidim / ceapaim ... the reported clause is introduced by go (or nach).',
         good={'text': '[Irish BLiMP dev pair 412]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 412]', 'split': 'dev'},
         check=rule('discourse.say_needs_go', say_no_go_pairs, say_no_go_msg)),
    dict(_M, id='v2.complement_no_particle', level='hard', feature='reported_speech', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4837, message=grammar_rules.py:4850',
         statement='A second finite clause (verb + subject) after a verb + subject needs go / gur before its verb (Dúirt siad go ndeachaigh siad abhaile).',
         good={'text': 'Dúirt siad go ndeachaigh siad abhaile.', 'split': 'constructed on the rule docstring pattern (no dev pair)'},
         bad={'text': 'Dúirt siad chuaigh siad abhaile.', 'split': 'constructed on the rule docstring pattern (no dev pair)'},
         check=rule('v2.complement_no_particle', say_verb_no_particle_pairs, _v2_complement_no_particle_message)),
    dict(_M, id='verb.say_ni', level='hard', feature='reported_speech', placement_confidence='low', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:650',
         statement='After a verb of saying or thinking + a pronoun subject, a negative reported clause starts nach / nár, not ní.',
         good={'text': '[Irish BLiMP dev pair 157]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 157]', 'split': 'dev'},
         check=rule('verb.say_ni', _verb_say_ni_find, _verb_say_ni_message)),
]
