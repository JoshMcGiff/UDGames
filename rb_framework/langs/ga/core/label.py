"""core / label: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import ga_helpers.verb_rules as VR


# from label_rules.py:18 (verbatim)
PARTICLES = {"an", "ní", "níor", "ar", "nár", "nach", "go", "gur", "ná", "má", "mura", "muna", "dá", "cá", "cé", "nuair", "sula", "a"}

# from label_rules.py:19 (verbatim)
OK_SKIP = {"d'", "d’", "agus", "nó", "ach"}

# from label_rules.py:20 (verbatim)
LENITED_TENSES = {"Past", "PastCont", "Cond"}

# from label_rules.py:21 (verbatim)
AUTO_PAST_END = ("adh", "eadh", "íodh", "aíodh", "ódh", "eodh")

# from label_rules.py:40 (verbatim)
def _real(slots):
    return [x for x in (slots or ()) if x not in ("verbalNoun", "verbalAdjective")]

# from label_rules.py:44 (verbatim)
def main_verb(s):
    """The first word that is not a particle or a conjunction (Irish is VSO). Returns (token, [('part'|'ok', form) ...] skipped)."""
    skipped = []
    for t in s.tokens:
        f = t.form.lower()
        if f in OK_SKIP:
            skipped.append(("ok", f))
            continue
        if f in PARTICLES and t.upos in ("PART", "SCONJ", "AUX", "ADP", "DET"):
            skipped.append(("part", f))
            continue
        return t, skipped
    return None, skipped

# from label_rules.py:59 (verbatim)
def _accept(tense):
    return {tense} | ({"Pres"} if tense == "PresCont" else set())

# from label_rules.py:63 (verbatim)
def _clause_start(s, t):
    """Right at the start of the sentence, or after a particle, d', a conjunction or a comma."""
    if t.id == 1:
        return True
    p = s.tokens[t.id - 2].form.lower()
    return p in PARTICLES or p in OK_SKIP or p == ","

# from label_rules.py:71 (verbatim)
def candidates(s):
    """Every word that can be the verb of a clause: tagged VERB, or any word with a verb reading at the start of a clause."""
    return [t for t in s.tokens if _real(getattr(t, "aslots", ())) and (t.upos == "VERB" or _clause_start(s, t))
            and not (getattr(t, "vinferred", False) and getattr(t, "vprefix", None))]       # inferred, but built on a known verb stem with no valid ending: judged by unknown_form

# from label_rules.py:77 (verbatim)
def _has_tense(t, ex):
    sl, acc = _real(getattr(t, "aslots", ())), _accept(ex["tense"])
    if ex.get("voice") == "auto":
        ok = any(x.split("|")[0] in acc and x.endswith("Auto") for x in sl)
        if not ok and ex["tense"] == "Past" and ((getattr(t, "mutbase", None) or t.form.lower()).endswith(AUTO_PAST_END) or t.form.lower().lstrip("d'").endswith(AUTO_PAST_END)):
            ok = True                                          # -adh / -íodh: the impersonal past is written like the imperfect 3sg; BuNaMo lists only one of them
        return ok
    return any(x.split("|")[0] in acc for x in sl)

# from label_rules.py:87 (verbatim)
def target_verb(s):
    """The first clause-initial verb that has the intended tense, or None. The label is about ONE verb, not necessarily the first ([Irish BLiMP dev pair 62] ...)."""
    ex = getattr(s, "expect", None)
    if not ex or not ex.get("tense"):
        return None
    return next((t for t in candidates(s) if _has_tense(t, ex)), None)

# from label_rules.py:95 (verbatim)
def tense_problem(s):
    ex = getattr(s, "expect", None)
    if not ex or not ex.get("tense") or target_verb(s) is not None:
        return []                                              # some verb of the sentence has the intended tense: the label is met
    w, _ = main_verb(s)
    if w is None or not _real(getattr(w, "aslots", ())):
        return []                                              # no verb reading: ga.label.not_verb / unknown_form look at those
    return [(w, w)]

# from label_rules.py:105 (verbatim)
def tense_msg(s, inst):
    ex, w = s.expect, inst[0]
    have = sorted({x.split("|")[0] for x in _real(w.aslots)})
    want = VR.TENSE_NAME.get(ex["tense"], ex["tense"]) + (" (impersonal)" if ex.get("voice") == "auto" else "")
    return f"This sentence should be in the {want}, but '{w.form}' is not a form of it (it is: {', '.join(VR.TENSE_NAME.get(t, t) for t in have)})."

# from label_rules.py:112 (verbatim except 1 RELINKED import: the pack's copy of the module)
def mutation_problem(s):
    """[(token, kind)]: judged on the TARGET verb, and only when no particle comes right before it."""
    ex = getattr(s, "expect", None)
    w = target_verb(s)
    if w is None:
        return []
    prev = s.by_id(w.id - 1)
    if prev is not None and prev.form.lower() in PARTICLES:
        return []                                              # after a particle the particle rows decide
    ms = getattr(w, "mutstate", None)
    if not ms:
        return []
    state, ini = ms
    tense, auto = ex["tense"], ex.get("voice") == "auto"
    has_d = prev is not None and prev.form.lower() in ("d'", "d’")
    lem = getattr(w, "vlemmas", frozenset())
    if tense == "Past" and auto:
        if state == "lenition":
            return [(w, "auto_lenited")]
        if has_d:
            return [(w, "auto_d")]
        return []
    if tense in LENITED_TENSES:
        if "abair" in lem or (tense == "Past" and lem & {"faigh"}):
            return []
        base = getattr(w, "mutbase", None) or w.form.lower()
        try:
            import ga_helpers.mutation_rules as MR  # RELINKED (was: import mutation_rules as MR)
            if base in MR.IRREGULAR_UNLENITED:
                return []
        except ImportError:
            pass
        if ini in tuple("bcdgmpst") and state == "none":
            return [(w, "needs_lenition")]
        if ini == "f" and state in ("none", "lenition") and not has_d:
            return [(w, "needs_d")]
        if ini == "V" and state == "none" and not has_d:
            return [(w, "needs_d")]
        return []
    if state == "lenition":
        return [(w, "no_lenition")]
    return []

# from label_rules.py:156 (verbatim)
def mutation_pairs(s):
    return [(w, w) for w, _ in mutation_problem(s)]

# from label_rules.py:160 (verbatim)
def mutation_msg(s, inst):
    kind = next(k for w, k in mutation_problem(s) if w is inst[0])
    w, ex = inst[0], s.expect
    name = VR.TENSE_NAME.get(ex["tense"], ex["tense"]) + (" (impersonal)" if ex.get("voice") == "auto" else "")
    return {"needs_lenition": f"The {name} is lenited when nothing comes before it: '{w.form}' needs lenition ('{w.form[0]}h{w.form[1:]}').",
            "needs_d": f"The {name} of a verb that begins with a vowel or f takes d': d'{w.form}.",
            "auto_lenited": f"The impersonal past is never lenited: '{w.form}' should be '{getattr(w, 'mutbase', None) or w.form}'.",
            "auto_d": f"The impersonal past takes no d': '{w.form}' without d'.",
            "no_lenition": f"The {name} takes no lenition: '{w.form}' should be '{getattr(w, 'mutbase', None) or w.form}'."}[kind]

# from label_rules.py:171 (verbatim)
def _lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]

# from label_rules.py:181 (verbatim)
def unknown_form_pairs(s):
    """The label says which tense; a word that starts with a known verb stem and has an ending that is no form of it (sroich + títear, cuir + íg) is wrong. Only when no
    verb of the sentence already has the intended tense, and only for words BuNaMo does not know at all."""
    ex = getattr(s, "expect", None)
    if not ex or not ex.get("tense") or target_verb(s) is not None:
        return []
    return [(t, t) for t in s.tokens if getattr(t, "vprefix", None)][:1]

# from label_rules.py:190 (verbatim)
def unknown_form_msg(s, inst):
    w, ex = inst[0], s.expect
    pf = w.vprefix
    forms = {f for (tense, person), fs in pf["paradigm"].items() if tense in _accept(ex["tense"]) and (ex.get("voice") != "auto" or person == "Auto") for f in fs}
    best = sorted(forms, key=lambda f: _lev(f, w.form.lower()))[:2]
    name = VR.TENSE_NAME.get(ex["tense"], ex["tense"]) + (" (impersonal)" if ex.get("voice") == "auto" else "")
    return f"'{w.form}' is not a form of '{pf['lemma']}': the ending -{pf['rest']} is not one of its endings." + (f" The {name} would be '{' / '.join(best)}'." if best else "")

# from label_rules.py:199 (verbatim)
def not_verb_pairs(s):
    ex = getattr(s, "expect", None)
    if not ex or ex.get("tense") not in LENITED_TENSES or target_verb(s) is not None:
        return []
    w, skipped = main_verb(s)
    if w is None or any(k == "part" for k, _ in skipped):
        return []
    ms = getattr(w, "mutstate", None)
    if ms and ms[0] == "lenition" and not _real(getattr(w, "aslots", ())):
        return [(w, w)]
    return []

# from label_rules.py:212 (verbatim)
def not_verb_msg(s, inst):
    return f"'{inst[0].form}' is lenited but is not a verb form: a {VR.TENSE_NAME.get(s.expect['tense'], s.expect['tense'])} verb is expected here."

# from label_rules.py:217 (verbatim)
def _common_prefix(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n

# from label_rules.py:267 (verbatim except 1 RELINKED import: the pack's copy of the module)
def lemma_form_problem(s):
    le = getattr(s, "lemma_expect", None)
    if not le or not le["every"] or not le["valid"]:
        return []
    import ga_helpers.morph as MO  # RELINKED (was: import morph as MO)
    best, best_n = None, 0
    for t in s.tokens:
        if not t.form.isalpha():
            continue
        base = MO.ortho_mutation(t.form)[2].lower()
        if base in le["valid"]:
            return []                                           # some word of the sentence IS a valid form of the lemma in that tense
        sb = VR.strip_accents(base)                              # find the word that is TRYING to be this verb: accents ignored (Bhinn ~ Bhínn), the membership test above is exact
        n = max((_common_prefix(sb, VR.strip_accents(f)) for f in le["every"]), default=0)
        if n >= 3 and n > best_n and len(base) - n <= 9:
            best, best_n = t, n
    return [(best, best)] if best is not None else []

# from label_rules.py:286 (verbatim except 1 RELINKED import: the pack's copy of the module)
def lemma_form_msg(s, inst):
    le, w = s.lemma_expect, inst[0]
    import ga_helpers.morph as MO  # RELINKED (was: import morph as MO)
    base = MO.ortho_mutation(w.form)[2].lower()
    near = sorted(le["valid"], key=lambda f: _lev(f, base))[:3]
    tense = VR.TENSE_NAME.get((getattr(s, "expect", None) or {}).get("tense", ""), "")
    return f"'{w.form}' is not a{' ' + tense if tense else ''} form of '{le['lemmas'][0]}'. Forms of that verb: {', '.join(near)}."


_M = dict(phenomenon='core', status="migrated")
RULES = [
    dict(_M, id='label.lemma_form', level='hard', feature='label', placement_confidence='high', origin='v1',
         moved_from='find=label_rules.py:267, message=label_rules.py:286',
         statement='Given the lemma, the written verb must be one of its forms in the labelled tense (modhnaigh: not Modhfaidh).',
         good={'text': 'Modhnóidh sé é.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Modhfaidh sé é.', 'split': 'rule note (no dev pair)'},
         no_example='no example can fire in udgames: this is a label-given rule (label_rules.py), checked only when the intended tense / mood / lemma is supplied with the sentence; udgames validate / equiv pass no labels, so it fires on no dev or IDT sentence',
         check=rule('label.lemma_form', lemma_form_problem, lemma_form_msg)),
    dict(_M, id='label.mutation', level='hard', feature='label', placement_confidence='high', origin='v1',
         moved_from='find=label_rules.py:156, message=label_rules.py:160',
         statement="Given the intended tense, the verb carries that tense's mutation or d' (D'aimridímis).",
         good={'text': "D'aimridímis go minic.", 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Aimridímis go minic.', 'split': 'constructed on the rule note (no dev pair)'},
         no_example='no example can fire in udgames: this is a label-given rule (label_rules.py), checked only when the intended tense / mood / lemma is supplied with the sentence; udgames validate / equiv pass no labels, so it fires on no dev or IDT sentence',
         check=rule('label.mutation', mutation_pairs, mutation_msg)),
    dict(_M, id='label.not_verb', level='hard', feature='label', placement_confidence='high', origin='v1',
         moved_from='find=label_rules.py:199, message=label_rules.py:212',
         statement='Given a past / habitual / conditional sentence, the lenited word in the verb slot must be that verb (Bhínn, not Bhinn).',
         good={'text': '[Irish BLiMP dev pair 116]', 'split': 'rule note (no dev pair)'},
         bad={'text': '[Irish BLiMP dev pair 116]', 'split': 'rule note (no dev pair)'},
         no_example='no example can fire in udgames: this is a label-given rule (label_rules.py), checked only when the intended tense / mood / lemma is supplied with the sentence; udgames validate / equiv pass no labels, so it fires on no dev or IDT sentence',
         check=rule('label.not_verb', not_verb_pairs, not_verb_msg)),
    dict(_M, id='label.tense', level='hard', feature='label', placement_confidence='high', origin='v1',
         moved_from='find=label_rules.py:95, message=label_rules.py:105',
         statement='Given the intended tense / mood / voice, the main verb is a form of it.',
         good={'text': 'Bhuail sé an liathróid inné.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Buaileann sé an liathróid inné.', 'split': 'constructed on the rule note (no dev pair)'},
         no_example='no example can fire in udgames: this is a label-given rule (label_rules.py), checked only when the intended tense / mood / lemma is supplied with the sentence; udgames validate / equiv pass no labels, so it fires on no dev or IDT sentence',
         check=rule('label.tense', tense_problem, tense_msg)),
    dict(_M, id='label.unknown_form', level='hard', feature='label', placement_confidence='high', origin='v1',
         moved_from='find=label_rules.py:181, message=label_rules.py:190',
         statement='Given the intended tense, a known verb stem must carry one of its real endings (sroichtear, not sroichtítear).',
         good={'text': 'Sroichtear an baile.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Sroichtítear an baile.', 'split': 'rule note (no dev pair)'},
         no_example='no example can fire in udgames: this is a label-given rule (label_rules.py), checked only when the intended tense / mood / lemma is supplied with the sentence; udgames validate / equiv pass no labels, so it fires on no dev or IDT sentence',
         check=rule('label.unknown_form', unknown_form_pairs, unknown_form_msg)),
]
