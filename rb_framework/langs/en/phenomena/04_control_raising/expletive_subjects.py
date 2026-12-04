"""04_control_raising / expletive_subjects: an expletive (there, it) can only be the subject or object of a RAISING predicate; a
control predicate (want, willing, persuade) gives its subject / object a role that an expletive cannot have."""
from en_core.sentence import sent, verb_lemma, AUXF, NEG_PART
from en_core import lexicon as lex


def _skip(s, j, words=NEG_PART | {'soon', 'not', 'also', 'really', 'probably', 'certainly', 'surely', 'still', 'always', 'never', 'ever', 'often'}):
    while j < s.n and (s.w[j] in words or s.T[j].pos == 'ADV' and s.w[j] != 'there'): j += 1
    return j


def there_control(T, pack):
    """*There is willing to be a cat.  *There can't want to be hair ...  (a control predicate has a thematic subject; 'there' is not one)"""
    s = sent(T); out = []
    for i in range(s.n - 3):
        if s.w[i] != 'there' or s.T[i].tag != 'EX': continue
        j = _skip(s, i + 1)
        while j < s.n and (s.w[j] in AUXF or s.T[j].pos == 'AUX'): j = _skip(s, j + 1)
        if j + 1 >= s.n or s.w[j + 1] != 'to': continue
        x = s.T[j]; L = (verb_lemma(x.t, x.l, x.pos) if x.pos != 'ADJ' else None) or x.l.lower()
        cls = lex.adj_class(s.w[j]) or lex.adj_class(L) or lex.verb_class(L)        # 'overjoyed' may be tagged VBN, 'long' ADJ
        if cls == 'control' or (x.pos != 'ADJ' and cls == 'obj_control'):
            out.append(('raising.there_control', f"'there … {x.t} to': '{L}' needs a real subject, not expletive 'there'"))
        elif cls == 'tough':
            out.append(('raising.there_control', f"'there … {x.t} to': '{L}' does not raise its subject"))
    return out


def expletive_object_control(T, pack):
    """*William has obliged there to be ...  *Tara wouldn't entice it to be noteworthy that ...  (object control, not ECM)"""
    s = sent(T); out = []
    for i in range(1, s.n - 2):
        if s.w[i] not in ('there', 'it') or s.w[i + 1] != 'to': continue
        if not s.verbal(i - 1): continue
        if s.w[i] == 'it' and not (i + 2 < s.n and s.w[i + 2] == 'be' and any(s.w[k] in ('that', 'to', 'whether') for k in range(i + 3, s.n))): continue
        L = s.vlemma(i - 1)
        if L and lex.verb_class(L) == 'obj_control' and L not in lex.CUR['ecm_verb']:
            out.append(('raising.expletive_object_control', f"'{s.T[i - 1].t} {s.T[i].t} to': '{L}' needs a real object, not expletive '{s.T[i].t}'"))
    return out


RULES = [
    dict(id='raising.there_control', level='hard', phenomenon='04_control_raising', feature='expletive_subjects', origin='y4', status='new',
         statement="Expletive 'there' can be the subject of a raising predicate (likely, seem) but not of a control or tough predicate (willing, want, easy).",
         good={'text': 'There was bound to be a fish escaping.', 'split': 'BLiMP dev'}, bad={'text': 'There was unable to be a fish escaping.', 'split': 'BLiMP dev'},
         blimp=['existential_there_subject_raising'], check=there_control),
    dict(id='raising.expletive_object_control', level='hard', phenomenon='04_control_raising', feature='expletive_subjects', origin='y4', status='new',
         statement="Expletive 'there' / 'it' can follow a raising-to-object verb (believe, declare) but not an object-control verb (oblige, persuade, urge).",
         good={'text': 'William has declared there to be no guests getting fired.', 'split': 'BLiMP dev'},
         bad={'text': 'William has obliged there to be no guests getting fired.', 'split': 'BLiMP dev'},
         blimp=['existential_there_object_raising', 'expletive_it_object_raising'], check=expletive_object_control),
]
