"""02_argument_structure / transitivity: a verb that takes no object, or whose object is never a person, used with one."""
from en_core.sentence import sent, is_human
from en_core import lexicon as lex

TIME_OBJ = {'day', 'days', 'week', 'weeks', 'year', 'years', 'month', 'months', 'hour', 'hours', 'minute', 'minutes', 'time', 'times', 'night',
            'nights', 'morning', 'evening', 'mile', 'miles', 'way', 'home', 'today', 'tomorrow', 'yesterday', 'lot', 'bit', 'while', 'part', 'kilometers',
            'kilometres', 'meters', 'feet', 'step', 'steps', 'round', 'rounds', 'race', 'course', 'distance', 'death', 'life', 'dream', 'sleep', 'smile',
            'laugh', 'cry', 'risk', 'shift', 'errand', 'errands', 'trip', 'show'}


def _objects(T):
    """-> [(verb, object, 'obj_intrans'|'obj_not_human')] (computed once per sentence)"""
    s = sent(T)
    if 'transitivity' in s.memo: return s.memo['transitivity']
    out = []
    for t in T:
        if t.pos != 'VERB' or s.passive(t.i): continue
        objs = [k for k in s.kids[t.i] if k.dep == 'obj' and k.i > t.i]
        if not objs: continue
        o = objs[0]
        if any(k.dep in ('nummod',) for k in s.kids[o.i]) or not s.kid(t.i, 'nsubj', 'expl') or s.w[o.i] in ('nuts', 'crazy', 'home'): continue   # 'rose 60 cents', 'From the AP comes this story'
        if o.tag == 'VBG' or s.w[o.i].endswith('ing') or s.T[o.i].pos == 'VERB' or any(k.dep in ('xcomp', 'ccomp') for k in s.kids[t.i]): continue   # 'go fishing', 'dare X to'
        if (s.w[o.i] in TIME_OBJ or o.l.lower() in TIME_OBJ) and not any(k.dep == 'nmod' for k in s.kids[o.i]) or o.pos in ('NUM', 'PRON') and s.w[o.i] in ('it', 'this', 'that', 'what'): continue
        if any(k.dep == 'compound:prt' for k in s.kids[t.i]): continue
        if o.l.lower() == t.l.lower() or o.l.lower() in (t.l.lower() + 'ing',): continue          # cognate object: 'dream a dream'
        if lex.no_object(t.l.lower()): out.append((t, o, 'obj_intrans'))
        elif is_human(s, o.i) and lex.object_human_ok(t.l.lower()) is False: out.append((t, o, 'obj_not_human'))
    s.memo['transitivity'] = out
    return out


def object_of_intransitive(T, pack):
    return [('argstr.object_of_intransitive', f"'{t.t} … {o.t}': '{t.l}' does not take a direct object") for t, o, k in _objects(T) if k == 'obj_intrans']


def object_not_human(T, pack):
    return [('argstr.object_not_human', f"'{t.t} … {o.t}': the object of '{t.l}' cannot be a person") for t, o, k in _objects(T) if k == 'obj_not_human']


RULES = [
    dict(id='argstr.object_of_intransitive', level='soft', phenomenon='02_argument_structure', feature='transitivity', origin='y4', status='new',
         statement='An intransitive verb (appear, exist, fall, scream) takes no direct object.',
         good={'text': 'Aaron breaks the glass.', 'split': 'BLiMP dev'}, bad={'text': 'Aaron appeared the glass.', 'split': 'BLiMP dev'},
         blimp=['transitive', 'causative'], check=object_of_intransitive),
    dict(id='argstr.object_not_human', level='soft', phenomenon='02_argument_structure', feature='transitivity', origin='y4', status='new',
         statement="A verb whose object is only ever a message or an amount (mutter, whisper, communicate) cannot take a person as its object.",
         good={'text': 'Diane muttered a prayer.', 'split': 'constructed'}, bad={'text': 'Diane muttered Alan.', 'split': 'constructed'},
         blimp=['transitive'], check=object_not_human),
]
