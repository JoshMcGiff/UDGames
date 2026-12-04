"""Shared code moved VERBATIM from the original bank's case_rules.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""


# from case_rules.py:22 (verbatim)
LENITABLE = set("bcdfgmpst")

# from case_rules.py:23 (verbatim)
NUMERALS = {"dhá", "dá", "trí", "ceithre", "cúig", "sé", "seacht", "ocht", "naoi", "deich", "beirt", "triúr", "ceathrar", "cúigear", "seisear", "seachtar", "ochtar", "naonúr",
            "deichniúr", "cúpla", "fiche", "tríocha", "daichead", "caoga"}

# from case_rules.py:25 (verbatim)
NONATTRIB = ("xcomp", "advcl", "ccomp", "conj", "parataxis", "root", "cop", "csubj", "acl")

# from case_rules.py:28 (verbatim)
def _ms(t):
    return getattr(t, "mutstate", None)

# from case_rules.py:32 (verbatim)
def _base(t):
    m = _mut(t)
    return m[2] if m and len(m) > 2 else t.form

# from case_rules.py:37 (verbatim except 1 RELINKED import: the pack's copy of the module)
def _mut(t):
    """the mutation of a word: BuNaMo's reading, else the spelling (an unknown word such as bhriosca, n-uathúil, mhórga)"""
    m = getattr(t, "mutstate", None)
    if m:
        return m
    if t is None or not t.form.replace("-", "").isalpha():
        return None
    import ga_helpers.morph as MO  # RELINKED (was: import morph as MO)
    kind, init, base = MO.ortho_mutation(t.form)
    return (kind, "V" if init and init in "aeiouáéíóú" else init, base)

# from case_rules.py:49 (verbatim)
def _fragment(s):
    """a noun-phrase fragment (no verb, no copula): a parser may label an adjective root / xcomp or attach it to the wrong noun, so adjacency is used instead of the dependency labels"""
    return not any(t.upos in ("VERB", "AUX") for t in s.tokens)

# from case_rules.py:54 (verbatim)
def _at(s, i):
    return s.by_id(i) if i >= 1 else None

# from case_rules.py:58 (verbatim)
def _lc(t):
    return t.form.lower() if t is not None else ""

# from case_rules.py:63 (verbatim)
def _attributive(s, n, need_slots=True, allow_va=False):
    a = _at(s, n.id + 1)
    if n.upos != "NOUN" or a is None or not (a.upos == "ADJ" or (a.upos == "NOUN" and getattr(a, "adjslots", None) and _fragment(s))) or getattr(n, "isvn", False) or (getattr(a, "isva", False) and not (allow_va and getattr(a, "isadj", False))):
        return None                                              # a fragment: the parser may tag an adjective as a noun ([Irish BLiMP dev pair 295])
    if a.deprel.split(":")[0] in NONATTRIB and not _fragment(s):
        return None
    if need_slots and not getattr(a, "adjslots", None):
        return None
    return a

# from case_rules.py:74 (verbatim)
INTENSIFIER_NOUNS = {"lán", "leath", "mí", "sár", "sean", "droch", "dea", "ard", "príomh", "comh", "il", "fíor", "buan", "bun", "lag", "neamh", "ró"}      # lán fhoghlamtha: a prefix the treebank writes as a word, not a noun with an adjective

# from case_rules.py:248 (verbatim)
GEN_PREP = [("de", "bharr"), ("le", "linn"), ("i", "rith"), ("ar", "feadh"), ("os", "comhair"), ("i", "measc"), ("faoi", "choinne"), ("ar", "son"), ("i", "ndiaidh"), ("ar", "fud"), ("i", "lár"),
            ("os", "cionn"), ("le", "haghaidh"), ("ag", "deireadh"), ("trasna",), ("timpeall",), ("ar", "mhaithe"), ("i", "gcóir"), ("sa", "chomhair"), ("ar", "bhonn"), ("i", "dtaobh")]

# from case_rules.py:327 (verbatim)
PERSON_NOUNS = {"cailín", "páiste", "leanbh", "duine", "cara", "comharsa", "baintreach", "stail", "cat", "madra", "capall", "éan", "muc", "caora", "buachaill", "iníon", "mac", "bean", "fear",
                "dochtúir", "múinteoir", "sagart", "garda", "peileadóir", "cuid"}          # natural gender can override the grammatical one (Is cailín í sin); cuid: is cuid é de ...

# from case_rules.py:329 (verbatim)
COPULAS = ("is", "ba", "ní", "níor", "nach", "nár")

# from case_rules.py:332 (verbatim)
def _sg_nom(n):
    sl = getattr(n, "nslots", frozenset())
    if not sl:
        return n.upos == "NOUN" and _gender_by_ending(n.form) is not None      # unknown to BuNaMo: judged by its ending
    return "sgNom" in sl and "plNom" not in sl                   # siopa: nominative = genitive, still a singular nominative; fir / báid (also plural) are left out

# from case_rules.py:339 (verbatim)
MASC_ENDINGS = ("éal", "éar", "án", "as", "ar", "eoir", "óir", "éir", "aí")        # textbook: all nouns ending in as, án, ar, éal, éar are masculine; agentive -(e)óir, -éir, -(a)í

# from case_rules.py:340 (verbatim)
FEM_ENDINGS = ("eog", "óg", "áil", "ilt", "int", "áid", "óid", "aois")

# from case_rules.py:343 (verbatim)
def _gender_by_ending(form):
    w = form.lower()
    if w.endswith(FEM_ENDINGS):
        return "fem"
    if w.endswith(MASC_ENDINGS):
        return "masc"
    return None

# from case_rules.py:352 (verbatim)
def _gender(n):
    g = (n.nprof or {}).get("gender") if getattr(n, "nprof", None) else None
    if g:
        return g
    if not getattr(n, "nslots", None) and n.upos == "NOUN" and n.form.isalpha():
        return _gender_by_ending(n.form)                         # a noun BuNaMo does not have: the textbook's endings (cinéal: -éal is masculine)
    return None

# from case_rules.py:361 (verbatim)
def _agent_noun(n):
    """an agent noun (scríbhneoir, múinteoir, dochtúir, siúinéir, oibrí) names a person of either sex: the pronoun follows the person"""
    return n.form.lower().endswith(("eoir", "óir", "úir", "éir", "aire", "oir", "ire", "irí"))

# from case_rules.py:366 (verbatim)
def pronoun_gender_pairs(s):
    out = []
    for t in s.tokens:
        a, b, c3 = _at(s, t.id + 1), _at(s, t.id + 2), _at(s, t.id + 3)
        if _lc(t) in COPULAS and a is not None and a.upos == "NOUN" and _sg_nom(a) and _gender(a) and _lc(a) not in PERSON_NOUNS and not _agent_noun(a):
            j = a.id + 1
            m = _at(s, j)
            if m is not None and _lc(m) not in ("é", "í", "iad", "sin", "seo") and ((m.upos == "NOUN" and m.deprel.startswith("nmod")) or getattr(m, "isvn", False) or m.upos == "VERB"):    # [Irish BLiMP dev pair 163] / [Irish BLiMP dev pair 164]: the pronoun agrees with the HEAD noun
                j += 1
            p = _at(s, j)
            if p is not None and _lc(p) in ("é", "í"):
                out.append((a, p, _gender(a)))                   # Is siopa é sin / Ba fhótaisintéis í sin
        if (_lc(t) in COPULAS + ("sin", "seo", "shin", "sheo") and a is not None and b is not None and c3 is not None and _lc(a) in ("é", "í") and _lc(b) == "an" and c3.upos == "NOUN"
                and _sg_nom(c3) and _gender(c3) and _lc(c3) not in PERSON_NOUNS and not _agent_noun(c3)):
            out.append((c3, a, _gender(c3)))                     # [Irish BLiMP dev pair 166] / [Irish BLiMP dev pair 161]
    return out
