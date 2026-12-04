"""8_clause_structure_word_order / relative_clauses: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _lc
from ga_helpers.clause_rules import dep_form_pairs, na_ok, na_pairs
from ga_helpers.grammar_rules import CLAUSE_END, PP_PRON, _LENITED_START, _fin, _is_aut, _m, _verb_after, go_relcl_pairs
from ga_helpers.rulebank import _has_marker, _vocative


# from clause_rules.py:396 (verbatim)
def dep_form_ok(s, i):
    return i[1].mutstate[0] == "eclipsis"

# from clause_rules.py:400 (verbatim)
def dep_form_msg(s, i):
    return f"After the relative particle 'a', '{i[1].form}' is a dependent form and is eclipsed (a bhfaca, a bhfuil), not lenited; the lenited form after 'a' is the independent one (a chonaic)."

# from clause_rules.py:476 (verbatim)
def na_msg(s, i):
    return f"'ná {i[1].form}': ná goes with an imperative or a subjunctive wish (Ná déan sin; Ná raibh maith agat). For a negative statement or a relative clause use nach / níor / nár."

# from grammar_rules.py:1354 (verbatim)
PERSON_HEADS = {"fear", "bean", "duine", "páiste", "buachaill", "cailín", "mac", "iníon", "múinteoir", "daoine", "fir", "mná", "leanaí", "páistí", "buachaillí", "cailíní", "dochtúir", "garda", "oibrí", "scríbhneoir", "file", "ceoltóir", "údar"}

# from grammar_rules.py:1355 (verbatim)
DEP_FORMS = {"bhfuil", "raibh", "bhfaca", "ndearna", "bhfuair", "ndeachaigh", "dtáinig", "mbeidh", "mbeadh"}

# from grammar_rules.py:1359 (verbatim)
PLACE_HEADS = {"teach", "scoil", "baile", "cathair", "seomra", "siopa", "tír", "contae", "ceantar", "oifig", "halla", "eaglais", "clós", "gairdín"}      # not áit: an adverbial relative of place needs none (áit a raibh sé)

# from grammar_rules.py:1362 (verbatim)
def _definite_subject(T, k):
    """the word at k starts a definite subject: an / na + a noun, a name, or a pronoun (teach a mbeidh na páistí; but teach a bhfuil cúig sheomra is existential)"""
    return k < len(T) and ((T[k].upos == "DET" and _lc(T[k]) in ("an", "na")) or T[k].upos in ("PROPN", "PRON"))

# from grammar_rules.py:1367 (verbatim)
def indirect_res_pairs(s):
    """An fear a bhfuil an madra: an indirect relative (a + a dependent form) on a PERSON head needs a resumptive: a preposition (aige), ann, or a possessive a (a mhac).
    IDT: 10 of 13 have a preposition, the other 3 a possessive a or are fragments."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-2]):
        base = getattr(t, "mutbase", None) or (t.form.lower()[0] + t.form.lower()[2:] if len(t.form) > 2 and t.form[1] == "h" and t.form[0].lower() in "bcdfgmpst" else t.form.lower())
        if t.upos in ("NOUN", "PROPN") and (base in PERSON_HEADS or _lc(t) in PERSON_HEADS or (base in PLACE_HEADS and _definite_subject(T, i + 3))) and _lc(T[i + 1]) == "a" and _lc(T[i + 2]) in DEP_FORMS:
            j, has = i + 3, False
            while j < len(T) and T[j].form not in CLAUSE_END and _lc(T[j]) not in ("agus", "ach", "nó"):
                x = T[j]
                if x.upos == "ADP" or _lc(x) in PP_PRON or _lc(x) in ("ann", "ina", "a", "á", "inti", "iontu"):
                    has = True
                j += 1
            if not has:
                out.append((t, T[i + 2]))
    return out

# from grammar_rules.py:1386 (verbatim)
def indirect_res_msg(s, i):
    return f"'{i[0].form} a {i[1].form} ...' is an indirect relative: it needs a resumptive, usually a preposition with a pronoun (An fear a bhfuil an madra aige) or a possessive (a mhac)."

# from grammar_rules.py:1390 (verbatim)
def direct_res_pairs(s):
    """An leabhar a léigh Seán é: a direct relative (a + a verb) has no pronoun repeating its head. IDT: about 2 of 4,456 (a noun directly before a, an overt subject, then é / í / iad at the end)."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-3]):
        off = 1 if (i + 3 < len(T) - 0 and _lc(T[i + 1]) in ("d'", "d’")) else 0          # a d'ól Seán é: d' is part of the verb
        if i + 3 + off >= len(T):
            continue
        v, sj = T[i + 1 + off], T[i + 2 + off]
        if (_lc(t) == "a" and t.upos in ("PART", "SCONJ") and i > 0 and T[i - 1].upos in ("NOUN", "PROPN") and v.upos == "VERB" and _fin(v) and _lc(v) not in DEP_FORMS and not _is_aut(v)
                and not (v.mutstate and v.mutstate[0] == "eclipsis") and sj.upos in ("PROPN", "NOUN", "PRON") and _lc(sj) not in ("é", "í", "iad") and sj.form.isalpha()):
            j = i + 3 + off
            while j < len(T) and T[j].form not in CLAUSE_END and _lc(T[j]) not in ("agus", "ach", "nó"):
                j += 1
            last = T[j - 1]
            if j - 1 > i + 2 + off and _lc(last) in ("é", "í", "iad"):
                out.append((T[i - 1], v, last))
    return out

# from grammar_rules.py:1410 (verbatim)
def direct_res_msg(s, i):
    return f"In a direct relative the head is the object, so '{i[2].form}' repeats it: '{i[0].form} a {i[1].form} ...' (An leabhar a léigh Seán)."

# from grammar_rules.py:1455 (verbatim)
INTRANSITIVE = {"tar", "téigh", "imigh", "fan", "tit", "éirigh", "cónaigh", "siúil", "rith", "tuirling", "tosaigh", "críochnaigh", "stop", "tarlaigh"}

# from grammar_rules.py:1494 (verbatim)
def indirect_poss_pairs(s):
    """[Irish BLiMP dev pair 445], not a thagann: a head that is the possessor of the subject takes an indirect relative (eclipsis). Only an intransitive verb whose initial can show it; IDT: 0 (rachaidh has no visible mutation)."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-3]):
        v = T[i + 1]
        if (_lc(t) == "a" and t.upos in ("PART", "SCONJ") and i > 0 and T[i - 1].upos in ("NOUN", "PROPN") and v.upos == "VERB" and getattr(v, "vlemmas", frozenset()) & INTRANSITIVE
                and _lc(T[i + 2]) in ("a", "ár", "bhur") and T[i + 2].upos in ("DET", "PRON") and T[i + 3].upos == "NOUN" and v.form[:1].lower() in "bcdfgmpstaeiouáéíóú"
                and not (v.mutstate and v.mutstate[0] == "eclipsis")):
            out.append((T[i - 1], v))
    return out

# from grammar_rules.py:1507 (verbatim)
def indirect_poss_msg(s, i):
    return f"'{i[0].form} a {i[1].form} a ...': the head is the possessor of the subject, so this is an indirect relative and the verb is eclipsed (An bhean a dtagann a páistí ar scoil, not a thagann)."

# from grammar_rules.py:1574 (verbatim)
BI_INDEPENDENT = {"tá", "bhí", "beidh", "bheadh", "bíonn", "bhíodh", "bhíonn"}

# from grammar_rules.py:1575 (verbatim)
RESUMPTIVE_PRON = {"aige", "aici", "acu", "againn", "agam", "agat", "agaibh", "leis", "léi", "leo", "linn", "liom", "leat", "libh", "air", "uirthi", "orthu", "orm", "ort", "orainn", "oraibh", "dó", "di", "dóibh", "dom", "duit", "dúinn", "daoibh", "uaidh", "uaithi", "uathu"}

# from grammar_rules.py:1602 (verbatim)
def independent_bi_pairs(s):
    """An buachaill a bhí an madra aige, not a raibh: a person head + a + an independent bí form + an overt subject + a prepositional pronoun (aige) or a possessive a is an indirect relative: the dependent form. IDT: 0 (a bhí sí ag iarraidh, áit a bhí siad ar fáil have no prepositional pronoun)."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-4]):
        base = getattr(t, "mutbase", None) or (t.form.lower()[0] + t.form.lower()[2:] if len(t.form) > 2 and t.form[1] == "h" and t.form[0].lower() in "bcdfgmpst" else t.form.lower())
        if t.upos in ("NOUN", "PROPN") and (base in PERSON_HEADS or base in PLACE_HEADS) and _lc(T[i + 1]) == "a" and T[i + 1].upos in ("PART", "SCONJ") and _lc(T[i + 2]) in BI_INDEPENDENT:
            k = i + 3
            poss = T[k].upos == "DET" and _lc(T[k]) in ("a", "á", "ár")
            if not (poss or _definite_subject(T, k)):
                continue
            j, has = k, poss
            while j < len(T) and T[j].form not in CLAUSE_END and _lc(T[j]) not in ("agus", "ach", "nó"):
                if (_lc(T[j]) in RESUMPTIVE_PRON and T[j].upos == "ADP") or (base in PLACE_HEADS and _lc(T[j]) in ("ann", "ina", "inti", "iontu")):
                    has = True                                  # a place head: ann is its resumptive ([Irish BLiMP val pair 219] raibh siad ann)
                j += 1
            if has:
                out.append((t, T[i + 2]))
    return out

# from grammar_rules.py:1623 (verbatim)
def independent_bi_msg(s, i):
    return f"'{i[0].form} a {i[1].form} ...' is an indirect relative (the {i[0].form} is the possessor or the object of a preposition), so bí takes its dependent form: a raibh / a bhfuil / a mbeidh."

# from grammar_rules.py:1698 (verbatim)
def relative_a_missing_pairs(s):
    """An bainne d'ól Seán / An cupán bhris Pól: a sentence that opens an / na + a noun + a finite verb + a subject is a relative clause with no a (An bainne a d'ól Seán). IDT: 0."""
    T = s.tokens
    if len(T) > 4 and _lc(T[0]) in ("an", "na") and T[0].upos == "DET" and T[1].upos == "NOUN" and T[1].form.isalpha():
        v = _verb_after(T, 2)
        j = 3 if _lc(T[2]) in ("d'", "d’") else 2
        if v is not None and v.upos == "VERB" and _fin(v) and not getattr(v, "isva", False) and v.lemma.lower() not in ("is", "bí") and _lc(v) not in ("atá", "ata") and j + 1 < len(T) and T[j + 1].upos in ("PROPN", "PRON", "NOUN", "DET"):
            return [(T[1], v)]
    return []

# from grammar_rules.py:1709 (verbatim)
def relative_a_missing_msg(s, i):
    return f"'{i[0].form} {i[1].form} ...' needs the relative particle: '{i[0].form} a {i[1].form} ...' (An bainne a d'ól Seán)."

# from grammar_rules.py:1730 (verbatim)
RES_BY_PREP = {"ar": {"orm", "ort", "air", "uirthi", "orainn", "oraibh", "orthu"}, "ag": {"agam", "agat", "aige", "aici", "againn", "agaibh", "acu"},
               "le": {"liom", "leat", "leis", "léi", "linn", "libh", "leo"}, "do": {"dom", "duit", "dó", "di", "dúinn", "daoibh", "dóibh"}}

# from grammar_rules.py:1734 (verbatim)
def double_res_pairs(s):
    """An bord ar a bhfuil an leabhar air: with the preposition in front of a there is no pronoun (ar a bhfuil an leabhar), with the pronoun there is no preposition in front (a bhfuil an leabhar air). IDT: 0."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-2]):
        if _lc(t) in RES_BY_PREP and t.upos == "ADP" and _lc(T[i + 1]) == "a" and _lc(T[i + 2]) in DEP_FORMS:
            j = i + 3
            while j < len(T) and T[j].form not in CLAUSE_END and _lc(T[j]) not in ("agus", "ach", "nó"):
                if _lc(T[j]) in RES_BY_PREP[_lc(t)]:
                    out.append((t, T[j]))
                    break
                j += 1
    return out

# from grammar_rules.py:1749 (verbatim)
def double_res_msg(s, i):
    return f"'{i[0].form} a ... {i[1].form}': the preposition is stated twice. Either '{i[0].form} a bhfuil ...' (the preposition first, no pronoun) or 'a bhfuil ... {i[1].form}' (the pronoun, no preposition first)."

# from grammar_rules.py:1888 (verbatim)
def imper_stem_slot_pairs(s):
    """a bare imperative stem (tar, téigh, tabhair, faigh, clois, beir: BuNaMo lists no other reading) directly after an / a / ag / á / chun: a verbal noun belongs there (a theacht, ag teacht).
    Tag-independent: the parser calls tar a preposition (tar éis). IDT: 0."""
    out = []
    T = s.tokens
    for i, t in enumerate(T):
        if getattr(t, "imper_only", False) and i > 0:
            nxt = T[i + 1] if i + 1 < len(T) else None
            if nxt is not None and nxt.form.lower() in ("éis", "sáile", "sháile", "ceann", "chionn"):
                continue                                        # tar éis: the preposition
            out.append((T[i - 1], t))
    return out

# from grammar_rules.py:1902 (verbatim)
def imper_stem_slot_msg(s, i):
    return f"'{i[1].form}' is only the command form of the verb (as in 'tar anseo!'). After '{i[0].form}' a verbal noun is needed (a theacht, ag teacht, an teacht)."

# from grammar_rules.py:4020 (verbatim)
def rel_particle_missing_pairs(s):
    """An fear bhuail mé / Tá an buachaill bhuail an liathróid: a lenited verb straight after a noun needs the relative particle (an fear a bhuail)."""
    T = s.tokens
    out = []
    for k in range(1, len(T)):
        a, b = T[k - 1], T[k]
        if a.upos in ("NOUN", "PROPN") and b.upos == "VERB" and _fin(b) and _LENITED_START.match(b.form) and _lc(b) not in ("dhá", "dheich") \
                and not getattr(b, "isvn", False) and a.form.isalpha() and not _LENITED_START.match(a.form) and k >= 3 and T[k - 2].upos == "DET" and _fin(T[k - 3]):
            out.append((a, b))
    return out

# from grammar_rules.py:4605 (verbatim)
_POSS_SHORT = ("m’", "m'", "d’", "d'")

# from grammar_rules.py:4608 (verbatim)
def rel_poss_no_particle_pairs(s):
    """sa teach m'athair thóg: a lenited past verb after 'noun + possessed noun' with no particle (sa teach a thóg m'athair)."""
    T = s.tokens
    out = []
    for k, v in enumerate(T):
        if k < 3 or v.upos != "VERB" or not getattr(v, "mutstate", None) or v.mutstate[0] != "lenition" or not v.form.isalpha():
            continue
        sl = set(getattr(v, "vslots", ()) or ())
        if not sl or not any(x.startswith("Past") for x in sl):
            continue
        n2, n1 = T[k - 1], T[k - 2]
        if n2.form.lower().startswith(_POSS_SHORT) and n1.upos == "NOUN" and getattr(n1, "lex", None) == "NOUN" and any(x.upos == "DET" or _lc(x) in ("sa", "san", "ar", "leis") for x in T[max(0, k - 5):k - 2]):
            out.append((n1, v))
        elif k >= 4 and n2.upos == "NOUN" and _lc(n1) in ("m’", "m'", "d’", "d'", "mo", "do", "ár", "bhur") and T[k - 3].upos == "NOUN" and getattr(T[k - 3], "lex", None) == "NOUN" \
                and any(x.upos == "DET" or _lc(x) in ("sa", "san", "ar", "leis") for x in T[max(0, k - 6):k - 3]):
            out.append((T[k - 3], v))
    return out

# from rulebank.py:390 (verbatim)
def h_is_noun(s, v):
    h = s.head_of(v)
    return bool(h and h.upos == "NOUN")

# from rulebank.py:401 (verbatim)
def _find_cleft(s):
    """Clefts (csubj:cleft) and relative clauses (acl:relcl): both normally carry a relative particle."""
    return [(h, v) for v in s.tokens if v.deprel in ("csubj:cleft", "acl:relcl") and v.upos == "VERB" and not (getattr(v, "vvn", False) and h_is_noun(s, v))
            for h in [s.head_of(v)] if h and not _vocative(s, h)]

# from rulebank.py:498 (verbatim)
def _cleft_msg(s: Sent, inst: tuple) -> str:
    h, v = inst
    return (f"'{h.form}' comes before the verb '{v.form}' with no particle between them. In a plain Irish sentence the verb comes first: "
            f"'{v.form} ...'. If you meant 'it is {h.form} that ...', that needs 'is' and the particle 'a': Is {h.form} a {v.form} ...")

# re-created: the message of rule clause.go_for_relative is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_clause_go_for_relative_message = _m("A relative clause after a noun takes 'a' (direct) or 'a' + eclipsis, not '{a}': 'an rud a {b}'.")

# from grammar_rules.py:4032 (verbatim: inline lambda, the message of rule clause.rel_particle_missing)
_clause_rel_particle_missing_message = lambda s, i: f"'{i[0].form} {i[1].form}': after a noun a verb needs the relative particle: '{i[0].form} a {i[1].form}' (an fear a bhuail mé)."

# from grammar_rules.py:4627 (verbatim: inline lambda, the message of rule clause.rel_poss_no_particle)
_clause_rel_poss_no_particle_message = lambda s, i: f"'{i[0].form} ... {i[1].form}': a relative clause needs the particle 'a' before the lenited verb ('{i[0].form} a {i[1].form} ...')."


_M = dict(phenomenon='8_clause_structure_word_order', status="migrated")
RULES = [
    dict(_M, id='clause.dep_form_after_a', level='hard', feature='relative_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:383, holds=clause_rules.py:396, message=clause_rules.py:400',
         statement='Relative a + a dependent-only form is eclipsed (a bhfuil, a bhfaca), not lenited (a fhaca).',
         good={'text': '[Irish BLiMP dev pair 442]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 442]', 'split': 'dev'},
         check=rule('clause.dep_form_after_a', dep_form_pairs, dep_form_msg, holds=dep_form_ok)),
    dict(_M, id='clause.direct_relative_resumptive', level='hard', feature='relative_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1390, message=grammar_rules.py:1410',
         statement='A direct relative (noun + a + a verb + subject) has no pronoun repeating the head (a léigh Seán é).',
         good={'text': '[Irish BLiMP dev pair 444]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 444]', 'split': 'dev'},
         check=rule('clause.direct_relative_resumptive', direct_res_pairs, direct_res_msg)),
    dict(_M, id='clause.double_resumptive', level='hard', feature='relative_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1734, message=grammar_rules.py:1749',
         statement='An indirect relative marks the preposition once: before a (ar a bhfuil) or as a pronoun at the end (a bhfuil ... air), not both.',
         good={'text': 'An bord ar a bhfuil an leabhar.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'An bord ar a bhfuil an leabhar air.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.double_resumptive', double_res_pairs, double_res_msg)),
    dict(_M, id='clause.go_for_relative', level='soft', feature='relative_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2825, message=grammar_rules.py:2533',
         statement='A relative clause is introduced by a, not go / gur (an fear a chonaic mé).',
         good={'text': 'Sin an fear a chonaic mé inné.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Sin an fear go bhfaca mé inné.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('clause.go_for_relative', go_relcl_pairs, _clause_go_for_relative_message)),
    dict(_M, id='clause.imper_stem_slot', level='hard', feature='relative_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1888, message=grammar_rules.py:1902',
         statement='A verb-only imperative stem (tar, téigh, tabhair) directly after an / a / ag where a verbal noun belongs, whatever the parser calls it.',
         good={'text': '[Irish BLiMP dev pair 454]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 454]', 'split': 'dev'},
         check=rule('clause.imper_stem_slot', imper_stem_slot_pairs, imper_stem_slot_msg)),
    dict(_M, id='clause.independent_bi_indirect', level='hard', feature='relative_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1602, message=grammar_rules.py:1623',
         statement='An indirect relative with a resumptive takes the dependent form of bí (an fear a raibh an madra aige).',
         good={'text': 'Sin an fear a raibh an madra aige.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Sin an fear a bhí an madra aige.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('clause.independent_bi_indirect', independent_bi_pairs, independent_bi_msg)),
    dict(_M, id='clause.indirect_relative_possessive', level='hard', feature='relative_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1494, message=grammar_rules.py:1507',
         statement='Head + a + an intransitive verb + a possessive a + a noun needs an eclipsed verb (a dtagann a páistí).',
         good={'text': '[Irish BLiMP dev pair 445]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 445]', 'split': 'dev'},
         check=rule('clause.indirect_relative_possessive', indirect_poss_pairs, indirect_poss_msg)),
    dict(_M, id='clause.indirect_relative_resumptive', level='hard', feature='relative_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1367, message=grammar_rules.py:1386',
         statement='A person head + a + a dependent form needs a resumptive pronoun or preposition (an fear a bhfuil an madra aige).',
         good={'text': 'Sin an fear a bhfuil an madra aige.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Sin an fear a bhfuil an madra.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('clause.indirect_relative_resumptive', indirect_res_pairs, indirect_res_msg)),
    dict(_M, id='clause.na_imperative', level='soft', feature='relative_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:460, holds=clause_rules.py:470, message=clause_rules.py:476',
         statement='Ná goes with an imperative; for a negative statement / relative use nach, níor, nár. Standard-Irish rule.',
         good={'text': '[Irish BLiMP dev pair 450]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 450]', 'split': 'dev'},
         check=rule('clause.na_imperative', na_pairs, na_msg, holds=na_ok)),
    dict(_M, id='clause.rel_particle_missing', level='soft', feature='relative_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4020, message=grammar_rules.py:4032',
         statement='A finite verb directly after the noun it describes needs the relative particle a (an buachaill a bhuail an liathróid).',
         good={'text': 'Tá an buachaill a bhuail an liathróid anseo.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Tá an buachaill bhuail an liathróid anseo.', 'split': 'rule docstring (no dev pair)'},
         check=rule('clause.rel_particle_missing', rel_particle_missing_pairs, _clause_rel_particle_missing_message)),
    dict(_M, id='clause.rel_poss_no_particle', level='hard', feature='relative_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4608, message=grammar_rules.py:4627',
         statement="Missing relative a before lenited verb (sa teach m'athair thóg).",
         good={'text': '[Irish BLiMP dev pair 718]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 718]', 'split': 'dev'},
         check=rule('clause.rel_poss_no_particle', rel_poss_no_particle_pairs, _clause_rel_poss_no_particle_message)),
    dict(_M, id='clause.relative_a_missing', level='hard', feature='relative_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1698, message=grammar_rules.py:1709',
         statement='An / na + a noun + a finite verb + a subject at the start is a relative clause and needs a (An cupán a bhris Pól).',
         good={'text': 'An cupán a bhris Pól inné.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'An cupán bhris Pól inné.', 'split': 'rule docstring (no dev pair)'},
         check=rule('clause.relative_a_missing', relative_a_missing_pairs, relative_a_missing_msg)),
    dict(_M, id='relative.particle_missing', level='soft', feature='relative_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=rulebank.py:401, holds=rulebank.py:411, message=rulebank.py:498',
         statement='Also fires when a parser reads a subject-before-verb error as a cleft.',
         good={'text': '[Irish BLiMP dev pair 418]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 418]', 'split': 'dev'},
         check=rule('relative.particle_missing', _find_cleft, _cleft_msg, holds=_has_marker)),
]
