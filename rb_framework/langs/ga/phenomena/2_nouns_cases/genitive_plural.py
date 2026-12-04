"""2_nouns_cases / genitive_plural: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re
from ga_helpers.case_rules import _at, _base, _fragment, _gender, _lc, _ms, _mut
from ga_helpers.grammar_rules import _eclipse, _na_valid


# from case_rules.py:475 (verbatim)
ECLIPSABLE = set("bcdfgpt")

# from case_rules.py:478 (verbatim)
def na_genpl_pairs(s):
    out = []
    for art in s.tokens:
        n = _at(s, art.id + 1)
        if not (_lc(art) == "na" and art.upos == "DET" and n is not None and n.upos == "NOUN" and not getattr(n, "isvn", False) and getattr(n, "nslots", None) and _mut(n)):
            continue
        if not (_mut(n)[1] in ECLIPSABLE or _mut(n)[1] == "V"):
            continue
        sl = n.nslots
        head = _at(s, art.id - 1)
        by_form = "plGen" in sl and not (sl & {"plNom", "sgGen"}) and head is not None and head.upos == "NOUN"       # not after a verb or pronoun (Modhnóidh mé na paraiméadar): no genitive is possible there
        by_context = ("plGen" in sl and (n.deprel.startswith("nmod") or _fragment(s)) and head is not None and head.upos == "NOUN" and not getattr(head, "isvn", False))   # tús na dteachtaireachtaí: plNom = plGen, the place decides
        if by_form or by_context:
            out.append((art, n))
    return out

# from case_rules.py:495 (verbatim)
def na_genpl_ok(s, i):
    return (_mut(i[1]) or ("",))[0] == "eclipsis"

# from case_rules.py:499 (verbatim)
def na_genpl_msg(s, i):
    return f"After 'na' a genitive plural is eclipsed: 'na + eclipsed {i[1].form}' (tús na ndroichead, ainm na gcleití, ag úsáid na n-úirinéal)."

# from case_rules.py:503 (verbatim)
def na_masc_pairs(s):
    out = []
    for p in s.tokens:
        art, n = _at(s, p.id + 1), _at(s, p.id + 2)
        if (p.upos == "NOUN" and art is not None and n is not None and _lc(art) == "na" and art.upos == "DET" and n.upos == "NOUN" and not getattr(n, "isvn", False)
                and getattr(n, "nslots", None) and _gender(n) == "masc"):
            sl = n.nslots
            if "sgGen" in sl and "plGen" not in sl:
                out.append((p, n))
    return out

# from case_rules.py:519 (verbatim)
def na_masc_msg(s, i):
    return f"'na {i[1].form}' after '{i[0].form}': '{i[1].form}' is masculine, so the genitive plural has its own form (ag díol na ríomhchlár, barr na gcarn), not the singular genitive / nominative plural."

# from case_rules.py:670 (verbatim)
def na_tprefix_pairs(s):
    out = []
    for a in s.tokens:
        n = _at(s, a.id + 1)
        if _lc(a) == "na" and a.upos == "DET" and n is not None and _ms(n) and _ms(n)[0] == "t-prefix":
            out.append((a, n))
    return out

# from case_rules.py:679 (verbatim)
def na_tprefix_msg(s, i):
    return f"'na' never takes a t-prefix: 'na {_base(i[1])}' (ainm na sléibhte, not na tsléibhte)."

# from grammar_rules.py:2008 (verbatim)
COMPOUND_PREP_NOUNS = {"dtí", "ndiaidh", "diaidh", "dhiaidh", "fhonn", "fonn", "rith", "féidir", "measc", "mheasc", "gcoinne", "choinne", "aghaidh", "haghaidh", "feadh", "fheadh", "son", "réir",
                       "bhfianaise", "fianaise", "chois", "gcois", "thaobh", "dtaobh", "mbun", "bhun", "chúl", "gcúl", "gcionn", "chionn", "dtreo", "treo", "ndáil", "bhfochair", "ghar", "nghar"}

# from grammar_rules.py:2012 (verbatim)
def na_plgen_eclipsis_pairs(s):
    """ainm na gcleití, [Irish BLiMP dev pair 179]: after a noun, na + a genitive plural eclipses (urú) the noun. Only where the noun has a genitive plural reading and no singular genitive one. IDT: see the audit."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-1]):
        n = T[i + 1]
        if (i > 0 and _lc(t) == "na" and t.upos == "DET" and T[i - 1].upos == "NOUN" and _lc(T[i - 1]) not in COMPOUND_PREP_NOUNS and n.upos == "NOUN" and n.form.isalpha() and n.form.islower()
                and not getattr(n, "isvn", False) and n.head == T[i - 1].id):          # the second noun hangs off the first (a possessor), not off a verb (ghlacfaidh an Chomhairle na forálacha); go dtí na cluichí, i ndiaidh na paidreacha: a compound preposition, so na cluichí is not a possessor
            sl = getattr(n, "nslots", frozenset()) or frozenset()
            if "plGen" in sl and "sgGen" not in sl and n.mutstate and n.mutstate[0] == "none" and (n.mutstate[1] in "bcdfgpt" or n.mutstate[1] == "V"):
                out.append((t, n))
    return out

# from grammar_rules.py:2026 (verbatim)
def na_plgen_eclipsis_msg(s, i):
    return f"After 'na' a genitive plural is eclipsed (urú): '{i[0].form} {_eclipse(i[1].form)}' (ainm na gcleití, barr na gcarn)."

# from grammar_rules.py:2143 (verbatim)
def na_plnom_genitive_pairs(s):
    """barr na gcarn, [Irish BLiMP dev pair 180]: after a noun (or a verbal noun) na + a plural is GENITIVE, and a strong plural's genitive is not its nominative plural (cairn / carn, ríomhchláir / ríomhchlár). The noun must hang off
    the one before it (not off a verb: ghlacfaidh an Chomhairle na forálacha). IDT: 5 in 4,456 train+dev (na gcoincheapa, na gcomharchumainn: plural forms used as genitive plurals), 0 in test."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-1]):
        n = T[i + 1]
        if (i > 0 and _lc(t) == "na" and t.upos == "DET" and T[i - 1].upos == "NOUN" and _lc(T[i - 1]) not in COMPOUND_PREP_NOUNS and n.upos == "NOUN" and n.form.isalpha() and n.form.islower()
                and not getattr(n, "isvn", False) and n.head == T[i - 1].id and _na_valid(n) == {"plNom"}):
            out.append((t, n))
    return out

# from grammar_rules.py:2156 (verbatim)
def na_plnom_genitive_msg(s, i):
    return f"After a noun, 'na {i[1].form}' is a genitive plural, and '{i[1].form}' is the nominative plural: use the genitive plural (barr na gcarn, not na gcairn; ag díol na ríomhchlár)."

# from grammar_rules.py:4720 (verbatim)
def n_hyphen_consonant_pairs(s):
    return [(t, t) for t in s.tokens if re.match(r"^n-[bcdfghjklmpqrstvwxyz]", t.form.lower()) and t.upos not in ("PROPN", "X")]

# from grammar_rules.py:4724 (verbatim: inline lambda, the message of rule v2.n_hyphen_consonant)
_v2_n_hyphen_consonant_message = lambda s, i: f"'{i[0].form}': the n- prefix goes only before a vowel (na n-éin); a consonant is eclipsed (na mbád) or unchanged."


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='noun.na_genitive_plural', level='soft', feature='genitive_plural', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:478, holds=case_rules.py:495, message=case_rules.py:499',
         statement='Na + a noun that can only be a genitive plural is eclipsed (na ndroichead, na gcleití, na n-úirinéal).',
         good={'text': '[Irish BLiMP dev pair 179]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 179]', 'split': 'dev'},
         check=rule('noun.na_genitive_plural', na_genpl_pairs, na_genpl_msg, holds=na_genpl_ok)),
    dict(_M, id='noun.na_masculine_plural', level='soft', feature='genitive_plural', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:503, message=case_rules.py:519',
         statement='After a head noun, na + a masculine noun takes the genitive plural, not the nominative plural / genitive singular form.',
         good={'text': '[Irish BLiMP dev pair 178]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 178]', 'split': 'dev'},
         check=rule('noun.na_masculine_plural', na_masc_pairs, na_masc_msg)),
    dict(_M, id='noun.na_plgen_eclipsis', level='hard', feature='genitive_plural', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:2012, message=grammar_rules.py:2026',
         statement='A noun + na + a genitive plural: eclipsis (ainm na gcleití).',
         good={'text': '[Irish BLiMP dev pair 179]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 179]', 'split': 'dev'},
         check=rule('noun.na_plgen_eclipsis', na_plgen_eclipsis_pairs, na_plgen_eclipsis_msg)),
    dict(_M, id='noun.na_plnom_genitive', level='hard', feature='genitive_plural', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2143, message=grammar_rules.py:2156',
         statement='Na + a possessor hanging off the noun before it takes the genitive plural, not a nominative-only plural.',
         good={'text': '[Irish BLiMP dev pair 180]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 180]', 'split': 'dev'},
         check=rule('noun.na_plnom_genitive', na_plnom_genitive_pairs, na_plnom_genitive_msg)),
    dict(_M, id='noun.na_tprefix', level='hard', feature='genitive_plural', placement_confidence='medium', origin='v1',
         moved_from='find=case_rules.py:670, message=case_rules.py:679',
         statement='Na never takes a t-prefix (ainm na sléibhte, not na tsléibhte).',
         good={'text': '[Irish BLiMP dev pair 215]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 215]', 'split': 'dev'},
         check=rule('noun.na_tprefix', na_tprefix_pairs, na_tprefix_msg)),
    dict(_M, id='v2.n_hyphen_consonant', level='hard', feature='genitive_plural', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4720, message=grammar_rules.py:4724',
         statement='The n- prefix goes only before a vowel (na n-éan); a consonant is eclipsed (na mbád).',
         good={'text': 'Seo ainm na mbád.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Seo ainm na n-bád.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.n_hyphen_consonant', n_hyphen_consonant_pairs, _v2_n_hyphen_consonant_message)),
]
