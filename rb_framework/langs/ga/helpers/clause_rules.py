"""Shared code moved VERBATIM from the original bank's clause_rules.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""


# from clause_rules.py:23 (verbatim)
LENITABLE = set("bcdfgmpst")

# from clause_rules.py:24 (verbatim)
TEMP = {"anois", "inné", "inniu", "amárach", "anocht", "aréir", "anuraidh"}

# from clause_rules.py:25 (verbatim)
PRON_SUBJ = {"mé", "tú", "sé", "sí", "muid", "sibh", "siad", "mise", "tusa", "seisean", "sise", "muidne", "sibhse", "siadsan", "sinn"}

# from clause_rules.py:26 (verbatim)
PLACE = {"ann", "anseo", "ansin", "abhaile", "amach", "isteach", "suas", "síos", "thuas", "thíos", "amuigh", "istigh", "ansiúd"}

# from clause_rules.py:27 (verbatim)
THIRD = {"sé", "sí", "siad", "é", "í", "iad"}

# from clause_rules.py:28 (verbatim)
CAUSAL = (("toisc",), ("de", "bharr"), ("ó", "tharla"), ("os", "rud", "é"))

# from clause_rules.py:31 (verbatim)
def _at(s, i):
    return s.by_id(i) if i >= 1 else None

# from clause_rules.py:35 (verbatim)
def _lc(t):
    return t.form.lower() if t is not None else ""

# from clause_rules.py:40 (verbatim)
def inf_a_pairs(s):
    out = []
    for a in s.tokens:
        if _lc(a) == "a" and a.upos == "PART":
            w = _at(s, a.id + 1)
            if w is None or not (getattr(w, "isvn", False) or getattr(w, "lenvn", False)):
                continue
            if getattr(w, "lenvn", False) and not getattr(w, "isvn", False):          # beith: not a word, but its lenited form (bheith) is a verbal noun: still unlenited
                out.append((a, w))
                continue
            if not w.mutstate or w.mutstate[1] not in LENITABLE:
                continue
            if w.upos == "VERB" and any(x.endswith("Auto") for x in getattr(w, "aslots", ())):
                continue                                         # a + an autonomous past (a ceapadh): not a verbal noun here
            out.append((a, w))
    return out

# from clause_rules.py:69 (verbatim)
def agus_pairs(s):
    out = []
    for t in s.tokens:
        if _lc(t) == "agus":
            p, n = _at(s, t.id + 1), _at(s, t.id + 2)
            if p is not None and n is not None and _lc(p) in THIRD and n.upos in ("ADP", "ADJ"):
                out.append((t, p))
    return out

# from clause_rules.py:79 (verbatim)
def agus_ok(s, i):
    return _lc(i[1]) in {"é", "í", "iad"}

# from clause_rules.py:83 (verbatim)
def agus_msg(s, i):
    fix = {"sé": "é", "sí": "í", "siad": "iad"}.get(_lc(i[1]), _lc(i[1]))
    return f"A hint, not an error: in a clause with no tensed verb (agus é ag marcaíocht) the standard pronoun is é / í / iad, not '{i[1].form}': 'agus {fix} ...'. ('agus {i[1].form} ag ...' is heard in casual speech.)"

# from clause_rules.py:89 (verbatim)
def neg_h_pairs(s):
    out = []
    for t in s.tokens:
        if _lc(t) == "ní":                                       # IDT: ní hé 13 of 13; but nach é (Nach é é a bhí ann?) and ná iad ('than') occur without h, so only ní
            p = _at(s, t.id + 1)
            if p is not None and _lc(p) in {"é", "í", "iad", "hé", "hí", "hiad"}:
                out.append((t, p))
    return out

# from clause_rules.py:99 (verbatim)
def neg_h_ok(s, i):
    return _lc(i[1]).startswith("h")

# from clause_rules.py:103 (verbatim)
def neg_h_msg(s, i):
    return f"After the negative copula '{i[0].form}' the pronoun takes an h-prefix: '{i[0].form} h{_lc(i[1])}'."

# from clause_rules.py:126 (verbatim)
def ag_vn_pairs(s):
    out = []
    for p in s.tokens:
        if _lc(p) in ("ag", "á") and p.upos == "ADP":
            w = _at(s, p.id + 1)
            if w is None or w.upos == "PROPN" or (w.form[:1].isupper() and w.id > 1):
                continue
            if getattr(w, "isvn", False) or getattr(w, "barevn", frozenset()):
                out.append((p, w))
    return out

# from clause_rules.py:150 (verbatim)
def temporal_pairs(s):
    out = []
    for v in s.tokens:
        if v.upos != "VERB":
            continue                                             # bí is included: IDT has no case of  bí + pronoun + time adverb + place  (the táimid anois ag cases have no pronoun)
        p = _at(s, v.id + 1)
        if p is None or _lc(p) not in PRON_SUBJ:
            continue
        a, b = _at(s, v.id + 2), _at(s, v.id + 3)
        if a is not None and b is not None and _lc(a) in TEMP and (_lc(b) in PLACE or b.upos == "ADP"):
            out.append((v, a, False))
        if a is not None and (_lc(a) in PLACE or a.upos == "ADP") and any(_lc(z) in TEMP for z in s.tokens[v.id + 1:v.id + 6]):
            out.append((v, a, True))
    return out

# from clause_rules.py:175 (verbatim)
def reltemp_pairs(s):
    out = []
    for n in s.tokens:
        a, b = _at(s, n.id + 1), _at(s, n.id + 2)
        c = _at(s, n.id + 3)
        if n.upos == "NOUN" and a is not None and b is not None and _lc(a) in TEMP and _lc(b) == "a" and b.upos == "PART" and c is not None and c.upos == "VERB":
            out.append((n, a, False))
        if n.upos == "NOUN" and a is not None and _lc(a) == "a" and a.upos == "PART" and b is not None and b.upos == "VERB" and any(_lc(z) in TEMP for z in s.tokens[b.id:b.id + 4]):
            out.append((n, a, True))
    return out

# from clause_rules.py:192 (verbatim)
def causal_pairs(s):
    out = []
    low = [_lc(t) for t in s.tokens]
    for ph in CAUSAL:
        n = len(ph)
        for k in range(len(low) - n):
            if tuple(low[k:k + n]) == ph:
                nxt = s.tokens[k + n]
                out.append((s.tokens[k], nxt))
    return out

# from clause_rules.py:215 (verbatim)
PERSON_ENDINGS = {"Sg1", "Pl1", "Sg2", "Pl2", "Pl3"}

# from clause_rules.py:219 (verbatim)
def vslot_pairs(s):
    """A word with verb readings that is tagged NOUN directly after an / na, or as a subject / object. Fine if BuNaMo also knows it as a noun or adjective (an bord, an cuir);
    wrong if it is ONLY a verb form (an léigh sin, go dtiocfaidh feabhsaigh orm)."""
    out = []
    for t in s.tokens:
        if t.upos != "NOUN" or not t.form.isalpha() or (t.form[:1].isupper() and t.id > 1) or not getattr(t, "aslots", None):
            continue
        if getattr(t, "isvn", False) or getattr(t, "isva", False):
            continue
        if any(x.split("|")[0] != "Imper" and x.split("|")[-1] in PERSON_ENDINGS for x in t.aslots):
            continue                                             # fheicim, chonaic mé ...: a finite verb with its own person ending is not a noun misused; a parser tag error
        p = _at(s, t.id - 1)
        if _lc(p) in ("an", "na") or t.deprel.split(":")[0] in ("nsubj", "obj"):
            out.append((t,))
    return out

# from clause_rules.py:257 (verbatim)
def toisc_a_pairs(s):
    out = []
    for t in s.tokens:
        if _lc(t) == "toisc":
            a, w = _at(s, t.id + 1), _at(s, t.id + 2)
            if a is not None and w is not None and _lc(a) == "a":
                out.append((t, w))
    return out

# from clause_rules.py:277 (verbatim)
def comp_pairs(s):
    out = []
    for t in s.tokens:
        if _lc(t) == "go":
            n = _at(s, t.id + 1)
            if n is not None:
                out.append((t, n))
    return out

# from clause_rules.py:287 (verbatim)
def comp_ok(s, i):
    return _lc(i[1]) not in ("nach", "nár", "gur")

# from clause_rules.py:296 (verbatim)
def two_finite_pairs(s):
    out = []
    for a in s.tokens:
        b = _at(s, a.id + 1)
        p = _at(s, a.id - 1)
        if (b is not None and a.upos == "VERB" and b.upos == "VERB" and getattr(a, "vslots", None) and getattr(b, "vslots", None) and not getattr(a, "isvn", False) and not getattr(b, "isvn", False)
                and not b.form[:1].isupper() and _lc(a) not in ("is", "ba", "ní") and _lc(p) not in ("a", "is") and _lc(b) not in ("atá", "ata")):
            out.append((a, b))
    return out

# from clause_rules.py:340 (verbatim)
PREP_PRON = {"leis", "liom", "leat", "léi", "linn", "libh", "leo", "dó", "di", "dom", "duit", "dúinn", "daoibh", "dóibh", "aige", "aici", "agam", "agat", "againn", "agaibh", "acu"}

# from clause_rules.py:341 (verbatim)
ECLIPSABLE = set("bcdfgpt")

# from clause_rules.py:344 (verbatim)
def prep_pron_pairs(s):
    out = []
    for p in s.tokens:
        if _lc(p) in PREP_PRON:
            w = _at(s, p.id + 1)
            if w is not None and w.upos in ("NOUN", "ADJ", "PROPN", "DET") and w.mutstate and w.mutstate[1] in ECLIPSABLE:
                out.append((p, w))
    return out

# from clause_rules.py:358 (verbatim)
def prep_pron_msg(s, i):
    return f"A prepositional pronoun ('{i[0].form}') does not eclipse the next word: '{i[0].form} {i[1].mutstate[2] if len(i[1].mutstate) > 2 else i[1].form}'."

# from clause_rules.py:363 (verbatim)
def va_masc_pairs(s):
    out = []
    for d in s.tokens:
        n, w = _at(s, d.id + 1), _at(s, d.id + 2)
        if (_lc(d) == "an" and d.upos == "DET" and n is not None and w is not None and n.upos == "NOUN" and getattr(n, "nprof", None)
                and n.nprof.get("gender") == "masc" and n.nprof.get("nom_number") == "sg" and n.mutstate and n.mutstate[0] in ("none", "t-prefix")
                and w.upos in ("NOUN", "ADJ") and getattr(w, "isva", False) and not getattr(w, "isadj", False) and w.mutstate and w.mutstate[1] in LENITABLE):
            out.append((n, w))
    return out

# from clause_rules.py:383 (verbatim)
def dep_form_pairs(s):
    """Relative a + a verb form that exists ONLY as a dependent form (faca, ndearna, fuil, raibh ...): it is eclipsed (a bhfaca, a bhfuil). The lenited form (a fhaca) is wrong:
    the lenited verb after a is the INDEPENDENT form (a chonaic).  IDT: 92 of 92 eclipsed."""
    out = []
    for p in s.tokens:
        w = _at(s, p.id + 1)
        if _lc(p) == "a" and p.upos == "PART" and w is not None and w.upos == "VERB" and getattr(w, "vslots", None) and w.mutstate and w.mutstate[1] in "bcdfgpt":
            tense = [x for x in w.vslots if x.split("|")[0] in ("Past", "Pres", "PresCont", "Fut", "Cond")]
            if tense and all("|Dep|" in x for x in tense) and not any("|Indep|" in x for x in w.vslots):
                out.append((p, w))
    return out

# from clause_rules.py:427 (verbatim)
WH = {"cé", "cad", "cathain", "conas", "cá", "cén"}

# from clause_rules.py:428 (verbatim)
WH_SKIP = {"é", "hé", "hí", "hiad", "mhéid", "mhéad", "méid", "acu", "thú", "sibh", "muid", "sinn"}

# from clause_rules.py:429 (verbatim)
COPULA = {"is", "ba", "ní", "nach", "níl", "an", "ar", "nár", "gurb", "ab", "níorbh", "arbh"}

# from clause_rules.py:430 (verbatim)
PUNCT_FORMS = {",", ".", "?", "!", ";", ":"}

# from clause_rules.py:433 (verbatim)
def wh_pairs(s):
    out = []
    T = s.tokens
    for i, t in enumerate(T):
        if _lc(t) in WH and (i == 0 or T[i - 1].form in PUNCT_FORMS or _lc(T[i - 1]) in ("agus", "ach", "nó")):
            j = i + 1
            while j < len(T) and T[j].form not in PUNCT_FORMS:
                j += 1
            out.append((t, T[i + 1:j]))
    return out

# from clause_rules.py:445 (verbatim)
def wh_ok(s, i):
    span = i[1]
    if len(span) <= 1 or _lc(span[0]) in WH_SKIP:
        return True                                              # elliptical (Cén fáth?), cad é, cé hé, cé mhéad
    return any(x.upos in ("VERB", "AUX") or _lc(x) in COPULA or getattr(x, "vslots", None) or getattr(x, "isvn", False) for x in span)

# from clause_rules.py:457 (verbatim)
NEGATIVES = {"ní", "níor", "níl", "nach", "nár", "gan"}

# from clause_rules.py:460 (verbatim)
def na_pairs(s):
    out = []
    for t in s.tokens:
        if _lc(t) == "ná":
            v = _at(s, t.id + 1)
            if v is not None and v.upos == "VERB" and getattr(v, "vslots", None):
                out.append((t, v))
    return out

# from clause_rules.py:470 (verbatim)
def na_ok(s, i):
    t, v = i
    tenses = {x.split("|")[0] for x in v.vslots}
    return bool(tenses & {"Imper", "Subj"}) or any(_lc(x) in NEGATIVES for x in s.tokens[:t.id - 1])   # Ná déan sin; Ná raibh maith agat (a negative wish takes the subjunctive); Ní dúirt sé ná rinne sé (nor)

# from clause_rules.py:481 (verbatim)
LE_FORMS = {"liom", "leat", "leis", "léi", "linn", "libh", "leo"}

# from clause_rules.py:482 (verbatim)
LE_IDIOMS = {"maith", "mhaith", "fearr", "fheárr", "breá", "bhreá", "fuath", "fhuath", "cuimhin", "gcuimhin", "ait", "mian", "mhian"}

# from clause_rules.py:485 (verbatim)
def maith_le_pairs(s):
    out = []
    for t in s.tokens:
        a = _at(s, t.id + 1)
        if _lc(t) in ("is", "ba", "ní", "níor", "an", "nach", "nár") and a is not None and _lc(a) in LE_IDIOMS:
            b = _at(s, a.id + 1)
            if b is None:
                continue
            if _lc(b) in LE_FORMS:
                out.append((t, a, b, True))
            elif _lc(b) in ("é", "í", "iad", "sin", "seo") and any(_lc(x) in LE_FORMS for x in s.tokens[b.id:b.id + 2]):
                out.append((t, a, b, False))
    return out

# from clause_rules.py:511 (verbatim)
SUBJ_PRON = {"mé", "tú", "sé", "sí", "muid", "sibh", "siad"}

# from clause_rules.py:515 (verbatim)
TIME_NOUNS = {"am", "lá", "oíche", "maidin", "tráthnóna", "meán", "uair", "ceathrú", "seachtain", "mí", "bliain", "tráth", "ráithe", "tús", "deireadh", "dorchadas", "solas", "fuacht", "teas", "geimhreadh", "samhradh", "fómhar", "earrach", "Domhnach"}      # Tá sé am lóin, Tá sé lá: time and weather, not classification

# from clause_rules.py:518 (verbatim)
def bi_noun_pairs(s):
    out = []
    for v in s.tokens:
        p, n = _at(s, v.id + 1), _at(s, v.id + 2)
        j = v.id + 3
        while _at(s, j) is not None and _at(s, j).upos == "NOUN" and _at(s, j).form not in PUNCT_FORMS and j < v.id + 5:
            j += 1                                               # [Irish BLiMP dev pair 323]: the predicate noun may carry a genitive / adjective modifier
        e = _at(s, j)
        if (v.upos == "VERB" and "bí" in (getattr(v, "vlemmas", ()) or ()) and p is not None and n is not None and _lc(p) in SUBJ_PRON and n.upos == "NOUN"
                and not getattr(n, "isvn", False) and not getattr(n, "isadj", False) and n.form.isalpha() and _lc(n) not in TIME_NOUNS and (e is None or e.form in PUNCT_FORMS)):
            out.append((v, p, n))
    return out

# from clause_rules.py:536 (verbatim)
def is_pron_noun_pairs(s):
    out = []
    for c in s.tokens:
        p, n, e = _at(s, c.id + 1), _at(s, c.id + 2), _at(s, c.id + 3)
        if (_lc(c) in ("is", "ba", "ní", "níor") and p is not None and n is not None and _lc(p) in ("é", "í", "iad", "mé", "tú", "muid", "sibh", "sinn") and n.upos == "NOUN" and n.form.isalpha() and _lc(n) not in ("seo", "sin", "siúd", "súd", "úd")
                and not any(x.deprel in ("det", "nmod", "amod") and x is not p for x in s.children(n)) and (e is None or e.form in PUNCT_FORMS)):      # the parser may attach the pronoun itself to the noun (nmod): it is not a modifier
            out.append((c, p, n))
    return out

# from clause_rules.py:551 (verbatim)
OPINION = {"creid", "síl", "ceap"}

# from clause_rules.py:554 (verbatim)
def opinion_a_pairs(s):
    out = []
    for v in s.tokens:
        a = _at(s, v.id + 1)
        if v.upos == "VERB" and a is not None and _lc(a) == "a" and a.upos == "PART" and OPINION & set(getattr(v, "vlemmas", ()) or ()):
            out.append((v, a))
    return out
