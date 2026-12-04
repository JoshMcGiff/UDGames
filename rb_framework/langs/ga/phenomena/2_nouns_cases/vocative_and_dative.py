"""2_nouns_cases / vocative_and_dative: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import LENITABLE, _at, _base, _lc, _mut


# from case_rules.py:173 (verbatim)
def vocative_pairs(s):
    out = []
    for p in s.tokens:
        w = _at(s, p.id + 1)
        if _lc(p) != "a" or w is None or not _mut(w) or _mut(w)[1] not in LENITABLE:
            continue
        nxt = _at(s, w.id + 1)
        frame = p.id == 1 and p.form == "A" and w.upos in ("NOUN", "PROPN") and nxt is not None and nxt.form in ("!", ",", ".", "?")      # A chailíní!  (a parser may call this A a possessive)
        if (p.upos == "PART" and w.upos == "NOUN" and (w.deprel.startswith("vocative") or p.id == 1)) or frame:
            out.append((p, w))
    return out

# from case_rules.py:186 (verbatim)
def vocative_ok(s, i):
    return _mut(i[1])[0] == "lenition"

# from case_rules.py:190 (verbatim)
def vocative_msg(s, i):
    return f"The vocative 'a' lenites the noun: 'a {_base(i[1])}' (a mhic, a chairde, a dheirfiúr)."

# from case_rules.py:598 (verbatim)
FIXED = [(("in", "éire"), "in Éirinn"), (("na", "héire"), "na hÉireann"), (("dáil", "éire"), "Dáil Éireann"), (("bolg-le-grian",), "bolg-le-gréin"), (("bolg", "-", "le", "-", "grian"), "bolg-le-gréin"), (("cur", "i", "gciall"), "cur i gcéill"),
         (("ó", "chríoch"), "ó chrích"), (("faoi", "dheara"), "faoi deara")]

# from case_rules.py:602 (verbatim)
def fixed_pairs(s):
    out = []
    low = [_lc(t) for t in s.tokens]
    for ph, right in FIXED:
        k = len(ph)
        for i in range(len(low) - k + 1):
            if tuple(low[i:i + k]) == ph:
                out.append((s.tokens[i], right))
    return out

# from case_rules.py:613 (verbatim)
def fixed_msg(s, i):
    return f"A fixed form keeps the old dative / genitive: '{i[1]}' (in Éirinn, na hÉireann, bolg-le-gréin, cur i gcéill, ó chrích)."

# from grammar_rules.py:3840 (verbatim)
def vocative_unslender_pairs(s):
    """A mhac! / A Sheán! / A Thomás!: a sentence-initial vocative of mac / Seán / Tomás / Séamus is slender (a mhic, a Sheáin, a Thomáis, a Shéamuis)."""
    T = s.tokens
    if len(T) >= 2 and T[0].form == "A" and _lc(T[1]) in ("mhac", "sheán", "thomás", "shéamus"):
        return [(T[0], T[1])]
    return []

# from grammar_rules.py:4406 (verbatim)
def eireann_genitive_pairs(s):
    """Tá Éireann in Eoraip: Éireann is the genitive (ar fud Éireann, Banc Éireann); on its own the form is Éire."""
    T = s.tokens
    out = []
    for k, t in enumerate(T):
        if t.form == "Éireann" and (k == 0 or T[k - 1].upos in ("VERB", "AUX", "PRON") or (T[k - 1].upos == "ADP" and _lc(T[k - 1]) in ("i", "in", "ar", "le", "ó", "go", "as", "chun"))):
            if k == 0 or _lc(T[k - 1]) not in ("chun", "ó", "fud", "timpeall", "trasna"):
                out.append((t,))
    return out

# from grammar_rules.py:4492 (verbatim)
def bun_os_ceann_pairs(s):
    T = s.tokens
    return [(a, c) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "bun" and _lc(b) == "os" and _lc(c) == "ceann"]

# from grammar_rules.py:4708 (verbatim)
def ceann_idiom_pairs(s):
    T = s.tokens
    out = []
    for k, (a, b) in enumerate(zip(T, T[1:])):
        if _lc(b) == "ceann" and (_lc(a) == "os" or (_lc(a) == "thar" and (k + 2 >= len(T) or T[k + 2].upos == "PUNCT"))):
            out.append((a, b))
    return out

# from grammar_rules.py:3848 (verbatim: inline lambda, the message of rule noun.vocative_unslender)
_noun_vocative_unslender_message = lambda s, i: f"The vocative of '{i[1].form}' is slender: a mhic, a Sheáin, a Thomáis, a Shéamuis."

# from grammar_rules.py:4417 (verbatim: inline lambda, the message of rule noun.eireann_genitive)
_noun_eireann_genitive_message = lambda s, i: "'Éireann' is the genitive (ar fud Éireann, Banc Éireann): on its own use 'Éire' (in Éirinn after in / i)."

# from grammar_rules.py:4497 (verbatim: inline lambda, the message of rule noun.bun_os_ceann)
_noun_bun_os_ceann_message = lambda s, i: "'bun os ceann' is not the fixed phrase: it is 'bun os cionn' (an old dative form kept in the idiom)."

# from grammar_rules.py:4717 (verbatim: inline lambda, the message of rule v2.os_thar_ceann)
_v2_os_thar_ceann_message = lambda s, i: f"'{i[0].form} ceann': the fixed phrase is '{i[0].form} cionn'."


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='noun.bun_os_ceann', level='hard', feature='vocative_and_dative', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4492, message=grammar_rules.py:4497',
         statement="In the idiom for 'upside down', os is followed by the old dative form cionn, not by ceann.",
         good={'text': '[Irish BLiMP dev pair 586]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 586]', 'split': 'dev'},
         check=rule('noun.bun_os_ceann', bun_os_ceann_pairs, _noun_bun_os_ceann_message)),
    dict(_M, id='noun.eireann_genitive', level='soft', feature='vocative_and_dative', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4406, message=grammar_rules.py:4417',
         statement='Éireann is the genitive; outside a genitive context the form is Éire / in Éirinn.',
         good={'text': '[Irish BLiMP dev pair 587]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 587]', 'split': 'dev'},
         check=rule('noun.eireann_genitive', eireann_genitive_pairs, _noun_eireann_genitive_message)),
    dict(_M, id='noun.fixed_forms', level='hard', feature='vocative_and_dative', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:602, message=case_rules.py:613',
         statement='Fixed phrases keep their old dative / genitive forms (in Éirinn, bolg le gréin).',
         good={'text': '[Irish BLiMP dev pair 184]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 184]', 'split': 'dev'},
         check=rule('noun.fixed_forms', fixed_pairs, fixed_msg)),
    dict(_M, id='noun.vocative_lenition', level='hard', feature='vocative_and_dative', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:173, holds=case_rules.py:186, message=case_rules.py:190',
         statement='A + a vocative noun is lenited (a mhic, a chairde).',
         good={'text': '[Irish BLiMP dev pair 191]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 191]', 'split': 'dev'},
         check=rule('noun.vocative_lenition', vocative_pairs, vocative_msg, holds=vocative_ok)),
    dict(_M, id='noun.vocative_unslender', level='hard', feature='vocative_and_dative', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3840, message=grammar_rules.py:3848',
         statement='A masculine vocative is slender (a mhic, a Sheáin), not a mhac.',
         good={'text': '[Irish BLiMP dev pair 588]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 588]', 'split': 'dev'},
         check=rule('noun.vocative_unslender', vocative_unslender_pairs, _noun_vocative_unslender_message)),
    dict(_M, id='v2.os_thar_ceann', level='hard', feature='vocative_and_dative', placement_confidence='medium', origin='v2',
         moved_from='find=grammar_rules.py:4708, message=grammar_rules.py:4717',
         statement='The fixed phrases are os cionn / thar cionn, not os ceann.',
         good={'text': '[Irish BLiMP dev pair 586]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 586]', 'split': 'dev'},
         check=rule('v2.os_thar_ceann', ceann_idiom_pairs, _v2_os_thar_ceann_message)),
]
