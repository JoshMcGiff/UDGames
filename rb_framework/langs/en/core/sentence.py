"""
en_core.sentence -- the sentence view and the analyses that several feature files share.

  S / sent(T)        a parsed sentence (udgames.core.Tok list) with children, ancestors, 'is this token verbal', NP starts ...
  slots()            open argument positions (gaps): a verb with nothing after it that is / could be its object, a stranded P
  island()           the island (adjunct, relative clause, embedded question, gerund subject ...) between a filler and a gap
  fillers()          wh fillers (matrix questions, embedded questions)
  unlicensed_gaps()  definite gaps that nothing licenses: argument structure (*Noah works with.) and filler-gap
                     (*that the actors conceal __.) both read it, each for its own clause type
  wh_filler_problems() wh fillers with no reachable gap: filler-gap ('no gap') and island effects ('only inside an island')
  names, verb lemmas, irregular forms, subject heads, number of a noun
Lexical knowledge comes from en_core.lexicon. Nothing here reads data except the names list (init()).
"""
import functools, os
from lemminflect import getAllLemmas, getInflection
from en_core import lexicon as lex

AUXF = {'is', 'are', 'was', 'were', 'am', 'be', 'been', 'being', "'s", "'re", "'m", 'has', 'have', 'had', 'having', "'ve", "'d", 'do', 'does',
        'did', 'can', 'could', 'will', 'would', 'shall', 'should', 'may', 'might', 'must', "'ll", 'ca', 'wo', 'sha'}
NEG_PART = {'not', "n't"}
WH_NP = {'who', 'whom', 'what'}                                  # fillers that are noun phrases on their own
WH_DET = {'which', 'whose', 'what'}                              # + noun
SUBORD = {'while', 'after', 'before', 'without', 'because', 'since', 'when', 'if', 'until', 'unless', 'although', 'though', 'upon',
          'whereas', 'once', 'whenever', 'wherever', 'whether'}
STRICT_P = {'about', 'with', 'from', 'to', 'at', 'for', 'of', 'like', 'into', 'onto', 'upon', 'toward', 'towards', 'without', 'among',
            'between', 'against', 'than', 'despite', 'during', 'via', 'regarding', 'concerning', 'beside', 'amongst'}
P_LIKE = STRICT_P | {'around', 'through', 'over', 'up', 'down', 'out', 'off', 'in', 'on', 'away', 'back', 'by', 'past', 'along', 'across',
                     'behind', 'under', 'inside', 'outside', 'underneath', 'beneath', 'above', 'near', 'throughout', 'beyond', 'below'}
ISLAND_DEPS = {'acl:relcl': 'relative clause', 'advcl': 'adjunct clause', 'csubj': 'sentential subject', 'csubj:pass': 'sentential subject',
               'acl': 'noun modifier clause'}
BE_FORMS = {'is', 'are', 'was', 'were', 'am', 'be', 'been', "'s", "'re", "'m"}
SMALL_CLAUSE = {'call', 'name', 'consider', 'make', 'find', 'elect', 'think', 'declare', 'deem', 'label', 'term', 'dub', 'title', 'appoint',
                'crown', 'keep', 'leave', 'paint', 'render', 'judge', 'believe', 'prove'}
REFL = {'himself': 'm', 'herself': 'f', 'itself': 'n', 'themselves': 'p', 'myself': '1', 'ourselves': 'p', 'yourself': '2', 'yourselves': 'p'}
QUANT_N = {'lot', 'lots', 'number', 'couple', 'bunch', 'group', 'majority', 'minority', 'total', 'variety', 'pair', 'kind', 'sort', 'type', 'set',
           'series', 'rest', 'plenty', 'host', 'handful', 'dozen', 'percent', '%', 'half', 'part', 'most', 'all', 'some', 'none', 'any',
           'portion', 'fraction', 'third', 'quarter', 'range', 'amount', 'mix', 'array', 'wealth', 'side', 'body', 'crowd', 'team', 'family',
           'staff', 'government', 'committee', 'audience', 'band', 'public', 'police', 'class', 'faculty', 'board', 'jury', 'council'}

# ---------------------------------------------------------------- names (data/names/{male,female}.txt: the NLTK names corpus)
_NAMES = {}


def init(data_dir):
    if _NAMES.get('dir') == data_dir: return
    read = lambda f: {l.strip().lower() for l in open(os.path.join(data_dir, 'names', f), encoding='latin-1') if l.strip() and not l.startswith('#')}
    m, f = read('male.txt'), read('female.txt')
    _NAMES.update(dir=data_dir, gender={**{n: 'm' for n in m - f}, **{n: 'f' for n in f - m}}, all=m | f)


def name_gender(w): return _NAMES['gender'].get(w)
def all_names(): return _NAMES['all']


# ---------------------------------------------------------------- verbs
@functools.lru_cache(maxsize=20000)
def verb_lemma(form, lemma, upos):
    ls = getAllLemmas(form.lower(), upos='VERB').get('VERB')
    if upos == 'VERB':
        L = lemma.lower()
        if ls and L not in ls and not (lex.vnv(L) or lex.mv(L)) and (lex.vnv(ls[0]) or lex.mv(ls[0])):
            return ls[0]                                         # Stanza 'prodd' for 'prodding': lemminflect's lemma is a known verb
        return L
    return ls[0] if ls else None


@functools.lru_cache(maxsize=None)
def forms(lemma):
    """all past and participle forms lemminflect knows ('wake' -> {woke, waked}, {woken, waked})"""
    try:
        return set(getInflection(lemma, 'VBD')), set(getInflection(lemma, 'VBN'))
    except Exception:
        return set(), set()


@functools.lru_cache(maxsize=None)
def irr(lemma):
    try:
        d = getInflection(lemma, 'VBD')[0]; p = getInflection(lemma, 'VBN')[0]
    except Exception:
        d = p = None
    return d, p


# ---------------------------------------------------------------- the sentence view
class S:
    """a parsed sentence with the indexes the rules need"""
    def __init__(self, T):
        self.T = T; self.n = len(T)
        self.w = [t.t.lower() for t in T]
        self.kids = [[] for _ in T]
        for t in T:
            if t.h != t.i and 0 <= t.h < self.n: self.kids[t.h].append(t)
        self.q = self.n > 0 and self.w[-1] == '?'
        self.memo = {}                                           # shared analyses, computed once per sentence
    def deps(self, i): return {k.dep for k in self.kids[i]}
    def kid(self, i, *deps): return [k for k in self.kids[i] if k.dep in deps]
    def ancestors(self, i):
        out, j, seen = [], i, 0
        while self.T[j].h != j and seen < 60 and 0 <= self.T[j].h < self.n:
            j = self.T[j].h; out.append(j); seen += 1
        return out
    def under(self, i, a):
        return i == a or a in self.ancestors(i)
    def verbal(self, i):
        t = self.T[i]
        if t.pos == 'AUX' or self.w[i] in AUXF and t.pos != 'VERB': return False
        if t.pos == 'VERB': return True
        if t.tag.startswith('VB'): return True
        if t.tag in ('JJ', 'NN') and self.w[i].endswith('ing') and verb_lemma(t.t, t.l, t.pos) and not (i + 1 < self.n and self.T[i + 1].pos in ('NOUN', 'PROPN')):
            return True
        if t.tag == 'JJ' and i > 0 and self.T[i - 1].pos in ('NOUN', 'PROPN') and self.T[i - 1].tag in ('NNS', 'NNPS', 'NN', 'NNP') and \
                verb_lemma(t.t, t.l, t.pos) and (i + 1 >= self.n or self.T[i + 1].pos == 'PUNCT'):
            return True                                                  # '... those banks upset.' (a verb tagged JJ after its subject)
        return False
    def vlemma(self, i): return verb_lemma(self.T[i].t, self.T[i].l, self.T[i].pos)
    def np_start(self, i):
        if i >= self.n: return False
        t = self.T[i]; w = self.w[i]
        if t.pos in ('DET', 'PROPN', 'NOUN', 'NUM') and w not in ('that', 'which', 'what', 'whose'): return True
        if t.pos == 'DET' and w == 'that' and i + 1 < self.n and self.T[i + 1].pos in ('NOUN', 'ADJ', 'PROPN'): return True
        if t.pos == 'PRON' and w not in WH_NP | {'that', 'which', 'whose', 'there'} and t.tag != 'EX': return True
        if t.tag == 'PRP$': return True
        if t.pos == 'ADJ' and i + 1 < self.n and self.T[i + 1].pos in ('NOUN', 'PROPN', 'ADJ'): return True
        return False
    def passive(self, i):
        return 'aux:pass' in self.deps(i)
    def passive_like(self, i):
        """passive, or be + participle that the parser labelled aux / cop ('aren't astounded')"""
        return self.passive(i) or self.T[i].tag == 'VBN' and any(k.dep in ('aux', 'cop') and k.l.lower() == 'be' for k in self.kids[i])
    def boundary(self, j, hi):
        """nothing (no object / no NP) follows at j"""
        if j >= hi: return True
        t = self.T[j]; w = self.w[j]
        return t.pos == 'PUNCT' or w in SUBORD or (t.pos == 'SCONJ' and w != 'that') or t.pos == 'CCONJ'


_LAST = [None, None]
def sent(T):
    """the S view of T, built once per sentence (every rule of the sentence shares it)"""
    if _LAST[0] is T: return _LAST[1]
    s = S(T); _LAST[0], _LAST[1] = T, s
    return s


# ---------------------------------------------------------------- gaps, islands, fillers
def slots(s, lo, hi, strict):
    """open argument positions (gaps) in tokens lo..hi-1 -> [(i, kind, word)]
    kind 'obj': a verb with nothing after it that could be its object; 'p': a stranded preposition; 'pred': clause-final be.
    strict=True: only gaps that MUST be gaps (usually-transitive verb, true preposition); False: anything that COULD be a gap."""
    out = []
    for i in range(lo, hi):
        t = s.T[i]; w = s.w[i]
        if s.verbal(i) and s.passive_like(i):
            L = s.vlemma(i)
            if not strict and L in SMALL_CLAUSE and s.boundary(i + 1, hi): out.append((i, 'obj', t.t))    # 'What is this tune called __?'
        elif s.verbal(i) or not strict and s.w[i] in BE_FORMS and s.T[i].pos in ('AUX', 'VERB') and s.boundary(i + 1, hi):
            L = s.vlemma(i) if s.verbal(i) else 'be'
            if not L: continue
            if L == 'be':
                if not strict and s.boundary(i + 1, hi): out.append((i, 'pred', t.t))       # 'what the dress code is __'
                continue
            if strict and L in ('have', 'do', 'get'): continue
            j = i + 1
            while j < hi and (s.T[j].tag == 'RP' or s.T[j].dep == 'compound:prt' or (s.T[j].pos == 'ADV' and s.w[j] not in P_LIKE)
                              or s.w[j] in NEG_PART):
                j += 1
            prt = [s.w[k] for k in range(i + 1, j) if s.T[k].tag == 'RP' or s.T[k].dep == 'compound:prt']
            if strict and s.deps(i) & {'ccomp', 'parataxis', 'xcomp', 'csubj', 'obj', 'iobj'}: continue   # '"...," the message claimed.'
            if s.boundary(j, hi):
                if strict and j < hi and s.T[j].pos == 'CCONJ': continue          # right-node raising: 'bought and ate the cake'
                if strict and (prt and f'{L}_{prt[0]}' in lex.CUR['particle_verbs_intrans']): continue
                ok = lex.usually_transitive(L) if strict else lex.can_take_object(L)
                if ok: out.append((i, 'obj', t.t))
            elif not strict and s.T[j].pos == 'ADP' and s.T[j].tag != 'TO' and (lex.p_object(L) or 0) >= 0.5:
                out.append((i, 'obj', t.t))                                    # 'What did you put __ on the table?'
            elif not strict and L in SMALL_CLAUSE and s.np_start(j):
                out.append((i, 'obj', t.t))                                    # 'what they call __ proof'
        is_p = (t.pos == 'ADP' and w in P_LIKE) or (t.pos in ('ADV', 'PART') and t.tag in ('RP', 'RB', 'IN') and w in P_LIKE)
        if is_p and not (w == 'to' and i + 1 < hi and s.verbal(i + 1)):
            m = i + 1
            if m >= hi or s.T[m].pos == 'PUNCT' or s.w[m] in SUBORD or s.T[m].pos in ('SCONJ', 'CCONJ') or s.verbal(m) or s.T[m].pos == 'AUX':
                if strict and (w not in STRICT_P or t.pos != 'ADP'): continue
                if strict and i > 0 and not (s.verbal(i - 1) or s.T[i - 1].tag == 'RP' or s.T[i - 1].pos == 'ADV'): continue
                out.append((i, 'p', t.t))
    return out


def island(s, i, f, lo):
    """-> the island between filler f and gap i (a description), or None if the gap is reachable"""
    v = slot_verb(s, i)
    for a in [i] + s.ancestors(i):
        if s.under(f, a): break
        d = s.T[a].dep
        if d in ISLAND_DEPS and a > f and s.T[a].h != f:                 # a clause hung off the filler itself is its own clause
            if a == v and d in ('acl', 'advcl') and final_matrix_verb(s, f, v): continue
            if d in ('acl:relcl', 'acl') and v is not None and v != a and verb_after_vp(s, a, v): continue
            return ISLAND_DEPS[d]
    for k in range(max(f + 1, lo), i):
        if s.w[k] in SUBORD and s.w[k] not in ('if', 'whether') and (s.verbal(k + 1) if k + 1 < s.n else False): return 'adjunct clause'
        if s.w[k] in SUBORD and s.w[k] in ('if', 'whether'): return 'embedded question'
        if s.w[k] in WH_NP and k > 0 and (s.verbal(k - 1) or s.T[k - 1].tag == 'RP'): return 'embedded question'
    if s.T[i].t.lower().endswith('ing') and i > 0 and (s.T[i - 1].tag == 'POS' or s.T[i - 1].tag == 'PRP$') and \
            any(s.verbal(k) for k in range(i + 1, s.n)):
        return 'gerund subject'
    return None


def slot_verb(s, i):
    """the verb a gap belongs to: the verb itself, or the nearest verb before a stranded preposition"""
    if s.verbal(i): return i
    for k in range(i - 1, -1, -1):
        if s.verbal(k): return k
        if s.T[k].pos == 'PUNCT': break
    return None


def final_matrix_verb(s, f, v):
    """in an inverted question, the clause-final verb that no subordinator / relativizer introduces is the matrix verb, whatever the
    parser hung it on ('Who have these girls' complaining about Phillip AGGRAVATED.')"""
    if any(s.verbal(k) for k in range(v + 1, s.n)): return False
    if not (f + 1 < s.n and (s.w[f + 1] in AUXF or s.T[f + 1].pos == 'AUX')): return False
    for k in range(f + 1, v):
        if s.w[k] in SUBORD: return False
    return v > 0 and s.w[v - 1] not in ('who', 'that', 'which', 'whom', 'to')


def verb_after_vp(s, a, v):
    """v is a second verb that the parser folded into the relative clause headed by a, but it comes after a's verb phrase
    ('the dancers who shocked Cheryl ATTACKED', 'teeth that hadn't fallen RESEMBLE'): it belongs to the matrix clause"""
    if v <= a: return False
    for k in range(a + 1, v):
        w, t = s.w[k], s.T[k]
        if w == 'to' and t.tag == 'TO' or w == 'that' and t.tag in ('IN', 'WDT') or w in ('and', 'or', 'but', 'who', 'which', 'what', 'whom') \
                or w in SUBORD or s.verbal(k) or (w in AUXF or t.pos == 'AUX') and t.tag != 'POS':
            return False
    return s.T[v].tag in ('VB', 'VBP', 'VBZ', 'VBD', 'VBN', 'VBG', 'JJ', 'NN') and s.T[v - 1].pos in ('NOUN', 'PROPN', 'VERB', 'ADV', 'ADJ', 'PRON') \
        and s.T[v - 1].tag not in ('TO', 'MD')


def fillers(s):
    """wh fillers -> [(f, body_start, kind)] kind 'matrix' | 'embedded'"""
    out = []
    for f in range(s.n):
        w = s.w[f]
        if w not in WH_NP | WH_DET: continue
        if s.T[f].tag not in ('WP', 'WDT', 'WP$'): continue
        b = f + 1
        det = w in ('which', 'whose') or s.T[f].tag in ('WDT', 'WP$') or s.T[f].dep in ('det', 'nmod:poss')
        if w in WH_DET and det and b < s.n and s.T[b].pos in ('NOUN', 'ADJ', 'PROPN'):
            while b < s.n and s.T[b].pos in ('NOUN', 'ADJ', 'PROPN'): b += 1
        elif w not in WH_NP: continue
        if f == 0 or s.T[f - 1].pos == 'PUNCT' and s.w[f - 1] in (',', ':', '"', '``', "''", '-', ';'):
            inverted = b < s.n and (s.w[b] in AUXF or s.T[b].pos == 'AUX')
            if not s.q and not inverted: continue                        # 'What he said was ...' is a free relative subject
            out.append((f, b, 'matrix'))
        elif s.q and not any(s.verbal(k) or s.w[k] in AUXF for k in range(b, s.n)):
            continue                                                   # wh in situ: 'Theresa did scare which men?' (echo question)
        elif s.verbal(f - 1) or s.T[f - 1].tag == 'RP' or (s.T[f - 1].pos == 'ADP' and f > 1 and s.verbal(f - 2)):
            if s.T[f - 1].pos == 'ADP' and s.T[f - 1].tag != 'RP' and s.w[f - 1] not in ('about', 'on', 'over', 'of'): continue
            out.append((f, b, 'embedded'))
    return out


def subject_gap(s, f, b, kind):
    """True if the filler itself is the subject (or a predicate nominal): nothing more is needed"""
    if b >= s.n: return True
    t = s.T[b]
    if kind == 'embedded':
        return t.pos in ('AUX', 'VERB') or s.w[b] in AUXF or (t.tag.startswith('VB'))
    if s.w[b] in AUXF or t.pos == 'AUX':
        j = b + 1
        while j < s.n and s.w[j] in NEG_PART: j += 1
        if not s.np_start(j): return True                      # 'Who has left?'  'Who is happy?'
        if not any(s.verbal(k) for k in range(j, s.n)): return True     # 'Who is the man?'
        return False
    return t.pos == 'VERB' or t.tag.startswith('VB')                    # 'Who left?'


def licensed(s, i, kind):
    """is a definite gap at i licensed by something: a wh-filler, a relative clause, tough / too / enough, a comparative, a passive..."""
    for a in [i] + s.ancestors(i):
        d = s.T[a].dep
        if d in ('acl:relcl', 'acl'): return True
        if s.T[a].pos == 'ADJ' and a != i: return True                             # 'easy to read __', 'ready to eat __'
        if kind == 'p' and s.passive(a): return True                               # 'the bed was slept in'
    for k in range(0, i):
        w = s.w[k]
        rel = w in ('that', 'who', 'which', 'whom') and k > 0 and s.T[k - 1].pos in ('NOUN', 'PROPN') and \
            (s.T[k].tag in ('WDT', 'WP') or w == 'that')              # Stanza often parses relative 'that' as a complementizer
        if rel:                                                        # a relative pronoun licenses gaps inside its own clause only
            r = s.T[k].h
            if r == k or s.T[r].dep not in ('acl:relcl', 'acl'): return True          # parse unclear: be permissive
            if s.under(i, r) and not verb_after_vp(s, r, slot_verb(s, i) or i): return True
            continue
        if w in WH_NP | WH_DET | {'whoever', 'whatever', 'whichever', 'where', 'whom'} and s.T[k].tag in ('WP', 'WDT', 'WP$', 'WRB'):
            if island(s, i, k, k + 1) is None: return True
            continue
        if w in ('too', 'enough', 'worth', 'than', 'as', 'how', 'so'): return True
    if s.q and s.w[0] not in WH_NP | WH_DET: return True               # yes/no questions: elliptical answers are common
    return False


def in_that_clause(s, i):
    """the gap at i is inside a complement clause introduced by complementizer 'that' (not a relative 'that' after a noun)"""
    return any(s.w[k] == 'that' and s.T[k].tag == 'IN' and k > 0 and s.T[k - 1].pos not in ('NOUN', 'PROPN', 'PRON') for k in range(i))


def unlicensed_gaps(s):
    """-> [(i, kind 'obj'|'p', word, in_that_clause)]: definite gaps that nothing licenses (computed once per sentence)"""
    if 'gaps' in s.memo: return s.memo['gaps']
    out = []
    for i, kind, word in slots(s, 0, s.n, strict=True):
        if licensed(s, i, kind): continue
        if kind == 'obj':
            if s.T[i].dep in ('xcomp', 'amod', 'compound') or s.T[i].tag == 'VBN' and not s.kid(i, 'aux', 'nsubj'): continue
            if s.T[i].tag in ('VBG', 'JJ', 'NN') and not any(k.dep == 'aux' and k.l.lower() == 'be' for k in s.kids[i]): continue
        out.append((i, kind, word, in_that_clause(s, i)))
    s.memo['gaps'] = out
    return out


def wh_filler_problems(s):
    """-> [(f, 'island' | 'no_gap', island description, gap word)]: wh fillers with no gap they can reach (computed once per sentence)"""
    if 'fillers' in s.memo: return s.memo['fillers']
    out = []
    for f, b, kind in fillers(s):
        if subject_gap(s, f, b, kind): continue
        cand = slots(s, b, s.n, strict=False)
        if any(island(s, g[0], f, b) is None for g in cand): continue
        isl = [island(s, g[0], f, b) for g in cand]
        out.append((f, 'island', isl[0], cand[0][2]) if isl else (f, 'no_gap', None, None))
    s.memo['fillers'] = out
    return out


# ---------------------------------------------------------------- nouns and subjects
def noun_number(t, pack):
    w = t.t.lower()
    if w in pack.lists.get('number_ambiguous', ()): return None
    if w in pack.lists.get('irregular_plural', ()): return 'pl'
    if w in pack.lists.get('irregular_singular', ()): return 'sg'
    if t.tag in ('NNS', 'NNPS'): return 'pl'
    if t.tag in ('NN', 'NNP'): return 'sg'
    return None


def subject_head(s, x):
    """'a lot of patients' -> patients;  relative 'who'/'that' -> its antecedent"""
    t = s.T[x]
    if t.t.lower() in ('who', 'that', 'which') and s.T[t.h].dep == 'acl:relcl':
        return subject_head(s, s.T[t.h].h)
    if t.t.lower() in QUANT_N:
        of = [k for k in s.kids[x] if k.dep == 'nmod' and any(c.dep == 'case' and c.t.lower() == 'of' for c in s.kids[k.i])]
        if of: return of[0].i
    return x


def is_human(s, x):
    t = s.T[x]
    if t.pos == 'PROPN': return s.w[x] in all_names()
    if t.pos == 'PRON': return s.w[x] in ('him', 'her', 'me', 'us', 'he', 'she', 'we')     # not 'them' / 'they': usually things
    return t.pos == 'NOUN' and lex.noun_animacy(t.l.lower()) == 'h'
