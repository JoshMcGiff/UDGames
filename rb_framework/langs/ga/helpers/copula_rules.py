"""Shared code moved VERBATIM from the original bank's copula_rules.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""
from ga_helpers.case_rules import _at, _lc


# from copula_rules.py:12 (verbatim)
COP = {"is", "ba", "nach", "nár", "nárbh", "ab"}

# from copula_rules.py:13 (verbatim)
REL_PARTS = {"a", "ar", "go", "nach", "nár", "gur", "ab", "nárbh"}

# from copula_rules.py:24 (verbatim)
def copula_definite_pairs(s):
    """Is é Tomás mo dheartháir, not *Is Tomás mo dheartháir; An é an múinteoir, not *An an múinteoir. A cleft (Is Seán a rinne é) is fine."""
    out = []
    for t in s.tokens:
        w = _lc(t)
        n = _at(s, t.id + 1)
        if n is None or t.upos not in ("AUX", "PART", "VERB", "SCONJ"):
            continue
        n2 = _at(s, t.id + 2)
        article = _lc(n) in ("an", "na") and n.upos == "DET"
        poss = _lc(n) in ("mo", "ár", "bhur") or (_lc(n) == "do" and n2 is not None and n2.upos == "NOUN")      # 'do' is also the past-tense particle (is do bhí)
        if not (article or poss) or not (w in COP or w in ("ní", "níor")):
            continue                                             # a name after is is left out: a title can be a predicate (agus is Eagarthóir Gaeilge ... é)
        if any(_lc(q) in REL_PARTS and q.upos in ("PART", "SCONJ") for q in s.tokens[t.id + 1:t.id + 6]):
            continue                                             # a cleft or a relative clause
        out.append((t, n))
    return out
