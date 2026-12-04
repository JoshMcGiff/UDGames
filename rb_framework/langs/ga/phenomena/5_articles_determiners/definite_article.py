"""5_articles_determiners / definite_article: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _at, _fragment, _lc, _mut
from ga_helpers.grammar_rules import _base_form, _m
from ga_helpers.noun_rules import article_violation
import ga_helpers.case_rules as CR
import ga_helpers.noun_rules as NR


# from case_rules.py:195 (verbatim)
def article_possessed_pairs(s):
    out = []
    for n2 in s.tokens:
        art2 = _at(s, n2.id - 1)
        if n2.upos != "NOUN" or not n2.deprel.startswith("nmod") or _lc(art2) not in ("an", "na") or art2.upos != "DET":
            continue
        h = s.head_of(n2)
        if h is None or h.upos != "NOUN" or h.id != art2.id - 1:
            continue
        art1 = _at(s, h.id - 1)
        out.append((h, n2, bool(_lc(art1) in ("an", "na") and art1.upos == "DET" and art1.head == h.id)))
    return out

# from case_rules.py:209 (verbatim)
def article_possessed_ok(s, i):
    return not i[2]

# from case_rules.py:213 (verbatim)
def article_possessed_msg(s, i):
    return f"No article before the possessed noun: '{i[0].form} {i[1].form}' with the article only on the possessor (teach an tsagairt, not an teach an tsagairt)."

# from grammar_rules.py:288 (verbatim)
def an_pl_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "an" and t.upos == "DET" and n is not None and n.upos == "NOUN" and getattr(n, "nslots", None) and not getattr(n, "isvn", False) and n.form.isalpha() \
                and "plNom" in n.nslots and not (n.nslots & {"sgNom", "sgGen"}):
            out.append((t, n))
    return out

# from grammar_rules.py:298 (verbatim)
def an_pl_msg(s, i):
    return f"'an' is the singular article; a plural noun takes 'na': 'na {i[1].form}'."

# from grammar_rules.py:302 (verbatim)
def na_sg_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "na" and t.upos == "DET" and n is not None and n.upos == "NOUN" and getattr(n, "nslots", None) and not getattr(n, "isvn", False) and n.form.isalpha() \
                and "sgNom" in n.nslots and not (n.nslots & ({"plNom", "plGen"} | (set() if CR._gender(n) == "masc" else {"sgGen"}))) and (n.deprel.split(":")[0] in ("nsubj", "obj") or _fragment(s)) and (_mut(n) or ("none",))[0] != "eclipsis":
            out.append((t, n))
    return out

# from grammar_rules.py:312 (verbatim)
def na_sg_msg(s, i):
    return f"'na' is the plural article (and the feminine genitive); '{i[1].form}' is a singular nominative here: 'an {i[1].form}'."

# from grammar_rules.py:316 (verbatim)
def gach_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "gach" and n is not None and n.upos == "NOUN" and getattr(n, "nslots", None) and n.form.isalpha():
            if ("plNom" in n.nslots and "sgNom" not in n.nslots) or (_mut(n) and _mut(n)[0] == "lenition"):
                out.append((t, n))
    return out

# from grammar_rules.py:326 (verbatim)
def gach_msg(s, i):
    return f"'gach' takes a singular noun with no mutation: 'gach {_base_form(i[1])}' (gach lá, gach duine)."

# from grammar_rules.py:852 (verbatim)
def an_pl_adj_pairs(s):
    """[Irish BLiMP dev pair 292]: the singular article with a plural adjective."""
    out = []
    for t in s.tokens:
        n, a = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) == "an" and t.upos == "DET" and n is not None and a is not None and n.upos == "NOUN" and (a.upos == "ADJ" or (a.upos == "NOUN" and getattr(a, "lex", None) == "ADJ")) \
                and getattr(a, "adjslots", None) and all(x.startswith("pl") for x in a.adjslots) and not getattr(n, "isvn", False):
            out.append((t, n, a))
    return out

# from grammar_rules.py:863 (verbatim)
def an_pl_adj_msg(s, i):
    return f"'an' is the singular article but '{i[2].form}' is a plural adjective: 'na {i[1].form} {i[2].form}' (na leabhair bheaga)."

# from grammar_rules.py:867 (verbatim)
def eigin_pairs(s):
    return [(p, n) for p, n in zip(s.tokens, s.tokens[1:]) if _lc(n) == "éigin" and p.upos == "NOUN" and getattr(p, "nslots", None) and "plNom" in p.nslots and "sgNom" not in p.nslots]

# from grammar_rules.py:871 (verbatim)
def eigin_msg(s, i):
    return f"'éigin' ('some') takes a singular noun: '{i[0].form}' is plural (páiste éigin; páistí áirithe)."

# from grammar_rules.py:2771 (verbatim)
def na_noun_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "na" and t.upos == "DET" and n is not None and n.upos == "NOUN" and n.form.isalpha() and getattr(n, "nfull", False):
            sl = getattr(n, "nslots", frozenset()) or frozenset()
            pr = getattr(n, "nprof", None) or {}
            p = _at(s, t.id - 1)
            if p is not None and (p.upos in ("NOUN", "PROPN") or _lc(p) in ("de", "do", "ar", "le", "ó", "faoi", "i", "as", "chuig", "ag", "roimh", "idir", "thar", "trí", "um")):
                continue                                   # a genitive plural (liosta na laoch) or a plural dative (do na creatha) is expected there
            if n.mutstate is not None and n.mutstate[0] != "none":
                continue                                   # eclipsed / h-prefixed forms are plural
            if sl == {"sgNom"} or (sl and sl <= {"sgNom", "sgGen"} and pr.get("gender") == "masc"):
                out.append((t, n))
    return out

# from grammar_rules.py:3546 (verbatim)
_NA_EXEMPT_PREP = {"sin", "seo", "úd", "siúd", "idir", "thar", "do", "chuige", "chuici", "chucu", "chugam", "chugat", "chugainn", "chuguibh"}

# from grammar_rules.py:3547 (verbatim)
_NA_GOV_PREP = {"chun", "trasna", "timpeall", "cois", "dála", "fearacht", "tuilleadh", "lena", "le", "dena"}

# from grammar_rules.py:3550 (verbatim)
def na_singular_noun_pairs(s):
    out = []
    for n in s.tokens:
        if _lc(n) != "na" or n.upos != "DET":
            continue
        t, p = _at(s, n.id + 1), _at(s, n.id - 1)
        if t is None or p is None or not t.form.isalpha() or t.mutstate is None or t.upos not in ("NOUN", "PROPN") or (t.upos == "PROPN" and t.mutstate[0] != "eclipsis"):
            continue
        sl = set(getattr(t, "nslots", ()) or ())
        if not sl:
            continue
        pl = _lc(p)
        gov = p.upos in ("NOUN", "PROPN", "ADJ", "CCONJ") or pl in _NA_GOV_PREP
        g = (getattr(t, "nprof", None) or {}).get("gender")
        if gov and t.upos == "NOUN" and t.mutstate[0] == "none" and "plNom" not in sl and not [k for k in s.tokens if k.head == t.id and k.deprel == "nummod"]:
            c0 = t.form[:1].lower()
            if "plGen" in sl and "sgNom" in sl and "sgGen" not in sl and c0 in "bcdfgpt":
                out.append((n, t))                           # a weak genitive plural (plGen = sgNom) is eclipsed after na: na bhfear, not na fear
            elif sl == {"sgGen", "sgNom"} and g == "masc" and _lc(t) != "bua":
                out.append((n, t))                           # a masculine singular genitive never follows na (an dlí, not na dlí)
            continue
        if gov or p.upos not in ("VERB", "ADP", "PRON", "AUX") or pl in _NA_EXEMPT_PREP or pl.endswith(("ithe", "aithe", "te", "ta", "tha", "the")) or _lc(t) in ("mórán", "cuid", "líon", "oiread"):
            continue
        m = t.mutstate[0]
        if m == "eclipsis" or (m == "none" and "plNom" not in sl):
            out.append((n, t))
    return out

# from grammar_rules.py:3584 (verbatim)
def an_unlenited_plural_pairs(s):
    """an bailiúcháin (a plural form after singular 'an' with no lenition): the masculine genitive would be lenited (an bhailiúcháin), so this is the plural, na bailiúcháin."""
    out = []
    for n in s.tokens:
        if _lc(n) != "an" or n.upos != "DET":
            continue
        t = _at(s, n.id + 1)
        if t is None or t.upos != "NOUN" or not t.form.isalpha() or t.mutstate is None or t.mutstate[0] != "none" or t.form[:1].lower() not in "bcfgmp":
            continue
        sl = set(getattr(t, "nslots", ()) or ())
        if sl and "plNom" in sl and not (sl & {"sgNom", "sgDat"}) and (getattr(t, "nprof", None) or {}).get("gender") == "masc":
            out.append((n, t))
    return out

# from grammar_rules.py:4348 (verbatim)
def na_no_reading_pairs(s):
    """[Irish BLiMP dev pair 640]: na needs a plural (na capaill), or a feminine genitive singular; a noun that is only a singular nominative or a genitive plural (capall) does not go with na on its own."""
    T = s.tokens
    out = []
    for i, n in enumerate(T[1:], 1):
        a = T[i - 1]
        if _lc(a) != "na" or a.upos != "DET" or n.upos != "NOUN" or not n.form.isalpha() or getattr(n, "isvn", False):
            continue
        sl = set(getattr(n, "nslots", ()) or ())
        g = (getattr(n, "nprof", None) or {}).get("gender")
        if not sl or "plNom" in sl or ("sgGen" in sl and g != "masc") or n.mutstate and n.mutstate[0] != "none":
            continue
        if i >= 2 and T[i - 2].upos not in ("VERB", "AUX", "PUNCT", "CCONJ"):
            continue
        if "sgNom" in sl and "plGen" in sl and "sgGen" not in sl:
            out.append((a, n))
    return out

# from noun_rules.py:54 (verbatim)
def article_msg(s, inst):
    return article_violation(s, inst[0], inst[1])[1]

# re-created: the message of rule determiner.na_wrong_noun is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_determiner_na_wrong_noun_message = _m("'na' goes with a plural noun or a feminine genitive singular; '{b}' is neither (an {b}).")

# from grammar_rules.py:3579 (verbatim: inline lambda, the message of rule determiner.na_singular_noun)
_determiner_na_singular_noun_message = lambda s, i: f"'na' is the plural article here (na fir, na leabhair), but '{i[1].form}' is a singular noun. For one thing use 'an' (an fear, an bord, an méid)."

# from grammar_rules.py:3599 (verbatim: inline lambda, the message of rule determiner.an_unlenited_plural)
_determiner_an_unlenited_plural_message = lambda s, i: f"'an' is the singular article, but '{i[1].form}' is a plural form (and a singular genitive after 'an' would be lenited): use 'na {i[1].form}'."

# from grammar_rules.py:4367 (verbatim: inline lambda, the message of rule noun.na_no_reading)
_noun_na_no_reading_message = lambda s, i: f"'na {i[1].form}': '{i[1].form}' is not a plural nominative; use 'na' with the plural (na {i[1].form[:-1]}...) or 'an {i[1].form}' for one."

# from rulebank.py:806 (verbatim: inline lambda, the find of rule noun.article_an)
_noun_article_an_find = lambda s: NR.article_pairs(s, "an")

# from rulebank.py:808 (verbatim: inline lambda, the find of rule noun.article_na)
_noun_article_na_find = lambda s: NR.article_pairs(s, "na")


_M = dict(phenomenon='5_articles_determiners', status="migrated")
RULES = [
    dict(_M, id='determiner.an_plural', level='hard', feature='definite_article', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:288, message=grammar_rules.py:298',
         statement='An is the singular article, na the plural.',
         good={'text': '[Irish BLiMP dev pair 291]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 291]', 'split': 'dev'},
         check=rule('determiner.an_plural', an_pl_pairs, an_pl_msg)),
    dict(_M, id='determiner.an_plural_adjective', level='hard', feature='definite_article', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:852, message=grammar_rules.py:863',
         statement='The singular article an does not go with a plural adjective.',
         good={'text': '[Irish BLiMP dev pair 291]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 291]', 'split': 'dev'},
         check=rule('determiner.an_plural_adjective', an_pl_adj_pairs, an_pl_adj_msg)),
    dict(_M, id='determiner.an_unlenited_plural', level='soft', feature='definite_article', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:3584, message=grammar_rules.py:3599',
         statement='An with a masculine plural form is wrong: the plural article is na (na bailiúcháin, not an bailiúcháin).',
         good={'text': '[Irish BLiMP dev pair 294]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 294]', 'split': 'dev'},
         check=rule('determiner.an_unlenited_plural', an_unlenited_plural_pairs, _determiner_an_unlenited_plural_message)),
    dict(_M, id='determiner.na_singular', level='soft', feature='definite_article', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:302, message=grammar_rules.py:312',
         statement='Na is the plural article; a singular nominative subject / object takes an.',
         good={'text': '[Irish BLiMP dev pair 293]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 293]', 'split': 'dev'},
         check=rule('determiner.na_singular', na_sg_pairs, na_sg_msg)),
    dict(_M, id='determiner.na_singular_noun', level='hard', feature='definite_article', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3550, message=grammar_rules.py:3579',
         statement='Na with a noun that has no plural nominative is wrong after a verb, preposition or pronoun (na bord, ar na gcúirt).',
         good={'text': '[Irish BLiMP dev pair 182]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 182]', 'split': 'dev'},
         check=rule('determiner.na_singular_noun', na_singular_noun_pairs, _determiner_na_singular_noun_message)),
    dict(_M, id='determiner.na_wrong_noun', level='soft', feature='definite_article', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2771, message=grammar_rules.py:2533',
         statement='Na goes with a plural or a feminine genitive singular, not with a form that can only be a singular nominative or a masculine genitive singular.',
         good={'text': '[Irish BLiMP dev pair 293]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 293]', 'split': 'dev'},
         check=rule('determiner.na_wrong_noun', na_noun_pairs, _determiner_na_wrong_noun_message)),
    dict(_M, id='noun.article_an', level='hard', feature='definite_article', placement_confidence='high', origin='v1',
         moved_from='find=rulebank.py:806, message=noun_rules.py:54',
         statement='An does not go before an unambiguously plural noun or a feminine genitive singular (foireann na leabharlainne).',
         good={'text': '[Irish BLiMP dev pair 176]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 176]', 'split': 'dev'},
         check=rule('noun.article_an', _noun_article_an_find, article_msg)),
    dict(_M, id='noun.article_na', level='soft', feature='definite_article', placement_confidence='medium', origin='v1',
         moved_from='find=rulebank.py:808, message=noun_rules.py:54',
         statement='Na does not go before a nominative singular or a masculine genitive singular (i mbun an scrúdaithe).',
         good={'text': '[Irish BLiMP dev pair 178]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 178]', 'split': 'dev'},
         check=rule('noun.article_na', _noun_article_na_find, article_msg)),
    dict(_M, id='noun.article_possessed', level='soft', feature='definite_article', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:195, holds=case_rules.py:209, message=case_rules.py:213',
         statement='No article before a possessed noun (teach an tsagairt, not an teach an tsagairt).',
         good={'text': 'teach an tsagairt', 'split': 'rule note (no dev pair)'},
         bad={'text': 'an teach an tsagairt', 'split': 'rule note (no dev pair)'},
         check=rule('noun.article_possessed', article_possessed_pairs, article_possessed_msg, holds=article_possessed_ok)),
    dict(_M, id='noun.na_no_reading', level='soft', feature='definite_article', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4348, message=grammar_rules.py:4367',
         statement='Na needs a noun that can be plural nominative (na capaill, not na capall in the nominative).',
         good={'text': '[Irish BLiMP dev pair 640]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 640]', 'split': 'dev'},
         check=rule('noun.na_no_reading', na_no_reading_pairs, _noun_na_no_reading_message)),
    dict(_M, id='determiner.eigin_singular', level='hard', feature='determiners', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:867, message=grammar_rules.py:871',
         statement='Éigin takes a singular noun (páiste éigin).',
         good={'text': '[Irish BLiMP dev pair 302]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 302]', 'split': 'dev'},
         check=rule('determiner.eigin_singular', eigin_pairs, eigin_msg)),
    dict(_M, id='determiner.gach_noun', level='soft', feature='determiners', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:316, message=grammar_rules.py:326',
         statement='Gach + a singular noun, no mutation (gach lá, gach duine).',
         good={'text': '[Irish BLiMP dev pair 304]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 304]', 'split': 'dev'},
         check=rule('determiner.gach_noun', gach_pairs, gach_msg)),
]
