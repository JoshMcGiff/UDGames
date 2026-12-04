"""Shared code moved VERBATIM from the original bank's mutation_rules.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""
import collections
import pathlib
import re


# from mutation_rules.py:31, RELOCATED (the only line not copied verbatim): the table now lives in langs/ga/data/mutation_rules.tsv
RULES_FILE = pathlib.Path(__file__).resolve().parent.parent / "data" / "mutation_rules.tsv"

# from mutation_rules.py:33 (verbatim)
SETS = {"C": set("bcdfgmpst"), "E": set("bcdfgpt"), "V": {"V"}}

# from mutation_rules.py:34 (verbatim)
TARGETS = ("NOUN", "ADJ", "VERB", "PRON", "PROPN")

# from mutation_rules.py:35 (verbatim)
PREP_AN = {"ag", "ar", "as", "chuig", "dar", "faoi", "le", "leis", "ó", "roimh", "thar", "trí", "tríd", "um"}   # prep + an: eclipsis, no t-prefix

# from mutation_rules.py:38 (verbatim)
def parse_sounds(spec):
    if spec in ("", "-", "any"):
        return None
    out = set()
    for part in spec.split("+"):
        base, _, minus = part.partition("-")
        got = set(SETS[base]) if base in SETS else {x for x in base.split(",") if x}
        if minus:
            got -= {x for x in minus.split(",") if x}
        out |= got
    return out

# from mutation_rules.py:51 (verbatim)
def _list(x):
    return None if x in ("", "-") else [v.strip().lower() for v in x.split("|")]

# from mutation_rules.py:55 (verbatim)
class Row:
    def __init__(self, c):
        (self.id, prev2, trig, upos, feats, target, ini, self.expect, self.strength, self.source, self.note, exc) = (c + [""] * 12)[:12]
        self.exceptions = set(_list(exc) or [])
        self.prev2, self.trigger = _list(prev2), _list(trig)
        self.upos = None if upos in ("", "-") else upos.split("|")
        self.feats = {} if feats in ("", "-") else dict(kv.split("=", 1) for kv in feats.split(";"))
        self.target = [t.strip().upper() for t in target.split("|")] if target not in ("", "-") else list(TARGETS)
        self.initial = parse_sounds(ini)

    def matches(self, trig, prev2, w, ini, probe=False):
        """probe=True: True only when the row matches EXCEPT for the autonomous-past exemption (see expected())."""
        if self.trigger and trig.form.lower() not in self.trigger:
            return False
        if self.upos and trig.upos not in self.upos:
            return False
        if any(trig.feats.get(k) != v for k, v in self.feats.items()):
            return False
        if self.prev2 is not None and (prev2 is None or prev2.form.lower() not in self.prev2):
            return False
        if self.exceptions and ((getattr(w, "mutbase", None) or w.form.lower()) in self.exceptions or ("@auto" in self.exceptions and getattr(w, "vauto", False))):
            return False
        if self.exceptions and any(x.startswith("@lemma:") and x[7:] in getattr(w, "vlemmas", frozenset()) for x in self.exceptions):
            return False                                           # @lemma:abair (never mutated after ní), @lemma:faigh (eclipsed after ní in the past, future and conditional)
        ok = ("NOUN" if w.upos == "PROPN" else w.upos) in self.target and (self.initial is None or ini in self.initial)      # a name is read like a noun
        # @auto_past: an autonomous PAST form (tugadh, cuireadh, creideadh; or a form that can be one) is not lenited, but is still never eclipsed
        auto_past = "@auto_past" in self.exceptions and any(x.startswith("Past|") and x.endswith("Auto") for x in getattr(w, "vslots", ()))
        if auto_past:
            return ok if probe else False
        return False if probe else ok

# from mutation_rules.py:87 (verbatim)
def load(path=RULES_FILE):
    rows = []
    for line in pathlib.Path(path).read_text(encoding="utf-8-sig").splitlines():
        if line.strip() and not line.startswith("#") and not line.startswith("id\t"):
            rows.append(Row(line.split("\t")))
    return rows

# from mutation_rules.py:95 (verbatim)
ROWS = load() if RULES_FILE.exists() else []

# from mutation_rules.py:96 (verbatim)
BY_TRIGGER = collections.defaultdict(list)
for _r in ROWS:
    for _t in (_r.trigger or ["*"]):
        BY_TRIGGER[_t].append(_r)
for _lst in BY_TRIGGER.values():
    _lst.sort(key=lambda r: (r.prev2 is None, -len(r.feats)))          # more specific rows first

# from mutation_rules.py:105 (verbatim)
ARTICLE_HARD = {"article.fem_gen", "article.fem_nom.none", "article.masc_gen.none", "article.pl_nom", "article.prep_an.eclipsis", "article.prep_an.vowel"}

# from mutation_rules.py:106 (verbatim)
ARTICLE_OFF = {"article.pl_gen.nmod", "article.pl_gen.vnobj"}            # 71.9% agreement on 185 IDT cases (the nmod tie-breaker is not reliable for the plural): not applied

# from mutation_rules.py:111 (verbatim)
ARTICLE_EXCEPTIONS = {
    "oighear": "user-asserted: 'an oighear' (no t-prefix); BuNaMo lists it as masculine, which predicts 'an t-oighear'. VERIFY (teanglann.ie).",
}

# from mutation_rules.py:117 (verbatim)
def article_expect(art, prev, w, ini, head_upos=None, prev3=None):
    """Expected mutation after the article an / na, from the noun's gender, number and case (BuNaMo profile) and the word before the
    article. Returns (expected, rule id, note) or None. Follows the rules as written: an + noun in the nominative, genitive, plural,
    and the prepositions that make 'an' eclipse."""
    form = art.form.lower()
    prof = getattr(w, "nprof", None) or {}
    if (getattr(w, "mutbase", None) or w.form.lower()) in ARTICLE_EXCEPTIONS:
        return None
    if form == "an" and prev is not None and prev.form.lower() in ("leis", "le") and prev3 is not None and prev3.form.lower() in ("ar", "is", "ba", "arb", "ní", "níl"):
        return None                                                   # ([Irish BLiMP dev pair 285]: 'leis' is the predicate of the copula, an carr is its subject
    if form == "an" and prev is not None and prev.form.lower() == "tríd" and ini in ("b", "c", "f", "g", "p"):
        return "eclipsis", "article.trid_an", "tríd an + eclipsis (tríd an gcoill): IDT 9 of 10 (soft)"
    if form == "an" and prev is not None and prev.form.lower() in PREP_AN:
        if ini in ("b", "c", "f", "g", "p"):
            return "eclipsis|lenition", "article.prep_an.eclipsis", "after ag/ar/as/chuig/faoi/le/ó/roimh/thar/trí/um + an a consonant is eclipsed (lenition is also attested: ar an phobal); not d, t"
        if ini == "V":
            return "none", "article.prep_an.vowel", "after a preposition + an a vowel takes no t-prefix"
        return None
    number, case, gender = prof.get("number"), prof.get("case"), prof.get("gender")
    src = "profile"                                               # how the case was decided: BuNaMo's form, or the parse
    if case is None and number is not None:                       # nominative = genitive in this form (cleití, madra): the PARSE decides
        dep = (getattr(w, "deprel", "") or "").split(":")[0]
        if dep == "nmod" and head_upos != "VERB":                  # a noun that depends directly on a VERB is never a genitive (An oiriúnaíteá an pápa)
            case, src = "gen", "nmod"
        elif dep in ("nsubj", "obj"):
            case = "gen" if head_upos == "NOUN" else ("nom" if head_upos == "VERB" else None)   # the object of a verbal noun is genitive: ag maisiú na dtithe
            src = "vnobj" if case == "gen" else "deprel"
        else:
            case = None
    if form == "an" and number == "sg" and case == "nom" and gender == "masc":
        return ("t-prefix" if ini == "V" else "none"), "article.masc_nom", "an + masculine nominative: t- before a vowel, otherwise no change"
    if form == "an" and number == "sg" and case == "nom" and gender == "fem":
        if ini in ("b", "c", "f", "g", "m", "p"):
            return "lenition", "article.fem_nom", "an + feminine nominative: lenition (not d, t); s + vowel takes t-"
        if ini == "s":
            return "t-prefix", "article.fem_nom.s", "an + feminine s-initial: t-prefix"
        return ("none", "article.fem_nom.none", "an + feminine nominative: d, t, sc, sm, sp, st, l, n, r and vowels do not change") if ini in ("d", "t", "sc", "sm", "sp", "st", "l", "n", "r", "V") else None
    if form == "an" and number == "sg" and case == "gen" and gender == "masc":
        if ini in ("b", "c", "f", "g", "m", "p"):
            return "lenition", "article.masc_gen", "an + masculine genitive: lenition (not d, t); s + vowel takes t-"
        if ini == "s":
            return "t-prefix", "article.masc_gen.s", "an + masculine genitive s-initial: t-prefix"
        return ("none", "article.masc_gen.none", "an + masculine genitive: d, t, vowels do not change") if ini in ("d", "t", "V") else None
    if form == "na" and number == "pl" and case == "nom":
        return ("h-prefix" if ini == "V" else "none"), "article.pl_nom", "na + plural nominative: h- before a vowel, otherwise no change"
    if form == "na" and number == "pl" and case == "gen":
        if ini in ("b", "c", "d", "f", "g", "p", "t", "V"):
            return "eclipsis", f"article.pl_gen.{src}", "na + plural genitive: eclipsis (n- before a vowel)"
        return None
    if form == "na" and number == "sg" and case == "gen" and gender == "fem":
        return ("h-prefix" if ini == "V" else "none"), "article.fem_gen", "na + feminine genitive: h- before a vowel, otherwise no change"
    return None

# from mutation_rules.py:172 (verbatim)
PARTICLE_BEFORE_VERB = {"ní", "níor", "an", "ar", "nach", "nár", "go", "gur", "má", "mura", "muna", "dá", "ná", "cá", "cé", "a", "nuair", "sula", "ó",
                        "mar", "do", "d'", "b'", "n'", "is", "ba", "gan", "chun", "um", "faoi", "le", "i", "de"}

# from mutation_rules.py:174 (verbatim)
SECOND_PERSON = {"tú", "thú", "tusa", "thusa", "sibh", "sibhse"}

# from mutation_rules.py:175 (verbatim)
LENITABLE_CLUSTERS = set("bcdfgmpst")

# from mutation_rules.py:177 (verbatim)
IRREGULAR_UNLENITED = {"dúirt", "fuair", "rinne", "chuala", "deir", "tá", "tugadh", "chonaic"}

# from mutation_rules.py:180 (verbatim)
LENITED_TENSES = {"Past", "PastCont", "Cond"}

# from mutation_rules.py:181 (verbatim)
UNLENITED_PAST_LEMMAS = {"faigh", "abair"}          # their independent past is unlenited: fuair, fuaireamar, dúirt, dúramar

# from mutation_rules.py:184 (verbatim)
def past_verb_expect(s, w):
    """A past-tense, imperfect or conditional verb after no particle is lenited: Choill sé, Bhíomar, agus chaithfinn, Gheobhaimis (not Coill sé, Bíomar ...).
    No judgement when the form is also a present / future / subjunctive form, can be an autonomous PAST form (cluineadh, creideadh: never lenited), is an
    unlenited irregular past (fuair, dúirt), or is also the imperative (the bare stem, -adh, -imis, -idís) without an explicit third-person subject."""
    vs = getattr(w, "vslots", None)
    if w.upos != "VERB" or not vs or getattr(w, "vskip", False):
        return None
    ts = {x.split("|")[0] for x in vs if x not in ("verbalNoun", "verbalAdjective")}
    if not (ts & LENITED_TENSES) or (ts - LENITED_TENSES - {"Imper"}):
        return None
    if any(x.startswith("Past|") and x.endswith("Auto") for x in vs):
        return None
    if "Past" in ts and (getattr(w, "vlemmas", frozenset()) & UNLENITED_PAST_LEMMAS):
        return None
    if getattr(w, "vlemmas", frozenset()) & {"abair"}:
        return None                                            # abair is never lenited, in any tense: dúirt, deirinn, deireadh sé, déarfainn, déarfadh
    state, ini = w.mutstate
    if state not in ("none", "lenition") or ini not in LENITABLE_CLUSTERS or (getattr(w, "mutbase", None) or w.form.lower()) in IRREGULAR_UNLENITED:
        return None
    prev = s.by_id(w.id - 1)
    if prev is not None and prev.form.lower() not in ("ach", "agus", "nó") and (prev.upos in ("PART", "SCONJ", "ADP", "AUX") or prev.form.lower() in PARTICLE_BEFORE_VERB):
        return None                                            # Ach / agus / nó are conjunctions whatever the parser tags them: Ach chaithfinn, not Ach caithfinn
    pron_subj = any(c.deprel.split(":")[0] == "nsubj" and c.form.lower() in ("mé", "sé", "sí", "muid", "sinn", "sibh", "siad") for c in s.children(w))
    if w.feats.get("Mood") == "Imp" and not pron_subj:        # an imperative takes no sé / sí / siad subject: Caith sé tamall, not Chaith ... is wrong whatever the parser's Mood says
        return None
    if any(x.startswith("PastCont") and x.endswith("Base") for x in vs):
        # the 3rd-person imperfect (-adh, -eadh, -íodh) is the same string as the autonomous past: Cluineadh Aoife (unlenited, 'Aoife was heard') or
        # Chluineadh Aoife ('Aoife used to hear'). Only a personal-pronoun subject (sé, sí, sibh) settles it.
        if not any(c.deprel.split(":")[0] == "nsubj" and c.form.lower() in ("mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad") for c in s.children(w)):
            return None
    if "Imper" in ts:
        subj = [c for c in s.children(w) if c.deprel.split(":")[0] == "nsubj"]
        if not subj or any(c.form.lower() in SECOND_PERSON for c in subj):
            return None
    return "lenition", "verb.past_independent", "a past, imperfect or conditional verb is lenited (Choill sé, Bhíomar, chaithfinn; not Coill sé, Bíomar, caithfinn)", "hard"

# from mutation_rules.py:222 (verbatim)
def expected(s, w, include_off=False):
    """(expected state, row id, note, strength) for word w, or None. Needs the annotation from lexicon_retag (w.mutstate, w.nprof)."""
    ms = getattr(w, "mutstate", None)
    if ms is None or w.upos not in TARGETS:
        return None
    if ms[0] == "lenition" and ms[1] in ("sc", "sm", "sp", "st") and w.upos in ("NOUN", "ADJ", "VERB"):
        return "none", "impossible.sC_lenition", "sc, sm, sp, st are never lenited (not shmaoinigh, shcaip)", "hard"
    pv = past_verb_expect(s, w)
    if pv:
        return pv
    t = s.by_id(w.id - 1)
    if t is None or t.upos in ("PUNCT", "SYM", "X"):
        return None
    prev2 = s.by_id(t.id - 1)
    ini = ms[1]
    if t.upos == "DET" and t.form.lower() in ("an", "na") and w.upos == "NOUN":
        head = s.head_of(w)
        r = article_expect(t, prev2, w, ini, head.upos if head else None, s.by_id(prev2.id - 1) if prev2 else None)
        if r and (include_off or r[1] not in ARTICLE_OFF):
            return r[0], r[1], r[2], "off" if r[1] in ARTICLE_OFF else ("hard" if r[1] in ARTICLE_HARD else "soft")
    tform = t.form.lower()
    for row in BY_TRIGGER.get(tform, []) + BY_TRIGGER.get("*", []):
        if row.strength == "off" and not include_off:
            continue
        if row.matches(t, prev2, w, ini, probe=True):
            return "none|lenition", row.id + ".auto_past", "autonomous past forms are not lenited, but eclipsis never follows this particle", "soft"    # 21 of 21 on IDT: too few for hard
        if row.matches(t, prev2, w, ini):
            exp = row.expect
            if exp == "lenition" and tform[-1:] in "dntls" and ini in ("d", "t", "s"):
                exp = "none"                                            # DNTLS
            strength = "soft" if (w.upos == "PROPN" or getattr(w, "mut_ortho", False)) and row.strength == "hard" else row.strength      # read from the spelling: never a hard flag
            return exp, row.id, row.note, strength
    return None

# from mutation_rules.py:257 (verbatim)
FADA = {"se": "sé", "si": "sí", "me": "mé", "tu": "tú"}

# from mutation_rules.py:258 (verbatim)
IMPOSSIBLE2 = re.compile(r"^(?:(?:bh(?!f)|ch|dh|fh|gh|mh|ph|sh|th)[bcdfgjkmpqstvwxz]|n[bcfjklmpqrstvwxz])")      # IDT: 0 + 1 (nteangacha) of 48,000 words: ghcuardach, ncosaint

# from mutation_rules.py:259 (verbatim)
IMPOSSIBLE = re.compile(r"^(?:[lnr]h|(?:bp|mb|gc|nd|dt|ng|bhf)h|ts[cmpt]|jh)", re.I)

# from mutation_rules.py:262 (verbatim)
def orth_violation(w):
    """A word that begins with a mutation Irish never makes: l, n, r are never lenited (lhiostaigh), eclipsis never combines with lenition
    (mbheannaí, gchuafaimid), t- never goes on sc, sm, sp, st (tscriorrfaidh). 1 of 48,167 NOUN/ADJ/VERB tokens in IDT (the acronym NH)."""
    if w.form in FADA and w.upos not in ("PUNCT", "NUM", "SYM"):
        return w.form                                          # se, si, me, tu: the pronoun without its fada (4 tokens in IDT, all typos)
    if w.upos not in ("NOUN", "ADJ", "VERB", "PROPN") or not w.form.isalpha() or w.form.isupper():
        return None                                            # names included: IDT has 0 of 5,000+ proper names that begin with an impossible mutation (A Jhennie)
    m = IMPOSSIBLE.match(w.form)
    if m:
        return m.group(0)
    if w.upos in ("NOUN", "ADJ", "VERB"):                      # not names: Nkosi, Khan
        m2 = IMPOSSIBLE2.match(w.form.lower())
        return m2.group(0) if m2 else None
    return None

# from mutation_rules.py:278 (verbatim)
def orth_msg(w):
    g = orth_violation(w).lower()
    if g in FADA:
        return f"'{w.form}' needs a fada: {FADA[g]}."
    if len(g) == 2 and g[0] == "n" or (len(g) == 3 and g[1] == "h"):
        return (f"'{w.form}' is not possible: n only goes before d, g or a vowel (nd, ng, n-)." if g[0] == "n" else f"'{w.form}' is not possible: lenition ('{g[:2]}') is followed by a vowel or l, n, r, not '{g[2]}'.")
    what = ("l, n and r are never lenited" if g[0] in "lnr" else "eclipsis and lenition are never combined" if g[1:] == "h" or g.endswith("h") and g != "jh"
            else "t- is never added to sc, sm, sp, st" if g.startswith("ts") else "j is not lenited")
    return f"'{w.form}' is not possible: {what}."

# from mutation_rules.py:289 (verbatim)
def pairs(s, hard):
    """(trigger, word) pairs where a rule applies, for the rule bank."""
    out = []
    for w in s.tokens:
        e = expected(s, w)
        if not e or (e[3] == "hard") != hard:
            continue
        t = s.by_id(w.id - 1)
        if t is None and e[1].startswith(("verb.", "impossible")):      # rules that need no trigger word: the word stands in for it
            t = w
        if t is not None:
            out.append((t, w))
    return out

# from mutation_rules.py:304 (verbatim)
def holds(s, inst):
    return inst[1].mutstate[0] in expected(s, inst[1])[0].split("|")

# from mutation_rules.py:308 (verbatim)
TEXT = {"lenition": "is lenited (séimhiú)", "eclipsis": "is eclipsed (urú)", "h-prefix": "takes an h before a vowel",
        "t-prefix": "takes a t before the word", "none": "takes no mutation"}

# from mutation_rules.py:312 (verbatim)
def _text(exp):
    return " or ".join(TEXT[e] for e in exp.split("|"))

# from mutation_rules.py:316 (verbatim)
def explain(s, inst):
    t, w = inst
    exp, rid, note, _ = expected(s, w)
    if rid.startswith(("impossible", "verb.")):
        return f"'{w.form}': {note}.  [{rid}]"
    prev2 = s.by_id(t.id - 1)
    ctx = f"{prev2.form} {t.form}" if (prev2 and rid.startswith("article.prep_an")) else t.form
    found = "no mutation" if w.mutstate[0] == "none" else w.mutstate[0]
    return f"After '{ctx}' a word beginning with '{w.mutstate[1]}' normally {_text(exp)}. '{w.form}' shows {found}.  [{rid}: {note}]"
