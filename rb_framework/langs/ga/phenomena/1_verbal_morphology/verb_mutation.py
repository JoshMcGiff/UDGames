"""1_verbal_morphology / verb_mutation: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _lc, _mut
from ga_helpers.grammar_rules import FIN_TENSES, PASTISH_T, VOWEL, _tenses
from ga_helpers.verb_rules import check_bare_stem_np, check_eclipsis_no_trigger, check_imperative_mutation, violations
import ga_helpers.verb_rules as VR


# from grammar_rules.py:1020 (verbatim)
FAIGH_FORMS = {"fuair", "fhuair", "bhfuair", "faigheann", "fhaigheann", "bhfaigheann", "faighidh", "fhaighidh", "bhfaighidh", "faigheadh", "fhaigheadh", "bhfaigheadh", "faighim", "fhaighim", "bhfaighim",
               "faigheann", "faighimid", "fhaighimid", "bhfaighimid", "faighfidh", "fhaighfidh", "bhfaighfidh"}

# from grammar_rules.py:1024 (verbatim)
def faigh_pairs(s):
    """Ní bhfuair, not Ní fhuair: the f of faigh is eclipsed (not lenited) after ní. IDT: 1 of 1 eclipsed (thin evidence), so soft."""
    out = []
    for p, w in zip(s.tokens, s.tokens[1:]):
        if _lc(p) == "ní" and _lc(w) in FAIGH_FORMS and not _lc(w).startswith("bhf"):
            out.append((p, w))
    return out

# from grammar_rules.py:1033 (verbatim)
def faigh_msg(s, i):
    return f"After 'ní' the verb faigh is eclipsed, not lenited: 'ní bhf{_lc(i[1]).lstrip('f').lstrip('h') if _lc(i[1]).startswith('fh') else _lc(i[1])[1:]}' (Ní bhfuair sé)."

# from grammar_rules.py:1055 (verbatim)
LEN_TRIG = {"ní", "níor", "nár", "ar", "a", "má", "cé", "cad", "céard", "cá", "cár", "nuair", "ná", "mura", "go", "gur", "dá", "sula", "ach", "mar", "i", "gan", "ina", "inar", "lena", "óna", "faoina", "trína",
            "fána", "ionas", "cén", "conas", "cathain", "an", "nach", "is", "ba", "le", "do", "mo", "ár", "bhur", "dar", "dár", "ó", "cha", "char", "chan", "sular", "ós"}

# from grammar_rules.py:1057 (verbatim)
NONPAST_T = {"Pres", "PresCont", "Fut", "Imper"}

# from grammar_rules.py:1065 (verbatim)
def lenited_nonpast_pairs(s):
    """Thuigeann Úna litir: a lenited verb with only present / future / imperative readings and nothing before it that lenites (ní, a, má, cé ...).
    IDT: 10 of 600 such verbs, mostly dialect (bheidh) and relative forms; forms BuNaMo lists as written (gheobhaidh) are exempt."""
    out = []
    for p, v in zip([None] + list(s.tokens), s.tokens):
        m = _mut(v)
        if v.upos == "VERB" and m and m[0] == "lenition" and getattr(v, "vslots", None) and not getattr(v, "vexact", False) and "faigh" not in getattr(v, "vlemmas", ()) and v.form.isalpha() and len(v.form) > 2 and v.form[1].lower() == "h":      # faigh: its independent forms are lenited as standard (gheobhaidh, gheibheann)
            ts = _tenses(v)
            if ts & NONPAST_T and not ts & PASTISH_T and (p is None or _lc(p) not in LEN_TRIG):
                out.append((p, v))
    return out

# from grammar_rules.py:1078 (verbatim)
def lenited_nonpast_msg(s, i):
    base = i[1].form[0] + i[1].form[2:]
    return f"'{i[1].form}' is lenited, but a present, future or imperative form is lenited only after ní, a, má, cé ...: '{base}' here (Tuigeann Úna litir, not Thuigeann)."

# from grammar_rules.py:1536 (verbatim)
STRAY_H_VERB_TRIG = {"a", "nach", "má", "mura", "muna", "dá", "nuair"}      # not go (go hálainn, go hobann: an adverb) and not an

# from grammar_rules.py:1539 (verbatim)
def stray_h_verb_pairs(s):
    """An fear a hólann / nach hólann: no h before a finite verb after a relative a, nach, má, mura ... (only an autonomous past after níor / ar / gur takes h)."""
    out = []
    for p, w in zip(s.tokens, s.tokens[1:]):
        f = w.form
        if f[:1] == "h" and len(f) > 2 and f[1].lower() in VOWEL and f.isalpha() and f.islower() and _lc(p) in STRAY_H_VERB_TRIG and p.upos in ("PART", "SCONJ"):
            sl = getattr(w, "vslots", None) or getattr(w, "vslots_any", None) or ()
            if any(x.split("|")[-1] == "Auto" for x in sl):
                continue                                        # a héilítear, níor hóladh: an autonomous form takes h after these particles
            if any(x.split("|")[0] in FIN_TENSES or x.startswith("Imper") for x in sl if x not in ("verbalNoun", "verbalAdjective")):
                out.append((p, w))
    return out

# from grammar_rules.py:1553 (verbatim)
def stray_h_verb_msg(s, i):
    return f"'{i[1].form}': a verb after '{i[0].form}' takes no h-prefix ('{i[1].form[1:]}'); h goes only before an autonomous past after níor / ar / gur (níor hóladh)."

# from grammar_rules.py:3908 (verbatim)
_AUT_PRES_END = ("tear", "thear", "tar", "thar", "ítear", "aítear", "fear", "far")

# from grammar_rules.py:3911 (verbatim)
def autonomous_lenited_pairs(s):
    """[Irish BLiMP dev pair 524] : an autonomous present / future form (-tear, -tar, -thar, -fear, -far) is never lenited unless a relative 'a' or other lenition trigger comes right before it.
    Checked only where the word before is a conjunction or the start of the sentence, so a lenition trigger cannot be missed."""
    T = s.tokens
    out = []
    for k, t in enumerate(T):
        lw = _lc(t)
        if len(lw) < 7 or not lw.endswith(_AUT_PRES_END) or not _re.match(r"^(bh|ch|dh|fh|gh|mh|ph|sh|th)", lw):
            continue
        if t.upos not in ("VERB", "NOUN", "X", "PROPN") or lw.startswith(("thar", "thart", "thíos", "thuas", "tharla")):
            continue
        p = T[k - 1] if k else None
        if p is not None and _lc(p) in ("agus", "ach", "nó") and not lw.startswith(("gheo", "gheob")):
            out.append((p, t))
    return out

# from grammar_rules.py:3928 (verbatim: inline lambda, the message of rule verb.autonomous_lenited)
_verb_autonomous_lenited_message = lambda s, i: f"'{i[1].form}' is an autonomous present / future form, which is not lenited here (bristear, not bhristear)."

# from rulebank.py:642 (verbatim: inline lambda, the message of rule verb.imperative_mutation)
_verb_imperative_mutation_message = lambda s, i: VR.imperative_msg(s, i[0])

# from rulebank.py:656 (verbatim: inline lambda, the message of rule verb.bare_stem_np)
_verb_bare_stem_np_message = lambda s, i: VR.bare_stem_msg(s, i[0])

# from rulebank.py:658 (verbatim: inline lambda, the message of rule verb.eclipsis_no_trigger)
_verb_eclipsis_no_trigger_message = lambda s, i: VR.eclipsis_msg(s, i[0])

# re-created: the find of rule verb.bare_stem_np is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_bare_stem_np_find = violations(check_bare_stem_np, None)

# re-created: the find of rule verb.eclipsis_no_trigger is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_eclipsis_no_trigger_find = violations(check_eclipsis_no_trigger, None)

# re-created: the find of rule verb.imperative_mutation is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_imperative_mutation_find = violations(check_imperative_mutation, None)


_M = dict(phenomenon='1_verbal_morphology', status="migrated")
RULES = [
    dict(_M, id='adverb.stray_h_verb', level='hard', feature='verb_mutation', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1539, message=grammar_rules.py:1553',
         statement='No h-prefix on a finite verb after relative a, nach, má, mura, dá ... (a ólann); only an autonomous past after níor / ar / gur takes h.',
         good={'text': 'An fear a ólann bainne.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'An fear a hólann bainne.', 'split': 'rule docstring (no dev pair)'},
         check=rule('adverb.stray_h_verb', stray_h_verb_pairs, stray_h_verb_msg)),
    dict(_M, id='verb.autonomous_lenited', level='hard', feature='verb_mutation', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3911, message=grammar_rules.py:3928',
         statement='An autonomous present / future is not lenited after agus / ach / nó or at the start of a sentence (bristear, not bhristear).',
         good={'text': '[Irish BLiMP dev pair 524]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 524]', 'split': 'dev'},
         check=rule('verb.autonomous_lenited', autonomous_lenited_pairs, _verb_autonomous_lenited_message)),
    dict(_M, id='verb.bare_stem_np', level='soft', feature='verb_mutation', placement_confidence='medium', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:656',
         statement='A clause-initial bare stem + a noun phrase reads as an imperative; the past would be lenited (Bhris na deora).',
         good={'text': '[Irish BLiMP dev pair 21]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 21]', 'split': 'dev'},
         check=rule('verb.bare_stem_np', _verb_bare_stem_np_find, _verb_bare_stem_np_message)),
    dict(_M, id='verb.eclipsis_no_trigger', level='hard', feature='verb_mutation', placement_confidence='low', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:658',
         statement='A verb is eclipsed only after go, nach, an, ní, gur, ná or a word ending in -a.',
         good={'text': '[Irish BLiMP dev pair 39]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 39]', 'split': 'dev'},
         check=rule('verb.eclipsis_no_trigger', _verb_eclipsis_no_trigger_find, _verb_eclipsis_no_trigger_message)),
    dict(_M, id='verb.faigh_eclipsis', level='hard', feature='verb_mutation', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1024, message=grammar_rules.py:1033',
         statement='The f of faigh is eclipsed after ní (Ní bhfuair).',
         good={'text': 'Ní bhfuair sé an litir.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Ní fhuair sé an litir.', 'split': 'rule docstring (no dev pair)'},
         check=rule('verb.faigh_eclipsis', faigh_pairs, faigh_msg)),
    dict(_M, id='verb.imperative_mutation', level='hard', feature='verb_mutation', placement_confidence='high', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:642',
         statement='An affirmative command is never mutated (Pósaigí, not Phósaigí).',
         good={'text': '[Irish BLiMP dev pair 128]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 128]', 'split': 'dev'},
         check=rule('verb.imperative_mutation', _verb_imperative_mutation_find, _verb_imperative_mutation_message)),
    dict(_M, id='verb.lenited_nonpast', level='hard', feature='verb_mutation', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:1065, message=grammar_rules.py:1078',
         statement='A verb with only present / future / imperative readings is not lenited without a trigger (Tuigeann, not Thuigeann).',
         good={'text': '[Irish BLiMP dev pair 128]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 128]', 'split': 'dev'},
         check=rule('verb.lenited_nonpast', lenited_nonpast_pairs, lenited_nonpast_msg)),
]
