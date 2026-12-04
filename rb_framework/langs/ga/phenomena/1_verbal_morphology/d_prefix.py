"""1_verbal_morphology / d_prefix: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import PASTISH_T, VOWEL, _m, _tenses
from ga_helpers.verb_rules import IRREGULAR, NONPAST_PARTICLES, PAST_PARTICLES, check_d_after_particle, tenses, violations
import ga_helpers.verb_rules as VR


# from grammar_rules.py:1083 (verbatim)
def d_misuse_pairs(s):
    """D'ólann / D'ólfaidh: d' belongs to the past and the conditional only; D'fanfadh: after d' the f is lenited (d'fhanfadh)."""
    out = []
    for p, v in zip(s.tokens, s.tokens[1:]):
        if p.form.lower() in ("d'", "d’") and v.upos == "VERB" and getattr(v, "vslots", None):
            ts = _tenses(v)
            if ts and not ts & PASTISH_T:
                out.append((p, v, "tense"))
            elif v.form[:1].lower() == "f" and not v.form.lower().startswith("fh") and v.form.isalpha():
                out.append((p, v, "f"))
    return out

# from grammar_rules.py:1096 (verbatim)
def d_misuse_msg(s, i):
    if i[2] == "tense":
        return f"d' is used only before a past or conditional form (D'ól, D'ólfadh), not before '{i[1].form}'."
    return f"After d' an f is lenited: d'fh{i[1].form[1:]} (d'fhanfadh)."

# from grammar_rules.py:1521 (verbatim)
def d_before_consonant_pairs(s):
    """D'mhol: d' goes before a vowel or fh only (d'ól, d'fhan), never before another consonant. IDT: 0 of 219 d' + verb."""
    out = []
    for p, w in zip(s.tokens, s.tokens[1:]):
        if p.form.lower() in ("d'", "d’") and w.form.isalpha() and (w.upos == "VERB" or (w.upos == "NOUN" and getattr(w, "vslots_any", None))):
            c = w.form.lower()
            if c[0] not in VOWEL and not c.startswith("fh") and c[0] != "h":
                out.append((p, w))
    return out

# from grammar_rules.py:1532 (verbatim)
def d_before_consonant_msg(s, i):
    return f"d' is used only before a vowel or fh (d'ól, d'fhan): not before '{i[1].form}' (Mhol Seán Gaeilge, not D'mhol)."

# from grammar_rules.py:2741 (verbatim)
def d_missing_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if t.upos != "VERB" or p is None or _lc(p) != "a" or t.deprel != "acl:relcl" or getattr(t, "isvn", False) or not t.form.isalpha():
            continue
        sl = getattr(t, "vslots", ()) or ()
        if not any(x.startswith("Past|Indep") for x in sl) or any(x.startswith(("PresCont", "Fut", "Cond", "Pres|")) or x.endswith("Auto") for x in sl):
            continue
        w = t.form.lower()
        if w[0] in "aeiouáéíóú" or w[:2] == "fh":
            out.append((p, t))
    return out

# from grammar_rules.py:4678 (verbatim)
def d_before_nonpast_pairs(s):
    """D'Ithim mo bhricfeasta: d' goes with the past / conditional / past habitual (D'ith mé, D'íosfainn); a present form takes no d'."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if _lc(a) in ("d'", "d’") and b.upos in ("VERB", "NOUN") and b.form.isalpha():
            sl = set(getattr(b, "vslots", ()) or ()) or set(getattr(b, "vslots_any", ()) or ())
            if sl and all(x.startswith(("Pres", "Fut", "Imper")) for x in sl) and not getattr(b, "isvn", False) and not (getattr(b, "nprof", None) or {}).get("gender"):
                out.append((a, b))
    return out

# from grammar_rules.py:4745 (verbatim)
def ag_dapos_pairs(s):
    T = s.tokens
    return [(a, b) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) in ("ag", "á", "lena") and b.form.lower().startswith(("d'", "d’")) and getattr(c, "isvn", False)]

# from verb_rules.py:29 (verbatim)
D_PREFIX_TENSES = {"Past", "PastCont", "Cond"}

# from verb_rules.py:30 (verbatim)
OTHER_TENSES = {"PresCont", "Fut", "Imper", "Subj"}

# from verb_rules.py:254 (verbatim)
def check_d_prefix(s, w):
    """(applies, violation). Past / imperfect / conditional verbs that begin with a vowel or f take d' (D'ith, D'fheicteá, D'fhaightí), unless a particle
    comes first. Not: autonomous PAST forms (eisíodh), irregular PAST forms (fuair, rinne), forms that are also present / future, or an imperative reading."""
    ms = getattr(w, "mutstate", None)
    if w.upos != "VERB" or not ms or not getattr(w, "vslots", None) or getattr(w, "vskip", False):
        return False, False
    state, ini = ms
    vowel = ini == "V" and state == "none"
    f_len = ini == "f" and state == "lenition"
    f_bare = ini == "f" and state == "none"
    if not (vowel or f_len or f_bare):
        return False, False
    ts = tenses(w)
    if not (ts & D_PREFIX_TENSES):
        return False, False
    if any(x.startswith("Past|") and x.endswith("Auto") for x in w.vslots):
        return False, False                                    # an autonomous past form takes no d' (eisíodh)
    if "Past" in ts and (getattr(w, "vlemmas", frozenset()) & IRREGULAR):
        return False, False                                    # irregular past forms (fuair, rinne ...) have their own pattern
    if ts & OTHER_TENSES and not (ts & OTHER_TENSES) <= {"Imper"}:
        return False, False                                    # the bare form is also a present / future form (atá, ithe ...)
    prev = s.by_id(w.id - 1)
    if prev is not None and prev.form.lower() in ("d'", "d’", "b'"):
        return True, False                                     # d' is there: correct
    if prev is not None and prev.form.lower() not in COORDINATORS and (prev.upos in ("PART", "SCONJ", "AUX", "ADP") or prev.form.lower() in PAST_PARTICLES | NONPAST_PARTICLES | {"ná", "cá", "cé", "a"}):
        return False, False                                    # after a particle d' drops (Ach / agus / nó are conjunctions, whatever the parser tags them)
    if "Imper" in ts:                                          # also the imperative (the bare stem, -adh, -imis, -idís): judge only with a 3rd-person subject
        pron = any(c.deprel.split(":")[0] == "nsubj" and c.form.lower() in ("mé", "sé", "sí", "muid", "sinn", "sibh", "siad") for c in s.children(w))
        if w.feats.get("Mood") == "Imp" and not pron:          # an imperative takes no sé / sí / siad subject: Ith sé is not an imperative whatever the parser's Mood says
            return False, False
        subj = [c for c in s.children(w) if c.deprel.split(":")[0] == "nsubj"]
        if not subj or any(c.form.lower() in ("tú", "thú", "tusa", "sibh", "sibhse") for c in subj):
            return False, False
    if f_bare and ts <= {"Imper"}:
        return False, False
    return True, True

# from verb_rules.py:360 (verbatim)
COORDINATORS = {"ach", "agus", "nó"}

# re-created: the message of rule verb.d_missing_relative is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_verb_d_missing_relative_message = _m("A past verb after the relative 'a' that starts with a vowel or f takes d': 'a d'{b}'.")

# from grammar_rules.py:4690 (verbatim: inline lambda, the message of rule v2.d_before_nonpast)
_v2_d_before_nonpast_message = lambda s, i: f"'d' {i[1].form}': d' is used before a past or conditional verb; '{i[1].form}' is a present / future form."

# from grammar_rules.py:4750 (verbatim: inline lambda, the message of rule v2.ag_d_apostrophe)
_v2_ag_d_apostrophe_message = lambda s, i: f"'{i[0].form} {i[1].form}': a verbal noun takes no d' (ag iarraidh); d' belongs to past verbs."

# from rulebank.py:638 (verbatim: inline lambda, the message of rule verb.d_prefix)
_verb_d_prefix_message = lambda s, i: VR.d_prefix_msg(s, i[0])

# from rulebank.py:662 (verbatim: inline lambda, the message of rule verb.d_after_particle)
_verb_d_after_particle_message = lambda s, i: VR.d_after_msg(s, i[0])

# re-created: the find of rule verb.d_after_particle is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_d_after_particle_find = violations(check_d_after_particle, None)

# re-created: the find of rule verb.d_prefix is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_d_prefix_find = violations(check_d_prefix, None)


_M = dict(phenomenon='1_verbal_morphology', status="migrated")
RULES = [
    dict(_M, id='v2.ag_d_apostrophe', level='hard', feature='d_prefix', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4745, message=grammar_rules.py:4750',
         statement="A verbal noun takes no d' (ag iarraidh); d' belongs to past verbs.",
         good={'text': 'Bhí sé ag iarraidh dul abhaile.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': "Bhí sé ag d'iarraidh dul abhaile.", 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.ag_d_apostrophe', ag_dapos_pairs, _v2_ag_d_apostrophe_message)),
    dict(_M, id='v2.d_before_nonpast', level='hard', feature='d_prefix', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4678, message=grammar_rules.py:4690',
         statement="D' goes with a past / conditional / past habitual verb, not a present or future form (Ithim, not D'ithim).",
         good={'text': 'Ithim mo bhricfeasta.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': "D'Ithim mo bhricfeasta.", 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.d_before_nonpast', d_before_nonpast_pairs, _v2_d_before_nonpast_message)),
    dict(_M, id='verb.d_after_particle', level='hard', feature='d_prefix', placement_confidence='medium', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:662',
         statement="D' is dropped after níor/nár/ar/ní/an/nach/go.",
         good={'text': '[Irish BLiMP dev pair 29]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 29]', 'split': 'dev'},
         check=rule('verb.d_after_particle', _verb_d_after_particle_find, _verb_d_after_particle_message)),
    dict(_M, id='verb.d_before_consonant', level='hard', feature='d_prefix', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1521, message=grammar_rules.py:1532',
         statement="D' goes before a vowel or fh only (d'ól, d'fhan), not D'mhol.",
         good={'text': '[Irish BLiMP dev pair 514]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 514]', 'split': 'dev'},
         check=rule('verb.d_before_consonant', d_before_consonant_pairs, d_before_consonant_msg)),
    dict(_M, id='verb.d_missing_relative', level='hard', feature='d_prefix', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2741, message=grammar_rules.py:2533',
         statement="A past verb after relative a that starts with a vowel or fh takes d' (a d'eisigh).",
         good={'text': "Seo an fear a d'eisigh an ráiteas.", 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Seo an fear a eisigh an ráiteas.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('verb.d_missing_relative', d_missing_pairs, _verb_d_missing_relative_message)),
    dict(_M, id='verb.d_misuse', level='hard', feature='d_prefix', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1083, message=grammar_rules.py:1096',
         statement="D' before a non-past verb (D'ólann) or before an unlenited f (D'fanfadh).",
         good={'text': '[Irish BLiMP dev pair 514]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 514]', 'split': 'dev'},
         check=rule('verb.d_misuse', d_misuse_pairs, d_misuse_msg)),
    dict(_M, id='verb.d_prefix', level='hard', feature='d_prefix', placement_confidence='high', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:638',
         statement="Past / imperfect / conditional verbs beginning with a vowel or f take d'.",
         good={'text': '[Irish BLiMP dev pair 18]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 18]', 'split': 'dev'},
         check=rule('verb.d_prefix', _verb_d_prefix_find, _verb_d_prefix_message)),
]
