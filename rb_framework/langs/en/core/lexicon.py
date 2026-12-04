"""
en_core.lexicon -- the English lexicon behind the rules (the counterpart of the Irish BuNaMo / Retagger layer).

Sources, in this order of authority (all read from the pack's data/ folder, fetched and verified by `udgames fetch-data en`;
nothing here is redistributed with the pack):
  1. mined     data/derived/mined.json: counts on GOLD UD trees (core/mine.py: EWT train + GUM train/dev; built by prepare_data)
  2. VerbNet   3.4 (data/derived/verbnet.json, built by core/verbnet.py from the pinned VerbNet archive): Levin-class frames,
               selectional restrictions (subject [+animate]; can the object be a person), to-infinitive control types
  3. OEWN      Open English WordNet 2024 (the `wn` package, database built in data/derived/wn/ from the pinned release file):
               verb sentence frames as a prior for valency / subject animacy, noun lexfiles + hypernyms for animacy and organisations
  4. curated   core/curated.yaml: closed grammatical classes from reference grammars (raising / control / tough / ECM predicates),
               with their sources. Part of the pack's code. Never taken from BLiMP's vocabulary.
Every function returns None when the evidence is too thin: a rule never fires on an unknown word (precision first).
init(pack) must run before any lookup (the adapter does it); importing this module needs no data.
"""
import functools, json, os
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
CUR = {k: (set(v) if isinstance(v, list) else v)
       for k, v in (yaml.safe_load(open(os.path.join(HERE, 'curated.yaml'), encoding='utf8')) or {}).items() if not k.startswith('_')}
MINED = VN = None
_DATA = None
OEWN = 'oewn:2024'


def init(data_dir):
    """load the derived lexicons from the pack's (verified) data folder"""
    global MINED, VN, _DATA
    if _DATA == data_dir: return
    MINED = json.load(open(os.path.join(data_dir, 'derived', 'mined.json'), encoding='utf8'))
    VN = json.load(open(os.path.join(data_dir, 'derived', 'verbnet.json'), encoding='utf8'))
    _DATA = data_dir
    for f in list(globals().values()):                           # a different data folder: forget cached answers
        if hasattr(f, 'cache_clear'): f.cache_clear()


_W = None
def W():
    """Open English WordNet 2024, from the database prepare_data built in data/derived/wn"""
    global _W
    if _W is None:
        import warnings, wn
        warnings.filterwarnings('ignore')
        wn.config.data_directory = os.path.join(_DATA, 'derived', 'wn')
        wn.config.allow_multithreading = True                    # one cached connection, used by every request thread of a server (read only)
        _W = wn.Wordnet(OEWN)
    return _W


def _frame_kind(f):
    """OEWN frame text ('Somebody ----s something to somebody') -> (subject is a thing, object kind 'h'|'t'|None, intransitive)"""
    head, _, rest = f.partition('----')
    rest = rest.split(' ', 1)[1].strip() if ' ' in rest else ''
    subj_thing = head.strip().split(' ')[0] in ('Something', 'It')
    obj = 'h' if rest.startswith('somebody') else 't' if rest.startswith('something') else None
    intrans = rest in ('', 'PP', 'Adjective/Noun', 'Adjective', 'to somebody', 'on something')
    return subj_thing, obj, intrans


DECAY = 1.5    # rank -> weight; stands in for the SemCor sense frequencies that Princeton WordNet had and OEWN does not


@functools.lru_cache(maxsize=None)
def wn_verb(lemma):
    """-> dict(w, trans, intrans, obj_h, obj_t, subj_t): rank-weighted proportions of OEWN senses with such a frame; None if not in OEWN"""
    senses = W().senses(lemma, pos='v')
    if not senses: return None
    tot = 0.0; acc = dict(trans=0.0, intrans=0.0, obj_h=0.0, obj_t=0.0, subj_t=0.0)
    for rank, s in enumerate(senses):
        fr = [_frame_kind(f) for f in s.frames()]
        if not fr: continue
        w = 1.0 / (1 + rank) ** DECAY                            # OEWN lists senses most frequent first, but has no counts
        tot += w
        acc['trans'] += w * any(o for _, o, _ in fr); acc['intrans'] += w * any(i for _, _, i in fr)
        acc['obj_h'] += w * any(o == 'h' for _, o, _ in fr); acc['obj_t'] += w * any(o == 't' for _, o, _ in fr)
        acc['subj_t'] += w * any(st for st, _, _ in fr)
    if not tot: return None
    return dict(w=tot, **{k: v / tot for k, v in acc.items()})


def mv(lemma):
    return MINED['verbs'].get(lemma, {})


def vnv(lemma):
    return VN.get(lemma)


@functools.lru_cache(maxsize=None)
def needs_object(lemma):
    """True: the verb cannot be used without an object ('*Travis is revealing.').  None: don't know / it can."""
    if lemma in CUR['optional_object'] or lemma in CUR['particle_verbs_intrans']: return None
    m = mv(lemma); n_act = m.get('n', 0) - m.get('pass', 0)
    bare = m.get('bare', 0) + m.get('bare_obl', 0)
    if n_act >= 8 and bare / n_act > 0.04: return None          # seen bare in gold text often enough: optional object
    v = vnv(lemma)
    if v is not None:
        if v['intrans'] or not v['trans']: return None           # VerbNet has an intransitive frame
    w = wn_verb(lemma)
    if w is None and v is None: return None
    if w is not None and (w['intrans'] > 0.0 or w['trans'] < 0.5): return None
    if n_act >= 5 and (m.get('obj', 0) + m.get('ccomp', 0) + m.get('xcomp', 0)) / n_act < 0.5: return None
    return True


BE_HAVE_DO = {'be', 'have', 'do', 'get', 'become', 'seem', 'remain', 'go', 'come'}


@functools.lru_cache(maxsize=None)
def usually_transitive(lemma):
    """True: a verb left without its object reads as a gap ('that the actors conceal __'). Weaker than needs_object: also verbs that
    drop the object only in special registers (wear, attack)."""
    if needs_object(lemma): return True
    if lemma in CUR['optional_object'] or lemma in CUR['particle_verbs_intrans'] or lemma in BE_HAVE_DO: return None
    m = mv(lemma); n_act = m.get('n', 0) - m.get('pass', 0)
    bare = m.get('bare', 0) + m.get('bare_obl', 0)
    if n_act >= 10:
        return True if (m.get('obj', 0) + m.get('ccomp', 0) + m.get('xcomp', 0)) / n_act >= 0.7 and bare / n_act <= 0.05 else None
    v = vnv(lemma)
    if v is not None: return True if v['trans'] and not v['intrans'] else None
    w = wn_verb(lemma)
    if w is None: return None
    return True if w['trans'] >= 0.85 and w['intrans'] <= 0.1 else None


@functools.lru_cache(maxsize=None)
def can_take_object(lemma):
    """permissive: could this verb's object be a gap? (everything except verbs known to be intransitive)"""
    return not no_object(lemma) and lemma not in ('be',)


@functools.lru_cache(maxsize=None)
def no_object(lemma):
    """True: the verb cannot take a direct object ('*Diane screamed Alan', '*Aaron appeared the glass')."""
    if lemma in CUR['takes_object_rare']: return None
    m = mv(lemma); n_act = m.get('n', 0) - m.get('pass', 0)
    if m.get('pass', 0) > max(1, 0.02 * m.get('n', 0)): return None   # passivised in gold text: has an object
    if n_act >= 8 and m.get('obj', 0) / n_act > 0.1: return None      # gold text has objects
    v = vnv(lemma)
    if v is not None and not v['trans'] and v['intrans']: return True   # VerbNet: no frame with a core object
    p = p_object(lemma); w = wn_verb(lemma)
    if p is None or p >= 0.15: return None
    if w is not None and (w['trans'] >= 0.2 or w['obj_h'] >= 0.1): return None   # a real transitive sense ('worry Diana', 'dare Eva')
    return True                     # (VerbNet's 'NP V NP' frames include cognate / resultative objects: not used as a veto)


K = 5.0   # prior strength: how many treebank occurrences the lexical prior is worth


@functools.lru_cache(maxsize=None)
def p_object(lemma):
    """smoothed probability that an active use has a direct object: treebank counts, OEWN frames as the prior"""
    w = wn_verb(lemma); m = mv(lemma); n_act = m.get('n', 0) - m.get('pass', 0)
    if w is None and n_act < 8: return None
    prior = w['trans'] if w else 0.5
    return (m.get('obj', 0) + K * prior) / (max(n_act, 0) + K)


@functools.lru_cache(maxsize=None)
def p_thing_subject(lemma):
    """smoothed probability that the subject is a non-human thing: GUM-annotated subjects, OEWN 'Something ----s' frames as prior"""
    w = wn_verb(lemma); m = mv(lemma)
    h, n = m.get('subj_h', 0), m.get('subj_n', 0) + m.get('subj_a', 0)
    if w is None and h + n < 8: return None
    prior = w['subj_t'] if w else 0.5
    return (n + K * prior) / (h + n + K)


@functools.lru_cache(maxsize=None)
def no_passive(lemma):
    """True: the verb has no passive ('*Tracy is muttered', '*sisters are communicated by Amy' with a human subject: see obj_human)."""
    if no_object(lemma): return True
    p = p_object(lemma); m = mv(lemma); w = wn_verb(lemma)
    if p is not None and p < 0.3 and m.get('pass', 0) == 0 and (m.get('n', 0) >= 5 or (w and w['obj_h'] == 0)):
        return True                                              # objects only through a preposition: laugh at, argue with, reply to
    return None


@functools.lru_cache(maxsize=None)
def object_human_ok(lemma):
    """False: the verb's object is never a person ('*Diane screamed Alan', '*Kristen was muttered'); True: it can be; None: unknown"""
    m = mv(lemma)
    if m.get('pass_agent', 0) >= 2: return None
    v = vnv(lemma); w = wn_verb(lemma)
    if v is not None and v.get('obj_anim_req'): return True      # VerbNet: an object role restricted to [+animate]
    if w is not None and w['obj_h'] > 0: return True             # OEWN: '... ----s somebody'
    if v is not None and v['trans'] and not v['obj_human']: return False    # VerbNet: objects are only Topic / Extent / ...
    if w is not None and w['obj_t'] > 0.5 and w['trans'] > 0.5: return False
    return None


@functools.lru_cache(maxsize=None)
def human_subject_only(lemma):
    """True: the verb wants an animate (human) agent ('*The horse revealed Margaret', '*Every fork bikes').
    VerbNet: every frame's subject role is [+animate]; overruled by gold text with thing subjects. Else the OEWN/treebank estimate."""
    if lemma in CUR['inanimate_subject_ok']: return None
    m = mv(lemma); h, n = m.get('subj_h', 0), m.get('subj_n', 0)
    if h + n >= 8 and n / (h + n) > 0.2: return None             # gold text has thing subjects
    v = vnv(lemma)
    if v is not None: return True if v['subj_anim'] else None
    p = p_thing_subject(lemma); w = wn_verb(lemma)
    if w is not None and w['subj_t'] >= 0.15: return None
    return True if p is not None and p < 0.12 else None


ORG_WORDS = {'organization', 'organisation', 'institution', 'social group', 'establishment'}


@functools.lru_cache(maxsize=None)
def is_organisation(l):
    for s in W().synsets(l, pos='n')[:3]:
        if s.lexfile() == 'noun.group' or any(set(h.lemmas()) & ORG_WORDS for path in s.hypernym_paths() for h in path):
            return True
    return False


INANIMATE_LEXFILES = {'noun.artifact', 'noun.object', 'noun.food', 'noun.plant', 'noun.substance', 'noun.body', 'noun.location',
                      'noun.phenomenon', 'noun.shape', 'noun.communication', 'noun.possession', 'noun.attribute', 'noun.event',
                      'noun.act', 'noun.cognition', 'noun.state', 'noun.time', 'noun.quantity', 'noun.relation'}


@functools.lru_cache(maxsize=None)
def noun_animacy(lemma, propn=False):
    """'h' human, 'a' animal, 'n' inanimate thing, None unknown/mixed"""
    l = lemma.lower()
    if propn:
        return None                                              # names: en_core.sentence.all_names()
    if l in CUR['human_nouns']: return 'h'
    if is_organisation(l): return None                           # organisations act as agents ('the bank forgot Kendra')
    v = MINED['nouns'].get(l, {}); tot = sum(v.values())
    if tot >= 5:
        best = max(v, key=v.get)
        if v[best] / tot >= 0.9: return best
        return None
    ss = W().synsets(l, pos='n')
    if not ss: return None
    votes = {}
    for rank, s in enumerate(ss[:4]):
        w = 1.0 / (1 + rank)
        lx = s.lexfile()
        a = 'h' if lx == 'noun.person' else 'a' if lx == 'noun.animal' else 'n' if lx in INANIMATE_LEXFILES else None
        if a: votes[a] = votes.get(a, 0) + w
    if not votes: return None
    tot = sum(votes.values()); best = max(votes, key=votes.get)
    return best if votes[best] / tot >= 0.75 else None


@functools.lru_cache(maxsize=None)
def adj_class(lemma):
    """'tough' (easy to please __), 'raising' (likely to win; there is likely to be), 'control' (eager / willing to win), None.
    Curated classes first (closed classes in reference grammars), then mined evidence."""
    for c in ('tough', 'raising', 'control'):
        if lemma in CUR[c + '_adj']: return c
    a = MINED['adjs'].get(lemma, {})
    ex, full = a.get('expl_clause', 0) + a.get('expl_to', 0), a.get('ref_to_full', 0)
    if ex >= 3 and full == 0: return 'tough'
    if full >= 3 and ex == 0: return 'control'
    return None


def verb_class(lemma):
    """'raising' (seem, tend: There seems to be ...), 'control' (want, try: *There wants to be ...), 'ecm' (believe there to be),
    'obj_control' (persuade X to: *persuade there to be), None.  Curated, then mined, then VerbNet's to-infinitive restrictions."""
    for c in ('raising', 'control', 'ecm', 'obj_control'):
        if lemma in CUR[c + '_verb']: return c
    m = mv(lemma)
    if m.get('expl_there', 0) >= 2 and m.get('xcomp', 0) >= 2: return 'raising'
    if m.get('ecm_expl', 0) >= 1: return 'ecm'
    v = vnv(lemma)
    if v is not None and v['control'] == ['oc']: return 'obj_control'
    if v is not None and v['control'] == ['sc']: return 'control'
    return None
