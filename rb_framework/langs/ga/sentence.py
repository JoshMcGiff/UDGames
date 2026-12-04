"""The sentence data model (Tok, Sent, Result), the CoNLL-U reader and the Stanza parse with its JSON parse cache, moved
VERBATIM from the original bank's rulebank.py (provenance above each block). Maintained by hand since Phase 3 (langs/ga/README.md).
Loaded by adapter.py as the module ga_sentence."""
from __future__ import annotations
from pathlib import Path
import dataclasses


# from rulebank.py:43 (verbatim)
@dataclasses.dataclass
class Tok:
    id: int
    form: str
    lemma: str
    upos: str
    feats: dict
    head: int
    deprel: str
    mutstate: object = None   # set by lexicon_retag (--retag); None when not retagged

# from rulebank.py:55 (verbatim)
@dataclasses.dataclass
class Sent:
    tokens: list[Tok]
    sent_id: str = "?"
    text: str = ""

    def by_id(self, i: int) -> Tok | None:
        return self.tokens[i - 1] if 1 <= i <= len(self.tokens) else None

    def head_of(self, t: Tok) -> Tok | None:
        return self.by_id(t.head) if t.head > 0 else None

    def children(self, t: Tok, *rels: str) -> list[Tok]:
        return [c for c in self.tokens if c.head == t.id and (not rels or c.deprel in rels or c.deprel.split(":")[0] in rels)]

    def words(self) -> str:
        return " ".join(t.form for t in self.tokens)

# from rulebank.py:74 (verbatim)
def parse_feats(s: str) -> dict:
    return {} if s in ("", "_") else dict(kv.split("=", 1) for kv in s.split("|") if "=" in kv)

# from rulebank.py:78 (verbatim)
def read_conllu(*paths) -> list[Sent]:
    sents: list[Sent] = []
    for p in paths:
        toks: list[Tok] = []
        sid, text = "?", ""

        def flush():
            nonlocal toks, sid, text
            if toks:
                sents.append(Sent(toks, sid, text))
            toks, sid, text = [], "?", ""

        for line in Path(p).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                flush()
            elif line.startswith("#"):
                if line.startswith("# sent_id"):
                    sid = line.split("=", 1)[1].strip()
                elif line.startswith("# text"):
                    text = line.split("=", 1)[1].strip()
            else:
                c = line.split("\t")
                if len(c) == 10 and c[0].isdigit():
                    toks.append(Tok(int(c[0]), c[1], c[2], c[3], parse_feats(c[5]), int(c[6]) if c[6].isdigit() else 0, c[7]))
        flush()
    return [s for s in sents if [t.id for t in s.tokens] == list(range(1, len(s.tokens) + 1))]

# from rulebank.py:121 (verbatim)
@dataclasses.dataclass
class Result:
    rule: str
    status: str                  # pass | fail | n/a | uncertain
    instance: tuple
    detail: str = ""

# from rulebank.py:1324 (verbatim)
_NLP = None

# from rulebank.py:1327 (verbatim)
_PCACHE = None

# from rulebank.py:1328 (verbatim)
_PCACHE_PATH = None

# from rulebank.py:1329 (verbatim)
_PCACHE_DIRTY = 0

# from rulebank.py:1332 (verbatim)
def use_parse_cache(path):
    """Keep every Stanza parse in a JSON file, keyed by the sentence text. A run then takes seconds instead of minutes, and every run sees IDENTICAL parses.
    The cache holds the RAW parse (before the lexicon retag), and each call returns fresh objects. Delete the file if you change the Stanza model."""
    global _PCACHE, _PCACHE_PATH
    import atexit
    import json
    _PCACHE_PATH = Path(path)
    _PCACHE = json.loads(_PCACHE_PATH.read_text(encoding="utf-8")) if _PCACHE_PATH.exists() else {}
    atexit.register(save_parse_cache)

# from rulebank.py:1343 (verbatim)
def save_parse_cache():
    global _PCACHE_DIRTY
    if _PCACHE is not None and _PCACHE_DIRTY:
        import json
        _PCACHE_PATH.write_text(json.dumps(_PCACHE, ensure_ascii=False), encoding="utf-8")
        _PCACHE_DIRTY = 0

# from rulebank.py:1382 (verbatim)
def _link(sents):
    """s.prev = the previous sentence of the same text (a question and its answer are two sentences)"""
    for i, s_ in enumerate(sents):
        s_.prev = sents[i - 1] if i else None
    return sents

# from rulebank.py:1389 (verbatim, except the message when Stanza is not installed)
def stanza_sents(text: str) -> list[Sent]:
    global _NLP, _PCACHE_DIRTY
    if _PCACHE is not None and text in _PCACHE:
        return _link([Sent([Tok(t[0], t[1], t[2], t[3], dict(t[4]), t[5], t[6]) for t in toks], sid, stext) for sid, stext, toks in _PCACHE[text]])
    try:
        import stanza
    except ModuleNotFoundError:
        raise SystemExit('langs/ga parses new text with Stanza, which is not installed: pip install ".[stanza]" '
                         '(its Irish model is downloaded on first use)') from None
    if _NLP is None:
        _NLP = stanza.Pipeline("ga", package="idt", processors="tokenize,pos,lemma,depparse", verbose=False)
    nlp = _NLP
    out = []
    for i, sent in enumerate(nlp(text).sentences, 1):
        toks = [Tok(int(w.id), w.text, w.lemma or "_", w.upos or "_", parse_feats(w.feats or "_"), int(w.head), w.deprel or "_") for w in sent.words]
        out.append(Sent(toks, f"text-{i}", sent.text))
    if _PCACHE is not None:
        _PCACHE[text] = [[s.sent_id, s.text, [[t.id, t.form, t.lemma, t.upos, t.feats, t.head, t.deprel] for t in s.tokens]] for s in out]
        _PCACHE_DIRTY += 1
        if _PCACHE_DIRTY >= 100:
            save_parse_cache()
    return _link(out)
