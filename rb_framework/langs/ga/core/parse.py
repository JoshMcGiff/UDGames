"""core / parse: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.rulebank import _has_marker, finite, wh_subject


# from rulebank.py:436 (verbatim)
def _find_double_subject(s):
    """A verb with two real subjects. The relative particle 'a' (often labelled nsubj) and question words do not count."""
    out = []
    for v in s.tokens:
        if finite(v):
            subs = [c for c in s.children(v, "nsubj") if c.upos not in ("PART", "ADJ", "VERB") and not wh_subject(c) and c.form.lower() not in ("fhios", "fios")]       # a verb labelled nsubj is a mis-parse; [Irish BLiMP dev pair 438]: the idiom has two noun phrases       # an ADJ labelled nsubj is a predicate ([Irish BLiMP dev pair 451])
            if len(subs) >= 2:
                out.append((v, subs[1]))
    return out

# from rulebank.py:504 (verbatim)
def _find_sole_verb_parataxis(s):
    """The only finite verb is attached as parataxis/dep to a nominal root, with no particle: the parser found a noun-first
    reading with the verb floating loose (Liam liom labhróidh amárach)."""
    fin = [t for t in s.tokens if finite(t)]
    root = next((t for t in s.tokens if t.deprel == "root"), None)
    if len(fin) == 1 and root and fin[0].deprel in ("parataxis", "dep") and root.upos in ("NOUN", "PROPN", "PRON") and not _has_marker(s, (root, fin[0])):
        pv = s.by_id(root.id - 1)
        if pv is not None and pv.form.lower() == "a" and root.upos in ("NOUN", "PROPN"):     # A Jason, an rithfeá ...: a vocative, not a subject before the verb
            return []
        return [(root, fin[0])]
    return []

# from rulebank.py:517 (verbatim)
PARTICLE_FORMS = {"ní", "níor", "nach", "nár", "ná", "an", "ar", "go", "gur", "mura", "muna"}

# from rulebank.py:520 (verbatim)
def _find_cop_on_verb(s):
    """A 'copula' attached to a full verb never makes sense (Sé ceannóidh ... read as 'is é' + verb)."""
    return [(s.head_of(t), t) for t in s.tokens if t.deprel == "cop" and s.head_of(t) and s.head_of(t).upos == "VERB"
            and t.form.lower() not in PARTICLE_FORMS]               # Ní bhím: ní is the negative particle here, not the copula

# from rulebank.py:542 (verbatim)
ODD_VERB_RELATIONS = {"punct", "dep", "flat", "flat:name", "amod", "det", "case", "cc", "fixed", "mark", "obl:prep", "obl", "nmod"}

# from rulebank.py:545 (verbatim)
def _find_odd_verb(s):
    return [(v,) for v in s.tokens if finite(v) and v.deprel in ODD_VERB_RELATIONS]

# from rulebank.py:591 (verbatim: inline lambda, the message of rule parse.sole_verb_loose)
_parse_sole_verb_loose_message = lambda s, i: f"I could not find a verb-first clause: the only verb ('{i[1].form}') hangs loose after '{i[0].form}'. In Irish the verb comes first: '{i[1].form} ...'."

# from rulebank.py:595 (verbatim: inline lambda, the message of rule parse.copula_before_verb)
_parse_copula_before_verb_message = lambda s, i: f"'{i[1].form}' looks like the copula 'is' but it stands before a full verb ('{i[0].form}'). Put the verb first: '{i[0].form} ...'."


_M = dict(phenomenon='core', status="migrated")
RULES = [
    dict(_M, id='parse.copula_before_verb', level='soft', feature='parse', placement_confidence='high', origin='v1',
         moved_from='find=rulebank.py:520, message=rulebank.py:595',
         statement='The copula is not attached to a full verb: put the verb first (Ceannóidh sé ...).',
         good={'text': 'Ceannóidh sé carr nua.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Is é ceannóidh carr nua.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('parse.copula_before_verb', _find_cop_on_verb, _parse_copula_before_verb_message)),
    dict(_M, id='parse.double_subject', level='soft', feature='parse', placement_confidence='high', origin='v1',
         moved_from='find=rulebank.py:436, message=string',
         statement='A verb does not have two subjects: check the order verb, subject, object (Déanann sí rudaí).',
         good={'text': '[Irish BLiMP dev pair 327]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 327]', 'split': 'dev'},
         check=rule('parse.double_subject', _find_double_subject, 'This verb seems to have two subjects. Check the order: verb, subject, object: Déanann sí rudaí.')),
    dict(_M, id='parse.sole_verb_loose', level='soft', feature='parse', placement_confidence='high', origin='v1',
         moved_from='find=rulebank.py:504, message=rulebank.py:591',
         statement='A main clause is verb-first: the only verb does not hang loose after a noun (Glanann Billy an fhuinneog).',
         good={'text': '[Irish BLiMP dev pair 336]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 336]', 'split': 'dev'},
         check=rule('parse.sole_verb_loose', _find_sole_verb_parataxis, _parse_sole_verb_loose_message)),
    dict(_M, id='parse.verb_attached_oddly', level='soft', feature='parse', placement_confidence='high', origin='v1',
         moved_from='find=rulebank.py:545, message=string',
         statement='A finite verb must fit into the clause structure (not attached as punct / dep).',
         good={'text': '[Irish BLiMP dev pair 143]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 143]', 'split': 'dev'},
         check=rule('parse.verb_attached_oddly', _find_odd_verb, 'I could not read this as a normal Irish clause: the verb does not fit into the sentence structure.')),
]
