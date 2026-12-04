"""8_clause_structure_word_order / complementizers_go_gur: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re
from ga_helpers.case_rules import _lc
from ga_helpers.clause_rules import comp_ok, comp_pairs, opinion_a_pairs
from ga_helpers.grammar_rules import _m, ccomp_noparticle_pairs, go_regular_past_pairs


# from clause_rules.py:291 (verbatim)
def comp_msg(s, i):
    return f"'go {i[1].form}': go and nach / nár / gur do not go together (go dtí nach raibh, 'until ... not')."

# from clause_rules.py:563 (verbatim)
def opinion_a_msg(s, i):
    return f"After '{i[0].form}' a clause is introduced by go / gur / nach / nár, not by 'a' (Ní chreidim gur chríochnaigh tú ...)."

# from grammar_rules.py:1270 (verbatim)
def go_regular_past_msg(s, i):
    return f"A past clause after a reported verb takes gur, not go: 'gur {i[1].form}' (Dúirt Seán gur ól Úna bainne); only the irregular verbs keep go (go raibh, go bhfuair)."

# from grammar_rules.py:1578 (verbatim)
def gur_bi_pairs(s):
    """bíodh is gur raibh sé tinn: bí takes go + the dependent form (go raibh, go bhfuil, go mbeidh), never gur and never an independent form. IDT: 0."""
    return [(p, w) for p, w in zip(s.tokens, s.tokens[1:]) if _lc(p) == "gur" and _lc(w) in ("raibh", "bhfuil", "bhí", "tá", "mbeidh", "beidh", "mbeadh", "bheadh")]

# from grammar_rules.py:1583 (verbatim)
def gur_bi_msg(s, i):
    return f"'gur {i[1].form}': bí takes 'go' (go raibh, go bhfuil, go mbeidh), not 'gur'."

# from grammar_rules.py:4454 (verbatim)
def nach_lenited_pairs(s):
    """[Irish BLiMP dev pair 725]: nach does not lenite (nach mian leo; nach bhfuil, nach gcreideann)."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "nach" and b.form.isalpha() and _lc(b).startswith(("mh", "ch", "ph", "th", "sh", "fh", "gh")) and b.upos in ("ADJ", "NOUN") and not _lc(b).startswith("bhf")]

# from grammar_rules.py:4799 (verbatim)
def go_cop_pairs(s):
    """go féidir / go leatsa: 'go' + a copula-only predicate is wrong; the copula form gur is needed."""
    T = s.tokens
    _pp = {"leat", "leatsa", "liom", "liomsa", "léi", "leis", "linn", "libh", "leo", "dom", "duit", "di", "dó", "dúinn", "daoibh", "dóibh", "orm", "ort", "air", "uirthi", "orainn", "oraibh", "orthu", "agam", "agat", "aige", "aici", "againn", "agaibh", "acu"}
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "go" and a.upos in ("SCONJ", "PART", "ADP") and (_lc(b) in ("féidir", "cuma") or (_lc(b) in _pp or _lc(b).rstrip("sn") in _pp and len(_lc(b)) > 4))]

# from grammar_rules.py:4809 (verbatim)
def go_lenited_pairs(s):
    """Deireann sé go cheart: 'go' does not lenite the word after it (go mbeidh, go bhfuil: eclipsis only)."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "go" and a.upos in ("SCONJ", "PART") and b.upos == "NOUN" and b.form.isalpha() and re.match(r"^(bh|ch|dh|fh|gh|mh|ph|sh|th)[aeiouáéíóú]?", b.form.lower()) and getattr(b, "mutstate", None) and b.mutstate[0] == "lenition" and b.form.lower().startswith("ch") and _lc(b) in ("cheart", "cheap", "chuir", "chonaic")]

# re-created: the message of rule clause.ccomp_no_particle is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_clause_ccomp_no_particle_message = _m("A clause that depends on a verb needs a particle (go, gur, nach, a) before its verb: '... {a} go/gur {b} ...'.")

# from grammar_rules.py:4460 (verbatim: inline lambda, the message of rule clause.nach_lenited)
_clause_nach_lenited_message = lambda s, i: f"'nach {i[1].form}': nach does not lenite: 'nach {i[1].form[0]}{i[1].form[2:]}'."

# from grammar_rules.py:4806 (verbatim: inline lambda, the message of rule v2.go_copula_pred)
_v2_go_copula_pred_message = lambda s, i: f"'go {i[1].form}': a copula clause after a verb of saying starts 'gur': 'gur {i[1].form}'."

# from grammar_rules.py:4815 (verbatim: inline lambda, the message of rule v2.go_lenited_word)
_v2_go_lenited_word_message = lambda s, i: f"'go {i[1].form}': 'go' does not lenite; the particle before a lenited word is 'gur'."


_M = dict(phenomenon='8_clause_structure_word_order', status="migrated")
RULES = [
    dict(_M, id='clause.ccomp_no_particle', level='soft', feature='complementizers_go_gur', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2791, message=grammar_rules.py:2533',
         statement='A finite verb that complements another verb, has its own subject and directly follows a noun needs go / gur before it.',
         good={'text': '[Irish BLiMP dev pair 730]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 730]', 'split': 'dev'},
         check=rule('clause.ccomp_no_particle', ccomp_noparticle_pairs, _clause_ccomp_no_particle_message)),
    dict(_M, id='clause.go_nach', level='hard', feature='complementizers_go_gur', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:277, holds=clause_rules.py:287, message=clause_rules.py:291',
         statement='Go directly followed by nach / nár / gur.',
         good={'text': '[Irish BLiMP dev pair 432]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 432]', 'split': 'dev'},
         check=rule('clause.go_nach', comp_pairs, comp_msg, holds=comp_ok)),
    dict(_M, id='clause.go_regular_past', level='hard', feature='complementizers_go_gur', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1258, message=grammar_rules.py:1270',
         statement='Go + a regular past verb should be gur (go ól); irregular verbs keep go (go raibh).',
         good={'text': '[Irish BLiMP dev pair 143]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 143]', 'split': 'dev'},
         check=rule('clause.go_regular_past', go_regular_past_pairs, go_regular_past_msg)),
    dict(_M, id='clause.gur_bi_form', level='hard', feature='complementizers_go_gur', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1578, message=grammar_rules.py:1583',
         statement='Gur + raibh / bhfuil / tá / mbeidh: bí takes go (go raibh).',
         good={'text': '[Irish BLiMP dev pair 332]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 332]', 'split': 'dev'},
         check=rule('clause.gur_bi_form', gur_bi_pairs, gur_bi_msg)),
    dict(_M, id='clause.nach_lenited', level='soft', feature='complementizers_go_gur', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4454, message=grammar_rules.py:4460',
         statement='Nach + lenition (nach mhian -> nach mian).',
         good={'text': '[Irish BLiMP dev pair 725]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 725]', 'split': 'dev'},
         check=rule('clause.nach_lenited', nach_lenited_pairs, _clause_nach_lenited_message)),
    dict(_M, id='clause.opinion_a', level='hard', feature='complementizers_go_gur', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:554, message=clause_rules.py:563',
         statement="Creid / síl / ceap + a: the clause is introduced by go / gur (a headless relative 'what' is possible after other verbs); no cases in.",
         good={'text': '[Irish BLiMP dev pair 411]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 411]', 'split': 'dev'},
         check=rule('clause.opinion_a', opinion_a_pairs, opinion_a_msg)),
    dict(_M, id='v2.go_copula_pred', level='hard', feature='complementizers_go_gur', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4799, message=grammar_rules.py:4806',
         statement='Before a copula predicate (féidir, cuma, leatsa ...) the complementiser is gur, not go (gur cuma leis).',
         good={'text': 'Dúirt sé gur cuma leis.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Dúirt sé go cuma leis.', 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.go_copula_pred', go_cop_pairs, _v2_go_copula_pred_message)),
    dict(_M, id='v2.go_lenited_word', level='hard', feature='complementizers_go_gur', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4809, message=grammar_rules.py:4815',
         statement='Go does not lenite; before a lenited word the particle is gur.',
         good={'text': 'Deireann sé go bhfuil sé ceart.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Deireann sé go cheart.', 'split': 'rule docstring (no dev pair)'},
         no_example='no sentence found that this rule flags: it needs go tagged SCONJ / PART before a lenited NOUN, but before a noun the parser tags go ADP (the preposition); it fires on no dev or IDT sentence',
         check=rule('v2.go_lenited_word', go_lenited_pairs, _v2_go_lenited_word_message)),
]
