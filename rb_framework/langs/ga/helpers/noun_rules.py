"""Shared code moved VERBATIM from the original bank's noun_rules.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""


# from noun_rules.py:20 (verbatim)
def article_violation(s, art, w):
    """(side, message) or None. side is 'an' or 'na'."""
    if art.upos != "DET" or w.upos != "NOUN":
        return None
    prof = getattr(w, "nprof", None) or {}
    number, case, gender = prof.get("number"), prof.get("case"), prof.get("gender")
    a = art.form.lower()
    if number is None:
        return None
    if a == "an":
        if number == "pl":
            return "an", f"'an' goes with a singular noun, but '{w.form}' is plural: use 'na'."
        if number == "sg" and case == "gen" and gender == "fem":
            return "an", f"'{w.form}' is a feminine genitive: the article is 'na', not 'an' (na {w.form})."
    if a == "na":
        ms = getattr(w, "mutstate", None)
        if ms and ms[0] == "eclipsis":                         # na + eclipsis marks the genitive plural; BuNaMo's genitive plurals are unreliable (briathar: lists briathra)
            return None
        if number == "sg" and case == "nom":
            return "na", f"'na' goes with plural nouns (or a feminine genitive), but '{w.form}' is a nominative singular."
        if number == "sg" and case == "gen" and gender == "masc":
            return "na", f"'{w.form}' is a masculine genitive singular: the article is 'an', not 'na' (an {w.form})."
    return None

# from noun_rules.py:45 (verbatim)
def article_pairs(s, side):
    out = []
    for a, w in zip(s.tokens, s.tokens[1:]):
        v = article_violation(s, a, w)
        if v and v[0] == side:
            out.append((a, w))
    return out
