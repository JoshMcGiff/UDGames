"""Shared code moved VERBATIM from the original bank's morph.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""
import collections
import re


# from morph.py:21 (verbatim)
VOWELS = "aeiouáéíóú"

# from morph.py:22 (verbatim)
SLENDER = set("eiéí")

# from morph.py:23 (verbatim)
ECL = {"bhf": "f", "mb": "b", "gc": "c", "nd": "d", "ng": "g", "bp": "p", "dt": "t"}

# from morph.py:24 (verbatim)
LENIT = "bcdfgmpst"

# from morph.py:27 (verbatim)
def nuclei(w):
    """Syllable nuclei: runs of vowel letters (ceann = 1, bail = 1, oiriúnaigh = 3)."""
    return len(re.findall(r"[aeiouáéíóú]+", w.lower()))

# from morph.py:32 (verbatim)
def last_vowel(x):
    return next((c for c in reversed(x.lower()) if c in VOWELS), None)

# from morph.py:36 (verbatim)
def first_vowel(x):
    return next((c for c in x.lower() if c in VOWELS), None)

# from morph.py:40 (verbatim)
def long_vowel_end(stem):
    """A stem may legitimately end in a vowel only when it is a long (accented) one or eo: athchrú-igh, cnaí-gh, díreo-igh. A plain a/e/i/o/u at the end is a mis-split
    (glane + ann): it steals the vowel of the wrong ending."""
    return bool(stem) and (stem[-1] in "áéíóú" or stem.endswith("eo"))

# from morph.py:46 (verbatim)
def harmony_ok(stem, ending):
    """Caol le caol: it is about the CONSONANT at the end of the stem, so a stem that ends in a vowel (athchrú-igh, cnaí-gh, díreo-igh) is not judged."""
    if not stem or long_vowel_end(stem):
        return True
    a, b = last_vowel(stem), first_vowel(ending)
    return a is None or b is None or ((a in SLENDER) == (b in SLENDER))

# from morph.py:54 (verbatim)
def cluster(w):
    if not w:
        return None
    if w[0] in VOWELS:
        return "V"
    if w[0] == "s" and len(w) > 1 and w[1] in "cmpt":
        return "s" + w[1]
    return w[0]

# from morph.py:64 (verbatim)
def ortho_mutation(form):
    """(state, first sound of the base, base form) read from the spelling alone."""
    f = form.lower()
    if len(f) > 2 and f[1] == "h" and f[0] in LENIT and f[2] in VOWELS + "lnr":
        b = f[0] + f[2:]
        return "lenition", cluster(b), b
    for pre, base in ECL.items():
        if f.startswith(pre) and len(f) > len(pre) and f[len(pre)] in VOWELS + "lnr":
            b = base + f[len(pre):]
            return "eclipsis", cluster(b), b
    if f.startswith("n-") and len(f) > 2 and f[2] in VOWELS:
        return "eclipsis", "V", f[2:]
    if f.startswith("t-") and len(f) > 2 and f[2] in "s":
        return "t-prefix", cluster(f[2:]), f[2:]
    if len(f) > 2 and f[0] == "h" and f[1] in VOWELS:
        return "h-prefix", "V", f[1:]
    return "none", cluster(f), f

# from morph.py:83 (verbatim)
class Morph:
    def __init__(self, entries, irregular=frozenset(), min_count=25):
        full = collections.defaultdict(collections.Counter)
        conj = collections.defaultdict(collections.Counter)
        for e in entries:
            if e["pos"] != "verb" or e["lemma"] in irregular:
                continue
            L = e["lemma"]
            if L.endswith("aigh") or L.endswith("igh"):
                c, stem = 2, L[:-4] if L.endswith("aigh") else L[:-3]
            elif nuclei(L) <= 1 or L.endswith("áil"):
                c, stem = 1, L
            else:
                continue                                        # syncopating and other multi-syllable verbs: not used for the table
            if stem and stem[-1] in VOWELS:
                continue                                        # vowel-stem families (athchrú-igh, athshaothra-igh, díreo-igh) borrow 1st-conjugation endings and blur the table
            for slot, form, _ in e["forms"]:
                if slot in ("verbalNoun", "verbalAdjective") or not form.startswith(stem) or not 1 <= len(form) - len(stem) <= 9:
                    continue
                end = form[len(stem):]
                full[end][slot] += 1
                conj[end][c] += 1
        self.info = {}
        for end, sc in full.items():
            n = sum(sc.values())
            if n < min_count or first_vowel(end) is None:         # an ending without a vowel (dh) would let a form steal a vowel from its own ending
                continue
            slots = frozenset(s for s, k in sc.items() if k >= 3 and k / n >= 0.05)
            cc = conj[end]
            top, share = cc.most_common(1)[0][0], max(cc.values()) / sum(cc.values())
            self.info[end] = {"slots": slots, "conj": top if share >= 0.8 else None, "n": n}
        self.ends = sorted(self.info, key=lambda x: -len(x))

    @staticmethod
    def stems(lemma):
        """[(stem, conjugation)] of a regular lemma: ceannaigh -> ceann (2), bailigh -> bail (2), glan -> glan (1), sábháil -> sábháil / sábhál (1). [] if the lemma is
        multi-syllable and does not end in -aigh / -igh / -áil (syncopating verbs: not generated)."""
        L = lemma.lower()
        if L.endswith("aigh"):
            return [(L[:-4], 2)]
        if L.endswith("igh"):
            return [(L[:-3], 2)]
        if L.endswith("áil"):
            return [(L, 1), (L[:-3] + "ál", 1)]
        if nuclei(L) <= 1:
            return [(L, 1)]
        return []

    def generate(self, lemma, tenses, auto=False):
        """Every form of a REGULAR lemma in the given tense(s), for every person (and the impersonal forms if auto): the stem + each ending of that conjugation that agrees with the stem."""
        out = set()
        for stem, c in self.stems(lemma):
            if c == 1 and not auto and ({"Past", "Imper"} & set(tenses)):
                out.add(stem)                                   # the bare stem: imperative 2sg, and the past of a 1st-conjugation verb
            for end, inf in self.info.items():
                if inf["conj"] not in (None, c):
                    continue
                if not any(s.split("|")[0] in tenses and (s.endswith("Auto") == auto) for s in inf["slots"]):
                    continue
                if harmony_ok(stem, end):
                    out.add(stem + end)
        return out

    def analyse(self, base):
        """{'stem','ending','slots','conj'} for the longest ending that agrees with the stem; or {'violation': 'harmony'|'conj', 'stem','ending'} if every reading breaks a rule;
        or None if no ending of the table fits."""
        cons, vowel = [], []
        for end in self.ends:
            if len(base) - len(end) >= 2 and base.endswith(end):
                stem = base[:-len(end)]
                if not any(c in VOWELS for c in stem):
                    continue
                inf = self.info[end]
                h = harmony_ok(stem, end)
                c = True if inf["conj"] != 1 else (nuclei(stem) <= 1 or stem.endswith(("ál", "áil")) or long_vowel_end(stem))
                (vowel if stem[-1] in VOWELS and not long_vowel_end(stem) is False and stem[-1] in VOWELS else cons).append((stem, end, inf, h, c))
        # Judge a form on a split whose stem ends in a CONSONANT (caol / leathan is about that consonant). A split whose stem ends in a vowel is only a last resort: it is how
        # a form with a wrong ending (glane + ann, from glaneann) would otherwise be read as valid.
        for group in (cons, vowel):
            good = [x for x in group if x[3] and x[4]]
            if good:
                stem, end, inf, _, _ = good[0]
                return {"stem": stem, "ending": end, "slots": inf["slots"], "conj": inf["conj"]}
            if group:
                stem, end, inf, h, c = group[0]
                return {"violation": "harmony" if not h else "conj", "stem": stem, "ending": end, "conj": inf["conj"]}
        return None
