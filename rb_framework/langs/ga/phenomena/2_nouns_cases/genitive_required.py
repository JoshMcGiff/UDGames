"""2_nouns_cases / genitive_required: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import GEN_PREP, _at, _lc
from ga_helpers.grammar_rules import _is_aut, _m


# from case_rules.py:218 (verbatim)
def _noun_after(s, i):
    t = _at(s, i)
    if t is not None and _lc(t) in ("an", "na") and t.upos == "DET":
        t = _at(s, i + 1)
    if t is None or t.upos != "NOUN" or getattr(t, "isvn", False) or not getattr(t, "ngen", False) or getattr(t, "ncase", None) is None:
        return None
    return t

# from case_rules.py:227 (verbatim)
def _gen_ok(s, i):
    return i[1].ncase == "gen"

# from case_rules.py:231 (verbatim)
QUANT = {"beagán", "mórán", "tuilleadh", "cuid", "lán", "formhór", "neart", "oiread"}

# from case_rules.py:234 (verbatim)
def quantity_pairs(s):
    out = []
    for t in s.tokens:
        if (_lc(t) in QUANT or (t.lemma or "").lower() in QUANT) and t.upos == "NOUN":
            n = _noun_after(s, t.id + 1)
            if n is not None:
                out.append((t, n))
    return out

# from case_rules.py:244 (verbatim)
def quantity_msg(s, i):
    return f"After '{i[0].form}' (a quantity) the noun is genitive: '{i[0].form} + the genitive of {i[1].form}' (beagán airgid)."

# from case_rules.py:252 (verbatim)
def prep_pairs(s):
    out = []
    low = [_lc(t) for t in s.tokens]
    for ph in GEN_PREP:
        k = len(ph)
        for i in range(len(low) - k):
            if tuple(low[i:i + k]) == ph:
                n = _noun_after(s, i + k + 1)
                if n is not None:
                    out.append((s.tokens[i], n))
    return out

# from case_rules.py:265 (verbatim)
def prep_msg(s, i):
    return f"'{i[0].form} ...' takes the genitive: '{i[1].form}' should be in the genitive case (de bharr scéime, timpeall an tí)."

# from case_rules.py:269 (verbatim)
def possessor_pairs(s):
    out = []
    for n2 in s.tokens:
        art = _at(s, n2.id - 1)
        if n2.upos != "NOUN" or not n2.deprel.startswith("nmod") or _lc(art) not in ("an", "na") or art.upos != "DET":
            continue
        h = s.head_of(n2)
        if h is None or h.upos != "NOUN" or h.id != art.id - 1 or getattr(h, "isvn", False):
            continue
        n = _noun_after(s, art.id)
        if n is n2:
            out.append((h, n2))
    return out

# from case_rules.py:284 (verbatim)
def possessor_msg(s, i):
    return f"The possessor of '{i[0].form}' is genitive: '{i[0].form} {i[1].form}' should have the genitive of {i[1].form} (cos na leapa, lár na cathrach)."

# from case_rules.py:288 (verbatim)
def vn_pairs(s):
    out = []
    for t in s.tokens:
        if getattr(t, "isvn", False) and t.upos == "NOUN" and _lc(_at(s, t.id - 1)) in ("ag", "á", "chun", "le", "ar", "i", "do") and _lc(t) not in ("cor", "chor", "gcor"):
            n = _noun_after(s, t.id + 1)
            if n is not None and _lc(n) != "bith":               # ar chor bith is a fixed idiom, not a verbal noun with an object
                out.append((t, n))
    return out

# from case_rules.py:298 (verbatim)
def vn_msg(s, i):
    return f"The object of the verbal noun '{i[0].form}' is genitive: '{i[1].form}' should be in the genitive case (ag inseacht na fírinne; usage varies)."

# from grammar_rules.py:1852 (verbatim)
DAY_NAMES = {"luan", "máirt", "céadaoin", "déardaoin", "aoine", "satharn", "domhnach", "dé"}

# from grammar_rules.py:1855 (verbatim)
def vn_genitive_proper_pairs(s):
    """Tá sí ag foghlaim Fraincis: a proper noun that BuNaMo lists (a language, a place) takes the genitive after a verbal noun (Fraincise). Names BuNaMo does not list are never flagged."""
    out = []
    T = s.tokens
    for i, v in enumerate(T[:-1]):
        n = T[i + 1]
        if (i > 0 and getattr(v, "isvn", False) and _lc(T[i - 1]) in ("ag", "chun", "le", "ar", "i", "do") and n.upos == "PROPN" and getattr(n, "pn_gen", None) and n.form.lower() not in n.pn_gen
                and _lc(v) != "fáil" and _lc(n) not in DAY_NAMES):
            out.append((v, n))                                  # ar fáil Luan go hAoine: a day name is an adverbial after the idiom ar fáil, not an object
    return out

# from grammar_rules.py:1867 (verbatim)
def vn_genitive_proper_msg(s, i):
    return f"After the verbal noun '{i[0].form}' the object is genitive: '{sorted(i[1].pn_gen)[0].capitalize()}', not '{i[1].form}' (ag foghlaim Fraincise)."

# from grammar_rules.py:2667 (verbatim)
_BARE_GEN_EXEMPT = {"cúpla", "dhá", "trí", "ceithre", "cúig", "sé", "seacht", "ocht", "naoi", "deich", "bliain", "lá", "uair", "mí", "seachtain", "ceann", "cuid", "mórán", "go", "leor"}

# from grammar_rules.py:2670 (verbatim)
def bare_gen_pairs(s):
    out = []
    for n2 in s.tokens:
        n1 = _at(s, n2.id - 1)
        if n1 is None or n1.upos != "NOUN" or n2.upos != "NOUN" or not n2.deprel.startswith("nmod") or n2.head != n1.id:
            continue
        if getattr(n1, "isvn", False) or getattr(n2, "isvn", False) or _lc(n1) in _BARE_GEN_EXEMPT or _lc(n2) in ("té", "tí") or not n2.form.isalpha() or n2.form[:1].isupper():
            continue
        if not getattr(n2, "ngen", False) or getattr(n2, "ncase", None) != "nom" or (getattr(n2, "nslots", frozenset()) or frozenset()) - {"sgNom"}:
            continue
        if any(k.head == n2.id and k.deprel.split(":")[0] in ("amod", "nmod", "det", "flat", "conj") for k in s.tokens):
            continue
        out.append((n1, n2))
    return out

# from grammar_rules.py:2936 (verbatim)
_NN_QUANT = {"rogha", "líon", "chuid", "cuid", "gcuid", "pracar", "clann", "chlann", "méid", "mhéid", "lán", "neart", "leath", "cineál", "sórt", "iomlán", "tuilleadh", "formhór", "mórán", "beagán", "oiread", "duine", "dhuine", "bheirt", "beirt", "triúr", "ceathrar", "seisear", "laghad", "roinnt", "cúpla", "mórchuid", "bliain", "bhliain", "thaobh", "dtreo", "gcás", "cás", "dhá", "trí", "milliún", "dáréag", "scór", "míle", "mílte", "ceann", "gcéad", "chéad"}

# from grammar_rules.py:2939 (verbatim)
def noun_noun_nominative_pairs(s):
    """Two nouns stand together only if the second is a genitive (an t-athrú béim, not béime). The second noun is one BuNaMo lists in full with a nominative singular and nothing else, and the parse makes it a modifier of the first. Quantity words, measures and names are skipped. IDT: ~30 sentences, so SOFT."""
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if t.upos == "NOUN" and n is not None and n.upos == "NOUN" and t.form.isalpha() and n.form.isalpha() and n.head == t.id and (n.deprel.split(":")[0] == "nmod" or (n.deprel.split(":")[0] == "amod" and getattr(n, "retagged_noun", True))) \
                and getattr(n, "nfull", False) and (getattr(n, "nslots", None) == frozenset({"sgNom"}) or (n.deprel.split(":")[0] == "amod" and "sgNom" in (getattr(n, "nslots", None) or ()) and (getattr(n, "nslots", None) or frozenset()) <= frozenset({"sgNom", "plGen"}))) and _lc(t) not in _NN_QUANT and not getattr(t, "isvn", False) \
                and n.mutstate is not None and n.mutstate[0] == "none" and not n.form[:1].isupper():
            p = _at(s, t.id - 1)
            if p is not None and (p.upos == "NUM" or _lc(p) in _NN_QUANT):
                continue
            nx = _at(s, n.id + 1)
            if nx is not None and nx.upos == "NOUN" and nx.form.isalpha():
                continue                      # obair bean tí: a three-noun compound (bean tí)
            out.append((t, n))
    return out

# from grammar_rules.py:3604 (verbatim except 1 RELINKED import: the pack's copy of the module)
_GN_EXEMPT_N1 = {w for ph in __import__("ga_helpers.case_rules", fromlist=["case_rules"]).GEN_PREP for w in ph[1:]} | {  # RELINKED (was: __import__("case_rules"))
    "gcás", "nós", "réir", "thaobh", "dála", "dtreo", "haghaidh", "gcoinne", "feadh", "dtí", "mhéid", "sórt", "croílár", "bheirt", "triúr", "cupla", "tada", "rialacha", "tseirbhís",
    "ndiaidh", "ndeireadh", "gceann", "bharr", "chionn", "chomhair", "fhad", "tús", "thús", "lár", "láthair", "dtaca", "ghaobhar", "mhaithe", "gcionn",
    "cúpla", "dhá", "trí", "ceithre", "cúig", "sé", "seacht", "ocht", "naoi", "deich", "bliain", "lá", "uair", "mí", "seachtain", "ceann", "cuid", "mórán", "go", "leor", "ábhar", "lán", "neart", "oiread", "formhór"}

# from grammar_rules.py:3610 (verbatim)
def gen_modifier_nominative_pairs(s):
    out = []
    for n2 in s.tokens:
        n1 = _at(s, n2.id - 1)
        if n1 is None or n1.upos != "NOUN" or n2.upos != "NOUN" or not n2.form.isalpha() or n2.form[:1].isupper() or not n2.deprel.startswith("nmod"):
            continue
        if set(getattr(n2, "nslots", ()) or ()) != {"sgNom"} or getattr(n1, "isvn", False) or getattr(n2, "isvn", False) or _lc(n1) in _GN_EXEMPT_N1 or _lc(n2) in _GN_EXEMPT_N1 or _lc(n2) in ("mhuintir", "muintir") or (_lc(n1), _lc(n2)) in (("obair", "bean"), ("rogha", "rud")):
            continue
        k = n1.id - 1
        while k >= 1 and _at(s, k).upos in ("DET", "ADJ", "NUM"):
            k -= 1
        p0 = _at(s, k)
        if p0 is not None and p0.upos in ("VERB", "AUX") and not _is_aut(p0) and not getattr(p0, "isvn", False):
            continue                                            # the first noun is the subject of the verb: Fuair duine bás
        if _at(s, n1.id - 1) is not None and _at(s, n1.id - 1).upos == "NUM":
            continue
        out.append((n1, n2))
    return out

# from grammar_rules.py:3634 (verbatim)
def _only_nom_noun(t):
    return t.upos == "NOUN" and t.form.isalpha() and not t.form[:1].isupper() and set(getattr(t, "nslots", ()) or ()) == {"sgNom"}

# from grammar_rules.py:3638 (verbatim)
def gen_vn_noun_modifier_pairs(s):
    """comhlachtaí próiseáil éisc: a verbal noun used as a noun after another noun, with its own genitive after it, is itself genitive (comhlachtaí próiseála éisc)."""
    out = []
    for n2 in s.tokens:
        p, nx = _at(s, n2.id - 1), _at(s, n2.id + 1)
        if not _only_nom_noun(n2) or not getattr(n2, "isvn", False) or not n2.deprel.startswith("nmod") or p is None or nx is None:
            continue
        if p.upos != "NOUN" or getattr(p, "isvn", False) or _lc(p) in _GN_EXEMPT_N1 or _lc(p) in ("méid", "roinnt", "sheisiún", "ionad", "gcomhthéacs") or _lc(n2) in _GN_EXEMPT_N1:
            continue
        if nx.upos != "NOUN" or not nx.deprel.startswith("nmod"):
            continue
        k = p.id - 1
        while k >= 1 and _at(s, k).upos in ("DET", "ADJ", "NUM"):
            k -= 1
        p0 = _at(s, k)
        if p0 is not None and p0.upos in ("VERB", "AUX") and not _is_aut(p0) and not getattr(p0, "isvn", False):
            continue
        out.append((p, n2))
    return out

# from grammar_rules.py:3662 (verbatim)
def gen_conjunct_mirror_pairs(s):
    """soláthar oideachas / oiliúna: a nominative-only noun coordinated with a genitive-only noun that follows it."""
    out = []
    for t in s.tokens:
        p, pp = _at(s, t.id - 1), _at(s, t.id - 2)
        if t.upos == "NOUN" and t.form.isalpha() and set(getattr(t, "nslots", ()) or ()) == {"sgGen"} and getattr(t, "nom", None) is False and p is not None and _lc(p) in ("/", "agus", "is", "nó", "ná") and pp is not None and _only_nom_noun(pp):
            out.append((t, pp))
    return out

# from noun_rules.py:58 (verbatim)
def neart_pairs(s):
    """neart takes the genitive: neart eolais, not neart eolas. 3 of 3 correct IDT cases have a genitive reading (soft: thin data)."""
    out = []
    for a, w in zip(s.tokens, s.tokens[1:]):
        if a.form.lower() == "neart" and w.upos == "NOUN":
            cs = (getattr(w, "nprof", None) or {}).get("cases_all")
            if cs and "gen" not in cs:
                out.append((a, w))
    return out

# from noun_rules.py:69 (verbatim)
def neart_msg(s, inst):
    return f"'neart' is followed by the genitive, but '{inst[1].form}' is not a genitive form."

# re-created: the message of rule noun.bare_possessor_genitive is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_bare_possessor_genitive_message = _m("'{a} {b}': a noun that belongs to the noun before it is genitive (cóta Mháirín, lucht éisteachta, ábhar magaidh), so '{b}' should be in the genitive.")

# re-created: the message of rule noun.gen_modifier_nominative is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_modifier_nominative_message = _m("'{b}' belongs to '{a}' (a noun that follows a noun and describes it), so it should be in the genitive case (riail chúirte, cúrsaí cumarsáide), not the nominative form.")

# re-created: the message of rule noun.gen_vn_noun_modifier is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_vn_noun_modifier_message = _m("'{b}' belongs to '{a}' and has its own genitive after it, so it is genitive too (comhlachtaí próiseála éisc, maoiniú reáchtála).")

# re-created: the message of rule noun.noun_noun_nominative is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_noun_noun_nominative_message = _m("'{a} {b}': two nouns together need the second in the genitive; '{b}' is a nominative form here (the genitive of '{b}' after '{a}').")

# from grammar_rules.py:3672 (verbatim: inline lambda, the message of rule noun.gen_conjunct_mirror)
_noun_gen_conjunct_mirror_message = lambda s, i: f"'{i[1].form}' is nominative but '{i[0].form}', coordinated with it, is genitive: the two should take the same case (soláthar oideachais / oiliúna)."


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='noun.bare_possessor_genitive', level='soft', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2670, message=grammar_rules.py:2533',
         statement='A possessor directly after the noun it belongs to is genitive (neart eolais).',
         good={'text': '[Irish BLiMP dev pair 158]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 158]', 'split': 'dev'},
         check=rule('noun.bare_possessor_genitive', bare_gen_pairs, _noun_bare_possessor_genitive_message)),
    dict(_M, id='noun.gen_conjunct_mirror', level='soft', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3662, message=grammar_rules.py:3672',
         statement='Coordinated nouns take the same case (soláthar oideachais agus oiliúna).',
         good={'text': 'Tá soláthar oideachais agus oiliúna ann.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá soláthar oideachas agus oiliúna ann.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.gen_conjunct_mirror', gen_conjunct_mirror_pairs, _noun_gen_conjunct_mirror_message)),
    dict(_M, id='noun.gen_modifier_nominative', level='soft', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3610, message=grammar_rules.py:2533',
         statement='A noun modifying the noun before it is genitive, not a nominative-only form.',
         good={'text': '[Irish BLiMP dev pair 719]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 719]', 'split': 'dev'},
         check=rule('noun.gen_modifier_nominative', gen_modifier_nominative_pairs, _noun_gen_modifier_nominative_message)),
    dict(_M, id='noun.gen_vn_noun_modifier', level='soft', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3638, message=grammar_rules.py:2533',
         statement='A verbal noun used as a noun after another noun, with its own genitive after it, is itself genitive (comhlachtaí próiseála éisc).',
         good={'text': 'Na comhlachtaí próiseála éisc.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Na comhlachtaí próiseáil éisc.', 'split': 'rule docstring (no dev pair)'},
         check=rule('noun.gen_vn_noun_modifier', gen_vn_noun_modifier_pairs, _noun_gen_vn_noun_modifier_message)),
    dict(_M, id='noun.neart_genitive', level='hard', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=noun_rules.py:58, message=noun_rules.py:69',
         statement='Neart takes the genitive (neart eolais).',
         good={'text': '[Irish BLiMP dev pair 158]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 158]', 'split': 'dev'},
         check=rule('noun.neart_genitive', neart_pairs, neart_msg)),
    dict(_M, id='noun.noun_noun_nominative', level='soft', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2939, message=grammar_rules.py:2533',
         statement='A noun modifying the noun before it is genitive; a nominative-only form there is wrong.',
         good={'text': '[Irish BLiMP dev pair 174]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 174]', 'split': 'dev'},
         check=rule('noun.noun_noun_nominative', noun_noun_nominative_pairs, _noun_noun_noun_nominative_message)),
    dict(_M, id='noun.possessor_genitive', level='soft', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:269, holds=case_rules.py:227, message=case_rules.py:284',
         statement='Head noun + an / na + possessor: the possessor is genitive (cos na leapa, dalta an mhúinteora).',
         good={'text': '[Irish BLiMP dev pair 714]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 714]', 'split': 'dev'},
         check=rule('noun.possessor_genitive', possessor_pairs, possessor_msg, holds=_gen_ok)),
    dict(_M, id='noun.prep_genitive', level='soft', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:252, holds=case_rules.py:227, message=case_rules.py:265',
         statement='De bharr / le linn / i rith / ar feadh / os comhair / i measc ... take the genitive (le linn an chogaidh).',
         good={'text': 'Bhí sé ann le linn an chogaidh.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Bhí sé ann le linn an cogadh.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.prep_genitive', prep_pairs, prep_msg, holds=_gen_ok)),
    dict(_M, id='noun.quantity_genitive', level='soft', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:234, holds=case_rules.py:227, message=case_rules.py:244',
         statement='Beagán / mórán / tuilleadh / cuid / lán / formhór / neart / oiread take the genitive.',
         good={'text': '[Irish BLiMP dev pair 158]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 158]', 'split': 'dev'},
         check=rule('noun.quantity_genitive', quantity_pairs, quantity_msg, holds=_gen_ok)),
    dict(_M, id='noun.vn_genitive', level='hard', feature='genitive_required', placement_confidence='medium', origin='v1',
         moved_from='find=case_rules.py:288, holds=case_rules.py:227, message=case_rules.py:298',
         statement='The object of a verbal noun is genitive (ag inseacht na fírinne).',
         good={'text': '[Irish BLiMP dev pair 219]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 219]', 'split': 'dev'},
         check=rule('noun.vn_genitive', vn_pairs, vn_msg, holds=_gen_ok)),
    dict(_M, id='noun.vn_genitive_proper', level='hard', feature='genitive_required', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1855, message=grammar_rules.py:1867',
         statement='The object of a verbal noun is genitive, also for a proper noun whose genitive differs (ag foghlaim na Fraincise).',
         good={'text': 'Tá sé ag foghlaim Fraincise.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá sé ag foghlaim Fraincis.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.vn_genitive_proper', vn_genitive_proper_pairs, vn_genitive_proper_msg)),
]
