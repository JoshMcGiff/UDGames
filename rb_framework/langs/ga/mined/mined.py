"""mined / mined: the 72 rules mined from the IDT treebank (word order of a dependent relative to its head), one per row of
mined.yaml. The data is rulebank.MINED exactly; the code that turns a row into a rule
(make_mined_rule and what it uses) is moved VERBATIM from the original Irish rule bank and builds each rule the way the bank does.
Not hand-written rules and not filed by phenomenon; all soft."""
from __future__ import annotations
import os

import yaml

from ga_helpers import rule
import dataclasses
from ga_helpers.rulebank import PRENOMINAL, wh_subject


# from rulebank.py:107 (verbatim)
@dataclasses.dataclass
class Rule:
    id: str
    level: int
    message: object              # a string, or a function (sent, instance) -> string
    find: Callable[[Sent], Iterable[tuple]]
    holds: Callable[[Sent, tuple], bool]
    skip: Callable[[Sent, tuple], str | None] = lambda s, i: None
    note: str = ""
    soft: bool = False           # a failed check is reported as "uncertain" (a hint), not "fail"
    flag_only: bool = False      # find() lists only suspicious cases, so a per-instance false-alarm % is meaningless
    mined: bool = False

# from rulebank.py:178 (verbatim)
def adj_exception(s: Sent, inst: tuple) -> str | None:
    head, adj = inst
    prev = s.by_id(adj.id - 1)
    if adj.lemma.lower() in PRENOMINAL or adj.lemma.endswith("-"):
        return "prenominal exception"
    if adj.id < head.id and prev and prev.form.lower() in ("níos", "nios", "ba"):
        return "comparative/quantifier before a noun (níos lú clocha, ba bheag snasa)"
    if adj.id < head.id and head.id > 1 and head.form[:1].isupper():
        return "title or proper name (an tArd-Mhaistéara, nua Clár Oibre)"
    return None

# from rulebank.py:192 (verbatim)
HARD_PURITY = 99.0

# from rulebank.py:195 (verbatim)
def pattern_sub(t: Tok) -> str:
    """Refines the pattern: articles (Art), demonstratives (Dem) and possessives sit on different sides of the noun."""
    return t.feats.get("PronType") or ("Poss" if t.feats.get("Poss") == "Yes" else "")

# from rulebank.py:204 (verbatim)
RELATIVE_PARTICLES = {"a", "nach", "nár", "ná"}

# from rulebank.py:207 (verbatim)
def relativised(s: Sent, inst: tuple) -> str | None:
    """The antecedent of a relative clause comes BEFORE its verb, with the relative particle between them: éin a ribeadh
    ('birds that were snared'). Parsers label the antecedent obj/nsubj of the relative verb, which is not a word-order error."""
    h, t = inst
    if t.id < h.id and any(x.upos == "PART" and x.lemma.lower() in RELATIVE_PARTICLES for x in s.tokens[t.id: h.id - 1]):
        return "antecedent of a relative clause"        # the particle sits BETWEEN the noun and its verb
    return None

# from rulebank.py:216 (verbatim)
def pattern_skip(rel: str) -> Callable[[Sent, tuple], str | None]:
    if rel in ("nsubj", "obj", "obl"):
        def _skip(s, i):
            if wh_subject(i[1]):
                return "fronted question word"
            nxt = s.tokens[i[1].id] if i[1].id < len(s.tokens) else None
            if nxt is not None and i[1].id < i[0].id and (nxt.form == "," or nxt.form.lower() in ("ní", "níor", "nach", "nár", "ná")):
                return "a fronted element: set off by a comma (Faraor, ...) or before a negative particle (Focal níor labhair sé)"
            return relativised(s, i)
        return _skip
    if rel == "amod":
        return adj_exception
    return lambda s, i: None

# from rulebank.py:346 (verbatim)
UPOS_NAME = {"ADP": "preposition", "NOUN": "noun", "PROPN": "proper noun", "VERB": "verb", "ADJ": "adjective", "DET": "determiner",
             "PRON": "pronoun", "PART": "particle", "AUX": "auxiliary/copula", "SCONJ": "subordinating conjunction", "ADV": "adverb",
             "NUM": "number", "CCONJ": "conjunction"}

# from rulebank.py:349 (verbatim)
FRIENDLY = {
    ("case", "ADP", "NOUN", ""): "Irish prepositions come before their noun: i dteach, ar an mbord.",
    ("nmod", "NOUN", "NOUN", ""): "A noun that describes another noun follows it (in the genitive): teach an fhir.",
    ("amod", "ADJ", "NOUN", ""): "In Irish the adjective normally follows the noun: teach mór, not mór teach.",
    ("nsubj", "NOUN", "VERB", ""): "In Irish the verb comes first, then the subject: Chonaic an fear an bhean.",
    ("nsubj", "PRON", "VERB", ""): "In Irish the verb comes first, then the subject: Chonaic mé an bhean.",
    ("obj", "NOUN", "VERB", ""): "The object follows the verb (and the subject): Chonaic mé an bhean.",
    ("mark", "PART", "VERB", ""): "Verbal particles (ní, an, go, a ...) come before the verb: Ní fheicim é.",
    ("nmod", "DET", "NOUN", "Poss"): "Possessives come before the noun: mo theach, a theach.",
    ("det", "DET", "NOUN", "Art"): "The article comes before the noun: an teach, na fir.",
    ("det", "DET", "NOUN", "Dem"): "Demonstratives come after the noun: an teach seo, an fear sin.",
    ("cop", "AUX", "NOUN", ""): "The copula comes before what it links: Is múinteoir é.",
}

# from rulebank.py:364 (verbatim)
def _level(n: int, pur: float) -> int:
    return 1 if pur >= 99.5 and n >= 1000 else 2 if pur >= 99.0 and n >= 100 else 3

# from rulebank.py:368 (verbatim)
def make_mined_rule(m: tuple) -> Rule:
    rel, dep, head, sub, direction, n, pur, dpur, ndev = m
    key = (rel, dep, head, sub)
    msg = FRIENDLY.get(key) or (f"A {UPOS_NAME.get(dep, dep)} that is the '{rel}' of a {UPOS_NAME.get(head, head)} "
                                f"normally comes {direction.upper()} it in Irish.")

    def find(s: Sent):
        return [(h, t) for t in s.tokens for h in [s.head_of(t)] if h and t.upos == dep and h.upos == head
                and t.deprel.split(":")[0] == rel and pattern_sub(t) == sub]

    holds = (lambda s, i: i[1].id > i[0].id) if direction == "after" else (lambda s, i: i[1].id < i[0].id)
    rid = f"ga.mined.{rel}.{dep}.{head}{('.' + sub) if sub else ''}.{direction}"
    hard = pur >= HARD_PURITY and ndev >= 15 and dpur is not None and dpur >= 98.0
    return Rule(rid, _level(n, pur), msg, find, holds, skip=pattern_skip(rel), soft=True, mined=True,
                note=f"mined: n={n}, purity {pur}%, dev {dpur}% (n={ndev}); ALWAYS SOFT: on Irish-BLiMP only 3 mined rules fire at all (1-2 catches each), while the hard ones flagged ~1.8% of correct IDT sentences (parse attachment oddities)")


# the data: one row per mined rule, exactly rulebank.MINED
MINED = [tuple(r) for r in yaml.safe_load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mined.yaml'), encoding='utf-8'))]

_M = dict(phenomenon="mined", feature="mined", placement_confidence="high", origin="v1", status="migrated")
RULES = []
for _m in MINED:
    _r = make_mined_rule(_m); _id = _r.id.replace("ga.", "", 1)
    RULES.append(dict(_M, id=_id, level="soft" if _r.soft else "hard", moved_from="rulebank.py:368 make_mined_rule(row of MINED)",
                      statement=_r.message, note=_r.note, check=rule(_id, _r.find, _r.message, holds=_r.holds, skip=_r.skip)))
