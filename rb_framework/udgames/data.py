"""Parsers (cache / spaCy / Stanza), benchmark loaders (BLiMP jsonl, TSV), treebank loaders (CoNLL-U gold or predicted)."""
import glob, json, os, pickle
from .core import Tok

def split_of(idx):            # index within a phenomenon file: mod-4 split, val always held out
    return 'val' if idx % 4 == 3 else ('test' if idx % 4 == 2 else 'dev')

class Parser:
    def __init__(self, cfg, packdir):
        self.cfg = cfg or {}; self.backend = self.cfg.get('backend', 'cache')
        self.cache_path = self.cfg.get('cache'); self.cache = {}
        if self.cache_path:
            self.cache_path = os.path.join(packdir, self.cache_path) if not os.path.isabs(self.cache_path) else self.cache_path
            for p in glob.glob(self.cache_path):
                self.cache.update(pickle.load(open(p, 'rb')))
        self._nlp = None
    def _load(self):
        if self._nlp is not None: return
        b = self.backend
        try:
            if b == 'spacy': import spacy
            elif b == 'stanza': import stanza
        except ModuleNotFoundError:
            raise SystemExit(f'this pack parses new text with {b}, which is not installed: pip install ".[{b}]"'
                             + (' (or ".[en]" for langs/en)' if b == 'stanza' else '')) from None
        if b == 'spacy':
            self._nlp = spacy.load(self.cfg['model'])
        elif b == 'stanza':
            kw = dict(package=self.cfg['package']) if self.cfg.get('package') else {}
            self._nlp = stanza.Pipeline(self.cfg['lang'], processors='tokenize,pos,lemma,depparse', tokenize_pretokenized=False,
                                        tokenize_no_ssplit=bool(self.cfg.get('no_ssplit')), verbose=False, **kw)
        else: raise RuntimeError(f'sentence not in cache and backend={b!r} cannot parse')
    def parse(self, sents):
        if self.backend == 'native': return list(sents)       # the pack's adapter does its own parsing
        miss = [s for s in dict.fromkeys(sents) if s not in self.cache]
        if miss:
            self._load()
            if self.backend == 'spacy':
                for s, d in zip(miss, self._nlp.pipe(miss, batch_size=256)):
                    self.cache[s] = [(t.i, t.text, t.lemma_, t.pos_, t.tag_, t.dep_, t.head.i, str(t.morph)) for t in d]
            elif self.backend == 'stanza':
                import stanza, sys, time
                bs = int(self.cfg.get('batch', 1)); t0 = time.time()
                for b0 in range(0, len(miss), bs):         # batch > 1: bulk_process (many times faster on a GPU); 1 = one call per text
                    chunk = miss[b0:b0 + bs]
                    docs = self._nlp.bulk_process([stanza.Document([], text=s) for s in chunk]) if bs > 1 else [self._nlp(s) for s in chunk]
                    for s, doc in zip(chunk, docs):
                        off = 0; rows = []
                        for sn in doc.sentences:
                            for w in sn.words:
                                rows.append((off + w.id - 1, w.text, w.lemma or w.text, w.upos, w.xpos or '', w.deprel, off + (w.head - 1 if w.head else w.id - 1), w.feats or ''))
                            off += len(sn.words)
                        self.cache[s] = rows
                    if bs > 1: print(f'  parsed {min(b0 + bs, len(miss))}/{len(miss)} ({time.time() - t0:.0f}s)', file=sys.stderr, flush=True)
            if self.cache_path and '*' not in self.cache_path: pickle.dump(self.cache, open(self.cache_path, 'wb'))
        return [[Tok.from_tuple(a) for a in self.cache[s]] for s in sents]

def load_benchmark(cfg, packdir):
    """-> list of dict(ph, split, good, bad)"""
    fmt = cfg['format']; rows = []
    base = cfg['path'] if os.path.isabs(cfg['path']) else os.path.join(packdir, cfg['path'])
    if not os.path.exists(base):
        raise FileNotFoundError(f"benchmark {cfg['path']!r} is not in the pack folder {os.path.basename(packdir)}/. A benchmark may be distributed "
                                f"separately (lang.yaml data:, source: local): put it there, or udgames fetch-data <pack> --from <folder>")
    if fmt == 'blimp_jsonl':
        for f in sorted(glob.glob(os.path.join(base, '*.jsonl'))):
            ph = os.path.basename(f)[:-6]
            for i, l in enumerate(open(f, encoding='utf8')):
                d = json.loads(l); rows.append(dict(ph=ph, split=split_of(i), good=d['sentence_good'], bad=d['sentence_bad']))
    elif fmt == 'tsv':                         # columns named in cfg: good, bad, phenomenon, [split]
        import csv
        for i, d in enumerate(csv.DictReader(open(base, encoding='utf8'), delimiter='\t')):
            rows.append(dict(ph=d.get(cfg.get('phenomenon', 'phenomenon'), 'all'), good=d[cfg.get('good', 'good')], bad=d[cfg.get('bad', 'bad')],
                             split=d.get(cfg.get('split_col', 'split')) or split_of(i)))
    else: raise ValueError(f'benchmark format {fmt}')
    return rows

def _pack_files(pat, packdir):
    """files matching a lang.yaml path: relative to the pack folder (pack_api 1), or absolute"""
    files = sorted(glob.glob(pat if os.path.isabs(pat) else os.path.join(packdir, pat)))
    if not files: raise FileNotFoundError(f"lang.yaml path {pat!r} matched no files (relative to the pack folder {os.path.basename(packdir)}/; "
                                          f"data files come from: udgames fetch-data <pack>)")
    return files

def treebank_files(cfg, packdir):
    return [f for pat in _aslist(cfg['path']) for f in _pack_files(pat, packdir)]

def load_treebank(cfg, packdir, parser):
    """-> list of token-lists. mode gold: use conllu annotation as-is; predicted: re-parse the raw text."""
    out = []; texts = []
    for files in [treebank_files(cfg, packdir)]:
        for f in files:
            cur, text = [], None
            for l in open(f, encoding='utf8'):
                l = l.rstrip('\n')
                if l.startswith('# text = '): text = l[9:]
                elif not l:
                    if cur:
                        if cfg.get('mode', 'predicted') == 'gold': out.append(cur)
                        elif text: texts.append(text)
                    cur, text = [], None
                elif l[0] != '#':
                    p = l.split('\t')
                    if '-' in p[0] or '.' in p[0]: continue
                    cur.append(Tok.from_tuple((int(p[0]) - 1, p[1], p[2], p[3], p[4], p[7], int(p[6]) - 1 if p[6] != '_' else 0, p[5] if p[5] != '_' else '')))
    if cfg.get('mode', 'predicted') != 'gold':
        texts = [t for t in texts if cfg.get('min_len', 3) <= len(t.split()) <= cfg.get('max_len', 60)]
        out = parser.parse(texts)
    return out
def _aslist(x): return x if isinstance(x, list) else [x]