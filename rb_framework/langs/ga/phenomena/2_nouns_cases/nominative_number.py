"""2_nouns_cases / nominative_number: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import COPULAS, _at, _lc


# from case_rules.py:303 (verbatim)
ARTICLE_NOUNS = {"tionscal", "aois", "sláinte", "gaelachas", "ceimic", "stair", "fisic", "matamaitic", "samhradh", "geimhreadh", "earrach", "fómhar", "cáisc", "nollaig", "samhain", "bealtaine", "dorchadas"}

# from case_rules.py:306 (verbatim)
def abstract_pairs(s):
    out = []
    for t in s.tokens:
        if t.upos != "NOUN" or t.deprel.split(":")[0] not in ("nsubj", "obj") or not (getattr(t, "nlemmas", frozenset()) & ARTICLE_NOUNS):
            continue
        kids = s.children(t)
        ok = any(x.deprel in ("det", "nmod", "amod", "acl", "nmod:poss", "det:poss", "conj", "flat") for x in kids) or t.deprel.startswith("conj")
        out.append((t, ok))
    return out

# from case_rules.py:317 (verbatim)
def abstract_ok(s, i):
    return i[1]

# from case_rules.py:321 (verbatim)
def abstract_msg(s, i):
    return f"'{i[0].form}' as a subject or object takes the article: 'an {i[0].form}' (an tsláinte, an samhradh, an Cháisc, an stair)."

# from case_rules.py:524 (verbatim)
def amhain_pairs(s):
    out = []
    for n in s.tokens:
        a = _at(s, n.id + 1)
        if n.upos == "NOUN" and a is not None and _lc(a) == "amháin" and getattr(n, "nslots", None) and "plNom" in n.nslots and "sgNom" not in n.nslots:
            out.append((n, a))
    return out

# from case_rules.py:533 (verbatim)
def amhain_msg(s, i):
    return f"'{i[0].form} amháin' ('one X') takes the singular: '{i[0].form}' is a plural form (Bhí intleacht amháin ann)."

# from case_rules.py:554 (verbatim)
DEMONSTRATIVES = {"seo", "sin", "siúd", "úd"}

# from case_rules.py:557 (verbatim)
def demonstrative_pairs(s):
    out = []
    for n in s.tokens:
        d = _at(s, n.id + 1)
        if n.upos == "NOUN" and not getattr(n, "isvn", False) and n.form.isalpha() and d is not None and _lc(d) in DEMONSTRATIVES and n.deprel.split(":")[0] in ("nsubj", "obj"):
            kids = [x for x in s.children(n) if x is not d]                  # the demonstrative is itself attached as a det: it is not an article
            has = any(x.deprel in ("det", "det:poss", "nmod:poss") for x in kids) or _lc(_at(s, n.id - 1)) in ("an", "na", "mo", "do", "a", "ár", "bhur")
            out.append((n, d, has))
    return out

# from case_rules.py:568 (verbatim)
def demonstrative_ok(s, i):
    return i[2]

# from case_rules.py:572 (verbatim)
def demonstrative_msg(s, i):
    return f"A demonstrative needs the article: 'an {i[0].form} {i[1].form}' (an aois sin, an teach seo)."

# from case_rules.py:697 (verbatim)
def pronoun_number_pairs(s):
    """Sin é mo phinn / Ba mhoncaithe é sin: é / í are singular, so the noun they stand for cannot be a plural-only form."""
    out = []
    for t in s.tokens:
        a, b, c3 = _at(s, t.id + 1), _at(s, t.id + 2), _at(s, t.id + 3)
        if _lc(t) in COPULAS + ("sin", "seo", "shin", "sheo") and a is not None and b is not None and c3 is not None and _lc(a) in ("é", "í") and _lc(b) in ("mo", "do", "a", "ár", "bhur", "an") \
                and c3.upos in ("NOUN", "ADJ", "VERB") and getattr(c3, "nslots", None) and "plNom" in c3.nslots and "sgNom" not in c3.nslots:
            out.append((a, c3))
        if _lc(t) in COPULAS and a is not None and b is not None and a.upos in ("NOUN", "ADJ", "VERB") and _lc(b) in ("é", "í") and getattr(a, "nslots", None) and "plNom" in a.nslots and "sgNom" not in a.nslots:
            out.append((b, a))
    return out

# from case_rules.py:710 (verbatim)
def pronoun_number_msg(s, i):
    return f"'{i[0].form}' is singular, but '{i[1].form}' is a plural form: use the singular (Sin é mo pheann; Ba mhoncaí é sin)."

# from grammar_rules.py:4861 (verbatim)
def is_iomai_pairs(s):
    T = s.tokens
    return [(b, c) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "is" and _lc(b) == "iomaí" and c.upos == "NOUN" and (getattr(c, "nprof", None) or {}).get("nom_number") == "pl" and "sg" not in str((getattr(c, "nprof", None) or {}).get("number", ""))]

# from noun_rules.py:17 (verbatim)
SG_PRONOUN = {"mé", "tú", "é", "í", "sé", "sí"}

# from noun_rules.py:73 (verbatim)
def pred_number_pairs(s):
    out = []
    for n in s.tokens:
        if n.upos != "NOUN" or not any(c.deprel == "cop" for c in s.children(n)):
            continue
        prof = getattr(n, "nprof", None) or {}
        if (prof.get("nom_number") or prof.get("number")) != "pl":      # a predicate noun is nominative: only the nominative slots count
            continue
        for c in s.children(n):
            if c.deprel.split(":")[0] == "nsubj" and c.upos == "PRON" and c.form.lower() in SG_PRONOUN:
                out.append((n, c))
    return out

# from noun_rules.py:87 (verbatim)
def pred_number_msg(s, inst):
    n, p = inst
    return f"'{n.form}' is plural but the subject '{p.form}' is singular: the predicate should be singular too."

# from grammar_rules.py:4866 (verbatim: inline lambda, the message of rule v2.is_iomai_plural)
_v2_is_iomai_plural_message = lambda s, i: f"'is iomaí {i[1].form}': 'is iomaí' takes a singular noun (is iomaí duine)."


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='noun.abstract_article', level='hard', feature='abstract_nouns', placement_confidence='medium', origin='v1',
         moved_from='find=case_rules.py:306, holds=case_rules.py:317, message=case_rules.py:321',
         statement='An abstract noun, season or holiday as a bare, unmodified subject or object takes the article.',
         good={'text': '[Irish BLiMP dev pair 225]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 225]', 'split': 'dev'},
         check=rule('noun.abstract_article', abstract_pairs, abstract_msg, holds=abstract_ok)),
    dict(_M, id='noun.demonstrative_article', level='hard', feature='abstract_nouns', placement_confidence='medium', origin='v1',
         moved_from='find=case_rules.py:557, holds=case_rules.py:568, message=case_rules.py:572',
         statement='A subject or object noun with seo / sin / siúd takes the article (an aois sin).',
         good={'text': '[Irish BLiMP dev pair 227]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 227]', 'split': 'dev'},
         check=rule('noun.demonstrative_article', demonstrative_pairs, demonstrative_msg, holds=demonstrative_ok)),
    dict(_M, id='noun.amhain_singular', level='soft', feature='nominative_number', placement_confidence='medium', origin='v1',
         moved_from='find=case_rules.py:524, message=case_rules.py:533',
         statement='Noun + amháin (one X) takes the singular.',
         good={'text': '[Irish BLiMP dev pair 168]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 168]', 'split': 'dev'},
         check=rule('noun.amhain_singular', amhain_pairs, amhain_msg)),
    dict(_M, id='noun.pred_number', level='hard', feature='nominative_number', placement_confidence='high', origin='v1',
         moved_from='find=noun_rules.py:73, message=noun_rules.py:87',
         statement='A singular pronoun subject does not take a plural predicate noun (Is duine mé, not Is daoine mé).',
         good={'text': '[Irish BLiMP dev pair 167]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 167]', 'split': 'dev'},
         check=rule('noun.pred_number', pred_number_pairs, pred_number_msg)),
    dict(_M, id='noun.pronoun_number', level='hard', feature='nominative_number', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:697, message=case_rules.py:710',
         statement='É / í are singular, so the noun they identify is singular too (Sin é mo pheann; Ba mhoncaí é sin), not a plural form.',
         good={'text': '[Irish BLiMP dev pair 170]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 170]', 'split': 'dev'},
         check=rule('noun.pronoun_number', pronoun_number_pairs, pronoun_number_msg)),
    dict(_M, id='v2.is_iomai_plural', level='hard', feature='nominative_number', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4861, message=grammar_rules.py:4866',
         statement='Is iomaí takes a singular noun (is iomaí duine).',
         good={'text': 'Is iomaí duine a tháinig.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Is iomaí daoine a tháinig.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.is_iomai_plural', is_iomai_pairs, _v2_is_iomai_plural_message)),
]
