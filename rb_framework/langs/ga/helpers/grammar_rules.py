"""Shared code moved VERBATIM from the original bank's grammar_rules.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""
import re as _re
import re
from ga_helpers.case_rules import _at, _lc


# from grammar_rules.py:13 (verbatim)
VOWEL = "aeiouáéíóú"

# from grammar_rules.py:15 (verbatim)
AUTONOMOUS = ("adh", "eadh", "tar", "tear", "far", "fear", "thas", "tí", "faí", "taí", "fí", "íodh")

# from grammar_rules.py:18 (verbatim)
def _fin(t):
    return t is not None and t.upos == "VERB" and "Mood" in t.feats

# from grammar_rules.py:22 (verbatim)
def _is_aut(t):
    return _lc(t).endswith(AUTONOMOUS)

# from grammar_rules.py:110 (verbatim)
BARE_PRON = {"mé", "tú", "thú", "é", "í", "sinn", "muid", "sibh", "iad", "siad"}

# from grammar_rules.py:139 (verbatim)
def ag_poss_pairs(s):
    out = []
    for t in s.tokens:
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) == "ag" and n is not None and m is not None and getattr(m, "isvn", False) and _lc(m) != "dó":
            if (_lc(n) in BARE_PRON and n.upos == "PRON") or (_lc(n) == "a" and n.upos in ("DET", "PRON")):
                out.append((t, n, m))
    return out

# from grammar_rules.py:425 (verbatim)
BI_ANALYTIC = {"tá", "bhí", "beidh", "bheadh", "bíonn", "bhíodh", "níl", "raibh", "bhfuil"}

# from grammar_rules.py:507 (verbatim)
PP_PRON = {"liom", "leat", "leis", "léi", "linn", "libh", "leo", "dom", "duit", "dó", "di", "dúinn", "daoibh", "dóibh", "orm", "ort", "air", "uirthi", "orainn", "oraibh", "orthu",
           "agam", "agat", "aige", "aici", "againn", "agaibh", "chugam", "chugat", "chuige", "chuici", "chugainn", "chugaibh", "chucu", "asam", "asat", "as", "tríom", "tríd", "trídi"}

# from grammar_rules.py:1004 (verbatim)
def bi_name_pairs(s):
    """Tá mé Josh, not Is mise Josh: bí does not take a name as its predicate (an identity is the copula with an emphatic pronoun)."""
    out = []
    for t in s.tokens:
        p, n, e = _at(s, t.id + 1), _at(s, t.id + 2), _at(s, t.id + 3)
        if _fin(t) and ("bí" in getattr(t, "vlemmas", ()) or t.lemma.lower() == "bí") and p is not None and n is not None and p.upos == "PRON" and _lc(p) in ("mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad") \
                and n.upos == "PROPN" and (e is None or e.form in ".,;:?!"):
            out.append((t, n))
    return out

# from grammar_rules.py:1058 (verbatim)
PASTISH_T = {"Past", "PastCont", "Cond", "Subj"}

# from grammar_rules.py:1061 (verbatim)
def _tenses(v):
    return {x.split("|")[0] for x in getattr(v, "vslots", ()) if x not in ("verbalNoun", "verbalAdjective")}

# from grammar_rules.py:1179 (verbatim)
IRREGULAR = {"bí", "déan", "faigh", "feic", "abair", "téigh", "tar", "tabhair", "beir", "clois", "ith"}

# from grammar_rules.py:1182 (verbatim)
def _is_bi(t):
    return _lc(t) in BI_ANALYTIC

# from grammar_rules.py:1258 (verbatim)
def go_regular_past_pairs(s):
    """Dúirt Seán go ól Úna bainne: a regular past verb after a reported verb takes gur (gur ól), not go; irregular verbs keep go (go raibh, go bhfuair). IDT: 0."""
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "go" and t.upos in ("SCONJ", "PART") and n is not None and n.upos in ("VERB", "NOUN") and (getattr(n, "vslots", None) or getattr(n, "vslots_any", None)) and n.form.isalpha() and n.form.islower():
            ts = _tenses(n) if getattr(n, "vslots", None) else {x.split("|")[0] for x in n.vslots_any if x not in ("verbalNoun", "verbalAdjective")}
            if "Past" in ts and "PastCont" not in ts and ts <= {"Past", "Imper"} and not (getattr(n, "vlemmas", frozenset()) & IRREGULAR):      # go + the past habitual / conditional is fine (go bhfilleadh)
                out.append((t, n))
    return out

# from grammar_rules.py:1299 (verbatim)
FIN_TENSES = {"Pres", "PresCont", "Past", "PastCont", "Fut", "Cond"}

# from grammar_rules.py:1302 (verbatim)
def _noun_tagged_finite(v):
    """a word the parser tagged as a noun that BuNaMo reads as an independent finite verb form (ól, léann)"""
    sl = getattr(v, "vslots_any", None) or ()
    return any(x.split("|")[0] in FIN_TENSES and "Indep" in x for x in sl)

# from grammar_rules.py:1356 (verbatim)
CLAUSE_END = {",", ".", ";", "?", "!", ":"}

# from grammar_rules.py:1633 (verbatim)
def _verb_after(T, j):
    """the finite verb at j, looking through d' ; (verb or None)"""
    v = T[j] if j < len(T) else None
    if v is not None and _lc(v) in ("d'", "d’") and j + 1 < len(T):
        v = T[j + 1]
    return v

# from grammar_rules.py:1641 (verbatim)
def _is_finite_verbish(v):
    if v is None:
        return False
    if v.upos == "VERB" and (_fin(v) or getattr(v, "vslots", None)) and not getattr(v, "isva", False) and _lc(v) not in ("atá", "ata") and v.lemma.lower() != "is" and v.feats.get("Mood") != "Imp":
        return True
    if v.upos == "NOUN":
        return v.form.islower() and _noun_tagged_finite(v)
    # an adjective / unknown tag is accepted only for a word that is ONLY a verb form (caoineann), never for an adjective that is also a verb stem (saor, glan)
    return v.upos in ("ADJ", "X") and v.form.islower() and not getattr(v, "isadj", False) and not getattr(v, "isnoun", False) and _noun_tagged_finite(v)

# from grammar_rules.py:1884 (verbatim)
RESULTATIVE_VERBS = {"fág", "coinnigh", "lig", "déan", "cuir", "bí", "faigh", "fan", "lean"}          # D'fhág sé an fhuinneog dúnta: the participle is a predicate, so it is not lenited

# from grammar_rules.py:1935 (verbatim)
def _lenite(w):
    return w[0] + "h" + w[1:] if w[:1].lower() in "bcdfgmpt" else w

# from grammar_rules.py:2030 (verbatim)
def _eclipse(w):
    c = w[:1].lower()
    return {"b": "m", "c": "g", "d": "n", "f": "bh", "g": "n", "p": "b", "t": "d"}.get(c, "") + w if c in "bcdfgpt" else ("n-" + w)

# from grammar_rules.py:2050 (verbatim)
def _base_form(t):
    b = getattr(t, "mutbase", None)
    return b if b else t.form

# from grammar_rules.py:2110 (verbatim)
def _na_valid(n):
    """the readings a noun can have right after na: plural nominative / genitive, or a FEMININE singular genitive (a masculine one takes an)"""
    sl = set(getattr(n, "nslots", ()) or ())
    g = (getattr(n, "nprof", None) or {}).get("gender")
    return sl & ({"plNom", "plGen"} | ({"sgGen"} if g != "masc" else set()))

# from grammar_rules.py:2381 (verbatim)
VOWELS = "aeiouáéíóú"

# from grammar_rules.py:2394 (verbatim)
def _synthetic2(v):
    """as _synthetic, but the bare imperative (Bhuail = Imper|Sg2 as well as the past) carries no person ending"""
    return any(x.split("|")[-1] in ("Sg1", "Sg2", "Sg3", "Pl1", "Pl2", "Pl3") and x != "Imper|Sg2" for x in getattr(v, "vslots", ()))

# from grammar_rules.py:2532 (verbatim)
def _m(fmt):
    return lambda s, i: fmt.format(a=i[0].form, b=i[-1].form)

# from grammar_rules.py:2576 (verbatim)
TIME_ADV = {"inné", "anois", "inniu", "aréir", "amárach", "anocht", "arú inné", "ansin", "anseo"}

# from grammar_rules.py:2791 (verbatim)
def ccomp_noparticle_pairs(s):
    out = []
    for t in s.tokens:
        if t.upos == "VERB" and "Mood" in t.feats and t.deprel == "ccomp" and t.id > 1:
            p = _at(s, t.id - 1)
            h = s.head_of(t)
            if p is None or p.upos not in ("NOUN", "PROPN") or h is None or h.upos != "VERB":
                continue
            if any(k.head == t.id and k.deprel.startswith(("mark", "cc")) for k in s.tokens):
                continue
            if any(k.head == t.id and k.deprel.split(":")[0] == "nsubj" for k in s.tokens):
                out.append((p, t))
    return out

# from grammar_rules.py:2825 (verbatim)
def go_relcl_pairs(s):
    return [(t, _at(s, t.id + 1)) for t in s.tokens if _lc(t) in ("go", "gur") and t.upos == "PART" and _at(s, t.id + 1) is not None and _at(s, t.id + 1).deprel == "acl:relcl"]

# from grammar_rules.py:3966 (verbatim)
_BI_FORMS = {"tá", "níl", "bhí", "raibh", "beidh", "bheidh", "bíonn", "bhíonn", "bhfuil", "mbeidh", "mbíonn", "bhí"}

# from grammar_rules.py:4017 (verbatim)
_LENITED_START = _re.compile(r"^(bh|ch|dh|fh|gh|mh|ph|sh|th)[a-záéíóú]", _re.I)

# from grammar_rules.py:4133 (verbatim)
def imperative_pl_ig_pairs(s):
    """[Irish BLiMP dev pair 129]: the imperative plural ends in -igí (cuirigí), never in a bare -íg."""
    out = []
    for t in s.tokens:
        f = _lc(t)
        if t.upos == "VERB" and f.isalpha() and len(f) > 4 and f.endswith("íg") and not getattr(t, "vslots", None) and not getattr(t, "vlemmas", None):
            out.append((t,))
    return out

# from grammar_rules.py:4390 (verbatim)
def subj_only_pairs(s):
    """ag rithe: a subjunctive form (rithe) only after go / nár / ná; elsewhere the verbal noun is needed (ag rith)."""
    T = s.tokens
    out = []
    for k, t in enumerate(T):
        sl = set(getattr(t, "vslots", ()) or ())
        if not sl and k >= 1 and _lc(T[k - 1]) in ("ag", "á"):
            sl = set(getattr(t, "vslots_any", ()) or ())
        if sl and all(x.startswith("Subj") for x in sl) and t.form.isalpha() and t.upos in ("VERB", "NOUN") and not getattr(t, "isvn", False) and not getattr(t, "nslots", None) and k >= 1 and _lc(T[k - 1]) in ("ag", "chun", "le", "á", "gan", "a"):
            out.append((T[k - 1], t))
    return out

# from grammar_rules.py:4514 (verbatim)
def a_nasal_t_pairs(s):
    """á nionsaí / á tionsaí: á + vowel-initial verbal noun takes no prefix (á ionsaí) or h- (á hionsaí); an unhyphenated n- / t- prefix is never valid."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        w = b.form.lower()
        if _lc(a) == "á" and b.form.isalpha() and len(w) > 4 and w[0] in "nt" and w[1] in "aeiouáéíóú" and getattr(b, "lex", None) is None \
                and not (getattr(b, "nprof", None) or {}).get("gender") and not getattr(b, "vslots_any", None):
            out.append((a, b))
    return out

# from grammar_rules.py:4548 (verbatim)
def lion_ending_pairs(s):
    """Líontaítear: -aítear / -aíodh endings belong to -aigh verbs (neartaigh); a form with these endings that BuNaMo does not know is a monosyllabic verb (líon) given the wrong ending (líontar)."""
    out = []
    for t in s.tokens:
        w = _lc(t)
        if re.search(r"(aítear|aíodh|aítí)$", w) and t.form.isalpha() and getattr(t, "unknown_word", False):
            out.append((t, t))
    return out

# from grammar_rules.py:4819 (verbatim)
_PRON_SUBJ = ("mé", "tú", "sé", "sí", "muid", "sibh", "siad", "sinn", "é", "í", "iad")

# from grammar_rules.py:4974 (verbatim)
_PREP_PRON = {"tharstu", "uathu", "uaidh", "uaithi", "uaim", "uait", "uainn", "uaibh", "orthu", "tharsta", "tharsti", "tríothu", "astu", "ortsa", "orthusan", "leo", "leosan"}

# from grammar_rules.py:4975 (verbatim)
_FEEL_VERB = ("mhothaigh", "mothaigh", "mothaíonn", "mhothaíonn", "mhothaím", "mothaím", "bhraith", "braithim", "airím", "d'airigh", "d’airigh", "airigh", "d'éirigh", "d’éirigh", "éirigh", "éiríonn", "fanann", "d'fhan", "d’fhan", "fan", "bhí", "tá", "beidh")

# from grammar_rules.py:4978 (verbatim)
def v2_exempt(rid, inst, s):
    toks = [x for x in (inst if isinstance(inst, (tuple, list)) else (inst,)) if hasattr(x, "id") and hasattr(x, "form")]
    if not toks:
        return False
    T = s.tokens
    lcs = [x.form.lower() for x in toks]

    def prev(t):
        i = t.id - 1
        return next((x for x in T if x.id == i), None)

    def nxt(t):
        i = t.id + 1
        return next((x for x in T if x.id == i), None)

    r = rid.split(".", 2)[-1] if rid.startswith("ga.") else rid
    r = r.split(".", 1)[-1] if r.count(".") else r
    last = rid.split(".")[-1]
    if last == "adjective_before_noun_any" and "óltaí" in lcs:
        return True
    if last in ("rule_table_soft", "rule_table"):
        for t in toks:
            p = prev(t)
            if p is not None and ((p.form.lower() == "ar" and t.form.lower() in ("siúil", "siúl")) or (p.form.lower() == "roimh" and t.form.lower() == "dul")):
                return True
    if last in ("harmony", "bare_stem_np", "unknown_verb", "form_invalid") and any(prev(x) is not None and prev(x).id > 1 and prev(x).upos == "DET" and prev(x).form.lower() in ("an", "na") for x in toks):
        return True          # a 'verb' right after the article is a mis-tagged noun (an riomhaire)
    if last in ("harmony", "bare_stem_np", "unknown_verb") and any(l == "siúil" and prev(x) is not None and prev(x).form.lower() == "ar" for l, x in zip(lcs, toks)):
        return True
    if last == "do_before_vowel_name" and any(x.form.isupper() and len(x.form) > 1 for x in toks):
        return True
    if last == "go_maith_liom" and any(x.form.lower() == "éirí" for x in T):
        return True
    if last == "harmony" and any(len(x.form) > 2 and x.form[1:] != x.form[1:].lower() for x in toks):
        return True
    if last == "adj_gender" and any(l in _PREP_PRON for l in lcs):
        return True
    if last == "no_subject":
        n = nxt(toks[0])
        if toks[0].form.lower().startswith(("teastaíonn", "teastaigh", "teastóidh")) and n is not None and n.form.lower() in _PREP_PRON:
            return True
    if last in ("hprefix", "bare_possessor_genitive", "gen_modifier_nominative") or "nummod" in last:
        for k, t in enumerate(T[:-1]):
            f = t.form.lower().lstrip("t-")
            if (f.endswith("ú") or f == "dara") and T[k + 1].form.lower().startswith("h") and len(T[k + 1].form) > 2:
                return True
    if last == "vn_genitive":
        for t in toks:
            n1 = nxt(t)
            n2 = nxt(n1) if n1 is not None else None
            if n1 is not None and n2 is not None and n1.form.lower() == "ar" and n2.form.lower() == "fad":
                return True
    if last in ("na_singular_noun", "na_singular", "na_wrong_noun"):
        if any(l.endswith("aí") and prev(t) is not None and prev(t).form.lower() == "na" for l, t in zip(lcs, toks)):
            return True
    if last == "manner_needs_go":
        for t in toks:
            for k in range(1, 4):
                q = next((x for x in T if x.id == t.id - k), None)
                if q is not None and q.form.lower() in _FEEL_VERB:
                    return True
    if last == "double_subject":
        if any(x.form.lower() in ("bliain", "lá", "seachtain", "mí", "oíche", "uair", "mhí", "bhliain") for x in T):
            return True
    if last == "form_invalid" and any(l in ("deireann",) for l in lcs):
        return True
    if last == "gen_object_of_verb":
        for t in toks:
            p = prev(t)
            if p is not None and p.upos == "NOUN" and t.upos == "NOUN":
                return True
    if last == "relative_bi":
        for k, t in enumerate(T[:-2]):
            if t.form.lower() == "bhfuil" and T[k + 1].form.lower() == "ag" and T[k + 2].form.lower() == "éirí":
                return True
    if last == "bi_noun_predicate" and any(re.match(r"^(rí|ró|fíor|an-)[a-záéíóú]{3,}", l) for l in lcs):
        return True
    return False
