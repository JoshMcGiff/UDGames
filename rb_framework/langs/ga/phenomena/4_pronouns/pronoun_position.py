"""4_pronouns / pronoun_position: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _fragment, _lc
from ga_helpers.grammar_rules import PP_PRON, TIME_ADV, _fin, _is_aut


# from grammar_rules.py:492 (verbatim)
def pron_obj_first_pairs(s):
    """[Irish BLiMP dev pair 286], not [Irish BLiMP dev pair 286]: the subject follows the verb; é / í / iad are never a subject."""
    out = []
    for t in s.tokens:
        p, n = _at(s, t.id + 1), _at(s, t.id + 2)
        if (_fin(t) and p is not None and n is not None and _lc(p) in ("é", "í", "iad") and p.upos == "PRON" and n.upos in ("NOUN", "PROPN", "DET") and not _is_aut(t)
                and not any(x.startswith("Imper") for x in getattr(t, "vslots", ())) and t.feats.get("Mood") != "Imp" and t.lemma.lower() != "is"):
            out.append((t, p))
    return out

# from grammar_rules.py:503 (verbatim)
def pron_obj_first_msg(s, i):
    return f"The subject comes right after '{i[0].form}'; a pronoun object comes last: not '{i[0].form} {i[1].form} ...' (Thug Máire do Ruairí é)."

# from grammar_rules.py:511 (verbatim)
def pp_in_np_pairs(s):
    """rudaí gránna léi, not rudaí léi gránna: a prepositional pronoun does not interrupt a noun phrase."""
    out = []
    for n in s.tokens:
        p, a = _at(s, n.id + 1), _at(s, n.id + 2)
        if (n.upos == "NOUN" and p is not None and a is not None and _lc(p) in PP_PRON - {"as"} and p.upos == "ADP" and a.upos == "ADJ" and not getattr(a, "isva", False)
                and _lc(a) not in ("amháin", "féin") and (a.head == n.id or _fragment(s)) and not getattr(n, "isvn", False)):
            out.append((n, p, a))
    return out

# from grammar_rules.py:522 (verbatim)
def pp_in_np_msg(s, i):
    return f"A prepositional pronoun does not come inside a noun phrase: '{i[0].form} {i[2].form} {i[1].form}', not '{i[0].form} {i[1].form} {i[2].form}'."

# from grammar_rules.py:526 (verbatim)
TIME_NOUNS = {"uair", "lá", "oíche", "bliain", "seachtain", "mí", "maidin", "tráthnóna", "tamall", "nóiméad", "nóimint", "scaitheamh", "tamaillín", "samhradh", "geimhreadh", "earrach", "fómhar", "lae", "uaireanta", "laethanta"}

# from grammar_rules.py:527 (verbatim)
GOV_PP = {"cabhraigh", "lig", "coisc", "abair", "inis", "tabhair", "ceadaigh", "cuir", "tar", "éirigh", "tuig", "taispeáin", "iarr", "ordaigh", "cuidigh"}

# from grammar_rules.py:530 (verbatim)
def pp_before_obj_pairs(s):
    """Labhair sí Gaeilge linn, not Labhair sí linn Gaeilge: a bare noun object comes before a prepositional pronoun (IDT: ditransitive verbs excepted)."""
    out = []
    for t in s.tokens:
        sj, a, b = _at(s, t.id + 1), _at(s, t.id + 2), _at(s, t.id + 3)
        if (_fin(t) and sj is not None and a is not None and b is not None and sj.upos == "PRON" and _lc(sj) in ("mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad") and _lc(a) in PP_PRON - {"as"}
                and a.upos == "ADP" and b.upos in ("NOUN", "PROPN") and not getattr(b, "isvn", False) and _lc(b) not in TIME_NOUNS and t.lemma.lower() not in GOV_PP and not (GOV_PP & set(getattr(t, "vlemmas", ()) or ())) and not any(c.deprel.split(":")[0] in ("det", "det:poss", "nmod:poss") for c in s.children(b))):
            out.append((t, a, b))
    return out

# from grammar_rules.py:541 (verbatim)
def pp_before_obj_msg(s, i):
    return f"A prepositional pronoun comes last: '{i[0].form} ... {i[2].form} {i[1].form}', not '{i[1].form} {i[2].form}' (Labhair sí Gaeilge linn)."

# from grammar_rules.py:912 (verbatim)
def subj_gap_pairs(s):
    """Canann siad go hálainn, not *Canann go hálainn siad: the pronoun subject comes right after the verb."""
    out = []
    for t in s.tokens:
        if t.upos == "PRON" and _lc(t) in ("mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad") and t.deprel.split(":")[0] == "nsubj":
            h = s.head_of(t)
            if h is not None and _fin(h) and h.id < t.id - 1:
                gap = s.tokens[h.id:t.id - 1]
                if 1 <= len(gap) <= 2 and all(x.upos in ("ADV", "ADJ", "PART") for x in gap):
                    out.append((h, t))
    return out

# from grammar_rules.py:925 (verbatim)
def subj_gap_msg(s, i):
    return f"The pronoun subject comes right after the verb: '{i[0].form} {i[1].form} ...' (Canann siad go hálainn)."

# from grammar_rules.py:2579 (verbatim)
def subj_after_time_adv_pairs(s):
    """Fuair Máire inné é, not Fuair inné Máire é: the subject comes right after the tensed verb, before a time adverb. IDT 0."""
    out = []
    for t in s.tokens:
        h = s.head_of(t)
        a = _at(s, t.id - 1)
        if t.deprel.split(":")[0] == "nsubj" and t.upos in ("NOUN", "PROPN", "PRON") and h is not None and _fin(h) and h.upos == "VERB" and h.id == t.id - 2 \
                and a is not None and a.upos == "ADV" and _lc(a) in TIME_ADV and not _is_aut(h):
            out.append((h, t))
    return out

# from grammar_rules.py:2591 (verbatim)
def subj_after_time_adv_msg(s, i):
    return f"The subject comes right after the verb, before a time adverb: '{i[0].form} {i[1].form} ...' (Fuair Máire inné é)."


_M = dict(phenomenon='4_pronouns', status="migrated")
RULES = [
    dict(_M, id='pron.pp_before_object', level='hard', feature='pronoun_position', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:530, message=grammar_rules.py:541',
         statement='A bare noun object precedes the prepositional pronoun (Labhair sí Gaeilge linn); ditransitive and PP + verbal-noun verbs excluded.',
         good={'text': '[Irish BLiMP dev pair 287]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 287]', 'split': 'dev'},
         check=rule('pron.pp_before_object', pp_before_obj_pairs, pp_before_obj_msg)),
    dict(_M, id='pron.pp_inside_np', level='hard', feature='pronoun_position', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:511, message=grammar_rules.py:522',
         statement='A prepositional pronoun does not interrupt a noun phrase (rudaí gránna léi).',
         good={'text': '[Irish BLiMP dev pair 289]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 289]', 'split': 'dev'},
         check=rule('pron.pp_inside_np', pp_in_np_pairs, pp_in_np_msg)),
    dict(_M, id='pron.pronoun_object_first', level='hard', feature='pronoun_position', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:492, message=grammar_rules.py:503',
         statement='The subject follows the verb, and a pronoun object comes last.',
         good={'text': '[Irish BLiMP dev pair 286]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 286]', 'split': 'dev'},
         check=rule('pron.pronoun_object_first', pron_obj_first_pairs, pron_obj_first_msg)),
    dict(_M, id='pron.subject_after_adverb', level='hard', feature='pronoun_position', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:912, message=grammar_rules.py:925',
         statement='The pronoun subject comes right after the verb (Canann siad go hálainn).',
         good={'text': '[Irish BLiMP dev pair 268]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 268]', 'split': 'dev'},
         check=rule('pron.subject_after_adverb', subj_gap_pairs, subj_gap_msg)),
    dict(_M, id='pron.subject_after_time_adverb', level='hard', feature='pronoun_position', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2579, message=grammar_rules.py:2591',
         statement='The subject comes right after the tensed verb, before a time adverb (Fuair Máire inné é).',
         good={'text': 'Fuair Máire inné é.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Fuair inné Máire é.', 'split': 'rule docstring (no dev pair)'},
         no_example='no sentence found that this rule flags: it needs the word after a time adverb parsed as the subject (nsubj) of the verb two to its left, which the parser does not produce; it fires on no dev or IDT sentence',
         check=rule('pron.subject_after_time_adverb', subj_after_time_adv_pairs, subj_after_time_adv_msg)),
]
