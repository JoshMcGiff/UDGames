"""13_subject_verb_agreement / subject_verb: a finite verb agrees in number with its subject, across relative clauses and PPs
(the subject of 'a lot of patients' is 'patients'; of a relative 'who', its antecedent)."""
from en_core.sentence import sent, subject_head, noun_number, QUANT_N

SGV = {'is', 'was', 'has', 'does', "isn't", "wasn't", "hasn't", "doesn't"}; PLV = {'are', 'were', 'have', 'do'}
PRON_SG = {'he', 'she', 'it', 'this', 'that', 'everyone', 'everybody', 'someone', 'somebody', 'nobody', 'anyone', 'anybody', 'one', 'each',
           'either', 'neither', 'everything', 'something', 'nothing', 'anything'}
PRON_PL = {'they', 'these', 'those', 'we', 'both', 'many', 'few', 'several'}


def subject_verb_number(T, pack):
    s = sent(T); out = []
    if s.n and s.w[0] in ('what', 'which', 'who', 'whom', 'whose', 'how', 'when', 'where', 'why'): return out
    for t in T:
        if t.dep not in ('nsubj', 'nsubj:pass'): continue
        h = s.T[t.h]
        cands = sorted([h] + [k for k in s.kids[h.i] if k.dep in ('aux', 'aux:pass', 'cop')], key=lambda x: x.i)
        fin = None; ftag = None
        for c in cands:
            if c.tag == 'MD' or c.t.lower() in ('to', 'will', 'would', 'can', 'could', 'should', 'may', 'might', 'must', 'shall'): fin = 'MD'; break
            if c.tag in ('VBZ', 'VBP', 'VBD') or c.t.lower() in SGV | PLV: fin = c; ftag = c.tag; break
            if c.tag == 'VB' and c is h and len(cands) == 1 and h.dep in ('root', 'ccomp', 'conj') and t.i < h.i and \
                    not any(k.dep == 'mark' for k in s.kids[h.i]) and not s.q and s.w[0] not in ('let', 'please'):
                fin = c; ftag = 'VBP'; break                     # 'Paula reference Robert.': a bare verb with its own subject is present tense
            if c.tag in ('VB', 'VBN', 'VBG'): break
        if fin is None or fin == 'MD': continue
        fw = fin.t.lower()
        if fw in ('was', 'were'): vn = 'sg' if fw == 'was' else 'pl'
        elif fw in SGV or ftag == 'VBZ': vn = 'sg'
        elif fw in PLV or ftag == 'VBP': vn = 'pl'
        else: continue
        if fw == 'were' and any(s.w[k] in ('if', 'wish', 'as', 'though') for k in range(0, t.i)): continue
        if t.i < h.i and any(s.w[k] == 'and' for k in range(t.i + 1, h.i)): continue     # mis-attached subject across a coordination
        x = subject_head(s, t.i); sx = s.T[x]; sw = sx.t.lower()
        if sw in ('i', 'you', 'there', 'here', 'what', 'who', 'which', 'that') and x == t.i and (sw != 'that' or sx.tag == 'WDT'): continue
        conj = [c for c in s.kids[x] if c.dep == 'conj']
        if conj and any(k.dep == 'cc' and k.t.lower() == 'and' for c in conj for k in s.kids[c.i]):
            sn = 'pl'
        elif any(k.dep == 'conj' for k in s.kids[x]): continue
        elif sw in PRON_SG: sn = 'sg'
        elif sw in PRON_PL: sn = 'pl'
        elif sx.pos in ('NOUN', 'PROPN'):
            if sw in QUANT_N: continue
            if any(k.dep == 'nummod' for k in s.kids[x]) and sx.tag == 'NN': continue
            if sx.pos == 'PROPN' and (sx.tag == 'NNPS' or sw.endswith('s')): continue    # 'The United States goes', 'Unconfirmed Sources has'
            if sx.pos == 'PROPN' and x + 1 < s.n and s.w[x + 1] == ',': continue          # vocative: 'Jen, you come ...'
            if x != t.i and any(k.dep == 'conj' for k in s.kids[x]): continue              # 'a date and time that is convenient'
            sn = noun_number(sx, pack)
        else: continue
        if sn is None or sn == vn: continue
        if sw == 'it' and fw in ('were', 'be'): continue
        if sw in ('this', 'that') and x == t.i and h.pos in ('NOUN',): continue
        out.append(('svagr.subject_verb_number', f"'{sx.t} … {fin.t}': subject and verb disagree in number"))
    return out


RULES = [
    dict(id='svagr.subject_verb_number', level='soft', phenomenon='13_subject_verb_agreement', feature='subject_verb', origin='y4', status='new',
         statement='A present-tense verb (and was/were) agrees in number with its subject, however far away the subject is (the customer who … has).',
         good={'text': 'This customer who had visited most children has worn some shoes.', 'split': 'BLiMP dev'},
         bad={'text': 'This customer who had visited most children have worn some shoes.', 'split': 'BLiMP dev'},
         blimp=['regular_plural_subject_verb_agreement_1', 'regular_plural_subject_verb_agreement_2', 'irregular_plural_subject_verb_agreement_1',
                'irregular_plural_subject_verb_agreement_2', 'distractor_agreement_relational_noun', 'distractor_agreement_relative_clause'],
         check=subject_verb_number),
]
