"""The public API: check a text with a language pack and get a JSON object back (docs/api/).

    from udgames import check
    result = check('ga', 'Tá Seán ag ólann tae.')      # a pack code, a pack folder, or a loaded LangPack
    json.dumps(result)                                 # result is a plain dict: str / list / dict / None only

The result (docs/api/check-response.schema.json):
    {"api_version": "2", "pack": "ga", "pack_version": "...", "text": "...",
     "verdict": "error" | "hint" | "ok",          # error: at least one hard flag; hint: only soft flags; ok: none
     "flags": [{"rule": "clause.ag_finite", "level": "hard", "message": "...",     # message: about this sentence
                "tier": "middle", "explanation": "..."}, ...]}                      # tier, explanation: about the rule
Flags come in the order the pack's rules run; a rule that fails at two places is listed twice.

tier is the rule's difficulty tier, from the pack's tiers file (lang.yaml `tiers:`), or null. The tiers are assigned by
the pack's authors and have not been validated against learner data or reviewed by a teacher; the game decides what a flag costs from its level and its tier.
explanation is the rule's one-sentence description (adapter.rule_info(pack), or a YAML rule's explanation / statement), or
null. info(pack) gives the pack's tiers in order, easiest first."""
import os, threading
import yaml
from .core import LangPack, check as _check_tokens
from .data import Parser

API_VERSION = '2'
_PACKS = {}                      # pack folder -> (LangPack, Parser, version): loaded once per process
_INFO = {}                       # pack folder -> (tiers in order or None, {rule id: {'tier', 'explanation'}})
_LOCK = threading.Lock()         # a pack (its parser, its adapter's caches) is used by one request at a time


def load(pack):
    """-> (LangPack, Parser, pack_version), loaded once and cached, from a code (ga), a folder (langs/ga) or a LangPack"""
    if isinstance(pack, LangPack): key = pack.path
    else:
        from .core import resolve_pack
        key = resolve_pack(pack)
    with _LOCK:
        if key not in _PACKS:
            from .validate import rules_hash
            pk = pack if isinstance(pack, LangPack) else LangPack(key)
            _PACKS[key] = (pk, Parser(pk.cfg.get('parser'), pk.path), rules_hash(pk))
        return _PACKS[key]


def read_tiers(pk):
    """-> (tiers in order, {phenomenon: tier}, {feature: tier}, {rule id: tier}) from lang.yaml `tiers:`, or None"""
    name = pk.cfg.get('tiers')
    if not name: return None
    if os.path.isabs(name): raise ValueError(f'{pk.code}: lang.yaml tiers must be a path relative to the pack, not {name!r}')
    d = yaml.safe_load(open(os.path.join(pk.path, name), encoding='utf-8')) or {}
    order = d.get('tiers')
    if not (isinstance(order, list) and order and all(isinstance(t, str) for t in order) and len(set(order)) == len(order)):
        raise ValueError(f'{pk.code}: {name}: tiers must be a list of distinct names, easiest first')
    maps = []
    for key in ('phenomena', 'features', 'rules'):
        m = d.get(key) or {}
        bad = {k: v for k, v in m.items() if v is not None and v not in order}
        if bad: raise ValueError(f'{pk.code}: {name}: {key} uses tiers that are not in {order}: {bad}')
        maps.append(m)
    return (order, *maps)


def _rule_info(pk):
    """-> {rule id: {'phenomenon', 'feature', 'explanation'}} from the adapter (rule_info) or from the pack's YAML rules"""
    if pk.adapter and hasattr(pk.adapter, 'rule_info'): return pk.adapter.rule_info(pk)
    return {r['id']: {'phenomenon': r.get('phenomenon'), 'feature': r.get('feature') or r.get('family'),
                      'explanation': r.get('explanation') or r.get('statement')} for r in pk.rules}


def _tier(t, rid, r):
    """a rule's tier: its own entry, else its feature's, else its phenomenon's, else None (an entry may be null on purpose)"""
    if not t: return None
    _, ph, feat, rules = t
    if rid in rules: return rules[rid]
    if r.get('feature') in feat: return feat[r['feature']]
    return ph.get(r.get('phenomenon'))


def _info(pk):
    if pk.path not in _INFO:
        t = read_tiers(pk)
        table = {rid: {'tier': _tier(t, rid, r), 'explanation': r.get('explanation') or None} for rid, r in _rule_info(pk).items()}
        _INFO[pk.path] = (t[0] if t else None, table)
    return _INFO[pk.path]


def info(pack):
    """-> {'api_version', 'pack', 'pack_version', 'tiers'}: what a client needs before it checks (tiers: easiest first, or None)"""
    pk, _, version = load(pack)
    with _LOCK: tiers, _ = _info(pk)
    return {'api_version': API_VERSION, 'pack': pk.code, 'pack_version': version, 'tiers': tiers}


def check(pack, text):
    """check one text (one or more sentences) -> the JSON object described in docs/api/check-response.schema.json"""
    if not isinstance(text, str): raise TypeError(f'text must be a str, not {type(text).__name__}')
    pk, parser, version = load(pack)
    with _LOCK:
        _, table = _info(pk)
        flags = [] if not text.strip() else _check_tokens(pk, parser.parse([text])[0])
    out = []
    for rid, lvl, msg, _ in flags:
        if lvl not in ('hard', 'soft'): raise ValueError(f"pack {pk.code}: rule {rid} returned level {lvl!r} (must be hard or soft)")
        r = table.get(rid) or table.get(rid.split(':')[0]) or {}           # a plugin's sub-flag (id:sub) belongs to its rule
        out.append({'rule': rid, 'level': lvl, 'message': str(msg), 'tier': r.get('tier'), 'explanation': r.get('explanation')})
    verdict = 'error' if any(f['level'] == 'hard' for f in out) else ('hint' if out else 'ok')
    return {'api_version': API_VERSION, 'pack': pk.code, 'pack_version': version, 'text': text, 'verdict': verdict, 'flags': out}
