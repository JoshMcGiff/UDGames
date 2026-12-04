"""1_verbal_morphology / subject_suffixes: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import _m
from ga_helpers.verb_rules import check_analytic_me, check_pronoun, violations
import ga_helpers.verb_rules as VR


# from grammar_rules.py:2690 (verbatim)
_LEN_INIT = set("bcdfgmpt")

# from grammar_rules.py:2693 (verbatim)
def _auto_strict(t):
    sl = getattr(t, "vslots", ()) or ()
    if not any(x.endswith("Auto") for x in sl):
        return False
    w = t.form.lower()
    if w.endswith(("tar", "far", "fear", "tear", "tí", "faí")):
        return True
    if w.endswith(("adh", "eadh", "íodh", "aíodh")):          # also the past habitual (bhíodh sé): the habitual is lenited, so an UNLENITED lenitable consonant is the autonomous past
        return bool(w[:1] in _LEN_INIT and t.mutstate is not None and t.mutstate[0] == "none")
    return False

# from grammar_rules.py:2705 (verbatim)
def aut_subject_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if t.upos == "VERB" and n is not None and n.upos == "PRON" and _lc(n) in ("sé", "sí", "siad") and _auto_strict(t):
            out.append((t, n))
    return out

# from grammar_rules.py:2717 (verbatim)
_SYNTH_SUBJ = {"mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad"}

# from grammar_rules.py:2720 (verbatim)
def synth_subject_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        sl = getattr(t, "vslots", ()) or ()
        if t.upos != "VERB" or n is None or n.upos != "PRON" or _lc(n) not in _SYNTH_SUBJ or not sl or _lc(t) in ("atá", "nach", "an"):
            continue
        if not n.deprel.startswith("nsubj"):
            continue
        nn = _at(s, t.id + 2)
        if nn is not None and _lc(nn) in ("féin", "fhéin"):
            continue                                       # braithfinn mé féin: mé is the object
        core = [x for x in sl if not x.startswith(("Imper", "Subj"))]
        if core and all(x.split("|")[-1] in ("Sg1", "Sg2", "Pl1", "Pl3") for x in core):
            out.append((t, n))
    return out

# re-created: the message of rule pron.synthetic_plus_pronoun is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_synthetic_plus_pronoun_message = _m("'{a}' already has its subject in its ending; the pronoun '{b}' goes with the analytic form (dúnann sé, not dúnaim sé).")

# re-created: the message of rule verb.autonomous_with_subject is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_verb_autonomous_with_subject_message = _m("The autonomous form '{a}' has no subject; its object is é / í / iad (Dáileadh é, not Dáileadh {b}).")

# from rulebank.py:640 (verbatim: inline lambda, the message of rule verb.pronoun)
_verb_pronoun_message = lambda s, i: VR.pronoun_msg(s, i[0])

# from rulebank.py:646 (verbatim: inline lambda, the message of rule verb.analytic_me)
_verb_analytic_me_message = lambda s, i: VR.analytic_me_msg(s, i[0])

# re-created: the find of rule verb.analytic_me is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_analytic_me_find = violations(check_analytic_me, None)

# re-created: the find of rule verb.pronoun is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_pronoun_find = violations(check_pronoun, None)


_M = dict(phenomenon='1_verbal_morphology', status="migrated")
RULES = [
    dict(_M, id='pron.synthetic_plus_pronoun', level='hard', feature='subject_suffixes', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:2720, message=grammar_rules.py:2533',
         statement='A verb form whose every reading carries its own person (dúnaim, táim, braithfinn) takes no subject pronoun.',
         good={'text': '[Irish BLiMP dev pair 117]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 149]', 'split': 'dev'},
         check=rule('pron.synthetic_plus_pronoun', synth_subject_pairs, _pron_synthetic_plus_pronoun_message)),
    dict(_M, id='verb.analytic_me', level='hard', feature='subject_suffixes', placement_confidence='medium', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:646',
         statement='The present tense uses the synthetic form for mé (Folcaim, not Folcann mé).',
         good={'text': '[Irish BLiMP dev pair 148]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 148]', 'split': 'dev'},
         check=rule('verb.analytic_me', _verb_analytic_me_find, _verb_analytic_me_message)),
    dict(_M, id='verb.autonomous_with_subject', level='hard', feature='subject_suffixes', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2705, message=grammar_rules.py:2533',
         statement='An autonomous form (cuireadh, tugtar) has no subject: its object is é / í / iad (Dáileadh é, not Dáileadh sé).',
         good={'text': 'Dáileadh é ar na daoine.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Dáileadh sé ar na daoine.', 'split': 'rule note (no dev pair)'},
         check=rule('verb.autonomous_with_subject', aut_subject_pairs, _verb_autonomous_with_subject_message)),
    dict(_M, id='verb.pronoun', level='hard', feature='subject_suffixes', placement_confidence='high', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:640',
         statement='A synthetic ending already shows the person (Ithim, not Ithim mé).',
         good={'text': '[Irish BLiMP dev pair 117]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 149]', 'split': 'dev'},
         check=rule('verb.pronoun', _verb_pronoun_find, _verb_pronoun_message)),
]
