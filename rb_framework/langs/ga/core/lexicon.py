"""core / lexicon: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import os
from ga_helpers.case_rules import _lc


# from grammar_rules.py:976 (verbatim)
def _dym(t):
    d = getattr(t, "did_you_mean", None)
    return f" Did you mean '{d[0]}'?" if d else ""

# from grammar_rules.py:981 (verbatim)
def unknown_verb_pairs(s):
    """táiodh: a word the parser takes to be a verb that is neither in BuNaMo nor in the treebank vocabulary. IDT: 4.0% / 2.9% of correct sentences (dialect verb forms)."""
    if os.environ.get("GA_UNKNOWN_VERB") == "0":
        return []                                               # benchmark scoring (test_pairs.py sets this): the hint is for the application, and the benchmark has typos in its good sentences
    return [(t,) for t in s.tokens if t.upos == "VERB" and getattr(t, "unknown_word", False) and not getattr(t, "vslots", None) and not getattr(t, "vskip", False) and not getattr(t, "emph_synth", False)]

# from grammar_rules.py:988 (verbatim)
def unknown_verb_msg(s, i):
    return f"'{i[0].form}' is not a form of any verb I know: check the spelling.{_dym(i[0])}"

# from grammar_rules.py:992 (verbatim)
def unknown_word_pairs(s):
    """STRICT MODE (set GA_STRICT_UNKNOWN=1): every word that is in neither BuNaMo nor the treebank vocabulary. On correct IDT text this is 28% / 24% of sentences,
    so it is for text with a controlled vocabulary (the game), not for open text."""
    if os.environ.get("GA_STRICT_UNKNOWN") != "1":
        return []
    return [(t,) for t in s.tokens if getattr(t, "unknown_word", False) and not (t.upos == "VERB" and not getattr(t, "vslots", None) and not getattr(t, "vskip", False))]

# from grammar_rules.py:1000 (verbatim)
def unknown_word_msg(s, i):
    return f"'{i[0].form}' is not a word I know (strict mode): check the spelling.{_dym(i[0])}"

# from grammar_rules.py:1141 (verbatim)
def no_valid_ending_pairs(s):
    """Tuigean, Tosaíoidh, Táiodh, Mholáil, Molaid: a word the parser takes for a verb, in neither BuNaMo nor the treebank, and NO ending I know explains it.
    IDT: 9 of 4,910 sentences, all dialect forms (rugas, thabharfas, ráinig, dúrt). A new loan verb in -áil whose stem is not a known verb stays a soft hint (see unknown_verb)."""
    if os.environ.get("GA_UNKNOWN_VERB") == "0":
        return []                                               # scored benchmark runs leave the unknown-word rules out
    out = []
    for t in s.tokens:
        if t.upos == "VERB" and getattr(t, "unknown_word", False) and not getattr(t, "vslots", None) and not getattr(t, "vskip", False) and not getattr(t, "emph_synth", False):
            vi = getattr(t, "vinfo", None)
            if isinstance(vi, dict) and vi.get("kind") == "unknown":
                if _lc(t).replace("-", "").endswith("áil") and not getattr(t, "ail_stem_known", False):
                    continue                                    # Stapláil: a new verb in -áil (a loan), not a form of a verb I know
                out.append((t,))
    return out

# from grammar_rules.py:1157 (verbatim)
def no_valid_ending_msg(s, i):
    t = i[0]
    extra = " A verbal noun is not a main verb." if _lc(t).replace("-", "").endswith("áil") else ""
    return f"'{t.form}' is not a form of any verb: no ending I know fits it.{extra}{_dym(t)} If it is a real verb, add it to your --verbs list."


_M = dict(phenomenon='core', status="migrated")
RULES = [
    dict(_M, id='lexicon.no_valid_ending', level='hard', feature='lexicon', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:1141, message=grammar_rules.py:1157',
         statement='A verb-tagged word that is in neither BuNaMo nor the treebank must be explained by some valid ending (not Tuigean, Tosaíoidh).',
         good={'text': '[Irish BLiMP dev pair 129]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 129]', 'split': 'dev'},
         check=rule('lexicon.no_valid_ending', no_valid_ending_pairs, no_valid_ending_msg)),
    dict(_M, id='lexicon.unknown_verb', level='soft', feature='lexicon', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:981, message=grammar_rules.py:988',
         statement='A word tagged as a verb must be in BuNaMo or the treebank vocabulary.',
         good={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 0]', 'split': 'dev'},
         check=rule('lexicon.unknown_verb', unknown_verb_pairs, unknown_verb_msg)),
    dict(_M, id='lexicon.unknown_word', level='soft', feature='lexicon', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:992, message=grammar_rules.py:1000',
         statement='Strict mode: every word must be in BuNaMo or the treebank vocabulary (déanamh, not déanamah).',
         good={'text': 'déanamh', 'split': 'rule note (no dev pair)'},
         bad={'text': 'déanamah', 'split': 'rule note (no dev pair)'},
         no_example='fires only in strict mode (environment variable GA_STRICT_UNKNOWN=1), which udgames does not set; it fires on no dev or IDT sentence here',
         check=rule('lexicon.unknown_word', unknown_word_pairs, unknown_word_msg)),
]
