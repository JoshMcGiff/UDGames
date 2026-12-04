"""5_articles_determiners / article_in_prepositions: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import VOWELS, _m


# from grammar_rules.py:2487 (verbatim)
AN_PREP = {"de", "do", "faoi", "ó", "i", "le", "trí"}

# from grammar_rules.py:2488 (verbatim)
NA_PREP = {"i", "le"}

# from grammar_rules.py:2489 (verbatim)
def uncontr_pairs(s):
    out = []
    for t in s.tokens:
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if n is None or t.upos != "ADP":
            continue
        if _lc(t) in AN_PREP and n.form == "an" and n.upos == "DET" and m is not None and m.upos in ("NOUN", "PROPN", "ADJ"):
            out.append((t, n))
        elif _lc(t) in NA_PREP and _lc(n) == "na" and n.upos == "DET" and m is not None and m.upos in ("NOUN", "ADJ"):
            out.append((t, n))
    return out

# from grammar_rules.py:2502 (verbatim)
def uncontr_rel_pairs(s):
    out = []
    for t in s.tokens:
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if n is not None and m is not None and _lc(t) in ("le", "ó", "faoi", "trí") and t.upos == "ADP" and _lc(n) == "a" and n.upos == "PART" and m.upos in ("VERB", "AUX"):
            out.append((t, n))
    return out

# from grammar_rules.py:2512 (verbatim)
def sa_vowel_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "sa" and t.upos == "ADP" and n is not None and n.upos in ("NOUN", "PROPN") and n.form[:1].lower() in VOWELS:
            out.append((t, n))
    return out

# from grammar_rules.py:2521 (verbatim)
def sa_plural_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "sa" and t.upos == "ADP" and n is not None and n.upos == "NOUN" and "plNom" in getattr(n, "nslots", ()) and "sgNom" not in getattr(n, "nslots", ()) and (getattr(n, "nprof", None) or {}).get("nom_number") == "pl":
            out.append((t, n))
    return out

# from grammar_rules.py:4201 (verbatim)
_ECLIPSING_ADP_AN = {"tríd", "thar"}

# from grammar_rules.py:4204 (verbatim)
def eclipsing_adp_an_lenited_pairs(s):
    """[Irish BLiMP dev pair 299] / thar an bhád: tríd an, thar an take eclipsis (tríd an gcathair, thar an mbóthar), not lenition."""
    T = s.tokens
    out = []
    for k in range(len(T) - 2):
        a, b, c = T[k], T[k + 1], T[k + 2]
        if _lc(a) in _ECLIPSING_ADP_AN and _lc(b) == "an" and c.upos in ("NOUN", "PROPN") and _lc(c).startswith(("bh", "ch", "dh", "fh", "gh", "mh", "ph", "th")) and c.form.isalpha() and c.form[2:3].islower() and not _lc(c).startswith("bhf"):
            out.append((a, c))
    return out

# from grammar_rules.py:4255 (verbatim)
_SA_LEN = _re.compile(r"^[bcfgmp][aeiouáéíóúlnr]", _re.I)

# from grammar_rules.py:4258 (verbatim)
def sa_unlenited_pairs(s):
    """sa Gearmáin / sa chathair: sa (in + the article) lenites b, c, f, g, m, p (sa Ghearmáin, sa bhaile); d, t, s stay."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "sa" and b.upos in ("NOUN", "PROPN") and b.form.isalpha() and _SA_LEN.match(b.form) and b.form[0].lower() in "bcfgmp"]

# from grammar_rules.py:4958 (verbatim)
def don_masc_s_pairs(s):
    """don shliabh: don/den/ón/faoin + a masculine noun: s is not lenited (don sliabh); fem nouns take t-."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if _lc(a) in ("don", "den", "ón", "faoin", "leis an") and b.upos == "NOUN" and b.form.lower().startswith("sh") and getattr(b, "mutstate", None) and b.mutstate[0] == "lenition":
            pr = getattr(b, "nprof", None) or {}
            if pr.get("gender") == "masc" and pr.get("number") == "sg":
                out.append((a, b))
    return out

# re-created: the message of rule determiner.sa_before_vowel is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_determiner_sa_before_vowel_message = _m("'sa' becomes 'san' before a vowel (san oifig), not '{a} {b}'.")

# re-created: the message of rule determiner.sa_plural is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_determiner_sa_plural_message = _m("'sa' is singular: before a plural noun it is 'sna' (sna siopaí), not '{a} {b}'.")

# re-created: the message of rule determiner.uncontracted_prep_article is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_determiner_uncontracted_prep_article_message = _m("'{a} {b}' contracts: de an = den, do an = don, faoi an = faoin, ó an = ón, i an = sa / san, i na = sna, le an = leis an.")

# re-created: the message of rule determiner.uncontracted_prep_rel is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_determiner_uncontracted_prep_rel_message = _m("'{a} {b}' contracts before a verb: le a = lena, ó a = óna, faoi a = faoina.")

# from grammar_rules.py:4215 (verbatim: inline lambda, the message of rule noun.eclipsing_adp_an_lenited)
_noun_eclipsing_adp_an_lenited_message = lambda s, i: f"'{i[0].form} an {i[1].form}': after '{i[0].form} an' the noun is eclipsed, not lenited (tríd an gcathair, thar an mbóthar)."

# from grammar_rules.py:4264 (verbatim: inline lambda, the message of rule noun.sa_unlenited)
_noun_sa_unlenited_message = lambda s, i: f"'sa {i[1].form}': sa lenites the next word: 'sa {i[1].form[0]}h{i[1].form[1:]}'."

# from grammar_rules.py:4970 (verbatim: inline lambda, the message of rule v2.don_masc_s)
_v2_don_masc_s_message = lambda s, i: f"'{i[0].form} {i[1].form}': after the article a masculine noun beginning with s is not lenited ('{i[0].form} {i[1].form[0]}{i[1].form[2:]}')."


_M = dict(phenomenon='5_articles_determiners', status="migrated")
RULES = [
    dict(_M, id='determiner.sa_before_vowel', level='hard', feature='article_in_prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2512, message=grammar_rules.py:2533',
         statement='Sa becomes san before a vowel (san oifig, not sa oifig).',
         good={'text': 'Tá sé san oifig.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá sé sa oifig.', 'split': 'rule note (no dev pair)'},
         check=rule('determiner.sa_before_vowel', sa_vowel_pairs, _determiner_sa_before_vowel_message)),
    dict(_M, id='determiner.sa_plural', level='hard', feature='article_in_prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2521, message=grammar_rules.py:2533',
         statement='Sa is singular; before a plural noun it is sna (sna siopaí, not sa siopaí).',
         good={'text': 'Tá siad sna siopaí.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá siad sa siopaí.', 'split': 'rule note (no dev pair)'},
         check=rule('determiner.sa_plural', sa_plural_pairs, _determiner_sa_plural_message)),
    dict(_M, id='determiner.uncontracted_prep_article', level='hard', feature='article_in_prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2489, message=grammar_rules.py:2533',
         statement='A preposition + the article contracts (den, don, faoin, ón, sa, sna, leis an): de an chapall is den chapall.',
         good={'text': 'Thit sé den chapall.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Thit sé de an chapall.', 'split': 'rule note (no dev pair)'},
         check=rule('determiner.uncontracted_prep_article', uncontr_pairs, _determiner_uncontracted_prep_article_message)),
    dict(_M, id='determiner.uncontracted_prep_rel', level='hard', feature='article_in_prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2502, message=grammar_rules.py:2533',
         statement='le / ó / faoi / trí + relative a contract before a verb (lena, óna, faoina).',
         good={'text': 'Sin an fear lena raibh mé ag caint.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Sin an fear le a raibh mé ag caint.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('determiner.uncontracted_prep_rel', uncontr_rel_pairs, _determiner_uncontracted_prep_rel_message)),
    dict(_M, id='noun.eclipsing_adp_an_lenited', level='soft', feature='article_in_prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4204, message=grammar_rules.py:4215',
         statement='After tríd an / thar an the noun is not lenited (tríd an margadh).',
         good={'text': 'tríd an margadh / gcathair: eclipsis', 'split': 'rule note (no dev pair)'},
         bad={'text': '[Irish BLiMP dev pair 299, good sentence]', 'split': 'rule note (no dev pair)'},
         check=rule('noun.eclipsing_adp_an_lenited', eclipsing_adp_an_lenited_pairs, _noun_eclipsing_adp_an_lenited_message)),
    dict(_M, id='noun.sa_unlenited', level='soft', feature='article_in_prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4258, message=grammar_rules.py:4264',
         statement='Sa lenites the next noun (sa charráiste, not sa carráiste).',
         good={'text': '[Irish BLiMP dev pair 278]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 278]', 'split': 'dev'},
         check=rule('noun.sa_unlenited', sa_unlenited_pairs, _noun_sa_unlenited_message)),
    dict(_M, id='v2.don_masc_s', level='hard', feature='article_in_prepositions', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4958, message=grammar_rules.py:4970',
         statement='After don / den / ón / faoin a masculine noun beginning with s is not lenited (den sliabh, not den shliabh).',
         good={'text': 'Chuaigh sé suas den sliabh.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Chuaigh sé suas den shliabh.', 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.don_masc_s', don_masc_s_pairs, _v2_don_masc_s_message)),
]
