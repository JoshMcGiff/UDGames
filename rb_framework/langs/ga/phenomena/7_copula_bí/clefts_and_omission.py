"""7_copula_bí / clefts_and_omission: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc


# from copula_rules.py:149 (verbatim)
def is_ata_pairs(s):
    out = []
    for p in s.tokens:
        c, a = _at(s, p.id + 1), _at(s, p.id + 2)
        if c is not None and a is not None and _lc(c) in ("is", "ba") and _lc(a) == "atá" and p.upos in ("NOUN", "PROPN") and _lc(p) not in ("fad", "mar"):
            out.append((c, a))
    return out

# from copula_rules.py:158 (verbatim)
def is_ata_msg(s, i):
    return "'is atá' is not a pattern: after a focused noun the copula is followed by 'ea' (Innealtóir bogearraí is ea mé), or the focus comes straight after 'is' (Is mise atá ann)."

# from copula_rules.py:162 (verbatim)
UNSTRESSED = {"mé", "tú", "sé", "sí", "sinn", "sibh", "siad", "thú"}

# from copula_rules.py:163 (verbatim)
STRESSED = {"mé": "mise", "tú": "tusa", "thú": "tusa", "sé": "seisean", "sí": "sise", "sinn": "sinne", "sibh": "sibhse", "siad": "siadsan"}

# from copula_rules.py:166 (verbatim)
def cleft_pron_pairs(s):
    T = s.tokens
    if len(T) > 2 and _lc(T[0]) in UNSTRESSED and _lc(T[1]) in ("a", "ar") and T[1].upos in ("PART", "SCONJ"):
        return [(T[0], T[1])]
    return []

# from copula_rules.py:173 (verbatim)
def cleft_pron_msg(s, i):
    return f"A pronoun that is the focus of a cleft without 'is' has its emphatic form: '{STRESSED.get(_lc(i[0]), i[0].form).capitalize()} a ...' (Mise a chuaigh go Gaillimh), not '{i[0].form} a ...'."

# from copula_rules.py:177 (verbatim)
def leis_name_pairs(s):
    return [(t, _at(s, t.id + 1)) for t in s.tokens if _lc(t) == "leis" and t.upos == "ADP" and _at(s, t.id + 1) is not None and _at(s, t.id + 1).upos == "PROPN" and _at(s, t.id + 1).form.lower() not in ("dé", "dia", "luain", "máirt", "céadaoin", "déardaoin", "aoine", "sathairn", "domhnaigh", "domhnach", "satharn")]       # leis Dé Céadaoin: a day

# from copula_rules.py:181 (verbatim)
def leis_name_msg(s, i):
    return f"'leis' is 'with him' or 'le' + 'an': before a name it is 'le' ('Le {i[1].form} a théann sí')."

# from copula_rules.py:185 (verbatim)
def bi_cleft_pairs(s):
    out = []
    T = s.tokens
    if len(T) > 4 and _lc(T[0]) in ("tá", "bhí", "beidh", "bheadh", "bíonn", "bhíodh") and T[1].upos in ("ADP", "ADV", "SCONJ"):
        for q in T[2:5]:
            nxt = _at(s, q.id + 1)
            if _lc(q) == "a" and q.upos in ("PART", "SCONJ") and nxt is not None and nxt.upos == "VERB" and not getattr(nxt, "isvn", False):
                out.append((T[0], q))
                break
    return out

# from copula_rules.py:197 (verbatim)
def bi_cleft_msg(s, i):
    return f"A cleft is introduced by the copula, not by 'bí': 'Ba go Luimneach a chuaigh sé', not '{i[0].form} go Luimneach a chuaigh sé'."

# from grammar_rules.py:3770 (verbatim)
def cleft_missing_copula_pairs(s):
    """Síle a thit / É a fheicim / Máire a d'ith with no 'Is': a sentence-initial é / í / iad or bare proper name followed by the relative 'a' and a verb.
    Emphatic pronouns (Eisean a thug ...) occur in the gold text, so only é / í / iad and PROPN are checked."""
    T = s.tokens
    if len(T) < 3 or _lc(T[1]) != "a" or T[2].upos not in ("VERB", "AUX"):
        return []
    t = T[0]
    if _lc(t) in ("é", "í", "iad"):
        return [(t, T[1])]
    return []

# from grammar_rules.py:4073 (verbatim)
_EMPH_SUBJ = {"mé", "tú", "sinn", "sibh"}

# from grammar_rules.py:4076 (verbatim)
def copula_unemphatic_name_pairs(s):
    """Is mé Máire / Is tú Seán: when the copula joins mé, tú, sinn or sibh to a name the emphatic form is used (Is mise Máire)."""
    T = s.tokens
    if len(T) >= 3 and _lc(T[0]) == "is" and _lc(T[1]) in _EMPH_SUBJ and T[2].upos == "PROPN":
        return [(T[1], T[2])]
    return []

# from grammar_rules.py:4929 (verbatim)
def is_dot_pairs(s):
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "is" and b.upos == "PUNCT" and b.form in (".", "!", "?")]

# from grammar_rules.py:3792 (verbatim: inline lambda, the message of rule clause.cleft_missing_copula)
_clause_cleft_missing_copula_message = lambda s, i: f"'{i[0].form} a ...' needs the copula in front: 'Is {i[0].form.lower() if i[0].upos != 'PROPN' else i[0].form} a ...' (Is é a fheicim; Is í Síle a thit)."

# from grammar_rules.py:4084 (verbatim: inline lambda, the message of rule copula.copula_unemphatic_name)
_copula_copula_unemphatic_name_message = lambda s, i: f"'Is {i[0].form} {i[1].form}': the emphatic form is needed: 'Is {i[0].form}se {i[1].form}' (Is mise Máire)."

# from grammar_rules.py:4934 (verbatim: inline lambda, the message of rule v2.is_incomplete)
_v2_is_incomplete_message = lambda s, i: "'Is' cannot end a clause: it needs a predicate (Is liomsa)."


_M = dict(phenomenon='7_copula_bí', status="migrated")
RULES = [
    dict(_M, id='clause.cleft_missing_copula', level='hard', feature='clefts_and_omission', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3770, message=grammar_rules.py:3792',
         statement='A cleft starts with the copula: Is í Síle a thit, not Síle a thit / É a fheicim.',
         good={'text': '[Irish BLiMP dev pair 374]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 374]', 'split': 'dev'},
         check=rule('clause.cleft_missing_copula', cleft_missing_copula_pairs, _clause_cleft_missing_copula_message)),
    dict(_M, id='copula.bi_cleft', level='hard', feature='clefts_and_omission', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:185, message=copula_rules.py:197',
         statement='A cleft is introduced by the copula, not by bí: a sentence does not start with bí + a focus + a + a finite verb.',
         good={'text': '[Irish BLiMP dev pair 328]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 328]', 'split': 'dev'},
         check=rule('copula.bi_cleft', bi_cleft_pairs, bi_cleft_msg)),
    dict(_M, id='copula.cleft_pronoun', level='hard', feature='clefts_and_omission', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:166, message=copula_rules.py:173',
         statement='The focus pronoun is emphatic (Mise a chuaigh).',
         good={'text': '[Irish BLiMP dev pair 334]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 334]', 'split': 'dev'},
         check=rule('copula.cleft_pronoun', cleft_pron_pairs, cleft_pron_msg)),
    dict(_M, id='copula.copula_unemphatic_name', level='hard', feature='clefts_and_omission', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4076, message=grammar_rules.py:4084',
         statement='When the copula joins mé / tú / sinn / sibh to a name, the emphatic form is used (Is mise Máire).',
         good={'text': 'Is mise Máire.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Is mé Máire.', 'split': 'rule docstring (no dev pair)'},
         check=rule('copula.copula_unemphatic_name', copula_unemphatic_name_pairs, _copula_copula_unemphatic_name_message)),
    dict(_M, id='copula.is_ata', level='hard', feature='clefts_and_omission', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:149, message=copula_rules.py:158',
         statement="'is atá' after a noun is not a pattern (is ea).",
         good={'text': '[Irish BLiMP dev pair 333]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 333]', 'split': 'dev'},
         check=rule('copula.is_ata', is_ata_pairs, is_ata_msg)),
    dict(_M, id='copula.leis_name', level='hard', feature='clefts_and_omission', placement_confidence='medium', origin='v1',
         moved_from='find=copula_rules.py:177, message=copula_rules.py:181',
         statement='Leis + a name should be le (Le John).',
         good={'text': '[Irish BLiMP dev pair 335]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 335]', 'split': 'dev'},
         check=rule('copula.leis_name', leis_name_pairs, leis_name_msg)),
    dict(_M, id='v2.is_incomplete', level='hard', feature='clefts_and_omission', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4929, message=grammar_rules.py:4934',
         statement='Is cannot end a clause: it needs a predicate (Is liomsa).',
         good={'text': 'Cé leis an leabhar seo? Is liomsa.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Cé leis an leabhar seo? Is.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.is_incomplete', is_dot_pairs, _v2_is_incomplete_message)),
]
