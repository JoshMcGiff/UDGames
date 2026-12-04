"""Shared code moved VERBATIM from the original bank's rulebank.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""
from __future__ import annotations


# from rulebank.py:161 (verbatim)
def finite(t: Tok) -> bool:
    """Finite verb in the Irish-IDT convention: UPOS VERB carrying a Mood feature (verbal nouns are NOUN)."""
    return t.upos == "VERB" and "Mood" in t.feats

# from rulebank.py:170 (verbatim)
WH_SUBJECTS = {"cé", "cad", "céard", "cén", "séard", "cathain", "conas"}      # fronted question words

# from rulebank.py:171 (verbatim)
PRENOMINAL = {"céad", "iomaí"}                                                  # adjectives that precede their noun

# from rulebank.py:174 (verbatim)
def wh_subject(t: Tok) -> bool:
    return t.feats.get("PronType") in ("Int", "Rel") or t.lemma.lower() in WH_SUBJECTS

# from rulebank.py:395 (verbatim)
def _vocative(s, tok):
    """A noun right after the vocative particle a (A Jason, an rithfeá ...) is addressed, not a subject or a cleft head."""
    p = s.by_id(tok.id - 1)
    return p is not None and p.form.lower() == "a" and tok.upos in ("NOUN", "PROPN") or tok.deprel.split(":")[0] == "vocative"

# from rulebank.py:407 (verbatim)
MARKER_LEMMAS = {"a", "nach", "nár", "ná", "go", "gur", "mar", "má", "do", "ar"}

# from rulebank.py:408 (verbatim)
CONTRACTED_RELATIVE = {"dá", "faoina", "lena", "ina", "óna", "trína", "inar", "lenar", "dar", "dár", "faoinar", "ónar", "ar"}

# from rulebank.py:411 (verbatim)
def _has_marker(s: Sent, inst: tuple) -> bool:
    _, v = inst
    prev = s.by_id(v.id - 1)
    if v.form.lower() in ("atá", "ata"):                      # the relative form of 'tá' already contains the particle
        return True
    if prev and prev.form.lower() in CONTRACTED_RELATIVE:     # dá bhfuil, faoina ndúirt: the preposition already contains the particle
        return True
    if any(c.upos in ("PART", "SCONJ") or c.deprel.startswith("mark") for c in s.children(v)):
        return True
    return bool(prev and (prev.upos in ("PART", "SCONJ") or prev.lemma.lower() in MARKER_LEMMAS))
