"""11_adverbs_modifiers / adverb_position: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import TIME_ADV


# from grammar_rules.py:379 (verbatim)
PLACE_ADV = {"anseo", "ansin", "ansiúd", "abhaile", "thall", "thuas", "istigh", "amuigh"}

# from grammar_rules.py:382 (verbatim)
def time_place_pairs(s):
    return [(t, _at(s, t.id + 1)) for t in s.tokens if _lc(t) in TIME_ADV and _at(s, t.id + 1) is not None and _lc(_at(s, t.id + 1)) in PLACE_ADV]

# from grammar_rules.py:386 (verbatim)
def time_place_msg(s, i):
    return f"A place adverb comes before a time adverb: '{i[1].form} {i[0].form}' (D'fhág mé an eochair anseo inné)."

# from grammar_rules.py:409 (verbatim)
def is_minic_go_pairs(s):
    out = []
    for t in s.tokens:
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) == "is" and n is not None and m is not None and _lc(n) in ("minic", "annamh", "beag") and _lc(m) == "go":
            out.append((t, n, m))
    return out

# from grammar_rules.py:418 (verbatim)
def is_minic_go_msg(s, i):
    return f"'is {i[1].form}' + a clause takes 'a' (Is minic a thagann siad) or the negative 'nár / nach' (Is beag nár thit mé), not 'go'."

# from grammar_rules.py:829 (verbatim)
def is_beag_pairs(s):
    out = []
    for t, n in zip(s.tokens, s.tokens[1:]):
        if _lc(t) == "is" and _lc(n) == "beag":
            a = _at(s, n.id + 1)
            if a is None or a.form in ".?!;":
                out.append((t, n))
    return out

# from grammar_rules.py:839 (verbatim)
def is_beag_msg(s, i):
    return "'is beag' ('almost') introduces the clause: 'Is beag nár thit mé', not 'Thit mé is beag'."

# from grammar_rules.py:929 (verbatim)
def medial_pairs(s):
    out = []
    for t, n in zip(s.tokens, s.tokens[1:]):
        if _lc(t) == "is" and _lc(n) == "dócha" and t.id > 1:
            p, a = _at(s, t.id - 1), _at(s, n.id + 1)
            if p is not None and p.form not in ",;:." and a is not None and a.form not in ",.;:?!" and _lc(a) != "go":
                out.append((t, n))
    return out

# from grammar_rules.py:939 (verbatim)
def medial_msg(s, i):
    return "A sentence adverb such as 'is dócha' comes at the start (Is dócha go mbeidh siad anseo) or the end (Beidh siad anseo, is dócha), not in the middle."

# from grammar_rules.py:4463 (verbatim)
def ar_eigean_before_adj_pairs(s):
    """[Irish BLiMP dev pair 752]: ar éigean ('hardly') comes after the predicate (Tá sé beo ar éigean), not before it."""
    T = s.tokens
    return [(b, c) for p, a, b, c, d in zip(T, T[1:], T[2:], T[3:], T[4:]) if _lc(p) in ("tá", "bhí", "beidh") and _lc(b) == "ar" and _lc(c) == "éigean" and d.upos == "ADJ"] if False else \
           [(b, c) for p, a, b, c, d in zip(T, T[1:], T[2:], T[3:], T[4:]) if _lc(p) in ("tá", "bhí", "beidh") and a.upos == "PRON" and _lc(b) == "ar" and _lc(c) == "éigean" and d.upos == "ADJ"]

# from grammar_rules.py:4869 (verbatim)
def is_minic_pairs(s):
    """Tagann tusa is minic: 'is minic' starts a clause; after a verb phrase the adverb is 'go minic'."""
    T = s.tokens
    out = []
    for k, (a, b) in enumerate(zip(T, T[1:])):
        if _lc(a) == "is" and _lc(b) == "minic" and k >= 2 and T[k - 1].upos in ("PRON", "NOUN", "ADV", "ADJ", "ADP") and T[k - 1].upos != "PUNCT" and not (k >= 1 and T[k - 1].upos == "PUNCT"):
            out.append((a, b))
    return out

# from grammar_rules.py:4470 (verbatim: inline lambda, the message of rule adverb.ar_eigean_before_adj)
_adverb_ar_eigean_before_adj_message = lambda s, i: "'ar éigean' goes after the adjective: 'Tá sé beo ar éigean'."

# from grammar_rules.py:4879 (verbatim: inline lambda, the message of rule v2.is_minic_mid)
_v2_is_minic_mid_message = lambda s, i: "'is minic' begins a clause (Is minic a thagann sé); after the verb use 'go minic'."


_M = dict(phenomenon='11_adverbs_modifiers', status="migrated")
RULES = [
    dict(_M, id='adverb.ar_eigean_before_adj', level='hard', feature='adverb_position', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4463, message=grammar_rules.py:4470',
         statement='Ar éigean comes after the adjective it modifies, not before it.',
         good={'text': '[Irish BLiMP dev pair 752]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 752]', 'split': 'dev'},
         check=rule('adverb.ar_eigean_before_adj', ar_eigean_before_adj_pairs, _adverb_ar_eigean_before_adj_message)),
    dict(_M, id='adverb.is_beag_final', level='hard', feature='adverb_position', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:829, message=grammar_rules.py:839',
         statement='Is beag introduces the clause; it does not come at the end of it.',
         good={'text': '[Irish BLiMP dev pair 498]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 498]', 'split': 'dev'},
         check=rule('adverb.is_beag_final', is_beag_pairs, is_beag_msg)),
    dict(_M, id='adverb.is_minic_go', level='soft', feature='adverb_position', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:409, message=grammar_rules.py:418',
         statement='Is minic / annamh is followed by the particle a and a verb (Is minic a thagann siad), not by go.',
         good={'text': 'Is minic a thagann siad.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Is minic go dtagann siad.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('adverb.is_minic_go', is_minic_go_pairs, is_minic_go_msg)),
    dict(_M, id='adverb.place_before_time', level='soft', feature='adverb_position', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:382, message=grammar_rules.py:386',
         statement='Place before time (anseo inné).',
         good={'text': 'Bhí sé anseo inné.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Bhí sé inné anseo.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('adverb.place_before_time', time_place_pairs, time_place_msg)),
    dict(_M, id='adverb.sentential_medial', level='soft', feature='adverb_position', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:929, message=grammar_rules.py:939',
         statement='Is dócha goes at the start or the end of the clause, not in the middle.',
         good={'text': '[Irish BLiMP dev pair 497]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 497]', 'split': 'dev'},
         check=rule('adverb.sentential_medial', medial_pairs, medial_msg)),
    dict(_M, id='v2.is_minic_mid', level='hard', feature='adverb_position', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4869, message=grammar_rules.py:4879',
         statement='Is minic begins a clause (Is minic a thagann sé); after the verb the adverb is go minic.',
         good={'text': 'Tagann sé go minic.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': '[Irish BLiMP val pair 243]', 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.is_minic_mid', is_minic_pairs, _v2_is_minic_mid_message)),
]
