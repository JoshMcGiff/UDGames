"""2_nouns_cases / prenominal_adjectives: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import _m
from ga_helpers.rulebank import PRENOMINAL


# from case_rules.py:589 (verbatim)
def prefix_pairs(s):
    return [(t,) for t in s.tokens if getattr(t, "prefix_issue", None)]

# from case_rules.py:593 (verbatim)
def prefix_msg(s, i):
    pre, rest, len_ = i[0].prefix_issue
    return f"After the prefix '{pre}-' the next word is lenited: '{len_}' (fíordheas, drochcharthanacht, corrdhuine), not '{i[0].form}'."

# from grammar_rules.py:2848 (verbatim)
_ADJ_PRE = {"chéad", "dara", "tríú", "ceathrú", "cúigiú", "séú", "seachtú", "t-aon", "aon", "uile", "iomaí", "gach", "cúpla", "sean", "droch", "dea", "príomh", "ard", "éigin"}

# from grammar_rules.py:2849 (verbatim)
_ADJ_PRED_PREV = {"tá", "bhí", "is", "ba", "ní", "níl", "níor", "nach", "an", "ar", "bheidh", "beidh", "raibh", "bhfuil", "atá", "bíonn", "bhíonn", "bheadh", "bheith", "gur", "go", "arb", "mura", "dá", "má", "cén", "cad", "nár", "cá", "níos", "chomh", "ró", "fíor"}

# from grammar_rules.py:2852 (verbatim)
_ADJ_ADVLIKE = {"amuigh", "istigh", "thuas", "amháin", "amáin"}                # taobh amuigh / oifigeach amháin: postposed words the parser tags ADV / PRON

# from grammar_rules.py:2853 (verbatim)
_ADJ_ALWAYS_AFTER = {"íseal", "ársa", "áirithe", "iomlán", "dubh", "bhig", "beag", "bheag", "mhór", "mór", "fhada", "láidir", "suimiúil", "orgánach", "nua", "céanna", "cinniúnach", "cothrom"}      # never in front of a noun in IDT, whatever tag the parser gives them

# from grammar_rules.py:2856 (verbatim)
def adj_before_noun_any_pairs(s):
    """An adjective stands after its noun, never before it (an Eorpach Aontas, beag Baile, amháin Oifigeach). The adjective is one the parser tags ADJ, the treebank usually tags ADJ, BuNaMo lists as an adjective only, or a small list of adjective-only words; the word before it is a determiner, preposition, punctuation, conjunction, number or nothing. After a NOUN it is flagged only if the next noun has no genitive form (forbairt cruthaitheach tionscal), because buidéal mór bainne is valid. IDT: ~10 correct sentences."""
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if n is None or t.upos not in ("ADJ", "NOUN", "PROPN", "ADV", "PRON") or not t.form.isalpha() or len(t.form) < 3:
            continue
        nns = getattr(n, "nslots", None) or frozenset()
        if n.upos == "ADJ" and nns:
            pass                                             # láithreacha turgnamhacha: the parser swapped the tags, but the lexicon has only a noun reading for the second word
        elif n.upos != "NOUN":
            continue
        if t.upos in ("ADV", "PRON"):
            adjlike = _lc(t) in _ADJ_ADVLIKE
        else:
            lexadj = bool(getattr(t, "adjslots", None)) and not getattr(t, "nslots", None) and bool(nns & {"sgNom", "plNom"})      # digiteacha íomhánna: an adjective only for BuNaMo, a nominative noun after it
            adjlike = t.upos == "ADJ" or getattr(t, "adjprior", False) or lexadj or _lc(t) in _ADJ_ALWAYS_AFTER
        if not adjlike or _lc(n) == _lc(t) or _lc(t) in _ADJ_PRE or getattr(t, "isvn", False):
            continue
        deg = t.feats.get("Degree", "")
        if "Cmp" in deg or "Sup" in deg:
            continue
        p = _at(s, t.id - 1)
        after_noun = p is not None and p.upos in ("NOUN", "PROPN")
        if after_noun and not (t.upos == "ADJ" and nns and not (nns & {"sgGen", "plGen"}) and n.deprel.split(":")[0] == "nmod" and n.mutstate is not None and n.mutstate[0] == "none") and _lc(p) not in ("dtí", "dtreo", "measc", "thaobh"):
            continue                                         # buidéal mór bainne: the adjective belongs to the noun before it
        if p is not None and p.upos in ("PRON", "ADJ"):
            continue                                         # coordinated adjectives (glór bog íseal) / a predicate after a pronoun
        if p is not None and p.upos not in ("DET", "ADP", "PUNCT", "SCONJ", "CCONJ", "PART", "NUM", "NOUN", "PROPN", "ADJ"):
            if _lc(p) in _ADJ_PRED_PREV or p.upos == "ADV" or (p.upos in ("VERB", "AUX") and (p.lemma or "").lower() in ("bí", "is", "ba", "tá", "")):
                continue                                     # Is deacair obair: a predicate adjective with an indefinite subject; any other verb (Cuirfear íseal voltas) takes no adjective in front of its noun
        if p is not None and p.upos not in ("DET", "ADP") and _lc(p) in _ADJ_PRED_PREV:
            continue                                         # a particle before it: a predicate adjective (Is breá an lá)
        base = t.deprel.split(":")[0]
        if p is not None and p.upos not in ("DET", "ADP", "PUNCT", "CCONJ", "NUM", "NOUN", "PROPN") and base in ("xcomp", "root", "csubj", "cop", "advmod", "parataxis"):
            continue
        out.append((t, n))
    return out

# from rulebank.py:447 (verbatim)
def _find_adj_after_pronoun(s):
    """pronoun/verb + ADJ + NOUN where the ADJ is not attached to that noun: a parser that attaches the adjective to the
    word before it (mé dubh madra) hides an adjective-before-noun error from the amod rule."""
    out = []
    for a, b in zip(s.tokens[1:], s.tokens[2:]):
        p = s.by_id(a.id - 1)
        if (a.upos == "ADJ" and b.upos == "NOUN" and a.head != b.id and p and p.upos in ("PRON", "VERB")
                and a.lemma.lower() not in PRENOMINAL and not a.lemma.endswith("-") and a.form.lower() not in ("fad",)
                and p.form.lower() not in ("níos", "nios", "ba", "is") and not (b.form[:1].isupper() and b.id > 1)
                and not getattr(b, "isvn", False) and b.form.lower() not in ("dul", "teacht", "déanamh", "feiceáil", "rá", "fáil", "tabhairt", "bheith", "imeacht", "fanacht")):
            out.append((p, a, b))
    return out

# from rulebank.py:461 (verbatim)
LEXICON_RULE_SKIP_FORMS = {"fad", "sin", "seo", "úd", "siúd", "faoin", "ón", "den"}          # BuNaMo lists these as adjectives or nouns, but they are function words here

# from rulebank.py:462 (verbatim)
PREDICATE_RELATIONS = {"xcomp:pred", "root", "ccomp", "advcl", "csubj:cop", "parataxis"}  # a predicate adjective may be followed by a noun

# from rulebank.py:465 (verbatim)
def _find_adj_lexicon(s):
    """pronoun/verb + ADJ + NOUN where the LEXICON (BuNaMo, via lexicon_retag) is certain the first word is only an adjective
    and the second only a noun. Needs `--retag`: the tokens carry t.lex. Independent of how the parser tagged or attached them."""
    out = []
    for a, b in zip(s.tokens[1:], s.tokens[2:]):
        p = s.by_id(a.id - 1)
        if (getattr(a, "lex", None) == "ADJ" and getattr(b, "lex", None) == "NOUN" and p and p.upos in ("PRON", "VERB")
                and a.lemma.lower() not in PRENOMINAL and a.form.lower() not in PRENOMINAL and not a.lemma.endswith("-")
                and p.form.lower() not in ("níos", "nios", "ba", "is") and not (b.form[:1].isupper() and b.id > 1)
                and a.form.lower() not in LEXICON_RULE_SKIP_FORMS and a.deprel not in PREDICATE_RELATIONS):
            out.append((p, a, b))
    return out

# re-created: the message of rule noun.adjective_before_noun_any is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_noun_adjective_before_noun_any_message = _m("'{a}' is an adjective, so it goes after the noun: '{b} {a}' (an tAontas Eorpach, not an Eorpach Aontas).")


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='noun.adjective_before_noun_any', level='hard', feature='prenominal_adjectives', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2856, message=grammar_rules.py:2533',
         statement='An ordinary adjective follows its noun (an tAontas Eorpach, not an Eorpach Aontas).',
         good={'text': 'Is ball den Aontas Eorpach í.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Is ball den Eorpach Aontas í.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.adjective_before_noun_any', adj_before_noun_any_pairs, _noun_adjective_before_noun_any_message)),
    dict(_M, id='noun.prefix_lenition', level='hard', feature='prenominal_adjectives', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:589, message=case_rules.py:593',
         statement='Droch- / fíor- / corr- / mí- / ró- / comh- lenite the next word (fíordheas, drochcharthanacht, corrdhuine); only b c d f g m p, and only an unknown word that is prefix + a known word.',
         good={'text': '[Irish BLiMP dev pair 220]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 220]', 'split': 'dev'},
         check=rule('noun.prefix_lenition', prefix_pairs, prefix_msg)),
    dict(_M, id='order.adjective_before_noun_lexicon', level='hard', feature='prenominal_adjectives', placement_confidence='low', origin='v1',
         moved_from='find=rulebank.py:465, message=string',
         statement='An adjective-only word does not come before a noun-only word (madra dubh, not dubh madra).',
         good={'text': 'Cheannaigh mé carr nua.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Cheannaigh mé nua carr.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('order.adjective_before_noun_lexicon', _find_adj_lexicon, 'In Irish the adjective follows the noun it describes: madra dubh, not dubh madra.')),
    dict(_M, id='order.adjective_before_noun_unattached', level='soft', feature='prenominal_adjectives', placement_confidence='low', origin='v1',
         moved_from='find=rulebank.py:447, message=string',
         statement='An adjective does not come before its noun, even when the parser attaches it to the word before.',
         good={'text': '[Irish BLiMP dev pair 241]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 241]', 'split': 'dev'},
         check=rule('order.adjective_before_noun_unattached', _find_adj_after_pronoun, 'In Irish the adjective follows the noun it describes: madra dubh, not dubh madra.')),
]
