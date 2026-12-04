"""5_articles_determiners / article_mutation: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _at, _base, _lc, _ms, _mut
from ga_helpers.grammar_rules import _m


# from case_rules.py:618 (verbatim)
def dental_pairs(s):
    out = []
    for a in s.tokens:
        n = _at(s, a.id + 1)
        if _lc(a) == "an" and a.upos == "DET" and n is not None and n.upos == "NOUN" and n.form.isalpha() and _ms(n) and _ms(n)[1] in "dt":
            out.append((a, n))
    return out

# from case_rules.py:627 (verbatim)
def dental_ok(s, i):
    return (_mut(i[1]) or ("",))[0] != "lenition"

# from case_rules.py:631 (verbatim)
def dental_msg(s, i):
    return f"After 'an' a noun beginning with d or t is not lenited: 'an {_base(i[1])}' (an deoch, an teach, an dinnéar)."

# from case_rules.py:635 (verbatim)
TPREFIX_TRIGGERS = ("an", "sa", "san", "den", "don", "faoin", "leis", "ón", "'n", "ag", "ar")

# from case_rules.py:638 (verbatim)
def tprefix_gen_pairs(s):
    """The t-prefix on a vowel after an belongs to a masculine NOMINATIVE (an t-uisce). A genitive (an ime, an urlacain) or a feminine noun takes none. IDT: 230 with a masculine nominative reading, 2 without (an t-eagla, an t-easpa). An s-initial genitive does take ts (an tsagairt)."""
    out = []
    for a in s.tokens:
        n = _at(s, a.id + 1)
        if _lc(a) == "an" and a.upos == "DET" and n is not None and n.upos == "NOUN" and n.form[:2].lower() == "t-" and n.form.replace("-", "").isalpha() and _mut(n) and _mut(n)[1] == "V":
            if getattr(n, "masc_nom", True) is False:
                out.append((a, n))                                # no masculine nominative reading: ime is a genitive (and a feminine noun), so an t-ime is wrong
    return out

# from case_rules.py:649 (verbatim)
def tprefix_stray_pairs(s):
    out = []
    for p in s.tokens:
        w = _at(s, p.id + 1)
        if w is not None and w.form[:2].lower() == "t-" and _mut(w) and _mut(w)[0] == "t-prefix" and _lc(p) not in TPREFIX_TRIGGERS:
            out.append((p, w))
    return out

# from case_rules.py:658 (verbatim)
def tprefix_stray_msg(s, i):
    return f"A t-prefix needs the article straight before it: '{i[1].form}' after '{i[0].form}' (an ithe ime, not an ithe t-ime)."

# from case_rules.py:662 (verbatim)
def tprefix_gen_ok(s, i):
    return (_mut(i[1]) or ("",))[0] != "t-prefix"

# from case_rules.py:666 (verbatim)
def tprefix_gen_msg(s, i):
    return f"A masculine genitive that begins with a vowel takes no t-prefix after 'an': '{i[0].form} an {_base(i[1])}' (blas an urlacain, ag ithe an ime)."

# from grammar_rules.py:2759 (verbatim)
def na_vowel_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "na" and t.upos == "DET" and n is not None and n.upos in ("NOUN", "ADJ", "PROPN") and n.form.isalpha() and n.form[:1] in "aeiouáéíóú":
            out.append((t, n))
    return out

# from grammar_rules.py:2832 (verbatim)
def na_lenited_pairs(s):
    """na + a lenited noun / adjective (na phápa): the article na never lenites; plural takes h- or eclipsis (genitive), a feminine genitive singular takes nothing. 'na = ina is excluded."""
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        p = _at(s, t.id - 1)
        if _lc(t) == "na" and t.form == t.form.lower() and t.upos == "DET" and n is not None and n.upos in ("NOUN", "PROPN", "ADJ") and n.form.isalpha() \
                and n.mutstate is not None and n.mutstate[0] == "lenition" and n.form.lower() != "mhárach" and not (p is not None and p.form in ("'", "\u2019", "‘")):
            out.append((t, n))
    return out

# from grammar_rules.py:3996 (verbatim)
def article_dental_lenited_pairs(s):
    """an theach / sa theach: after the article an (and sa = i + an) d and t are not lenited (an doras, sa teach)."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if _lc(a) in ("an", "sa") and a.upos in ("DET", "ADP") and _re.match(r"^(th|dh)[a-záéíóú]", b.form) and b.form.isalpha() and _lc(b) not in ("dhá", "dhia", "dhó", "dhéag"):
            out.append((a, b))
    return out

# re-created: the message of rule determiner.na_before_vowel is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_determiner_na_before_vowel_message = _m("After 'na' a vowel-initial noun takes h: 'na h{b}'.")

# re-created: the message of rule determiner.na_lenited is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_determiner_na_lenited_message = _m("'na' does not lenite the next word: '{b}' should not be lenited after na (na mná, na pápaí).")

# from grammar_rules.py:4006 (verbatim: inline lambda, the message of rule noun.article_dental_lenited)
_noun_article_dental_lenited_message = lambda s, i: f"After '{i[0].form}' d and t are not lenited: '{i[0].form} {i[1].form[0]}{i[1].form[2:]}' (an doras, sa teach)."


_M = dict(phenomenon='5_articles_determiners', status="migrated")
RULES = [
    dict(_M, id='determiner.na_before_vowel', level='hard', feature='article_mutation', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2759, message=grammar_rules.py:2533',
         statement='Na takes h- before a vowel-initial noun or adjective (na hoíche, not na oíche).',
         good={'text': '[Irish BLiMP dev pair 179]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 179]', 'split': 'dev'},
         check=rule('determiner.na_before_vowel', na_vowel_pairs, _determiner_na_before_vowel_message)),
    dict(_M, id='determiner.na_lenited', level='hard', feature='article_mutation', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2832, message=grammar_rules.py:2533',
         statement='The article na never lenites (na páistí, not na pháistí).',
         good={'text': 'Tá na páistí sa bhaile.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá na pháistí sa bhaile.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('determiner.na_lenited', na_lenited_pairs, _determiner_na_lenited_message)),
    dict(_M, id='noun.article_dental_lenited', level='hard', feature='article_mutation', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3996, message=grammar_rules.py:4006',
         statement='After an / sa a noun beginning with t or d is not lenited (an teach, sa teach; not an theach).',
         good={'text': '[Irish BLiMP dev pair 177]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 177]', 'split': 'dev'},
         check=rule('noun.article_dental_lenited', article_dental_lenited_pairs, _noun_article_dental_lenited_message)),
    dict(_M, id='noun.dental_after_an', level='hard', feature='article_mutation', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:618, holds=case_rules.py:627, message=case_rules.py:631',
         statement='After an a noun beginning with d or t is not lenited (an deoch, an teach, an dinnéar).',
         good={'text': '[Irish BLiMP dev pair 177]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 177]', 'split': 'dev'},
         check=rule('noun.dental_after_an', dental_pairs, dental_msg, holds=dental_ok)),
    dict(_M, id='noun.tprefix_genitive', level='hard', feature='article_mutation', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:638, holds=case_rules.py:662, message=case_rules.py:666',
         statement='A t-prefix on a vowel after an belongs to a masculine nominative (an t-uisce); a genitive or a feminine noun takes none (ag ithe an ime).',
         good={'text': '[Irish BLiMP dev pair 175]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 175]', 'split': 'dev'},
         check=rule('noun.tprefix_genitive', tprefix_gen_pairs, tprefix_gen_msg, holds=tprefix_gen_ok)),
    dict(_M, id='noun.tprefix_stray', level='soft', feature='article_mutation', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:649, message=case_rules.py:658',
         statement='A t-prefix needs an / sa / san straight before it (an ithe ime, not an ithe t-ime).',
         good={'text': '[Irish BLiMP dev pair 213]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 213]', 'split': 'dev'},
         check=rule('noun.tprefix_stray', tprefix_stray_pairs, tprefix_stray_msg)),
]
