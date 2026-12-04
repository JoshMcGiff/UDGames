"""Shared code moved VERBATIM from the original bank's verb_rules.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""
import collections
import os


# from verb_rules.py:23 (verbatim)
PRONOUN_PERSON = {"mé": "Sg1", "tú": "Sg2", "thú": "Sg2", "muid": "Pl1", "sinn": "Pl1", "siad": "Pl3"}

# from verb_rules.py:24 (verbatim)
PAST_PARTICLES = {"níor", "nár", "ar", "gur", "cár", "sular", "sarar"}

# from verb_rules.py:25 (verbatim)
NONPAST_PARTICLES = {"ní", "an", "nach", "go", "dá"}            # má, mura, dá take other forms: má bhí, má theastaigh

# from verb_rules.py:26 (verbatim)
IRREGULAR = {"bí", "abair", "beir", "clois", "cluin", "déan", "faigh", "feic", "tabhair", "tar", "téigh"}

# from verb_rules.py:27 (verbatim)
DEP_IRREGULAR_PAST = {"bí", "déan", "faigh", "téigh"}     # their past has a dependent form (ní raibh, an ndearna, ní bhfuair, an ndeachaigh): not níor/nár/ar/gur

# from verb_rules.py:33 (verbatim)
def strip_accents(x):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", x) if unicodedata.category(c) != "Mn")

# from verb_rules.py:38 (verbatim)
def split_slot(slot):
    """'Past|Indep|Pl1' -> ('Past', 'Indep', 'Pl1'); 'Imper|Sg2' -> ('Imper', '', 'Sg2'); verbalNoun / verbalAdjective -> None."""
    p = slot.split("|")
    if p[0] in ("verbalNoun", "verbalAdjective"):
        return None
    return p[0], (p[1] if len(p) == 3 else ""), p[-1]

# from verb_rules.py:47 (verbatim)
class VerbIndex:
    """stem -> lemmas, ending -> tense/person, and every lemma's forms by (tense, person). Built once from BuNaMo."""

    def __init__(self, db):
        self.paradigm = {}                                    # lemma -> {(tense, person): set(forms)}
        self.synthetic_lemmas = {e["lemma"] for e in db.entries if e.get("attrs", {}).get("synthetic")}
        self.stem_lemmas = collections.defaultdict(set)       # stem -> {lemma}
        ending_slots = collections.defaultdict(collections.Counter)
        for e in db.entries:
            if e["pos"] != "verb":
                continue
            L = e["lemma"]
            synthetic = bool(e.get("attrs", {}).get("synthetic"))          # generated from the verb list: known as a verb, but never allowed to teach the endings table
            stems = [L] + ([L[:-4]] if L.endswith("aigh") else []) + ([L[:-3]] if L.endswith("igh") and not L.endswith("aigh") else [])
            par = self.paradigm.setdefault(L, collections.defaultdict(set))
            for stem in stems:
                if len(stem) >= 2:
                    self.stem_lemmas[stem].add(L)
            for slot, form, _ in e["forms"]:
                sp = split_slot(slot)
                if not sp:
                    continue
                par[(sp[0], sp[2])].add(form)
                for stem in stems:
                    if not synthetic and form.startswith(stem) and 2 <= len(form) - len(stem) <= 9:
                        ending_slots[form[len(stem):]][(sp[0], sp[2])] += 1
        # keep endings seen often (regular verbs); each ending gets its commonest (tense, person)
        self.ending_slot = {end: c.most_common(1)[0][0] for end, c in ending_slots.items() if sum(c.values()) >= 25}
        self.stripped_slot = {}
        for end, slot in self.ending_slot.items():
            self.stripped_slot.setdefault(strip_accents(end), slot)
        # tense stems from the verb's real forms (irregular verbs too): tiocf- for tiocfaidh / tiocfaimid, rach- for rachaidh / rachaimid
        self.tstems = collections.defaultdict(set)
        tend_counts = collections.defaultdict(collections.Counter)
        for lemma, par in self.paradigm.items():
            by_tense = collections.defaultdict(list)
            for (tense, person), forms in par.items():
                by_tense[tense] += list(forms)
            for tense, forms in by_tense.items():
                if len(forms) >= 2:
                    lcp = os.path.commonprefix(forms).rstrip("aeiouáéíóúAEIOUÁÉÍÓÚ")     # rachai -> rach, tiocfai -> tiocf (the thematic vowel belongs to the ending)
                    if len(lcp) >= 3:
                        self.tstems[lcp].add((lemma, tense))
                        if tense in ("Fut", "Cond") and lcp.endswith("f") and len(lcp) - 1 >= 3:
                            self.tstems[lcp[:-1]].add((lemma, tense))      # déarf- also as déar-: the f is part of the ending (déar + faidh), so déar + óidh is a wrong-conjugation form
                        for (t2, person), fs in par.items():
                            if t2 == tense:
                                for f in fs:
                                    if f.startswith(lcp) and 1 <= len(f) - len(lcp) <= 8 and lemma not in self.synthetic_lemmas:
                                        tend_counts[f[len(lcp):]][(tense, person)] += 1
        # endings measured from the tense stem: after tiocf- the future ending is -idh (Tiocfaidh / Tiocfidh), after glanf- it is -aidh
        self.tend_slot = {e: c.most_common(1)[0][0] for e, c in tend_counts.items() if sum(c.values()) >= 25}
        self.tend_stripped = {}
        for e, slot in self.tend_slot.items():
            self.tend_stripped.setdefault(strip_accents(e), slot)

    def prefix_lemma(self, base):
        """A known verb stem (4+ letters) followed by 2-8 letters that are NOT a valid ending: Sroichtítear (sroich + títear), Cuiríg (cuir + íg). Used in the label-given mode."""
        for k in range(len(base) - 2, 3, -1):
            stem, rest = base[:k], base[k:]
            if stem in self.stem_lemmas and 2 <= len(rest) <= 8:
                lemma = sorted(self.stem_lemmas[stem], key=len)[0]
                return {"lemma": lemma, "stem": stem, "rest": rest, "paradigm": self.paradigm[lemma]}
        return None

    def explain_unknown(self, base):
        """For a form BuNaMo does not know: find a verb stem + a known ending. Returns dict or None."""
        for k in range(len(base) - 2, 1, -1):
            stem, ending = base[:k], base[k:]
            if stem in self.stem_lemmas and (ending in self.ending_slot or strip_accents(ending) in self.stripped_slot):
                lemma = sorted(self.stem_lemmas[stem], key=len)[0]
                slot = self.ending_slot.get(ending) or self.stripped_slot[strip_accents(ending)]
                return {"lemma": lemma, "ending": ending, "slot": slot, "suggest": sorted(self.paradigm[lemma].get(slot, set()))}
        # a known TENSE STEM of some verb + an ending of that tense that does not belong to it (tiocf+idh, rach+óidh, ceann+eófaí)
        for k in range(len(base) - 2, 2, -1):
            stem, ending = base[:k], base[k:]
            slot = self.tend_slot.get(ending) or self.tend_stripped.get(strip_accents(ending))
            if not slot:
                continue
            for lemma, tense in sorted(self.tstems.get(stem, ())):
                # same tense for any verb; an ending of ANOTHER tense only for the irregular verbs, whose tense stems differ (rug- is the past stem of beir: rug + ann = rugann)
                if tense == slot[0] or lemma in IRREGULAR:
                    sug = sorted(self.paradigm[lemma].get(slot, set()))
                    if sug:
                        return {"lemma": lemma, "ending": ending, "slot": slot, "suggest": sug}
        return None

# from verb_rules.py:135 (verbatim)
ECL = {"bp": "p", "mb": "b", "bhf": "f", "gc": "c", "ng": "g", "dt": "t", "nd": "d"}

# from verb_rules.py:138 (verbatim)
def demutations(form):
    """The form itself plus orthographic readings with one mutation removed (for forms BuNaMo does not know)."""
    f = form.lower()
    out = [f]
    if len(f) > 2 and f[1] == "h" and f[0] in "bcdfgmpst":
        out.append(f[0] + f[2:])
    for pre, base in ECL.items():
        if f.startswith(pre) and len(f) > len(pre):
            out.append(base + f[len(pre):])
    if f.startswith(("n-", "t-", "h-")):
        out.append(f[2:])
    elif len(f) > 2 and f[0] in "nth" and f[1] in "aeiouáéíóú":
        out.append(f[1:])
    return out

# from verb_rules.py:176 (verbatim)
def tenses(w):
    return {sp[0] for sp in (split_slot(x) for x in getattr(w, "vslots", ())) if sp}

# from verb_rules.py:184 (verbatim)
def deps(w):
    return {sp[1] for sp in (split_slot(x) for x in getattr(w, "vslots", ())) if sp and sp[1]}

# from verb_rules.py:203 (verbatim)
def check_particle(s, w):
    """(applies, message). A verb right after níor/nár/ar or ní/an/nach/go with a form of the wrong kind."""
    if w.upos != "VERB" or not getattr(w, "vslots", None) or getattr(w, "vskip", False):
        return False, None
    prev = s.by_id(w.id - 1)
    if prev is None or prev.form.lower() not in PAST_PARTICLES | NONPAST_PARTICLES:
        return False, None
    if prev.upos not in ("PART", "SCONJ", "AUX") and not (prev.form.lower() == "ar" and prev.upos == "ADP"):    # Stanza often tags the question particle Ar as a preposition (0 gold ADP 'ar' before a VERB in IDT)
        return False, None
    p = prev.form.lower()
    ts = tenses(w) - {"Imper"}
    if not ts:
        return True, None
    if p in PAST_PARTICLES:
        if not (ts & {"Past", "Subj"}):                        # Subj: Nár lige Dia
            if ts & {"PastCont", "Cond"}:
                return True, f"The imperfect and the conditional take ní / an / nach / go, not '{prev.form}': '{prev.form} {w.form}' should be 'ní / an / nach {w.form}'."
            return True, f"'{prev.form}' needs a past-tense form, but '{w.form}' is not past."
        if ts == {"Past"} and (getattr(w, "vlemmas", frozenset()) & DEP_IRREGULAR_PAST):
            lem = sorted(w.vlemmas & DEP_IRREGULAR_PAST)[0]
            return True, f"'{lem}' has its own dependent past form: after ní / an / nach / go (An bhfuair, Ní bhfuair), not after '{prev.form}'."
        return True, None
    if ts <= {"Past"}:
        if getattr(w, "vlemmas", frozenset()) & IRREGULAR:       # irregular verbs have dependent past forms: ní raibh, go bhfuair, nach ndeachaigh
            if "Indep" in deps(w) and "Dep" not in deps(w):
                return True, f"After '{prev.form}' the dependent form of this verb is needed, not '{w.form}' (An ndeachaigh, not An chuaigh)."
            return True, None
        if "Indep" in deps(w):
            right = {"ní": "níor", "an": "ar", "nach": "nár", "go": "gur"}.get(p, "níor / nár / ar")
            return True, f"'{w.form}' is a past-tense form: after '{prev.form}' use the past particle '{right}' ('{right} {w.form}')."
    return True, None

# from verb_rules.py:236 (verbatim)
STANDARD_DEP_ONLY = {"abair", "feic"}     # standard: ní dúirt, ní fhaca. IDT also has níor dhúirt, níor chonaic: a soft rule

# from verb_rules.py:239 (verbatim)
def check_particle_soft(s, w):
    """(applies, message). abair and feic: the standard dependent past is ní dúirt / ní fhaca (your table); níor dhúirt and níor chonaic occur in IDT, so this is soft."""
    if w.upos != "VERB" or not getattr(w, "vslots", None) or getattr(w, "vskip", False):
        return False, None
    prev = s.by_id(w.id - 1)
    if prev is None or prev.form.lower() not in PAST_PARTICLES or prev.upos not in ("PART", "SCONJ", "AUX"):
        return False, None
    lem = getattr(w, "vlemmas", frozenset()) & STANDARD_DEP_ONLY
    if lem and tenses(w) - {"Imper"} == {"Past"}:
        l = sorted(lem)[0]
        ex = "ní dúirt" if l == "abair" else "ní fhaca"
        return True, f"The standard dependent past of '{l}' is '{ex}', not '{prev.form} {w.form}' (níor dhúirt / níor chonaic occur in real texts, but are not standard)."
    return True, None

# from verb_rules.py:292 (verbatim)
def check_pronoun(s, w):
    """(applies, message). A synthetic ending already shows the person; an explicit pronoun of that person is redundant (Ithim mé)."""
    if w.upos != "VERB" or not getattr(w, "vslots", None) or getattr(w, "vskip", False):
        return False, None
    subj = [c for c in s.children(w) if c.deprel.split(":")[0] == "nsubj" and c.form.lower() in PRONOUN_PERSON]
    if not subj:
        return False, None
    sl = [sp for sp in (split_slot(x) for x in w.vslots) if sp and sp[0] != "Imper"]
    if not sl:
        return False, None
    wanted = PRONOUN_PERSON[subj[0].form.lower()]
    forms_persons = {sp[2] for sp in sl}
    nxt = s.by_id(subj[0].id + 1)
    if "bí" in getattr(w, "vlemmas", frozenset()) or (nxt is not None and nxt.form.lower() == "féin"):
        return True, None
    if forms_persons & {"Base", "Auto"}:
        return True, None                                      # the same string is also an analytic form: no judgement
    if wanted in forms_persons:
        return True, f"The ending of '{w.form}' already shows the person; '{subj[0].form}' is redundant ({w.form} on its own)."
    return True, None

# from verb_rules.py:314 (verbatim)
def check_imperative_mutation(s, w):
    """(applies, message). An affirmative command is never mutated (Pósaigí, not Phósaigí; Bígí, not Bhígí). Reads the form with BuNaMo whatever the parser
    tagged it; only words whose every reading is an imperative form count."""
    vs, ms = getattr(w, "aslots", None), getattr(w, "mutstate", None)
    if not vs or getattr(w, "anonverb", False) or not ms:
        return False, None
    real = [x for x in vs if x not in ("verbalNoun", "verbalAdjective")]
    if not real or not all(x.startswith("Imper") for x in real):
        return False, None
    prev = s.by_id(w.id - 1)
    if prev is not None and prev.form.lower() in ("ná", "go", "gan", "cá", "a"):
        return False, None                                     # ná takes h before a vowel; the others are different constructions
    if ms[0] in ("lenition", "eclipsis"):
        return True, f"An affirmative command is never mutated: '{w.form}' should be '{getattr(w, 'mutbase', None) or w.form}'."
    return True, None

# from verb_rules.py:331 (verbatim)
def check_optative(s, w):
    """(applies, message). A wish that begins the sentence with Go takes the subjunctive: Go dté tú slán, not [Irish BLiMP dev pair 139]"""
    p = s.by_id(1)
    if w.id != 2 or p is None or p.form.lower() != "go" or p.upos not in ("PART", "SCONJ"):
        return False, None
    if w.upos != "VERB" or not getattr(w, "vslots", None) or getattr(w, "vskip", False):
        return False, None
    if "Subj" in tenses(w):
        return True, None
    return True, f"A wish that begins with 'Go' takes the subjunctive, but '{w.form}' is not a subjunctive form."

# from verb_rules.py:343 (verbatim)
def check_analytic_me(s, w):
    """(applies, message). The present tense uses the synthetic form with mé: Folcaim, not Folcann mé."""
    if w.upos != "VERB" or not getattr(w, "vslots", None) or getattr(w, "vskip", False) or "bí" in getattr(w, "vlemmas", frozenset()):
        return False, None
    if not any(x.startswith("PresCont") and x.endswith("Base") for x in w.vslots):
        return False, None
    if not [c for c in s.children(w) if c.deprel.split(":")[0] == "nsubj" and c.form.lower() == "mé"]:
        return False, None
    if any(x.startswith("PresCont") and x.endswith("Sg1") for x in w.vslots):
        return True, None
    sug = getattr(w, "vsg1", [])
    if not sug:
        return False, None
    return True, f"The present tense uses the synthetic form with 'mé': '{sug[0]}', not '{w.form} mé'."

# from verb_rules.py:359 (verbatim)
ECLIPSING = {"go", "nach", "an", "ní", "gur", "ná"}

# from verb_rules.py:361 (verbatim)
NO_SUBJECT_SKIP = {"bí", "éirigh", "tar", "téigh", "tabhair", "ceap", "caith", "féad", "tarlaigh"}    # impersonal and modal verbs

# from verb_rules.py:366 (verbatim)
def check_eclipsis_no_trigger(s, w):
    """(applies, message). A verb is eclipsed only after go, nach, an, ní, gur, ná or a word that ends in -a (a, dá, ina, lena, faoina, cá, mura, muna, sula).
    IDT: 1,201 of 1,206 eclipsed finite verbs follow one of these. Muna gceadaítear ... anois dtiocfaí -> thiocfaí."""
    ms = getattr(w, "mutstate", None)
    if w.upos != "VERB" or not ms or ms[0] != "eclipsis" or not getattr(w, "vslots", None) or getattr(w, "vskip", False):
        return False, None
    prev = s.by_id(w.id - 1)
    if prev is None:
        return False, None
    p = prev.form.lower()
    if p in ECLIPSING or p.endswith(("a", "á")):
        return True, None
    return True, f"'{w.form}' is eclipsed, but '{prev.form}' is not a word that eclipses a verb (go, nach, an, dá, mura, muna, sula, cá, a ...)."

# from verb_rules.py:381 (verbatim)
def check_no_subject(s, w):
    """(applies, message). Irish has no pro-drop for the analytic verb: a sentence-initial finite verb with no subject is an imperative (Abair amach é) or wrong
    (Deir amach é, Buaileann liom níos déanaí). In VSO order the first noun phrase after the verb IS the subject (Leáfaidh an oighear), so only a verb followed by
    an adverb / preposition / accusative pronoun counts. Soft: parse slips and modals."""
    if w.id != 1 or w.upos != "VERB" or w.deprel != "root" or not getattr(w, "vslots", None) or getattr(w, "vskip", False) or len(s.tokens) < 4 or getattr(w, "emph_synth", False):
        return False, None                                     # emph_synth: Táimse, Bímse: the subject is in the ending
    if getattr(w, "vlemmas", frozenset()) & NO_SUBJECT_SKIP:
        return False, None
    sl = [x for x in w.vslots if x not in ("verbalNoun", "verbalAdjective")]
    if not sl or any(x.startswith("Imper") or x.endswith("Auto") for x in sl) or not all(x.endswith("Base") for x in sl):
        return False, None
    if [c for c in s.children(w) if c.deprel.split(":")[0] == "nsubj" and c.form.lower() not in ("é", "í", "iad")]:
        return True, None
    for t in s.tokens[1:]:
        if t.upos in ("ADV", "PART"):
            continue
        if t.upos in ("NOUN", "PROPN", "DET", "NUM") or (t.upos == "PRON" and t.form.lower() in ("sé", "sí", "mé", "tú", "muid", "sinn", "sibh", "siad", "seo", "sin")):
            return True, None                                  # a noun phrase right after the verb: the subject
        break
    return True, f"'{w.form}' needs a subject (Irish does not drop it: {w.form} sé ...), or it should be the imperative."

# from verb_rules.py:403 (verbatim)
SAY_VERBS = {"abair", "ceap", "creid", "síl", "tuig", "mothaigh", "feic", "clois", "cluin", "fiafraigh"}

# from verb_rules.py:406 (verbatim)
def check_say_ni(s, w):
    """(applies, message). After a verb of saying / thinking + its subject the next clause needs go / gur (positive) or nach / nár (negative): [Irish BLiMP dev pair 157],
    not [Irish BLiMP dev pair 157] IDT: 29 correct cases with go/gur/nach/nár, 0 with a bare ní."""
    if w.form.lower() not in ("ní", "níor", "go", "gur", "nach", "nár") or w.id < 3:
        return False, None
    subj, verb = s.by_id(w.id - 1), s.by_id(w.id - 2)
    if verb is None or subj is None or verb.upos != "VERB" or not (getattr(verb, "vlemmas", frozenset()) & SAY_VERBS) or subj.form.lower() not in PRONOUN_PERSON | {"sé": 1, "sí": 1}.keys():
        return False, None
    if w.form.lower() in ("go", "gur", "nach", "nár"):
        return True, None
    return True, f"After '{verb.form} {subj.form}' the next clause needs go / gur (positive) or nach / nár (negative), not '{w.form}': '{verb.form} {subj.form} nach ...'."

# from verb_rules.py:455 (verbatim)
def check_bare_stem_np(s, w):
    """(applies, message). Soft. A clause-initial unlenited bare stem that is also a past form, followed by a noun phrase (Bris na deora leo): it is the imperative, and the
    past tense would be lenited (Bhris). The game knows the tense and can override this; the 13 correct imperatives of this shape in IDT (Cuir na briathra, Clúdaigh an bia)
    are 0.24% of sentences."""
    ms = getattr(w, "mutstate", None)
    if w.upos != "VERB" or not ms or not getattr(w, "vslots", None) or getattr(w, "vskip", False) or ms[0] != "none" or ms[1] not in ("b", "c", "d", "f", "g", "m", "p", "s", "t"):
        return False, None
    sl = [x for x in w.vslots if x not in ("verbalNoun", "verbalAdjective")]
    if not (any(x.startswith("Imper|Sg2") for x in sl) and any(x.startswith("Past|") and x.endswith("Base") for x in sl)):
        return False, None
    if not (w.id == 1 or s.tokens[w.id - 2].form.lower() in ("agus", "nó", "ach", ",")):
        return False, None
    nx = s.by_id(w.id + 1)
    if nx is None or nx.upos not in ("NOUN", "PROPN", "DET", "NUM"):
        return False, None
    return True, (f"'{w.form}' is a bare stem: that is the imperative ('{w.form} ...!'). If you mean the past tense it is lenited: "
                  f"'{(w.form[0] + 'h' + w.form[1:]).capitalize() if w.id == 1 else w.form[0] + 'h' + w.form[1:]} ...'.")

# from verb_rules.py:474 (verbatim)
def check_d_after_particle(s, w):
    """(applies, message). The word right after níor / nár / ar / ní / an / nach / go / gur: d' is dropped there (Ar ullmhaigh, not Ar d'ullmhaigh)."""
    prev = s.by_id(w.id - 1)
    if prev is None or (prev.upos not in ("PART", "SCONJ", "AUX") and prev.form.lower() not in ("sular", "sarar")) or prev.form.lower() not in PAST_PARTICLES | NONPAST_PARTICLES:
        return False, None
    if w.form.lower() in ("d'", "d’"):
        nxt = s.by_id(w.id + 1)
        return True, f"After '{prev.form}' the d' is dropped: {prev.form} {nxt.form if nxt else '...'}, not {prev.form} d'{nxt.form if nxt else '...'}."
    return True, None

# from verb_rules.py:486 (verbatim)
TENSE_NAME = {"PresCont": "present", "Past": "past", "PastCont": "imperfect (past habitual)", "Fut": "future", "Cond": "conditional",
              "Imper": "imperative", "Subj": "subjunctive"}

# from verb_rules.py:488 (verbatim)
PERSON_NAME = {"Base": "analytic (3rd person, or with a pronoun)", "Sg1": "I", "Sg2": "you", "Pl1": "we", "Pl3": "they", "Pl2": "you (pl.)", "Auto": "impersonal"}

# from verb_rules.py:491 (verbatim)
def form_msg(s, w):
    i = w.vinfo
    if i.get("kind") == "harmony" and i.get("why") == "conj":
        return (f"In '{w.form}' the ending '-{i['ending']}' belongs to the 1st conjugation (one-syllable verbs), but the stem '{i['stem']}' has more than one syllable: "
                f"such a verb is 2nd conjugation (-aigh / -igh) and takes the 2nd-conjugation endings.")
    if i.get("kind") == "harmony":
        return (f"Caol le caol, leathan le leathan: in '{w.form}' the stem '{i['stem']}' and the ending '-{i['ending']}' do not match "
                f"(a slender stem takes a slender ending, a broad stem a broad one).")
    if i.get("kind") != "invalid":
        return f"'{w.form}' is not a form of any verb I know."
    t, p = i["slot"]
    sug = " / ".join(i["suggest"][:2])
    return (f"'{w.form}' is not a form of the verb '{i['lemma']}': the ending -{i['ending']} ({TENSE_NAME.get(t, t)}, {PERSON_NAME.get(p, p)}) does not go with this stem."
            + (f" Did you mean '{sug}'?" if sug else ""))

# from verb_rules.py:507 (verbatim)
def particle_msg(s, w):
    return check_particle(s, w)[1]

# from verb_rules.py:511 (verbatim)
def d_prefix_msg(s, w):
    return f"A past, imperfect or conditional verb that begins with a vowel or f takes d': d'{w.form[0].lower() + w.form[1:] if w.form[:1].isupper() else w.form}."

# from verb_rules.py:515 (verbatim)
def pronoun_msg(s, w):
    return check_pronoun(s, w)[1]

# from verb_rules.py:519 (verbatim)
def say_ni_msg(s, w):
    return check_say_ni(s, w)[1]

# from verb_rules.py:523 (verbatim)
def bare_stem_msg(s, w):
    return check_bare_stem_np(s, w)[1]

# from verb_rules.py:527 (verbatim)
def particle_soft_msg(s, w):
    return check_particle_soft(s, w)[1]

# from verb_rules.py:531 (verbatim)
def eclipsis_msg(s, w):
    return check_eclipsis_no_trigger(s, w)[1]

# from verb_rules.py:535 (verbatim)
def no_subject_msg(s, w):
    return check_no_subject(s, w)[1]

# from verb_rules.py:539 (verbatim)
def d_after_msg(s, w):
    return check_d_after_particle(s, w)[1]

# from verb_rules.py:543 (verbatim)
def imperative_msg(s, w):
    return check_imperative_mutation(s, w)[1]

# from verb_rules.py:547 (verbatim)
def optative_msg(s, w):
    return check_optative(s, w)[1]

# from verb_rules.py:551 (verbatim)
def analytic_me_msg(s, w):
    return check_analytic_me(s, w)[1]

# from verb_rules.py:556 (verbatim)
def violations(check, kind=None):
    def find(s):
        out = []
        for w in s.tokens:
            ap, v = check(s, w)
            if ap and v and (kind is None or (isinstance(v, dict) and v.get("kind") == kind)):
                out.append((w, w))
        return out
    return find
