"""7_copula_bí / copula_forms: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc, _mut
from ga_helpers.clause_rules import neg_h_msg, neg_h_ok, neg_h_pairs


# from copula_rules.py:11 (verbatim)
PUNCT = {",", ".", "?", "!", ";", ":", "…"}

# from copula_rules.py:14 (verbatim)
SUBJ_PRON = {"mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad", "tusa", "mise", "seisean", "sise", "sinne", "sibhse", "siadsan", "thú"}

# from copula_rules.py:15 (verbatim)
VOWEL = "aeiouáéíóú"

# from copula_rules.py:18 (verbatim)
def _vowel_or_fh(w):
    w = w.lower()
    return w[:1] in VOWEL or w[:2] == "fh"

# from copula_rules.py:48 (verbatim)
def rel_bi_pairs(s):
    """[Irish BLiMP dev pair 339], not *[Irish BLiMP dev pair 339]: with the subject relativised and no overt subject after the verb, a bhfuil / a raibh is wrong."""
    out = []
    T = s.tokens
    for h in T:
        a, v, x = _at(s, h.id + 1), _at(s, h.id + 2), _at(s, h.id + 3)
        head_ok = h.upos in ("NOUN", "PROPN") or (h.upos == "PRON" and _lc(h) in ("mise", "tusa", "seisean", "sise", "sinne", "sibhse", "siadsan", "muidne")) \
            or (h.upos == "ADV" and _lc(h) in ("inniu", "anois", "inné", "amárach", "anocht", "aréir"))        # [Irish BLiMP dev pair 726], Ní inniu atá sé ag dul
        if not (head_ok and a is not None and v is not None and x is not None and _lc(a) == "a" and a.upos in ("PART", "SCONJ")
                and _lc(v) in ("bhfuil", "raibh") and x.upos in ("ADP", "ADJ", "ADV", "PART")):
            continue
        j = x.id + 1
        if x.upos == "ADP":                                      # ina banríon / mar chara: the noun inside the predicate is not a subject
            while _at(s, j) is not None and _at(s, j).upos != "NOUN" and _at(s, j).form not in PUNCT and j < x.id + 4:
                j += 1
            j += 1
        subject = False
        while True:
            q = _at(s, j)
            if q is None or q.form in PUNCT:
                break
            if q.upos in ("NOUN", "PROPN") or (q.upos == "PRON" and _lc(q) in SUBJ_PRON):
                subject = True
                break
            j += 1
        if not subject:
            out.append((h, a, v))
    return out

# from copula_rules.py:78 (verbatim)
def rel_bi_msg(s, i):
    want = "atá" if _lc(i[2]) == "bhfuil" else "a bhí"
    return f"A relative clause whose subject is '{i[0].form}' itself has no subject after the verb, so it takes the independent form '{want}', not 'a {i[2].form}' (an bhean atá mar chara liom)."

# from copula_rules.py:84 (verbatim)
def ba_rel_pairs(s):
    out = []
    for h in s.tokens:
        b, n = _at(s, h.id + 1), _at(s, h.id + 2)
        if (h.upos in ("NOUN", "PROPN") and b is not None and n is not None and _lc(b) == "ba" and n.form.isalpha() and _vowel_or_fh(n.form)
                and n.upos in ("ADJ", "NOUN", "ADV")):            # not a pronoun: 'ba ea', 'ba í' are main-clause copulas (IDT 3 cases)
            out.append((h, b, n))
    return out

# from copula_rules.py:94 (verbatim)
def ba_rel_msg(s, i):
    return f"In a relative clause 'ba' becomes 'ab' before a vowel or fh: '{i[0].form} ab {i[2].form}' (an múinteoir ab fhearr liom)."

# from copula_rules.py:98 (verbatim)
def nar_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "nár" and n is not None and n.form.isalpha() and _vowel_or_fh(n.form) and n.upos in ("ADJ", "NOUN"):
            pos = getattr(n, "bnm_pos", frozenset())
            if pos and "verb" not in pos:
                out.append((t, n))
    return out

# from copula_rules.py:109 (verbatim)
def nar_msg(s, i):
    return f"The copula 'nár' becomes 'nárbh' before a vowel or fh: 'nárbh {i[1].form}' (an rud nárbh fhíor)."

# from grammar_rules.py:751 (verbatim)
def nar_len_pairs(s):
    out = []
    for t, n in zip(s.tokens, s.tokens[1:]):
        m = _mut(n)
        if _lc(t) in ("nár", "níor") and n.upos in ("ADJ", "NOUN") and m and m[0] == "none" and m[1] in "bcdfgmpst" and n.form.isalpha():
            out.append((t, n))
    return out

# from grammar_rules.py:760 (verbatim)
def nar_len_msg(s, i):
    return f"After '{i[0].form}' the copula predicate is lenited: '{i[0].form} {i[1].form[0]}h{i[1].form[1:]}' (nár mhaith leo)."

# from grammar_rules.py:4218 (verbatim)
def a_bhfuil_ina_pairs(s):
    """[Irish BLiMP dev pair 338]: a bhfuil never takes ina ([Irish BLiMP dev pair 338]); a bhfuil needs its own complement."""
    T = s.tokens
    return [(b, c) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "a" and _lc(b) == "bhfuil" and _lc(c) in ("ina", "inar", "ar")] if False else \
           [(b, c) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "a" and _lc(b) == "bhfuil" and _lc(c) == "ina"]

# from grammar_rules.py:4311 (verbatim)
def narbh_a_pairs(s):
    """[Irish BLiMP dev pair 660]: nárbh / níorbh need a copula complement (Nárbh fhéidir leat?)."""
    T = s.tokens
    return [(T[0], T[1])] if len(T) > 3 and _lc(T[0]) in ("nárbh", "níorbh") and _lc(T[1]) == "a" else []

# from grammar_rules.py:4853 (verbatim)
def ata_lenition_pairs(s):
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "atá" and b.form.isalpha() and getattr(b, "mutstate", None) and b.mutstate[0] == "lenition" and b.upos in ("ADJ", "NOUN", "ADP")]

# from grammar_rules.py:4937 (verbatim)
def niorbh_lenition_pairs(s):
    """Nárbh pandaí: níorbh / nárbh / gurbh lenite the next word (Nárbh phandaí)."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if _lc(a) in ("níorbh", "nárbh", "gurbh", "arbh") and b.form.isalpha() and b.form.islower() and b.form[0] in "bcfgmp" and not (len(b.form) > 1 and b.form[1] == "h") and getattr(b, "mutstate", None) and b.mutstate[0] == "none":
            out.append((a, b))
    return out

# from grammar_rules.py:4225 (verbatim: inline lambda, the message of rule clause.a_bhfuil_ina)
_clause_a_bhfuil_ina_message = lambda s, i: "'a bhfuil ina ...': the relative form with ina is 'atá ina ...' (M'iníon atá ina banríon)."

# from grammar_rules.py:4317 (verbatim: inline lambda, the message of rule copula.narbh_a)
_copula_narbh_a_message = lambda s, i: "'nárbh a ...': nárbh needs a copula complement; for 'there is no such thing' use 'Níl a leithéid de rud ann'."

# from grammar_rules.py:4858 (verbatim: inline lambda, the message of rule v2.ata_lenition)
_v2_ata_lenition_message = lambda s, i: f"'atá {i[1].form}': 'atá' does not lenite the next word."

# from grammar_rules.py:4947 (verbatim: inline lambda, the message of rule v2.niorbh_no_lenition)
_v2_niorbh_no_lenition_message = lambda s, i: f"'{i[0].form} {i[1].form}': '{i[0].form}' lenites the next word: '{i[0].form} {i[1].form[0]}h{i[1].form[1:]}'."


_M = dict(phenomenon='7_copula_bí', status="migrated")
RULES = [
    dict(_M, id='clause.a_bhfuil_ina', level='soft', feature='copula_forms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4218, message=grammar_rules.py:4225',
         statement='A subject relative with ina takes atá (atá ina banríon), not a bhfuil.',
         good={'text': '[Irish BLiMP dev pair 338]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 338]', 'split': 'dev'},
         check=rule('clause.a_bhfuil_ina', a_bhfuil_ina_pairs, _clause_a_bhfuil_ina_message)),
    dict(_M, id='clause.neg_h', level='soft', feature='copula_forms', placement_confidence='low', origin='v1',
         moved_from='find=clause_rules.py:89, holds=clause_rules.py:99, message=clause_rules.py:103',
         statement='After the negative copula ní, é / í / iad take h- (Ní hé).',
         good={'text': 'Ní hé Seán a bhí ann.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Ní é Seán a bhí ann.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('clause.neg_h', neg_h_pairs, neg_h_msg, holds=neg_h_ok)),
    dict(_M, id='copula.ba_relative', level='hard', feature='copula_forms', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:84, message=copula_rules.py:94',
         statement='Ba -> ab before a vowel or fh (an rud ab fhearr liom).',
         good={'text': '[Irish BLiMP dev pair 337]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 337]', 'split': 'dev'},
         check=rule('copula.ba_relative', ba_rel_pairs, ba_rel_msg)),
    dict(_M, id='copula.nar_narbh', level='hard', feature='copula_forms', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:98, message=copula_rules.py:109',
         statement='Nár -> nárbh before a vowel or fh with the copula; verbs keep nár.',
         good={'text': '[Irish BLiMP dev pair 341]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 341]', 'split': 'dev'},
         check=rule('copula.nar_narbh', nar_pairs, nar_msg)),
    dict(_M, id='copula.narbh_a', level='soft', feature='copula_forms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4311, message=grammar_rules.py:4317',
         statement='Nárbh needs a copula complement, not the particle a.',
         good={'text': '[Irish BLiMP dev pair 660]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 660]', 'split': 'dev'},
         check=rule('copula.narbh_a', narbh_a_pairs, _copula_narbh_a_message)),
    dict(_M, id='copula.relative_bi', level='hard', feature='copula_forms', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:48, message=copula_rules.py:78',
         statement='A subject relative takes atá / a bhí; a bhfuil / a raibh needs an overt subject after it.',
         good={'text': '[Irish BLiMP dev pair 330]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 330]', 'split': 'dev'},
         check=rule('copula.relative_bi', rel_bi_pairs, rel_bi_msg)),
    dict(_M, id='discourse.nar_lenition', level='soft', feature='copula_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:751, message=grammar_rules.py:760',
         statement='Nár / níor + a copula predicate lenites it (nár mhaith leo).',
         good={'text': '[Irish BLiMP dev pair 463]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 463]', 'split': 'dev'},
         check=rule('discourse.nar_lenition', nar_len_pairs, nar_len_msg)),
    dict(_M, id='v2.ata_lenition', level='hard', feature='copula_forms', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4853, message=grammar_rules.py:4858',
         statement='Atá does not lenite the next word (atá breoite).',
         good={'text': 'Sin an fear atá breoite.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Sin an fear atá bhreoite.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.ata_lenition', ata_lenition_pairs, _v2_ata_lenition_message)),
    dict(_M, id='v2.niorbh_no_lenition', level='hard', feature='copula_forms', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4937, message=grammar_rules.py:4947',
         statement='Níorbh / nárbh / gurbh / arbh lenite the next word (Nárbh phandaí).',
         good={'text': 'Nárbh phandaí iad?', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Nárbh pandaí iad?', 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.niorbh_no_lenition', niorbh_lenition_pairs, _v2_niorbh_no_lenition_message)),
]
