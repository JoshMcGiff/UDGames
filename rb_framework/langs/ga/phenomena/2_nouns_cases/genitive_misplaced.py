"""2_nouns_cases / genitive_misplaced: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import _BI_FORMS, _m


# from grammar_rules.py:3350 (verbatim)
def _gonly(t):
    sl = getattr(t, "nslots", ()) or ()
    return t.upos == "NOUN" and t.form.isalpha() and not t.form[:1].isupper() and set(sl) == {"sgGen"} and getattr(t, "nom", None) is False

# from grammar_rules.py:3355 (verbatim)
def _kid_deprels(s, t):
    return [k.deprel for k in s.tokens if k.head == t.id]

# from grammar_rules.py:3359 (verbatim)
def gen_before_inf_a_pairs(s):
    """chun fostaíocht a chur ar fáil (not fostaíochta a chur): the object fronted before 'a' + verbal noun is nominative."""
    out = []
    for t in s.tokens:
        if not _gonly(t) or not t.deprel.startswith("obj"):
            continue
        p, a, v = _at(s, t.id - 1), _at(s, t.id + 1), _at(s, t.id + 2)
        if p is None or a is None or v is None or _lc(a) != "a" or a.upos != "PART":
            continue
        if not (getattr(v, "isvn", False) and v.upos == "NOUN") or not (p.upos in ("ADP", "VERB", "PUNCT", "SCONJ", "NUM", "ADJ", "PROPN", "DET") or p.deprel.startswith("nsubj")):
            continue
        if any(d in ("det", "nmod", "amod") for d in _kid_deprels(s, t)):
            continue
        out.append((t, v))
    return out

# from grammar_rules.py:3379 (verbatim)
def cen_genitive_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _gonly(t) and p is not None and _lc(p) == "cén":
            out.append((p, t))
    return out

# from grammar_rules.py:3390 (verbatim)
_OBJ_GEN_EXEMPT = {"teagaisc", "probháide"}

# verbs that take no object: a genitive after them is never their object ('Cá ndeachaigh do líonta iascaigh?')
_NO_OBJECT_VERBS = {"téigh", "tar", "imigh", "fan", "éirigh", "tit", "rith", "siúil", "suigh", "seas", "codail", "fill", "teith", "snámh"}


def _noun_modifier(s, t):
    """t follows 'article / possessive + noun' (do líonta iascaigh, an hata fir): it is that noun's genitive modifier, which is
    right, whatever the parser attached it to"""
    p, pp = _at(s, t.id - 1), _at(s, t.id - 2)
    return p is not None and p.upos == "NOUN" and pp is not None and pp.upos == "DET"

# from grammar_rules.py:3393 (verbatim)
def gen_object_of_verb_pairs(s):
    """Fuair duine bás, not báis: a bare object of a finite verb is nominative; a form BuNaMo knows only as genitive cannot be it."""
    out = []
    for t in s.tokens:
        if not _gonly(t) or not t.deprel.startswith("obj") or _lc(t) in _OBJ_GEN_EXEMPT:
            continue
        hd = _at(s, t.head)
        if hd is None or hd.upos != "VERB" or getattr(hd, "isvn", False) or _lc(hd).endswith(("tar", "thar", "fear", "tear", "far")):
            continue
        if (hd.lemma or "").lower() in _NO_OBJECT_VERBS or _noun_modifier(s, t):
            continue
        p = _at(s, t.id - 1)
        if p is None or p.upos in ("ADP", "DET", "ADJ", "NUM") or _kid_deprels(s, t):
            continue
        out.append((hd, t))
    return out

# from grammar_rules.py:3418 (verbatim)
_BI_LEMMAS = {"bí", "is", "tá", "bheith"}

# from grammar_rules.py:3420 (verbatim)
_OKD = ("obj", "advmod", "xcomp", "amod", "conj")

# from grammar_rules.py:3423 (verbatim)
def _gany(t):
    sl = getattr(t, "nslots", ()) or ()
    return t.upos in ("NOUN", "ADJ") and t.form.isalpha() and not t.form[:1].isupper() and set(sl) == {"sgGen"} and getattr(t, "nom", None) is False

# from grammar_rules.py:3428 (verbatim)
def _finverb(p):
    return p is not None and p.upos == "VERB" and not getattr(p, "isvn", False) and (p.lemma or "").lower() not in _BI_LEMMAS and _lc(p) not in _BI_FORMS and not _lc(p).startswith(("níl", "tá", "bhí", "raibh", "bhfuil"))

# from grammar_rules.py:3432 (verbatim)
def gen_after_verb_pairs(s):
    """Tháinig méadú, not méadaithe; Fuair duine bás, not báis: a genitive-only form right after the verb (or after the verb + its subject)."""
    out = []
    for t in s.tokens:
        if not _gany(t) or _lc(t) in _OBJ_GEN_EXEMPT or not t.deprel.startswith(_OKD) or [d for d in _kid_deprels(s, t) if d not in ("conj", "cc", "punct")]:
            continue
        if _noun_modifier(s, t):
            continue
        p = _at(s, t.id - 1)
        n = _at(s, t.id + 1)
        if n is not None and n.upos in ("NOUN", "PROPN", "ADJ") and n.deprel.startswith(("nmod", "amod")):
            continue
        if t.upos == "ADJ" and not t.form.lower().endswith(("aithe", "ithe")):
            continue                                            # cinnte, cliste, éigin: ordinary adjectives; only the -aithe / -ithe genitive of a verbal noun is the target
        if _finverb(p):
            out.append((p, t))
            continue
        for k in (2, 3, 4):
            v = _at(s, t.id - k)
            if v is None or not _finverb(v):
                continue
            mid = [_at(s, t.id - j) for j in range(1, k)]
            if all(m is not None and m.upos in ("NOUN", "PROPN", "PRON", "DET", "NUM", "ADJ") for m in mid) and any(m.deprel.startswith("nsubj") for m in mid):
                out.append((v, t))
            break
    return out

# from grammar_rules.py:3461 (verbatim)
def gen_after_numeral_pairs(s):
    return [(_at(s, t.id - 1), t) for t in s.tokens
            if _gany(t) and t.upos == "NOUN" and _at(s, t.id - 1) is not None and _at(s, t.id - 1).upos == "NUM" and _at(s, t.id - 1).form.isdigit()]

# from grammar_rules.py:3469 (verbatim)
def gen_after_sin_pairs(s):
    return [(_at(s, t.id - 1), t) for t in s.tokens
            if _gany(t) and t.upos == "NOUN" and _at(s, t.id - 1) is not None and _lc(_at(s, t.id - 1)) in ("sin", "seo", "siúd") and t.deprel.startswith("nsubj")]

# from grammar_rules.py:3475 (verbatim)
_POSS = {"mo", "do", "a", "ár", "bhur", "lena", "dá", "ina", "dár", "ónár", "lenár", "inár", "dom", "óna", "fána", "dena"}

# from grammar_rules.py:3478 (verbatim)
def gen_poss_after_verb_pairs(s):
    out = []
    for t in s.tokens:
        p, q = _at(s, t.id - 1), _at(s, t.id - 2)
        if not _gany(t) or t.upos != "NOUN" or p is None or _lc(p) not in _POSS or p.upos not in ("DET", "ADP") or q is None:
            continue
        if not (q.upos in ("VERB", "SCONJ", "CCONJ") or (q.upos == "ADP" and _lc(q) in ("chun", "le", "do"))):
            continue
        if [d for d in _kid_deprels(s, t) if d != "nmod:poss"]:
            continue
        n = _at(s, t.id + 1)
        if n is not None and n.upos in ("NOUN", "PROPN") and n.deprel.startswith("nmod"):
            continue
        out.append((p, t))
    return out

# from grammar_rules.py:3502 (verbatim)
def gen_conjunct_pairs(s):
    """caismirt is clampar / chun teicneolaíocht, táirgí agus ceangail: in a coordination the nouns share a case; a genitive-only noun next to a nominative-only one is the odd one out."""
    out = []
    for t in s.tokens:
        if not _gany(t) or t.upos != "NOUN" or _lc(t) in ("comhair", "taobh", "dhiaidh", "ndiaidh"):
            continue
        p = _at(s, t.id - 1)
        if p is not None and (p.upos in ("NOUN", "PROPN", "NUM") and _lc(p) != "deara") or [d for d in _kid_deprels(s, t) if d in ("det", "nmod", "amod", "nummod")]:
            continue
        mates = [k for k in s.tokens if (k.head == t.id and k.deprel == "conj") or (t.deprel == "conj" and k.id == t.head)]
        n1, n2 = _at(s, t.id + 1), _at(s, t.id + 2)
        if n1 is not None and n2 is not None and (_lc(n1) in ("agus", "is", "nó", "ná", ",") and n2.upos == "NOUN"):
            mates.append(n2)
        for u in mates:
            sl = getattr(u, "nslots", ()) or ()
            if u.upos == "NOUN" and u.form.isalpha() and sl and all(x.endswith("Nom") for x in sl) and abs(u.id - t.id) <= 4:
                out.append((u, t))
                break
    return out

# from grammar_rules.py:3526 (verbatim)
def gen_poss_object_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if not _gany(t) or t.upos != "NOUN" or not t.deprel.startswith("obj") or p is None or _lc(p) not in _POSS or p.upos != "DET":
            continue
        hd = _at(s, t.head)
        if hd is None or hd.upos != "VERB" or getattr(hd, "isvn", False) or [d for d in _kid_deprels(s, t) if d != "nmod:poss"]:
            continue
        out.append((hd, t))
    return out

# from rulebank.py:479 (verbatim)
def _find_genitive_as_argument(s):
    """A subject or object of a VERB needs a nominative-type noun form. If BuNaMo knows the written form ONLY as a genitive
    (fiáin: the genitive of fián; tí: the genitive of teach) it cannot be right here. Needs `--retag` (tokens carry t.nom)."""
    out = []
    for t in s.tokens:
        h = s.head_of(t)
        if not (t.upos == "NOUN" and t.deprel.split(":")[0] in ("nsubj", "obj") and h and h.upos == "VERB" and getattr(t, "nom", None) is False):
            continue
        p = s.by_id(t.id - 1)
        if p is not None and p.upos == "DET":                  # aintín a máthar: skip the possessive/article
            p = s.by_id(t.id - 2)
        if p is not None and p.upos in ("NOUN", "PROPN"):      # it follows a noun: a genitive MODIFIER (tinneas clainne), not an argument
            continue
        if (p is not None and p.upos == "NUM") or any(c.deprel.split(":")[0] == "nummod" for c in s.children(t)):
            continue                                            # trí bliana, ceithre bliana: the form after a numeral
        out.append((h, t))
    return out

# re-created: the message of rule noun.cen_genitive is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_cen_genitive_message = _m("After '{a}' the noun is nominative (Cén áit, Cén fáth), not the genitive form '{b}'.")

# re-created: the message of rule noun.gen_after_numeral is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_after_numeral_message = _m("After the number '{a}' the noun is nominative singular, not the genitive form '{b}' (9 scéim).")

# re-created: the message of rule noun.gen_after_sin is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_after_sin_message = _m("After '{a}' the noun is nominative (Sin aicíd), not the genitive form '{b}'.")

# re-created: the message of rule noun.gen_after_verb is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_after_verb_message = _m("After the verb '{a}' the noun is nominative: '{b}' is a genitive form (Tháinig méadú, Fuair sé bás, Rinne sí scrúdú).")

# re-created: the message of rule noun.gen_before_inf_a is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_before_inf_a_message = _m("'{a}' is a genitive form, but an object placed before 'a' + a verbal noun is nominative (chun fostaíocht a chur ar fáil, tuairim a thabhairt, not the genitive).")

# re-created: the message of rule noun.gen_object_of_verb is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_object_of_verb_message = _m("The object of '{a}' needs the nominative: '{b}' is a genitive form (Fuair sé bás, Rinne sí iarracht).")

# re-created: the message of rule noun.gen_poss_after_verb is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_poss_after_verb_message = _m("After '{a}' the possessed noun is nominative (a mháthair, a tuairim), not the genitive form '{b}'.")

# re-created: the message of rule noun.gen_poss_object is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_gen_poss_object_message = _m("The object of '{a}' is nominative after a possessive (a mhalairt, a thuairim), not the genitive form '{b}'.")

# from grammar_rules.py:3523 (verbatim: inline lambda, the message of rule noun.gen_conjunct)
_noun_gen_conjunct_message = lambda s, i: f"'{i[1].form}' is a genitive form but '{i[0].form}', coordinated with it, is nominative: both take the same case (caismirt is clampar)."


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='case.genitive_form_as_subject_or_object', level='soft', feature='genitive_misplaced', placement_confidence='medium', origin='v1',
         moved_from='find=rulebank.py:479, message=string',
         statement='A form that can only be genitive is not the subject or object of a verb.',
         good={'text': '[Irish BLiMP dev pair 583]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 583]', 'split': 'dev'},
         check=rule('case.genitive_form_as_subject_or_object', _find_genitive_as_argument, 'This form is genitive, but a subject or object needs the nominative form: Chonaic mé teach, not Chonaic mé tí.')),
    dict(_M, id='noun.cen_genitive', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3379, message=grammar_rules.py:2533',
         statement='After cén the noun is nominative (Cén áit), not genitive (Cén áite).',
         good={'text': 'Cén áit a bhfuil tú?', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Cén áite a bhfuil tú?', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.cen_genitive', cen_genitive_pairs, _noun_cen_genitive_message)),
    dict(_M, id='noun.gen_after_numeral', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3461, message=grammar_rules.py:2533',
         statement='After a digit the noun is nominative singular (9 scéim), not genitive.',
         good={'text': 'Tá 9 scéim ann.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá 9 scéime ann.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.gen_after_numeral', gen_after_numeral_pairs, _noun_gen_after_numeral_message)),
    dict(_M, id='noun.gen_after_sin', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3469, message=grammar_rules.py:2533',
         statement='After sin / seo / siúd the noun is nominative (Sin aicíd), not genitive.',
         good={'text': 'Sin aicíd.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Sin aicíde.', 'split': 'rule note (no dev pair)'},
         check=rule('noun.gen_after_sin', gen_after_sin_pairs, _noun_gen_after_sin_message)),
    dict(_M, id='noun.gen_after_verb', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3432, message=grammar_rules.py:2533',
         statement='A noun right after a finite non-bí verb is nominative (Fuair duine bás), not a genitive-only form.',
         good={'text': 'Fuair duine bás.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Fuair duine báis.', 'split': 'rule note (no dev pair)'},
         check=rule('noun.gen_after_verb', gen_after_verb_pairs, _noun_gen_after_verb_message)),
    dict(_M, id='noun.gen_before_inf_a', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3359, message=grammar_rules.py:2533',
         statement='An object placed before a + a verbal noun is nominative (chun fostaíocht a chur ar fáil).',
         good={'text': 'Rinne sé é chun fostaíocht a chur ar fáil.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Rinne sé é chun fostaíochta a chur ar fáil.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.gen_before_inf_a', gen_before_inf_a_pairs, _noun_gen_before_inf_a_message)),
    dict(_M, id='noun.gen_conjunct', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3502, message=grammar_rules.py:3523',
         statement='Coordinated nouns take the same case (caismirt is clampar).',
         good={'text': 'Bhí caismirt is clampar ann.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Bhí caismirte is clampar ann.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.gen_conjunct', gen_conjunct_pairs, _noun_gen_conjunct_message)),
    dict(_M, id='noun.gen_object_of_verb', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3393, message=grammar_rules.py:2533',
         statement='The bare object of a finite verb is nominative (Fuair sé bás), not a genitive-only form.',
         good={'text': 'Fuair sé bás inné.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Fuair sé báis inné.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.gen_object_of_verb', gen_object_of_verb_pairs, _noun_gen_object_of_verb_message)),
    dict(_M, id='noun.gen_poss_after_verb', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3478, message=grammar_rules.py:2533',
         statement='After a possessive the possessed noun is nominative (a máthair, a tuairim), not genitive.',
         good={'text': 'Ghlaoigh a máthair uirthi.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Ghlaoigh a máthar uirthi.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.gen_poss_after_verb', gen_poss_after_verb_pairs, _noun_gen_poss_after_verb_message)),
    dict(_M, id='noun.gen_poss_object', level='hard', feature='genitive_misplaced', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3526, message=grammar_rules.py:2533',
         statement='A possessed noun as the object of a verb is nominative (a malairt), not genitive.',
         good={'text': 'Rinne sé a malairt.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Rinne sé a malairte.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.gen_poss_object', gen_poss_object_pairs, _noun_gen_poss_object_message)),
]
