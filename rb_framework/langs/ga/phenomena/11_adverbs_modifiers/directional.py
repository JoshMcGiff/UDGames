"""11_adverbs_modifiers / directional: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import _fin


# from grammar_rules.py:390 (verbatim)
POSITION = {"istigh", "amuigh", "thuas", "thíos", "thall", "abhus", "thoir", "thiar", "theas", "thuaidh"}

# from grammar_rules.py:391 (verbatim)
MOTION_V = {"dul", "teacht", "chuaigh", "tháinig", "téigh", "tar", "rachaidh", "tiocfaidh", "théann", "tagann"}

# from grammar_rules.py:394 (verbatim)
def pos_after_motion_pairs(s):
    out = []
    for t in s.tokens:
        if _lc(t) in POSITION:
            for x in s.tokens[max(0, t.id - 4):t.id - 1]:
                if _lc(x) in MOTION_V:
                    out.append((x, t))
                    break
    return out

# from grammar_rules.py:405 (verbatim)
def pos_after_motion_msg(s, i):
    return f"After '{i[0].form}' (movement towards a place) the adverb names the direction of motion, not the position '{i[1].form}': 'ag dul amach', 'ag teacht isteach', 'ag dul abhaile'."

# from grammar_rules.py:791 (verbatim)
MOTION_ADV = {"isteach", "amach", "suas", "síos", "abhaile", "anuas", "aníos", "anonn", "anall"}

# from grammar_rules.py:794 (verbatim)
def bi_motion_pairs(s):
    """Tá sí amuigh / sa bhaile, not Tá sí isteach: bí names a position; a motion adverb needs a verb of motion (ag dul, ag teacht)."""
    out = []
    for t in s.tokens:
        if _fin(t) and ("bí" in getattr(t, "vlemmas", ()) or t.lemma.lower() == "bí"):
            n = _at(s, t.id + 1)
            if n is not None and n.upos == "PRON" and _lc(n) in ("mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad"):
                n = _at(s, t.id + 2)
            if n is not None and _lc(n) in MOTION_ADV:
                after = _at(s, n.id + 1)
                if after is None or _lc(after) not in ("le", "as", "ó", "de", "ar", "chuig", "chun", "romhainn", "romham", "romhat", "roimhe", "roimpi", "romhaibh", "rompu"):          # suas le, amach as, amach romhainn: prepositional idioms
                    out.append((t, n))
    return out

# from grammar_rules.py:809 (verbatim)
def bi_motion_msg(s, i):
    return f"'{i[0].form} ... {i[1].form}': bí gives a position (amuigh, istigh, thuas, sa bhaile); '{i[1].form}' is a motion adverb (Tá sí amuigh; Tá sí ag dul isteach)."

# from grammar_rules.py:813 (verbatim)
def teacht_away_pairs(s):
    return [(t, _at(s, t.id + 1)) for t in s.tokens if _lc(t) in ("teacht", "tháinig", "tagann", "tar") and _at(s, t.id + 1) is not None and _lc(_at(s, t.id + 1)) in ("suas", "síos", "anonn")]

# from grammar_rules.py:817 (verbatim)
def teacht_away_msg(s, i):
    return f"After '{i[0].form}' (movement towards the speaker) the adverb is aníos / anuas / anall, not '{i[1].form}' (Tá Éibhlín ag teacht aníos)."


_M = dict(phenomenon='11_adverbs_modifiers', status="migrated")
RULES = [
    dict(_M, id='adverb.bi_motion_adverb', level='hard', feature='directional', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:794, message=grammar_rules.py:809',
         statement='Bí names a position, a motion adverb needs a verb of motion (Tá sí amuigh, not Tá sí isteach).',
         good={'text': '[Irish BLiMP dev pair 484]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 484]', 'split': 'dev'},
         check=rule('adverb.bi_motion_adverb', bi_motion_pairs, bi_motion_msg)),
    dict(_M, id='adverb.position_after_motion', level='hard', feature='directional', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:394, message=grammar_rules.py:405',
         statement='Directed motion takes the motion adverb (ag dul amach), not the position adverb (amuigh).',
         good={'text': '[Irish BLiMP dev pair 486]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 486]', 'split': 'dev'},
         check=rule('adverb.position_after_motion', pos_after_motion_pairs, pos_after_motion_msg)),
    dict(_M, id='adverb.teacht_away', level='hard', feature='directional', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:813, message=grammar_rules.py:817',
         statement='Teacht takes aníos / anuas / anall, not suas / síos / anonn.',
         good={'text': '[Irish BLiMP dev pair 488]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 488]', 'split': 'dev'},
         check=rule('adverb.teacht_away', teacht_away_pairs, teacht_away_msg)),
]
