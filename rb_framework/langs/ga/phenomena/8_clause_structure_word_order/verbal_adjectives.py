"""8_clause_structure_word_order / verbal_adjectives: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _lc
from ga_helpers.clause_rules import LENITABLE, _at, va_masc_pairs
from ga_helpers.grammar_rules import RESULTATIVE_VERBS, _lenite


# from clause_rules.py:108 (verbatim)
def va_pairs(s):
    out = []
    for n in s.tokens:
        w = _at(s, n.id + 1)
        if n.upos == "NOUN" and w is not None and w.upos in ("ADJ", "VERB") and getattr(w, "isva", False) and not getattr(w, "isadj", False) and w.mutstate and w.mutstate[1] in LENITABLE:
            out.append((n, w))
    return out

# from clause_rules.py:117 (verbatim)
def va_ok(s, i):
    return i[1].mutstate[0] != "lenition"

# from clause_rules.py:121 (verbatim)
def va_msg(s, i):
    return f"A verbal adjective ('{i[1].form}') after a noun is not usually lenited like an ordinary adjective (an bainne buailte, not an bainne bhuailte)."

# from clause_rules.py:374 (verbatim)
def va_masc_ok(s, i):
    return i[1].mutstate[0] != "lenition"

# from clause_rules.py:378 (verbatim)
def va_masc_msg(s, i):
    return f"After 'an' + a masculine singular noun ('{i[0].form}') the verbal adjective '{i[1].form}' is not lenited."

# from grammar_rules.py:1805 (verbatim)
def va_masc_lenited_pairs(s):
    """an doras dhúnta, an cupán bhriste, an t-éan thite: a masculine singular noun takes an UNLENITED adjective, and a predicate adjective is unlenited too, so a lenited verbal adjective is wrong under both readings.
    Only after an + a noun that cannot be a genitive (no sgGen reading). IDT: 0 verbal adjectives (the 3 lenited adjectives after a masculine noun are ordinary adjectives and stay soft)."""
    out = []
    T = s.tokens
    for i, n in enumerate(T[:-1]):
        a = T[i + 1]
        if i == 0 or n.upos != "NOUN" or T[i - 1].upos != "DET" or _lc(T[i - 1]) != "an" or not getattr(a, "isva", False) or not a.form.isalpha() or _lc(n) in INTENSIFIER_PREFIXES:
            continue
        prof = getattr(n, "nprof", None) or {}
        sl = getattr(n, "nslots", frozenset()) or frozenset()
        if prof.get("gender") == "masc" and "sgNom" in sl and "sgGen" not in sl and "plNom" not in sl and a.mutstate and a.mutstate[0] == "lenition":
            out.append((n, a))
    return out

# from grammar_rules.py:1821 (verbatim)
INTENSIFIER_PREFIXES = {"lán", "leath", "mí", "sár", "sean", "droch", "dea", "ard", "príomh", "comh", "il", "fíor", "buan", "bun", "lag", "neamh", "ró"}

# from grammar_rules.py:1824 (verbatim)
def va_masc_lenited_msg(s, i):
    return f"'{i[0].form}' is masculine, so the adjective after it is not lenited: '{i[0].form} {i[1].mutbase if getattr(i[1], 'mutbase', None) else i[1].form}' (an doras dúnta, not dhúnta)."

# from grammar_rules.py:1872 (verbatim)
def invented_va_pairs(s):
    """Chonaic mé an leabhar scríobhta: not a verbal adjective (scríofa). An unknown word that is a known verb stem + a participle ending whose real participle is another word. IDT: see the audit."""
    return [(t,) for t in s.tokens if getattr(t, "va_t", None)]

# from grammar_rules.py:1877 (verbatim)
def invented_va_msg(s, i):
    lemma, real = i[0].va_t
    return f"'{i[0].form}' is not a word I know. Did you mean the verbal adjective of '{lemma}': '{real}'? (a hint: attested variants such as baistithe exist)"

# from grammar_rules.py:1906 (verbatim)
def va_fem_unlenited_pairs(s):
    """an fhuinneog dhúnta, not an fhuinneog dúnta: an adjective that MODIFIES a feminine noun is lenited (DNTLS excepted). A participle that is the PREDICATE is not (Tá an fhuinneog dúnta),
    so only an attributive reading (amod) counts, and not after bí or a verb that takes a result (fág, coinnigh). IDT: 0 attributive cases; the 7 unlenited ones are all predicates (xcomp)."""
    out = []
    T = s.tokens
    for i, n in enumerate(T[:-1]):
        a = T[i + 1]
        if i == 0 or n.upos != "NOUN" or T[i - 1].upos != "DET" or _lc(T[i - 1]) != "an" or not getattr(a, "isva", False) or not a.form.isalpha() or a.deprel.split(":")[0] != "amod" or getattr(n, "isvn", False):
            continue
        prof = getattr(n, "nprof", None) or {}
        sl = getattr(n, "nslots", frozenset()) or frozenset()
        c0 = a.form.lower()[:1]
        if not (prof.get("gender") == "fem" and "sgNom" in sl and "sgGen" not in sl and "plNom" not in sl) or c0 not in "bcdfgmpt":
            continue
        if n.form.lower()[-1:] in "dntls" and c0 in "dt":
            continue                                            # the dental rule: no lenition of d / t after a noun ending in d n t l s
        if not (a.mutstate and a.mutstate[0] == "none"):
            continue
        head = s.head_of(n)
        if head is not None and (("bí" in (getattr(head, "vlemmas", ()) or ()) and n.deprel.split(":")[0] == "nsubj") or head.lemma.lower() in RESULTATIVE_VERBS or RESULTATIVE_VERBS & set(getattr(head, "vlemmas", ()) or ())):
            continue
        out.append((n, a))
    return out

# from grammar_rules.py:1931 (verbatim)
def va_fem_unlenited_msg(s, i):
    return f"'{i[0].form}' is feminine, so an adjective that describes it is lenited: '{i[0].form} {_lenite(i[1].form)}' (an fhuinneog dhúnta). (As a predicate it is not: Tá an fhuinneog dúnta.)"

# from grammar_rules.py:1939 (verbatim)
def invented_va_attr_pairs(s):
    """a participle that is not a word, directly after a noun (an leabhar scríobhta: not scríofa). Where it is a head (na glúinte) or follows atá (atá baistithe, an attested variant) it stays a soft hint."""
    T = s.tokens
    return [(t,) for i, t in enumerate(T) if getattr(t, "va_t", None) and i > 0 and T[i - 1].upos == "NOUN"]

# from grammar_rules.py:1945 (verbatim)
def invented_va_attr_msg(s, i):
    lemma, real = i[0].va_t
    return f"'{i[0].form}' is not a word: the verbal adjective of '{lemma}' is '{real}'."


_M = dict(phenomenon='8_clause_structure_word_order', status="migrated")
RULES = [
    dict(_M, id='clause.invented_va', level='soft', feature='verbal_adjectives', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1872, message=grammar_rules.py:1877',
         statement='An unknown word made of a known verb stem + a participle ending whose real verbal adjective is another word (scríobhta, glanaithe, ceannta, oscailta). Hard version flagged.',
         good={'text': '[Irish BLiMP dev pair 698]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 698]', 'split': 'dev'},
         check=rule('clause.invented_va', invented_va_pairs, invented_va_msg)),
    dict(_M, id='clause.invented_va_attr', level='hard', feature='verbal_adjectives', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1939, message=grammar_rules.py:1945',
         statement='A participle after a noun must be a real verbal adjective (an leabhar scríofa, not scríobhta).',
         good={'text': 'Léigh mé an leabhar scríofa.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Léigh mé an leabhar scríobhta.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.invented_va_attr', invented_va_attr_pairs, invented_va_attr_msg)),
    dict(_M, id='clause.va_fem_unlenited', level='hard', feature='verbal_adjectives', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1906, message=grammar_rules.py:1931',
         statement='After an + a feminine noun an attributive verbal adjective is lenited (an fhuinneog dhúnta).',
         good={'text': 'Bhris sé an fhuinneog dhúnta.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Bhris sé an fhuinneog dúnta.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.va_fem_unlenited', va_fem_unlenited_pairs, va_fem_unlenited_msg)),
    dict(_M, id='clause.va_lenition', level='soft', feature='verbal_adjectives', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:108, holds=clause_rules.py:117, message=clause_rules.py:121',
         statement='A verbal adjective after a noun is not lenited.',
         good={'text': '[Irish BLiMP dev pair 393]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 393]', 'split': 'dev'},
         check=rule('clause.va_lenition', va_pairs, va_msg, holds=va_ok)),
    dict(_M, id='clause.va_masc', level='hard', feature='verbal_adjectives', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:363, holds=clause_rules.py:374, message=clause_rules.py:378',
         statement='An + masculine noun + a verbal adjective is not lenited.',
         good={'text': '[Irish BLiMP dev pair 394]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 394]', 'split': 'dev'},
         check=rule('clause.va_masc', va_masc_pairs, va_masc_msg, holds=va_masc_ok)),
    dict(_M, id='clause.va_masc_lenited', level='hard', feature='verbal_adjectives', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1805, message=grammar_rules.py:1824',
         statement='An + a masculine singular noun + a LENITED verbal adjective (an doras dhúnta): wrong as an attributive and as a predicate.',
         good={'text': '[Irish BLiMP dev pair 395]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 395]', 'split': 'dev'},
         check=rule('clause.va_masc_lenited', va_masc_lenited_pairs, va_masc_lenited_msg)),
]
