"""4_pronouns / progressive_possessive: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.clause_rules import _at, _lc
from ga_helpers.grammar_rules import a_nasal_t_pairs, ag_poss_pairs


# from clause_rules.py:312 (verbatim)
PRON_OBJ = {"é", "í", "iad", "mé", "tú", "thú", "sinn", "sibh", "muid"}

# from clause_rules.py:315 (verbatim)
def vn_pron_pairs(s):
    out = []
    for p in s.tokens:
        if _lc(p) == "ag" and p.upos == "ADP":
            w, n = _at(s, p.id + 1), _at(s, p.id + 2)
            if w is not None and getattr(w, "isvn", False):
                out.append((p, w, n))
    return out

# from clause_rules.py:325 (verbatim)
def vn_pron_ok(s, i):
    n = i[2]
    if n is None or _lc(n) not in PRON_OBJ or _lc(i[1]) == "iarraidh":      # [Irish BLiMP val pair 182]: iarraidh takes its object after it
        return True
    after = _at(s, n.id + 1)
    return _lc(after) in ("féin", "fhéin", "a")

# from clause_rules.py:333 (verbatim)
def vn_pron_msg(s, i):
    if i[2] is None:
        return ""
    return f"A pronoun object comes BEFORE the verbal noun as a possessive (Tá siad á imirt; ag + a = á), not after it ('{i[1].form} {i[2].form}')."

# from grammar_rules.py:149 (verbatim)
def ag_poss_msg(s, i):
    return f"A pronoun object of a verbal noun is a possessive in front of it, and 'ag' + 'a' contracts to 'á': 'Tá siad á imirt', not 'ag {i[1].form} {i[2].form}'."

# from grammar_rules.py:4526 (verbatim: inline lambda, the message of rule mutation.a_nasal_t)
_mutation_a_nasal_t_message = lambda s, i: f"'á {i[1].form}': after 'á' a vowel-initial verbal noun takes no prefix (á ionsaí) or h- (á hionsaí), never n- or t-."


_M = dict(phenomenon='4_pronouns', status="migrated")
RULES = [
    dict(_M, id='clause.vn_pronoun_object', level='hard', feature='progressive_possessive', placement_confidence='low', origin='v1',
         moved_from='find=clause_rules.py:315, holds=clause_rules.py:325, message=clause_rules.py:333',
         statement='A pronoun object of ag + a verbal noun goes before it as a possessive (á cheartú, do mo mholadh), not after (ag ceartú iad).',
         good={'text': '[Irish BLiMP dev pair 402]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 402]', 'split': 'dev'},
         check=rule('clause.vn_pronoun_object', vn_pron_pairs, vn_pron_msg, holds=vn_pron_ok)),
    dict(_M, id='mutation.a_nasal_t', level='hard', feature='progressive_possessive', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4514, message=grammar_rules.py:4526',
         statement='After á a vowel-initial verbal noun takes no prefix (á ionsaí) or h- (á hionsaí), never n- or t-.',
         good={'text': '[Irish BLiMP dev pair 620]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 620]', 'split': 'dev'},
         check=rule('mutation.a_nasal_t', a_nasal_t_pairs, _mutation_a_nasal_t_message)),
    dict(_M, id='pron.ag_possessive_vn', level='soft', feature='progressive_possessive', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:139, message=grammar_rules.py:149',
         statement='A pronoun object of a verbal noun is a possessive in front of it, ag + a = á (Tá siad á imirt).',
         good={'text': 'Tá siad á imirt.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá siad ag é imirt.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('pron.ag_possessive_vn', ag_poss_pairs, ag_poss_msg)),
]
