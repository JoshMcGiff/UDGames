"""1_verbal_morphology / verb_forms: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
import re as _re
import re
from ga_helpers.clause_rules import PUNCT_FORMS, _at, _lc
from ga_helpers.grammar_rules import _LENITED_START, imperative_pl_ig_pairs, lion_ending_pairs, subj_only_pairs
from ga_helpers.verb_rules import check_optative, violations
import ga_helpers.verb_rules as VR


# from clause_rules.py:568 (verbatim)
PAST_ADV = {"inné", "aréir", "anuraidh"}

# from clause_rules.py:569 (verbatim)
FUT_ADV = {"amárach", "anocht"}

# from clause_rules.py:572 (verbatim)
def _verbish(s, x):
    """a finite verb, or a noun-tagged word with finite readings directly before a subject (a scríobh mé inné)"""
    nx = _at(s, x.id + 1)
    if x.upos == "VERB" and getattr(x, "vslots", None) and (not getattr(x, "isvn", False) or (nx is not None and nx.upos in ("PRON", "PROPN"))):
        return True                                             # scríobh mé: the verbal noun is also the verb stem, directly before its subject
    return bool(x.upos == "NOUN" and getattr(x, "vslots_any", None) and not getattr(x, "isva", False) and nx is not None and nx.upos in ("PRON", "PROPN"))      # scríobh mé: a verbal noun that is also the verb stem, directly before its subject

# from clause_rules.py:580 (verbatim)
def _clause_verb(s, adv):
    """the finite verb a time adverb belongs to: the nearest one to the left in its clause, else the first one to the right (Inné, bhí mé ...)"""
    T = s.tokens
    for x in reversed(T[:adv.id - 1]):
        if x.form in PUNCT_FORMS:
            break
        if _verbish(s, x):
            return x
    for x in T[adv.id:adv.id + 4]:
        if _verbish(s, x):
            return x
        if x.form in PUNCT_FORMS and x.form != ",":
            break
    return None

# from clause_rules.py:596 (verbatim)
def time_tense_pairs(s):
    out = []
    for t in s.tokens:
        if _lc(t) in PAST_ADV | FUT_ADV:
            v = _clause_verb(s, t)
            if v is not None:
                out.append((t, v))
    return out

# from clause_rules.py:606 (verbatim)
def time_tense_ok(s, i):
    t, v = i
    tenses = {x.split("|")[0] for x in (getattr(v, "vslots", None) or getattr(v, "vslots_any", None) or ())}
    if _lc(t) in PAST_ADV:
        return bool(tenses & {"Past", "PastCont"})                                          # inné + a form with no past reading (feicim: BuNaMo also lists an imperative reading, which is no help)
    only_past = tenses <= {"Past", "PastCont"}
    only_present = tenses <= {"Pres", "PresCont"} and "bí" in (getattr(v, "vlemmas", ()) or ())
    return not (only_past or only_present)                                                     # anocht / amárach + a past form, or + a present form of bí ([Irish BLiMP dev pair 420])

# from clause_rules.py:616 (verbatim)
def time_tense_msg(s, i):
    t, v = i
    want = "past" if _lc(t) in PAST_ADV else "future"
    return f"'{t.form}' goes with the {want} tense, but '{v.form}' is not a {want} form (inné / aréir: past; anocht / amárach: future, e.g. go mbeidh sé ann anocht)."

# from grammar_rules.py:4115 (verbatim)
def _vowel_groups(w):
    return len(_re.findall(r"[aeiouáéíóú]+", w.lower()))

# from grammar_rules.py:4119 (verbatim)
def conj2_ending_on_conj1_stem_pairs(s):
    """Sroichtítear / Sroichtear: a 1st-conjugation (one-syllable) stem takes -tear / -thear, not the 2nd-conjugation -ítear / -aítear."""
    out = []
    for t in s.tokens:
        vi = getattr(t, "vinfo", None)
        if t.upos == "VERB" and vi and vi.get("kind") == "inferred" and vi.get("conj") == 2 and vi.get("ending", "").startswith(("ít", "aít")) \
                and vi.get("stem", "").endswith(("cht", "ght")) and _vowel_groups(vi["stem"]) == 1:
            out.append((t,))
    return out

# from grammar_rules.py:4170 (verbatim)
def lenited_start_no_verb_pairs(s):
    """[Irish BLiMP dev pair 116]: a sentence that opens on a lenited word but has no verb at all (a verb with a missing fada, a typo)."""
    T = s.tokens
    if len(T) < 4 or T[-1].form not in (".", "!") or any(t.upos in ("VERB", "AUX") for t in T):
        return []
    f = T[0]
    if _LENITED_START.match(f.form) and f.upos in ("PROPN", "NOUN", "ADJ") and f.form.isalpha() and f.form[0].isupper() and (getattr(f, "mutstate", None) or ("",))[0] == "lenition" and T[1].upos not in ("PROPN", "PUNCT"):
        return [(f,)]
    return []

# from grammar_rules.py:4642 (verbatim)
_VERB_END = re.compile(r"(faidh|fidh|fead|feadh|fadh|fainn|faimid|faimis|fimid|fimis|fear|far|fad|fá|faí|ódh|óidh|óinn|óimid|óimis|aígí|ígí|aíodh|aítear|taí|tí|tar|tear|ann|eann|aim|im|imid|aidís|idís|eadh|adh)$")

# from grammar_rules.py:4645 (verbatim)
def unknown_verb_pairs(s):
    """A word the parser reads as a verb, that BuNaMo and the treebank do not know, but that looks like a verb form of a word that is known (a near match): íosfad, soilfear, rugfainn, óltí, tagaígí, íodfaimid."""
    out = []
    for k, t in enumerate(s.tokens):
        if t.upos != "VERB" or not getattr(t, "unknown_word", False) or not t.form.isalpha() or len(t.form) < 5:
            continue
        if t.form[:1].isupper() and k > 0:
            continue
        if getattr(t, "ail_stem_known", False):
            continue
        if not _VERB_END.search(t.form.lower()) or not getattr(t, "did_you_mean", None):
            continue
        out.append((t, t))
    return out

# from verb_rules.py:188 (verbatim)
def check_form(s, w):
    """(applies, violation). Applies to every VERB token; a violation is a written form that is not a form of any known verb."""
    if w.upos != "VERB" or not hasattr(w, "vslots") or getattr(w, "vskip", False):
        return False, None
    if w.vslots:
        return True, None
    info = getattr(w, "vinfo", None)
    if not info or info.get("kind") == "nonverb":              # known as something else (a noun, an adjective): not judged here
        return False, None
    lf = w.form.lower()
    if info.get("kind") == "invalid" and lf.endswith("míd") and (lf[:-3] + "mid") in [x.lower() for x in (info.get("suggest") or [])]:
        return True, None                                      # the 1pl ending -imíd / -aimíd / -eoimíd is the Munster spelling of -imid (BLiMP's own correct sentences use it)
    return True, info

# from grammar_rules.py:4130 (verbatim: inline lambda, the message of rule verb.conj2_ending_on_conj1_stem)
_verb_conj2_ending_on_conj1_stem_message = lambda s, i: f"'{i[0].form}': the stem is one syllable (1st conjugation), so the autonomous ending is -tear / -thear, not -ítear."

# from grammar_rules.py:4143 (verbatim: inline lambda, the message of rule verb.imperative_pl_ig)
_verb_imperative_pl_ig_message = lambda s, i: f"'{i[0].form}': the imperative plural ends in -igí ('{i[0].form}í')."

# from grammar_rules.py:4181 (verbatim: inline lambda, the message of rule verb.lenited_start_no_verb)
_verb_lenited_start_no_verb_message = lambda s, i: f"'{i[0].form}' opens the sentence lenited, but the sentence has no verb: check the spelling of the verb (a missing fada?)."

# from grammar_rules.py:4403 (verbatim: inline lambda, the message of rule verb.subj_only)
_verb_subj_only_message = lambda s, i: f"'{i[0].form} {i[1].form}': {i[1].form} is a subjunctive form, used only after 'go' / 'nár' / 'ná'; here the verbal noun is needed."

# from grammar_rules.py:4558 (verbatim: inline lambda, the message of rule verb.mono_ending_polysyllabic)
_verb_mono_ending_polysyllabic_message = lambda s, i: f"'{i[0].form}': the ending -aítear/-aíodh goes with verbs of two or more syllables; a one-syllable stem takes -tar / -adh (líontar)."

# from grammar_rules.py:4661 (verbatim: inline lambda, the message of rule v2.unknown_verb_form)
_v2_unknown_verb_form_message = lambda s, i: f"'{i[0].form}' is not a form of any verb I know" + (f" (did you mean '{i[0].did_you_mean}'?)." if getattr(i[0], "did_you_mean", None) else ".")

# from rulebank.py:634 (verbatim: inline lambda, the message of rule verb.form_invalid)
_verb_form_invalid_message = lambda s, i: VR.form_msg(s, i[0])

# from rulebank.py:644 (verbatim: inline lambda, the message of rule verb.optative)
_verb_optative_message = lambda s, i: VR.optative_msg(s, i[0])

# from rulebank.py:648 (verbatim: inline lambda, the message of rule verb.harmony)
_verb_harmony_message = lambda s, i: VR.form_msg(s, i[0])

# re-created: the find of rule verb.form_invalid is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_form_invalid_find = violations(check_form, 'invalid')

# re-created: the find of rule verb.harmony is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_harmony_find = violations(check_form, 'harmony')

# re-created: the find of rule verb.optative is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_optative_find = violations(check_optative, None)


_M = dict(phenomenon='1_verbal_morphology', status="migrated")
RULES = [
    dict(_M, id='clause.time_tense', level='soft', feature='tense_mood_choice', placement_confidence='low', origin='v1',
         moved_from='find=clause_rules.py:596, holds=clause_rules.py:606, message=clause_rules.py:616',
         statement='Inné / aréir / anuraidh go with a past verb; amárach / anocht not with a past verb or a present form of bí.',
         good={'text': '[Irish BLiMP dev pair 420]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 420]', 'split': 'dev'},
         check=rule('clause.time_tense', time_tense_pairs, time_tense_msg, holds=time_tense_ok)),
    dict(_M, id='verb.optative', level='hard', feature='tense_mood_choice', placement_confidence='high', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:644',
         statement='A wish beginning with Go takes the subjunctive (Go dté tú slán).',
         good={'text': '[Irish BLiMP dev pair 139]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 139]', 'split': 'dev'},
         check=rule('verb.optative', _verb_optative_find, _verb_optative_message)),
    dict(_M, id='v2.unknown_verb_form', level='soft', feature='verb_forms', placement_confidence='high', origin='v2',
         moved_from='find=grammar_rules.py:4645, message=grammar_rules.py:4661',
         statement='A word tagged as a verb must be a form of a known verb (glanann, not glaneann).',
         good={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         check=rule('v2.unknown_verb_form', unknown_verb_pairs, _v2_unknown_verb_form_message)),
    dict(_M, id='verb.conj2_ending_on_conj1_stem', level='hard', feature='verb_forms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4119, message=grammar_rules.py:4130',
         statement='A one-syllable stem takes -tear, not the second-conjugation -ítear (sroichtear, not sroichtítear).',
         good={'text': '[Irish BLiMP dev pair 12]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 12]', 'split': 'dev'},
         check=rule('verb.conj2_ending_on_conj1_stem', conj2_ending_on_conj1_stem_pairs, _verb_conj2_ending_on_conj1_stem_message)),
    dict(_M, id='verb.form_invalid', level='hard', feature='verb_forms', placement_confidence='high', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:634',
         statement='A known verb stem with an ending that is not one of its forms (Óleann).',
         good={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         check=rule('verb.form_invalid', _verb_form_invalid_find, _verb_form_invalid_message)),
    dict(_M, id='verb.harmony', level='soft', feature='verb_forms', placement_confidence='high', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:648',
         statement='Caol le caol: a verb form BuNaMo does not know must still follow vowel harmony (mbeifeá, not mbeifá).',
         good={'text': '[Irish BLiMP dev pair 46]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 46]', 'split': 'dev'},
         check=rule('verb.harmony', _verb_harmony_find, _verb_harmony_message)),
    dict(_M, id='verb.imperative_pl_ig', level='hard', feature='verb_forms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4133, message=grammar_rules.py:4143',
         statement='The imperative plural ends in -igí, not bare -íg (cuirigí, not cuiríg).',
         good={'text': '[Irish BLiMP dev pair 129]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 129]', 'split': 'dev'},
         check=rule('verb.imperative_pl_ig', imperative_pl_ig_pairs, _verb_imperative_pl_ig_message)),
    dict(_M, id='verb.lenited_start_no_verb', level='hard', feature='verb_forms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4170, message=grammar_rules.py:4181',
         statement='A sentence that opens on a lenited non-verb and has no verb is a misspelt verb (bhínn, not bhinn).',
         good={'text': '[Irish BLiMP dev pair 116]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 116]', 'split': 'dev'},
         check=rule('verb.lenited_start_no_verb', lenited_start_no_verb_pairs, _verb_lenited_start_no_verb_message)),
    dict(_M, id='verb.mono_ending_polysyllabic', level='hard', feature='verb_forms', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:4548, message=grammar_rules.py:4558',
         statement='A monosyllabic stem does not take the polysyllabic ending -aítear / -aíodh.',
         good={'text': '[Irish BLiMP dev pair 118]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 118]', 'split': 'dev'},
         check=rule('verb.mono_ending_polysyllabic', lion_ending_pairs, _verb_mono_ending_polysyllabic_message)),
    dict(_M, id='verb.subj_only', level='hard', feature='verb_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4390, message=grammar_rules.py:4403',
         statement='A subjunctive-only form needs go / nár / ná before it.',
         good={'text': '[Irish BLiMP dev pair 691]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 691]', 'split': 'dev'},
         check=rule('verb.subj_only', subj_only_pairs, _verb_subj_only_message)),
]
