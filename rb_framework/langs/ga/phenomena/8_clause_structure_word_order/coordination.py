"""8_clause_structure_word_order / coordination: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _lc
from ga_helpers.clause_rules import agus_msg, agus_ok, agus_pairs
from ga_helpers.grammar_rules import BI_ANALYTIC, CLAUSE_END, _fin, _is_finite_verbish, _verb_after


# from grammar_rules.py:1426 (verbatim)
def agus_ag_pairs(s):
    """Tháinig sé agus ag ól: agus + ag + a verbal noun right after a subject pronoun has no subject of its own (agus é ag ól). IDT: valid coordinations (dírithe agus ag brath) never follow a pronoun."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-3]):
        if _lc(t) in ("sé", "sí", "siad", "mé", "tú", "sibh", "muid", "sinn") and t.upos == "PRON" and _lc(T[i + 1]) == "agus" and _lc(T[i + 2]) == "ag" and getattr(T[i + 3], "isvn", False):
            out.append((t, T[i + 1]))
    return out

# from grammar_rules.py:1436 (verbatim)
def agus_ag_after_verb_pairs(s):
    """Tháinig Sorcha isteach agus ag caoineadh: after a non-bí finite verb, with no earlier ag, agus + ag + a verbal noun straight after an adverb / noun / name (no comma, no participle) has no subject. IDT: 0 (the three valid ones follow a comma or dírithe)."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-2]):
        if _lc(t) == "agus" and i > 0 and _lc(T[i + 1]) == "ag" and getattr(T[i + 2], "isvn", False) and T[i - 1].upos in ("ADV", "NOUN", "PROPN", "PRON") and T[i - 1].form not in CLAUSE_END:
            before = T[:i]
            if not any(_lc(x) in ("ag", "á", "do") for x in before) and any(x.upos == "VERB" and _fin(x) and x.lemma.lower() not in ("bí", "is") and _lc(x) not in BI_ANALYTIC for x in before):
                out.append((T[i - 1], t))
    return out

# from grammar_rules.py:1448 (verbatim)
def agus_ag_msg(s, i):
    return f"'agus ag ...' after '{i[0].form}' needs a subject of its own: 'agus é ag ól' (Tháinig sé agus é ag ól)."

# from grammar_rules.py:1684 (verbatim)
def agus_pronoun_finite_pairs(s):
    """Tháinig sé agus é ólann: agus + a pronoun + a finite verb is not a clause: agus é ag ól (circumstantial) or agus ólann sé. IDT: 0."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-2]):
        if _lc(t) == "agus" and _lc(T[i + 1]) in ("é", "í", "iad", "sé", "sí", "siad") and _is_finite_verbish(_verb_after(T, i + 2)):
            out.append((T[i + 1], _verb_after(T, i + 2)))
    return out

# from grammar_rules.py:1694 (verbatim)
def agus_pronoun_finite_msg(s, i):
    return f"'agus {i[0].form} {i[1].form}': a circumstantial clause needs ag + a verbal noun (agus é ag ól); with a finite verb the verb comes first (agus ólann sé)."

# from grammar_rules.py:1753 (verbatim)
def np_verb_conj_pairs(s):
    """agus a fear tá 34 bliain / agus an fear d'ól: after agus, ach or nó the verb comes first in the next clause, so a noun phrase directly before the finite verb is out of order. IDT: 0."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-3]):
        if _lc(t) in ("agus", "ach", "nó") and T[i + 1].upos == "DET" and _lc(T[i + 1]) in ("an", "na", "a", "mo", "do", "ár", "bhur") and T[i + 2].upos == "NOUN" and T[i + 2].form.isalpha():
            k = i + 3
            if k < len(T) and _lc(T[k]) in ("d'", "d’"):
                k += 1
            v = T[k] if k < len(T) else None
            if v is not None and v.upos == "VERB" and _fin(v) and v.lemma.lower() != "is" and _lc(v) not in ("atá", "ata") and not getattr(v, "isva", False):
                out.append((T[i + 2], v))
    return out

# from grammar_rules.py:1768 (verbatim)
def np_verb_conj_msg(s, i):
    return f"After the conjunction the verb comes first: '{i[1].form} {i[0].form} ...', not '{i[0].form} {i[1].form}'."

# from grammar_rules.py:2325 (verbatim: inline lambda, the find of rule clause.agus_ag_no_subject)
_clause_agus_ag_no_subject_find = lambda s: agus_ag_pairs(s) + agus_ag_after_verb_pairs(s)


_M = dict(phenomenon='8_clause_structure_word_order', status="migrated")
RULES = [
    dict(_M, id='clause.agus_ag_no_subject', level='hard', feature='coordination', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2325, message=grammar_rules.py:1448',
         statement='Agus + ag + a verbal noun after a subject pronoun needs its own pronoun (agus é ag ól).',
         good={'text': 'Tháinig sé agus é ag ól.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tháinig sé agus ag ól.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.agus_ag_no_subject', _clause_agus_ag_no_subject_find, agus_ag_msg)),
    dict(_M, id='clause.agus_pronoun', level='soft', feature='coordination', placement_confidence='low', origin='v1',
         moved_from='find=clause_rules.py:69, holds=clause_rules.py:79, message=clause_rules.py:83',
         statement='After agus, before ag / a preposition / an adjective, the pronoun is é / í / iad, not sé / sí / siad.',
         good={'text': 'Tháinig sí isteach agus í ag gol.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tháinig sí isteach agus sí ag gol.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('clause.agus_pronoun', agus_pairs, agus_msg, holds=agus_ok)),
    dict(_M, id='clause.agus_pronoun_finite', level='hard', feature='coordination', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1684, message=grammar_rules.py:1694',
         statement='Agus + é / sé / siad ... + a finite verb (agus é ólann): needs ag + a verbal noun or the verb first.',
         good={'text': '[Irish BLiMP dev pair 418]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 418]', 'split': 'dev'},
         check=rule('clause.agus_pronoun_finite', agus_pronoun_finite_pairs, agus_pronoun_finite_msg)),
    dict(_M, id='clause.np_verb_after_conj', level='hard', feature='coordination', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1753, message=grammar_rules.py:1768',
         statement='After agus / ach / nó the verb comes before its subject (agus tá a fear ..., not agus a fear tá ...).',
         good={'text': "Tá sí pósta agus tá a fear 34 bliain d'aois.", 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': "Tá sí pósta agus a fear tá 34 bliain d'aois.", 'split': 'rule note (no dev pair)'},
         check=rule('clause.np_verb_after_conj', np_verb_conj_pairs, np_verb_conj_msg)),
]
