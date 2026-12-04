"""
en_core.mine -- build data/derived/mined.json from GOLD English UD treebanks (adapter.prepare_data).

Mining data:  EWT train + GUM train + GUM dev (UD r2.17, pinned in lang.yaml)   (never EWT dev/test or GUM test: those are the GATE)
Never BLiMP:  the lexicon must not be fitted to the benchmark.

What is counted (all on gold UD trees):
  verbs   per lemma: occurrences, active-with-object, active-bare (no object/complement, in a clause where an object could not
          have been extracted), passive, xcomp/ccomp complements, particles (compound:prt), prepositions of obl dependents,
          prepositions stranded clause-finally, subject animacy (human / non-human), expletive subjects (there / it), raising-to-object
          (V + expletive obj + to-infinitive)
  nouns   per lemma: human / animal / inanimate votes from GUM entity types (person, animal, object, ...)
  adjs    per lemma: +to-infinitive with an expletive subject ('it is easy to', 'there is likely to'), with a referential subject and an
          infinitive that has an object gap ('X is easy to read __'), with a referential subject and no gap ('X is eager to read Y')
  preps   per form: how often used as a verb particle (compound:prt) vs. as a preposition (case)

mine(data_dir, out): reads the treebank files from data_dir (a few seconds).
"""
import collections, json, os, re

FILES = ['en_ewt-ud-train.conllu', 'en_gum-ud-train.conllu', 'en_gum-ud-dev.conllu']

HUMAN_PRON = {'i', 'you', 'he', 'she', 'we', 'me', 'him', 'her', 'us', 'who', 'whom', 'someone', 'somebody', 'everyone', 'everybody',
              'anyone', 'anybody', 'nobody', 'myself', 'himself', 'herself', 'yourself', 'ourselves'}
GUM_HUMAN = {'person'}; GUM_ANIMAL = {'animal'}; GUM_INANIMATE = {'object', 'plant', 'substance', 'place', 'abstract', 'event', 'time', 'quantity'}
OBJ = {'obj', 'iobj'}; COMP = {'ccomp', 'xcomp', 'csubj'}
WH = {'what', 'who', 'whom', 'which', 'whose', 'where', 'when', 'why', 'how', 'that', 'whatever', 'whoever'}


def read(path):
    """-> sentences: list of dict rows (id 0-based, form, lemma, upos, xpos, feats, head 0-based or -1, deprel, ent)"""
    sents, cur, stack = [], [], []
    for line in open(path, encoding='utf8'):
        line = line.rstrip('\n')
        if not line:
            if cur: sents.append(cur)
            cur, stack = [], []
            continue
        if line.startswith('#'): continue
        c = line.split('\t')
        if '-' in c[0] or '.' in c[0]: continue
        ent = None
        m = re.search(r'Entity=([^|]*)', c[9])
        if m:
            spec = m.group(1); single = []
            for o in re.finditer(r'\((\d+)-(\w+)[^()]*(\))?', spec):          # '(5-person-...)' opens and closes on this token
                stack.append((o.group(1), o.group(2)))
                if o.group(3): single.append(o.group(1))
            ent = stack[-1][1] if stack else None
            for cl in re.finditer(r'(?<![\w-])(\d+)\)', spec): single.append(cl.group(1))
            for eid in single:
                for k in range(len(stack) - 1, -1, -1):
                    if stack[k][0] == eid: del stack[k]; break
        else:
            ent = stack[-1][1] if stack else None
        cur.append(dict(i=int(c[0]) - 1, form=c[1], lemma=c[2].lower(), upos=c[3], xpos=c[4], feats=c[5],
                        head=int(c[6]) - 1 if c[6] not in ('_', '0') else -1, dep=c[7], ent=ent))
    if cur: sents.append(cur)
    return sents


def animacy(tok):
    """'h' human, 'a' animal, 'n' inanimate, None unknown -- from the gold annotation only (pronoun or GUM entity type)"""
    w = tok['form'].lower()
    if tok['upos'] == 'PRON':
        return 'h' if w in HUMAN_PRON else None
    if tok['upos'] in ('NOUN', 'PROPN') and tok['ent']:
        if tok['ent'] in GUM_HUMAN: return 'h'
        if tok['ent'] in GUM_ANIMAL: return 'a'
        if tok['ent'] in GUM_INANIMATE: return 'n'
    return None


def mine(D, out_path):
    V = collections.defaultdict(lambda: collections.Counter())
    Vprt = collections.defaultdict(collections.Counter); Vobl = collections.defaultdict(collections.Counter)
    Vstrand = collections.defaultdict(collections.Counter)
    N = collections.defaultdict(collections.Counter)
    A = collections.defaultdict(collections.Counter)
    P = collections.defaultdict(collections.Counter)
    nsent = 0
    for f in FILES:
        for S in read(os.path.join(D, f)):
            nsent += 1
            kids = collections.defaultdict(list)
            for t in S:
                if t['head'] >= 0: kids[t['head']].append(t)
            has_wh_front = any(t['form'].lower() in WH and t['xpos'] in ('WP', 'WDT', 'WRB', 'WP$') for t in S)
            for t in S:
                if t['upos'] == 'ADP': P[t['form'].lower()][t['dep']] += 1
                if t['upos'] in ('NOUN', 'PROPN'):
                    a = animacy(t)
                    if a: N[t['lemma']][a] += 1
                if t['upos'] == 'ADJ':
                    ks = kids[t['i']]
                    xc = [k for k in ks if k['dep'] == 'xcomp' and any(m['lemma'] == 'to' and m['dep'] == 'mark' for m in kids[k['i']])]
                    subj = [k for k in ks if k['dep'] in ('nsubj', 'expl')]
                    if xc:
                        x = xc[0]; xk = kids[x['i']]
                        if any(s['dep'] == 'expl' or s['form'].lower() == 'it' for s in subj): A[t['lemma']]['expl_to'] += 1
                        elif subj:
                            gap = not any(k['dep'] in OBJ | COMP for k in xk)
                            A[t['lemma']]['ref_to_gap' if gap else 'ref_to_full'] += 1
                    if any(k['dep'] == 'csubj' for k in ks) or (any(s['dep'] == 'expl' for s in subj) and any(k['dep'] == 'ccomp' for k in ks)):
                        A[t['lemma']]['expl_clause'] += 1
                if t['upos'] != 'VERB': continue
                L = t['lemma']; ks = kids[t['i']]; deps = {k['dep'] for k in ks}
                V[L]['n'] += 1
                passive = bool(deps & {'nsubj:pass', 'aux:pass', 'csubj:pass'})
                if passive:
                    V[L]['pass'] += 1
                    if t['xpos'] == 'VBN' and any(k['dep'] == 'obl:agent' for k in ks): V[L]['pass_agent'] += 1
                    continue
                if deps & OBJ: V[L]['obj'] += 1
                if 'xcomp' in deps: V[L]['xcomp'] += 1
                if 'ccomp' in deps: V[L]['ccomp'] += 1
                for k in ks:
                    if k['dep'] == 'compound:prt': Vprt[L][k['form'].lower()] += 1
                    if k['dep'].startswith('obl'):
                        cs = [m['form'].lower() for m in kids[k['i']] if m['dep'] == 'case']
                        if cs: Vobl[L][cs[0]] += 1
                # stranded preposition: ADP depending on the verb (or on an obl with no noun) that ends the clause
                for k in ks:
                    if k['upos'] == 'ADP' and k['dep'] in ('obl', 'case', 'compound:prt', 'advmod') and not kids[k['i']]:
                        Vstrand[L][k['form'].lower()] += 1
                # subject animacy and expletive subjects
                for k in ks:
                    if k['dep'] == 'nsubj':
                        a = animacy(k)
                        if a: V[L]['subj_' + a] += 1
                    if k['dep'] == 'expl': V[L]['expl_' + k['form'].lower()] += 1
                # raising to object: V + expletive 'there'/'it' object + to-infinitive ('believe there to be')
                if 'xcomp' in deps and any(k['dep'] in ('obj', 'expl') and k['form'].lower() in ('there',) for k in ks): V[L]['ecm_expl'] += 1
                # a clean intransitive use: finite, has its own subject, no object/complement, not a relative/question/coordinated-object site
                if deps & (OBJ | COMP) or deps & {'compound:prt'}: continue
                if t['dep'] in ('acl:relcl', 'acl', 'xcomp', 'amod', 'csubj') or has_wh_front: continue
                if t['dep'] == 'conj' and any(k['dep'] in OBJ for k in kids[t['head']]): continue
                if any(c['dep'] == 'conj' and any(m['dep'] in OBJ for m in kids[c['i']]) for c in ks): continue
                if not deps & {'nsubj', 'expl'}: continue
                V[L]['bare_obl' if any(d.startswith('obl') for d in deps) else 'bare'] += 1
    out = dict(sentences=nsent, files=FILES,
               verbs={l: dict(c, prt=dict(Vprt[l]), obl=dict(Vobl[l]), strand=dict(Vstrand[l])) for l, c in V.items()},
               nouns={l: dict(c) for l, c in N.items()},
               adjs={l: dict(c) for l, c in A.items()},
               preps={l: dict(c) for l, c in P.items()})
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(out, open(out_path, 'w', encoding='utf8'), indent=0, sort_keys=True)
    return f"mined {nsent} gold sentences: {len(V)} verbs, {len(N)} nouns with animacy, {len(A)} adjectives with to-infinitives, {len(P)} prepositions"

