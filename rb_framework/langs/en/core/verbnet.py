"""
en_core.verbnet -- VerbNet 3.4 (github.com/cu-clear/verbnet, pinned in lang.yaml) as per-verb facts for en_core.lexicon.

For every member verb (over all the classes it belongs to; subclasses inherit their parents' roles and frames):
  trans      some frame has an NP directly after the verb               ('NP V NP')
  intrans    some frame has nothing nominal after the verb              ('NP V', 'NP V PP', 'NP V ADV')
  subj_anim  every frame's subject role is restricted to [+animate] (or [+animate | +organization]): wants a living agent
  obj_anim   'yes' if some object role is [+animate] or unrestricted-human-capable, 'no' if every object role is [-animate]/[+concrete]-only
  control    infinitive frames: 'sc' subject control, 'oc' object control, 'rs' raising (from VerbNet's sc_to_inf / oc_to_inf / rs_to_inf)
build(src_dir, out): src_dir = the unpacked verbnet3.4/*.xml (data/verbnet3.4); out = data/derived/verbnet.json (adapter.prepare_data).
"""
import collections, glob, json, os
import xml.etree.ElementTree as E

ANIM_OK = {'animate', 'human', 'organization'}
NONCORE = {'Extent', 'Value', 'Attribute', 'Duration', 'Time', 'Frequency', 'Initial_Time', 'Final_Time', 'Cost', 'Asset', 'Manner', 'Predicate'}
HUMAN_OBJ = {'Patient', 'Experiencer', 'Recipient', 'Beneficiary', 'Co-Agent', 'Co-Patient', 'Co-Theme', 'Stimulus', 'Theme', 'Agent', 'Causer',
             'Goal', 'Pivot', 'Source'}


def _restr(node):
    """SELRESTRS element -> (logic, [(value, type), ...]) including nested groups flattened"""
    if node is None: return ('and', [])
    out = [(r.get('Value'), r.get('type')) for r in node.iter('SELRESTR')]
    return (node.get('logic') or 'and', out)


def _requires_animate(restr):
    logic, rs = restr
    if not rs: return False
    pos = {t for v, t in rs if v == '+'}
    if logic == 'or': return bool(pos) and pos <= ANIM_OK                  # [+animate | +organization]
    return 'animate' in pos or 'human' in pos


def _inanimate_only(restr):
    logic, rs = restr
    if not rs: return False
    if logic == 'or': return all((v == '-' and t == 'animate') or (v == '+' and t in ('concrete', 'solid', 'communication', 'location', 'abstract')) for v, t in rs)
    return any(v == '-' and t == 'animate' for v, t in rs)


def _walk(node, roles, frames, out):
    roles = dict(roles)
    tr = node.find('THEMROLES')
    if tr is not None:
        for r in tr.findall('THEMROLE'):
            roles[r.get('type')] = _restr(r.find('SELRESTRS'))
    fr = node.find('FRAMES')
    frames = list(frames) + (list(fr.findall('FRAME')) if fr is not None else [])
    mem = node.find('MEMBERS')
    names = [m.get('name').lower() for m in mem.findall('MEMBER')] if mem is not None else []
    for name in names:
        for f in frames: out[name].append((f, roles, node.get('ID')))
    sub = node.find('SUBCLASSES')
    if sub is not None:
        for s in sub.findall('VNSUBCLASS'): _walk(s, roles, frames, out)


def build(src_dir, out):
    occ = collections.defaultdict(list)
    files = sorted(glob.glob(os.path.join(src_dir, '*.xml')))
    if not files: raise FileNotFoundError(f'no VerbNet class files in {src_dir}')
    for f in files:
        _walk(E.parse(f).getroot(), {}, [], occ)
    facts = {}
    for verb, fl in occ.items():
        d = dict(trans=False, intrans=False, subj_anim=True, n_frames=0, obj_anim=None, obj_human=False, obj_anim_req=False, obj_roles=[], control=[], classes=[])
        subj_seen = False; obj_states = []
        for f, roles, cid in fl:
            if cid not in d['classes']: d['classes'].append(cid)
            syn = [c for c in f.find('SYNTAX')]
            tags = [c.tag for c in syn]
            if 'VERB' not in tags: continue
            d['n_frames'] += 1
            v = tags.index('VERB'); after = syn[v + 1:]; before = syn[:v]
            prim = (f.find('DESCRIPTION').get('primary') or '')
            passive = 'passive' in prim.lower()
            if passive or prim.split()[:1] in (['There'], ['It']): continue        # existential / extraposition frames: no object
            if after and after[0].tag == 'NP':
                role = after[0].get('value') or ''
                if role not in d['obj_roles']: d['obj_roles'].append(role)
                if role not in NONCORE:
                    d['trans'] = True
                    r = roles.get(role, ('and', []))
                    if (role in HUMAN_OBJ or _requires_animate(r)) and not _inanimate_only(r): d['obj_human'] = True
                    if _requires_animate(r): d['obj_anim_req'] = True
            elif not after or after[0].tag in ('PREP', 'ADV', 'ADJ', 'LEX'):
                sec = (f.find('DESCRIPTION').get('secondary') or '')
                if 'Middle' not in prim and 'Middle' not in sec and 'Characteristic Property' not in sec and 'PRO-Arb' not in sec + prim and 'ADV' not in prim.split()[2:3]:
                    d['intrans'] = True                     # a real intransitive use (not 'This book reads *easily*')
            # subject: the NP right before the verb
            subj = [c for c in before if c.tag == 'NP']
            if subj and subj[-1].get('value') in roles and prim.split()[0:1] != ['There'] and subj[-1].get('value') not in ('Pivot',):
                subj_seen = True
                if not _requires_animate(roles[subj[-1].get('value')]): d['subj_anim'] = False
            elif subj:
                subj_seen = True; d['subj_anim'] = False
            # object: the NP right after the verb
            if after and after[0].tag == 'NP':
                role = after[0].get('value')
                r = roles.get(role, ('and', []))
                obj_states.append('no' if _inanimate_only(r) else 'yes')
            for sr in f.iter('SYNRESTR'):
                if sr.get('Value') == '+' and sr.get('type') in ('sc_to_inf', 'oc_to_inf', 'rs_to_inf', 'ac_to_inf', 'oc_bare_inf'):
                    c = sr.get('type').split('_')[0]
                    if c not in d['control']: d['control'].append(c)
        if not subj_seen: d['subj_anim'] = False
        if obj_states: d['obj_anim'] = 'yes' if 'yes' in obj_states else 'no'
        facts[verb] = d
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(facts, open(out, 'w', encoding='utf8'), indent=0, sort_keys=True)
    return facts

