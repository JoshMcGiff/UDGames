"""Core: tokens, language packs, declarative rule matching, plugin hook."""
import importlib.util, os, re, sys, yaml

class Tok:
    __slots__ = ('i','t','l','pos','tag','dep','h','feats')
    def __init__(s, i, t, l, pos, tag, dep, h, feats=None):
        s.i,s.t,s.l,s.pos,s.tag,s.dep,s.h = i,t,l,pos,tag,dep,h
        s.feats = feats or {}
    @staticmethod
    def from_tuple(a):                       # (i,text,lemma,upos,xpos,deprel,head,"A=b|C=d")
        f = {}
        if len(a) > 7 and a[7]:
            for kv in str(a[7]).split('|'):
                if '=' in kv: k, v = kv.split('=', 1); f[k] = v
        return Tok(a[0], a[1], a[2], a[3], a[4], a[5], a[6], f)

def _aslist(x): return x if isinstance(x, list) else [x]

PACK_API = 1          # the language-pack format this engine reads (docs/language-pack-spec.md); lang.yaml must say pack_api: 1


def resolve_pack(name):
    """a pack folder from a path (langs/ga) or a code (ga): a folder with lang.yaml, else langs/<code> under the working
    folder, else under $UDGAMES_PACKS"""
    cands = [name, os.path.join('langs', name)] + ([os.path.join(os.environ['UDGAMES_PACKS'], name)] if os.environ.get('UDGAMES_PACKS') else [])
    for c in cands:
        if os.path.isfile(os.path.join(c, 'lang.yaml')): return os.path.abspath(c)
    raise FileNotFoundError(f'no language pack {name!r}: give its folder, or run from the folder that holds langs/ (or set UDGAMES_PACKS)')


class LangPack:
    """One folder = one language. Loads lang.yaml, rules/*.yaml, optional plugins.py / adapter.py."""
    def __init__(self, path, load_code=True):
        """load_code=False reads lang.yaml and the rule files only (fetch-data must work before a pack's dependencies are installed)"""
        path = resolve_pack(path)
        self.path = os.path.abspath(path)
        self.cfg = yaml.safe_load(open(os.path.join(path, 'lang.yaml'), encoding='utf8'))
        if self.cfg.get('pack_api') != PACK_API:
            raise ValueError(f"{self.path}: lang.yaml says pack_api: {self.cfg.get('pack_api')!r}; this engine reads pack_api: {PACK_API} (docs/language-pack-spec.md)")
        self.code = self.cfg['code']
        self.lists = {k: (set(v) if isinstance(v, list) else v) for k, v in (self.cfg.get('lists') or {}).items()}
        self.tag_number = self.cfg.get('tag_number', {})
        self.plugins = self.adapter = None
        if load_code: self.load_code()
        self.rules = []
        rdir = os.path.join(path, 'rules')
        for fn in sorted(os.listdir(rdir)) if os.path.isdir(rdir) else []:
            if fn.endswith(('.yaml', '.yml')):
                for r in yaml.safe_load(open(os.path.join(rdir, fn), encoding='utf8')) or []:
                    r.setdefault('family', fn.rsplit('.', 1)[0]); r.setdefault('level', 'hard'); r['_file'] = fn
                    self.rules.append(r)
        ids = [r['id'] for r in self.rules]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup: raise ValueError(f'duplicate rule ids: {dup}')
    def load_code(self):
        self.plugins = self._load('plugins.py'); self.adapter = self._load('adapter.py')

    def _load(self, name):
        p = os.path.join(self.path, name)
        if not os.path.exists(p): return None
        spec = importlib.util.spec_from_file_location(f'rbpack_{self.code}_{name[:-3]}', p)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
    # ---- feature access (adapter may override) ----
    def feat(self, tok, name, T):
        if self.adapter and hasattr(self.adapter, 'feat'):
            v = self.adapter.feat(tok, name, T, self)
            if v is not None: return v
        w = tok.t.lower()
        if name == 'Number':
            for lst, val in (('irregular_plural', 'pl'), ('irregular_singular', 'sg')):
                if w in self.lists.get(lst, ()): return val
            if w in self.lists.get('number_ambiguous', ()): return None
            if tok.tag in self.tag_number: return self.tag_number[tok.tag]
            n = tok.feats.get('Number'); return {'Plur': 'pl', 'Sing': 'sg'}.get(n)
        return tok.feats.get(name)

# ---------------- constraints on a single token ----------------
def _strs(v, key):
    out = []
    for x in _aslist(v):
        if not isinstance(x, str):
            raise ValueError(f"rule value for '{key}' is {x!r} ({type(x).__name__}), not a string - quote it in YAML ('no', 'yes', 'on' parse as booleans)")
        out.append(x.lower())
    return out
def tmatch(c, tok, T, pack):
    """c: dict of constraints. Keys: upos, tag, dep, lemma, form, form_in, lemma_in, feat, not, prev, next, sentence_final."""
    if tok is None: return False
    for k, v in c.items():
        if k == 'upos' and tok.pos not in _aslist(v): return False
        elif k == 'tag' and tok.tag not in _aslist(v): return False
        elif k == 'dep' and tok.dep not in _aslist(v): return False
        elif k == 'lemma' and tok.l.lower() not in _strs(v, k): return False
        elif k == 'form' and tok.t.lower() not in _strs(v, k): return False
        elif k == 'form_in' and tok.t.lower() not in pack.lists.get(v, ()): return False
        elif k == 'lemma_in' and tok.l.lower() not in pack.lists.get(v, ()): return False
        elif k == 'feat':
            for fk, fv in v.items():
                if pack.feat(tok, fk, T) not in _strs(fv, fk) and pack.feat(tok, fk, T) not in _aslist(fv): return False
        elif k == 'form_re' and not re.search(v, tok.t, re.I): return False
        elif k == 'lemma_re' and not re.search(v, tok.l, re.I): return False
        elif k == 'not' and tmatch(v, tok, T, pack): return False
        elif k == 'prev' and not tmatch(v, T[tok.i-1] if tok.i > 0 else None, T, pack): return False
        elif k == 'next' and not tmatch(v, T[tok.i+1] if tok.i+1 < len(T) else None, T, pack): return False
        elif k == 'sentence_final' and (tok.i == len(T)-1 or T[-1].pos == 'PUNCT' and tok.i == len(T)-2) != bool(v): return False
        elif k not in ('upos','tag','dep','lemma','form','form_in','lemma_in','feat','not','prev','next','sentence_final','form_re','lemma_re'):
            raise ValueError(f'unknown constraint key: {k}')
    return True

# ---------------- relations: from a token to a target token ----------------
def relate(spec, tok, T, pack):
    rel = spec if isinstance(spec, str) else spec['rel']
    opt = {} if isinstance(spec, str) else spec
    if rel == 'self': return tok
    if rel == 'head': return T[tok.h] if tok.h != tok.i else None
    if rel == 'next': return T[tok.i+1] if tok.i+1 < len(T) else None
    if rel == 'prev': return T[tok.i-1] if tok.i > 0 else None
    if rel == 'np_head_right':   # skip modifiers to the right, then extend over a noun chain
        skip = opt.get('skip', ['ADJ', 'NUM']); noun = opt.get('noun', ['NOUN', 'PROPN'])
        j = tok.i + 1
        skip_tag = opt.get('skip_tag', [])
        while j < len(T) and (T[j].pos in skip or (T[j].tag in skip_tag and j+1 < len(T) and T[j+1].pos in noun + ['ADJ'])): j += 1
        if j >= len(T) or T[j].pos not in noun: return None
        k = j
        while k+1 < len(T) and T[k+1].pos in noun and not _chain_break(T[k], T[k+1], T, pack): k += 1
        return T[k]
    if rel == 'child':
        for c in T:
            if c.h == tok.i and c.i != tok.i and tmatch(opt.get('where', {}), c, T, pack): return c
        return None
    raise ValueError(f'unknown relation {rel}')

def _chain_break(a, b, T, pack):
    if pack.adapter and hasattr(pack.adapter, 'chain_break'): return pack.adapter.chain_break(a, b, T, pack)
    return False

def _exempt(rule, tok, tgt, T, pack):
    for e in rule.get('exempt', []):
        ok = True
        for k, v in e.items():
            if k == 'self': ok &= tmatch(v, tok, T, pack)
            elif k == 'target': ok &= tmatch(v, tgt, T, pack)
            elif k == 'after_target': ok &= tmatch(v, T[tgt.i+1] if tgt is not None and tgt.i+1 < len(T) else None, T, pack)
            elif k == 'before_self': ok &= tmatch(v, T[tok.i-1] if tok.i > 0 else None, T, pack)
            elif k == 'after_self': ok &= tmatch(v, T[tok.i+1] if tok.i+1 < len(T) else None, T, pack)
            else: raise ValueError(f'unknown exempt key {k}')
        if ok: return True
    return False

def _fmt(msg, tok, tgt):
    return msg.replace('{self}', tok.t).replace('{target}', tgt.t if tgt is not None else '')

# ---------------- rule kinds ----------------
def run_rule(rule, T, pack):
    out = []
    kind = rule.get('kind', 'relation')
    if 'plugin' in rule:                       # Python escape hatch: fn(T, pack) -> [(sub_id, message)]
        fn = getattr(pack.plugins, rule['plugin'])
        return [(rule['id'] + (':' + s if s and s != rule['id'] else ''), m) for s, m in fn(T, pack)]
    if kind == 'relation':
        for tok in T:
            if not tmatch(rule['match'], tok, T, pack): continue
            tgt = relate(rule.get('target', 'self'), tok, T, pack)
            if tgt is None: continue
            if 'target_match' in rule and not tmatch(rule['target_match'], tgt, T, pack): continue
            if _exempt(rule, tok, tgt, T, pack): continue
            f = rule['flag']
            if 'incompatible' in f:            # {feature, self: value|{list:..}, pairs: [[a,b],..]}
                feat = f['feature']
                sv = _value(f['self'], tok, T, pack, feat); tv = _value(f.get('target', 'feat'), tgt, T, pack, feat)
                if sv is None or tv is None: continue
                if [sv, tv] in f['pairs']: out.append((rule['id'], _fmt(rule['msg'], tok, tgt)))
            elif 'always' in f and f['always']:
                out.append((rule['id'], _fmt(rule['msg'], tok, tgt)))
            else: raise ValueError(f"rule {rule['id']}: unknown flag spec")
    elif kind == 'sequence':                   # consecutive tokens; items may be {opt: true, repeat: true}
        seq = rule['seq']
        for s in range(len(T)):
            j = s; ok = True; first_tok = T[s]
            for item in seq:
                c = {k: v for k, v in item.items() if k not in ('opt', 'repeat')}
                if item.get('repeat'):
                    while j < len(T) and tmatch(c, T[j], T, pack): j += 1
                    continue
                if j < len(T) and tmatch(c, T[j], T, pack): j += 1
                elif item.get('opt'): pass
                else: ok = False; break
            if ok and not _exempt(rule, first_tok, T[j-1], T, pack):
                out.append((rule['id'], _fmt(rule['msg'], first_tok, T[j-1])))
    elif kind == 'sentence':                   # first token constraint + contains-sequence anywhere
        if tmatch(rule.get('first', {}), T[0], T, pack) and any(
            all(tmatch(c, T[s+k], T, pack) for k, c in enumerate(rule['contains'])) for s in range(len(T)-len(rule['contains'])+1)):
            out.append((rule['id'], rule['msg']))
    else: raise ValueError(f'unknown kind {kind}')
    return out

def _value(spec, tok, T, pack, feat):
    if spec == 'feat': return pack.feat(tok, feat, T)
    if isinstance(spec, dict) and 'list' in spec: return pack.lists[spec['list']].get(tok.t.lower())
    return spec                                 # literal

def check(pack, T, only=None):
    """-> list of (rule_id, level, message, rule_id)."""
    if pack.adapter and hasattr(pack.adapter, 'native_check'):      # "native" pack: an existing rule bank wrapped as-is
        return pack.adapter.native_check(T, pack)
    res = []
    ph = getattr(pack, 'enabled_phenomena', None)
    for r in pack.rules:
        if only and r['id'] not in only: continue
        if ph is not None and r.get('phenomenon') not in ph: continue          # --phenomena (rules carry a 'phenomenon' key)
        for rid, msg in run_rule(r, T, pack): res.append((rid, r['level'], msg, r['id']))
    return res
