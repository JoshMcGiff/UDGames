"""English pack (langs/en): loads the rule files, runs them, and builds / reads the lexical data. Needs no code outside this pack.

Pipeline per sentence:  text -> Stanza (the engine's parser, lang.yaml parser:, cached in cache/) -> every rule, in file order
    phenomena/<NN_feature>/<file>.py     RULES = [dict(<metadata>, check=fn)], fn(T, pack) -> [(rule_id, message), ...]
    phenomena/<NN_feature>/<file>.yaml   a YAML list; each rule = metadata + a udgames rule spec (kind / seq / match / flag / msg),
                                         evaluated by udgames.core.run_rule on the same tokens
  metadata (required on every rule): id ('<family>.<name>'), level (hard|soft), phenomenon (= the folder), feature (= the file stem),
      origin, status, statement (one sentence: what the rule checks), good / bad ({text, split}: an example pair), blimp (the BLiMP
      paradigms the rule is meant for; [] for rules beyond BLiMP).
Rules are filed by phenomenon: the 13 BLiMP linguistic features (01-13, BLiMP's own `linguistics_term` names) and 4 features
beyond BLiMP (14-17). en_core/ (core/) holds the code several feature files share and the lexicon.

The data (read only) comes only from this pack's data/ folder, as lang.yaml `data:` lists it (source, licence, sha256).
`udgames fetch-data en` downloads it; prepare_data() then builds data/derived/ from it (the mined lexicon, the VerbNet facts and the
Open English WordNet database). Nothing fetched or derived is versioned or redistributed with the pack.
"""
import glob, importlib.util, os, sys
import yaml

_HERE = os.path.dirname(os.path.abspath(__file__))
_S = {}
_RULE_DIRS = ('phenomena',)
DOC_FIELDS = ('statement', 'good', 'bad')
META_FIELDS = ('id', 'level', 'phenomenon', 'feature', 'origin', 'status') + DOC_FIELDS + ('blimp',)


def _load_module(name, path, package_dir=None):
    """import a file of this pack under a fixed module name (registered in sys.modules, as an import would)"""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path, submodule_search_locations=[package_dir] if package_dir else None)
        m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return sys.modules[name]


_load_module('en_core', os.path.join(_HERE, 'core', '__init__.py'), os.path.join(_HERE, 'core'))


# ---------------------------------------------------------------- feature hooks of the declarative engine (YAML rules)
def _verbish(w):
    from lemminflect import getAllLemmas
    try: return bool(getAllLemmas(w, upos='VERB')) and w.endswith('s')
    except Exception: return False


def feat(tok, name, T, pack):
    """Verbish: a plural noun that is also a 3sg verb ('fires', 'actresses alarm')"""
    if name == 'Verbish': return 'yes' if _verbish(tok.t.lower()) and tok.t.lower() not in pack.lists['irregular_plural'] else 'no'
    return None


def chain_break(a, b, T, pack):
    """noun-noun chain stops where a plural noun that is also a 3sg verb is followed by an object ('those actresses alarm X')"""
    return bool(b.i + 1 < len(T) and b.tag == 'NNS' and pack.tag_number.get(a.tag) == 'sg' and _verbish(b.t.lower())
                and T[b.i + 1].pos in ('DET', 'PRON', 'PROPN', 'NUM'))


# ---------------------------------------------------------------- rule files
def _rule_files(pack):
    out = []
    for d in _RULE_DIRS:
        for f in sorted(glob.glob(os.path.join(pack.path, d, '**', '*.*'), recursive=True)):
            if f.endswith(('.yaml', '.yml', '.py')) and '__pycache__' not in f: out.append(f)
    return out


def load_rule_files(pack):
    """-> [spec] in run order (folder, then file, then position). Raises on any rule whose metadata is missing or does not match
    where it lives."""
    specs, errors, seen = [], [], set()
    for f in _rule_files(pack):
        rel = os.path.relpath(f, pack.path).replace(os.sep, '/').split('/')
        ph, stem = rel[1], os.path.splitext(rel[-1])[0]
        if f.endswith('.py'):
            m = _load_module(f'rben_{ph}_{stem}'.replace('-', '_'), f)
            rules = [dict(r, _kind='py') for r in getattr(m, 'RULES', [])]
        else:
            rules = [dict(r, _kind='yaml') for r in (yaml.safe_load(open(f, encoding='utf-8')) or [])]
        for r in rules:
            rid = r.get('id'); where = f"{'/'.join(rel)}: {rid}"
            for k in META_FIELDS:
                if k not in r or (k in DOC_FIELDS and not r[k]): errors.append(f'{where}: no {k!r}')
            if rid in seen: errors.append(f'{where}: declared twice')
            seen.add(rid)
            if r.get('phenomenon') != ph: errors.append(f"{where}: phenomenon is {r.get('phenomenon')!r}, but the rule lives in {ph}/")
            if r.get('feature') != stem: errors.append(f"{where}: feature is {r.get('feature')!r}, but the rule lives in {stem}.*")
            if r.get('level') not in ('hard', 'soft'): errors.append(f"{where}: level must be hard or soft")
            if r['_kind'] == 'py' and not callable(r.get('check')): errors.append(f'{where}: no check function')
            if r['_kind'] == 'yaml' and 'kind' not in r and 'match' not in r: errors.append(f'{where}: no rule spec (kind / match)')
            r['_file'] = '/'.join(rel); specs.append(r)
    if errors: raise ValueError('rule files of langs/en:\n  ' + '\n  '.join(errors))
    return specs


def _init(pack):
    if _S: return _S
    from udgames import fetch
    fetch.require(pack)                                          # every data file present and matching its sha256 (udgames fetch-data en)
    d = fetch.data_dir(pack)
    import en_core.lexicon as L, en_core.sentence as S
    L.init(d); S.init(d)
    _S.update(specs=load_rule_files(pack), data_dir=d)
    return _S


def native_check(T, pack):
    """every rule on one parsed sentence (udgames.core.Tok list) -> [(rule_id, level, message, rule_id)]"""
    from udgames.core import run_rule
    S = _init(pack)
    fams = getattr(pack, 'enabled_families', None); phs = getattr(pack, 'enabled_phenomena', None)
    out = []
    for r in S['specs']:
        if fams is not None and r['id'].split('.')[0] not in fams: continue
        if phs is not None and r['phenomenon'] not in phs: continue
        flags = r['check'](T, pack) if r['_kind'] == 'py' else run_rule(r, T, pack)
        for rid, msg in flags: out.append((rid, r['level'], msg, r['id']))
    return out


def rule_info(pack):
    """the public API (check()): every rule's phenomenon, feature and one-sentence explanation. Reads the rule files only (no data)."""
    specs = _S['specs'] if _S else load_rule_files(pack)
    return {r['id']: {'phenomenon': r['phenomenon'], 'feature': r['feature'], 'explanation': r.get('statement')} for r in specs}


# ---------------------------------------------------------------- data: build data/derived/ from the fetched files
def prepare_data(pack):
    """udgames fetch-data en, after the downloads: build the derived lexicons from the pinned files
       derived/mined.json    counts on gold UD trees (EWT train + GUM train/dev)        en_core.mine
       derived/verbnet.json  per-verb facts from VerbNet 3.4 (verbnet3.4/*.xml)          en_core.verbnet
       derived/wn/wn.db      the Open English WordNet 2024 database (wn package)        from english-wordnet-2024.xml.gz"""
    from udgames import fetch
    d = fetch.data_dir(pack); out = os.path.join(d, 'derived'); os.makedirs(out, exist_ok=True)
    import en_core.mine as M, en_core.verbnet as V
    print(M.mine(d, os.path.join(out, 'mined.json')), file=sys.stderr)
    facts = V.build(os.path.join(d, 'verbnet3.4'), os.path.join(out, 'verbnet.json'))
    print(f'VerbNet: {len(facts)} verbs', file=sys.stderr)
    import wn
    wn.config.data_directory = os.path.join(out, 'wn')
    if not any(l.id == 'oewn' and l.version == '2024' for l in wn.lexicons()):
        wn.add(os.path.join(d, 'english-wordnet-2024.xml.gz'), progress_handler=None)
    print(f"OEWN: {', '.join(f'{l.id}:{l.version}' for l in wn.lexicons())} in {os.path.relpath(wn.config.data_directory)}", file=sys.stderr)


def lint(pack):
    """udgames lint langs\\en: check every rule file and list the rules per phenomenon"""
    import collections
    specs = load_rule_files(pack)
    by = collections.defaultdict(collections.Counter)
    for r in specs: by[r['phenomenon']][(r['_kind'], r['level'])] += 1
    print(f'en: {len(specs)} rules in {len(by)} phenomena; rule files OK.')
    print(f"  {'phenomenon':30} {'rules':>5} {'python':>6} {'yaml':>5} {'hard':>5} {'soft':>5}")
    for ph in sorted(by):
        c = by[ph]
        print(f"  {ph:30} {sum(c.values()):5} {sum(v for (k, _), v in c.items() if k == 'py'):6} {sum(v for (k, _), v in c.items() if k == 'yaml'):5}"
              f" {sum(v for (_, l), v in c.items() if l == 'hard'):5} {sum(v for (_, l), v in c.items() if l == 'soft'):5}")
