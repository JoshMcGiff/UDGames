"""4_pronouns / subject_presence: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import BI_ANALYTIC, _fin, _is_aut, _m, _synthetic2
from ga_helpers.verb_rules import check_no_subject, violations
import ga_helpers.verb_rules as VR


# from grammar_rules.py:426 (verbatim)
CLEFT_PREPS = {"timpeall", "ar", "ag", "i", "in", "le", "ó", "de", "do", "faoi", "chuig", "thar", "trí", "idir", "roimh", "as", "um", "mar", "go", "chun", "tar", "ina", "sa", "san", "lena", "ón"}

# from grammar_rules.py:427 (verbatim)
DEICTIC = {"anseo", "ansin", "anois", "inniu", "ansiúd", "amárach", "inné"}

# from grammar_rules.py:430 (verbatim)
def bi_no_subject_pairs(s):
    """Tá anseo anois / Bhí ag insint bréag / dia dhaoibh, tá ag teacht: an analytic form of bí needs its subject (Níl ansin ach ..., Tá ag gach duine an ceart are idioms)."""
    T = s.tokens
    out = []
    if len(T) < 4:
        return out
    starts = [T[0]] + [T[k + 1] for k, x in enumerate(T[:-1]) if x.form == ","]
    for t in starts:
        if _lc(t) not in BI_ANALYTIC:
            continue
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if n is None or m is None:
            continue
        if (_lc(n) in DEICTIC and _lc(m) != "ach") or (_lc(n) == "ag" and getattr(m, "isvn", False)):
            out.append((t, n))
    # Beidh a dhéanamh: bí + a + a verbal noun and no subject (the idiom is tá ... le déanamh)
    for t in T:
        if _lc(t) in ("tá", "bhí", "atá", "beidh", "bheidh", "níl", "bhíonn", "bíonn", "bheadh", "bhíodh"):
            n, m = _at(s, t.id + 1), _at(s, t.id + 2)
            pv = _at(s, t.id - 1)
            if pv is not None and _lc(pv) in ("a", "mar", "ná", "ach", "ar", "ag", "go", "nach"):
                continue
            if n is not None and m is not None and _lc(n) == "a" and getattr(m, "isvn", False) and not any(k.deprel.split(":")[0] in ("nsubj", "csubj", "expl") for k in T if k.head == t.id):
                out.append((t, n))
    # go bhfuil beagáinín mífhéaráilte: beagán / beagáinín + an adjective is adverbial ('a bit upset'), so bí still has no subject
    for t in T:
        if _lc(t) in BI_ANALYTIC:
            n, m = _at(s, t.id + 1), _at(s, t.id + 2)
            pv = _at(s, t.id - 1)
            if pv is not None and _lc(pv) in ("a", "mar", "ná", "ach", "ar", "ag"):
                continue                                   # mar a bheadh beagán seargtha: the subject is outside the clause
            if n is not None and m is not None and _lc(n) in ("beagáinín", "beagán") and m.upos == "ADJ" and m.mutstate and m.mutstate[0] == "none" \
                    and not any(k.deprel.split(":")[0] in ("nsubj", "csubj", "expl") and k is not n for k in T if k.head == t.id) \
                    and not any(k.deprel.split(":")[0] == "nsubj" for k in T if k.head == t.id and k is not n):
                out.append((t, n))
    return out

# from grammar_rules.py:468 (verbatim)
def bi_no_subject_msg(s, i):
    return f"'{i[0].form}' needs a subject: '{i[0].form} sí {i[1].form} ...' (Tá sí anseo anois; Bhí sibh ag insint bréag)."

# from grammar_rules.py:472 (verbatim)
def cleft_verb_last_pairs(s):
    """[Irish BLiMP dev pair 251]: after a prepositional focus the verb has its own subject."""
    out = []
    for t in s.tokens:
        if _lc(t) in ("is", "ní", "ba", "níor") and t.id <= 2:
            f = _at(s, t.id + 1)
            if f is not None and (f.upos == "ADP" or _lc(f) in CLEFT_PREPS):
                for k in range(2, 8):
                    a, v, e = _at(s, t.id + k), _at(s, t.id + k + 1), _at(s, t.id + k + 2)
                    if a is not None and v is not None and _lc(a) == "a" and _fin(v):
                        if e is None or e.form in ".?!;":
                            out.append((t, v))
                        break
    return out

# from grammar_rules.py:488 (verbatim)
def cleft_verb_last_msg(s, i):
    return f"After a prepositional focus the clause needs its own subject: '... a {i[1].form} sé' (Is timpeall mhí na Nollag a tharla sé)."

# from grammar_rules.py:1102 (verbatim)
def bi_adj_pairs(s):
    """Tá tuirseach, not Tá sí tuirseach: an analytic bí form followed straight by an adjective has no subject (Tá ceaptha do ..., Tá leath chéad: participles and leath are exempt)."""
    out = []
    T = s.tokens
    for k, t in enumerate(T[:-1]):
        if _lc(t) in BI_ANALYTIC and (k == 0 or T[k - 1].form == ","):
            n = T[k + 1]
            if n.upos == "ADJ" and not getattr(n, "isva", False) and _lc(n) not in ("leath", "ceathrú", "gach", "iomlán") and not _lc(n).endswith(("ta", "te", "tha", "the")):
                out.append((t, n))
    return out

# from grammar_rules.py:1114 (verbatim)
def bi_adj_msg(s, i):
    return f"'{i[0].form} {i[1].form}' has no subject: '{i[0].form} sé / sí / siad {i[1].form}' (Tá sí tuirseach)."

# from grammar_rules.py:2597 (verbatim)
def subj_missing_pairs(s):
    out = []
    T = s.tokens
    if not T:
        return out
    v = T[0]
    if not (_fin(v) and v.upos == "VERB") or _is_aut(v) or _synthetic2(v) or v.feats.get("Mood") not in ("Ind", "Cnd") or _lc(v) == (v.lemma or "").lower():
        return out
    lw = _re.sub(r"(sa|se|sean|san)$", "", _lc(v))
    if _re.search(r"(íodh|mid|maid|mar|íomar|dar|tá|ta|íos|aíos|adh|ít|óidh|fad|fainn|nn)$", lw) or lw in ("chonac", "dúrt", "chuala", "d'fhág") or _lc(v) in BI_ANALYTIC:
        return out
    ks = [k for k in T if k.head == v.id]
    if any(k.deprel.split(":")[0] in ("nsubj", "csubj", "expl") for k in ks):
        return out
    objs = [k for k in ks if k.deprel.split(":")[0] == "obj"]
    if objs and len(T) > v.id and _lc(T[v.id]) == "an" and objs[0].id == v.id + 2 and not any(k.deprel.split(":")[0] in ("obl", "iobj", "xcomp") and k.upos in ("NOUN", "PROPN", "PRON") for k in ks):
        return out
    if objs:
        out.append((v, objs[0]))
    return out

# from grammar_rules.py:2899 (verbatim)
def verb_obj_pron_pairs(s):
    """scríobh í síos / cuirfidh é / dúirt iad gur: é / í / iad right after an analytic verb, with no other subject in the clause. The subject comes right after the verb and is sé / sí / siad (the parse calls this pronoun an object when the real subject is missing). Skipped: imperative homographs (scríobh í), autonomous and synthetic forms, relative clauses (a chonaic é). IDT: see the audit."""
    out = []
    for t in s.tokens:
        v = _at(s, t.id - 1)
        if t.upos != "PRON" or _lc(t) not in ("é", "í", "iad") or v is None or v.upos != "VERB" or getattr(v, "isvn", False):
            continue
        vs = getattr(v, "vslots", None) or frozenset()
        if not vs and _lc(v).endswith(("ann", "eann", "faidh", "fidh", "óidh", "eoidh", "fadh", "feadh", "faí", "fá")) and not getattr(v, "isvn", False):
            vs = frozenset({"Pres|Indep|Base"})              # BuNaMo lacks the verb (deireann, leanann): a tense ending that no imperative has
        if not vs or any(x.endswith("Auto") for x in vs) or _synthetic2(v):
            continue                                         # (not _is_aut: mbeadh / fhéadfadh end in -adh but are conditional)
        core = [x for x in vs if not x.startswith("verbalNoun")]
        if not any(x.split("|")[0] in ("Past", "PastCont", "Pres", "PresCont", "Fut", "Cond") and "Base" in x for x in core):
            continue
        imper = any(x.startswith("Imper") for x in core)
        mut = getattr(v, "mutstate", None)
        if imper and not (mut is not None and mut[0] in ("lenition", "eclipsis")):
            continue                                         # scríobh í síos: the imperative reading is possible
        p = _at(s, v.id - 1)
        rel = v.deprel.split(":")[0] == "acl" or v.deprel in ("csubj:cleft", "csubj:cop", "amod", "nmod")
        if p is not None and _lc(p) in ("a", "ar", "á", "i", "'s") and (rel or True):
            continue                                         # a chonaic é: a relative clause, é is its object
        if p is not None and _lc(p) in ("nach", "nár", "ná", "an") and rel:
            continue
        n = _at(s, t.id + 1)
        if n is not None and _lc(n) in ("féin", "fhéin", "seo", "sin", "siúd"):
            continue
        if any(k.head == v.id and k is not t and k.deprel.split(":")[0] in ("nsubj", "csubj", "expl") for k in s.tokens):
            continue
        out.append((v, t))
    return out

# from grammar_rules.py:3021 (verbatim)
_BI_NOSUBJ_FORMS = {"tá", "bhí", "beidh", "bheidh", "níl", "bíonn", "bhíonn", "bheadh", "bhíodh", "bhfuil"}

# from grammar_rules.py:3025 (verbatim)
def bi_nosubj_pred_pairs(s):
    T = s.tokens
    out = []
    for t in T:
        if _lc(t) not in _BI_NOSUBJ_FORMS:
            continue
        pv = _at(s, t.id - 1)
        if pv is not None and pv.upos not in ("PUNCT", "CCONJ", "SCONJ") and _lc(pv) not in ("agus", "ach", "is", "ná", "ar", "mar"):
            if not (t.id == 2 and pv.upos == "PUNCT"):
                continue
        if pv is not None and _lc(pv) in ("ar", "mar", "ná"):
            continue
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if n is None or m is None:
            continue
        ln = _lc(n)
        vnlike = _re.search(r"(acht|áil|ail|adh|eadh|ú|iú|úint|int|eacht|ireacht)$", _lc(m)) is not None and m.upos in ("NOUN", "VERB") and m.form[:1].islower()
        lexical = ln in ("thíos", "thuas") or (ln == "ag" and (getattr(m, "isvn", False) or vnlike))
        if not lexical and any(k.deprel.split(":")[0] in ("nsubj", "csubj", "expl") for k in T if k.head == t.id):
            continue
        hit = False
        if ln in ("ina", "thíos", "thuas", "amuigh", "istigh"):
            hit = True
        elif ln == "ag" and (getattr(m, "isvn", False) or vnlike):
            hit = True
        elif ln == "go" and m.form.startswith("h") and m.upos in ("ADJ", "ADV"):
            hit = True
        elif ln == "i" and _lc(m) == "ndiaidh":
            hit = True
        elif ln in ("do", "dom", "dod", "á") and (_lc(m) in ("mo", "do", "a") or getattr(m, "isvn", False)):
            hit = True
        elif (ln == "ar" and _lc(m) in ("fáil", "intinn")) or (ln == "mar" and m.upos == "NOUN") or ln == "chomh" \
                or (ln == "thar" and _lc(m) == "a"):
            hit = True
        elif (ln.endswith(("ta", "te", "tha", "the")) and len(ln) > 5 and n.upos in ("ADJ", "VERB")
              and _lc(m) not in ("do", "dó", "don") and not any(_lc(x) in ("ag", "aige", "aici", "acu", "againn", "agam", "agat", "agaibh") for x in T[t.id:t.id + 12] if x.id > t.id)):
            hit = True            # Tá ráite go glan: a bare participle, no agent
        if hit:
            out.append((t, n))
    return out

# from grammar_rules.py:3067 (verbatim)
_GO_VERBS = {"dúirt", "thug", "tabharfaidh", "chuir", "cuireann", "fuair", "faigheann", "chuaigh", "téann", "théann", "rachaidh", "théadh", "tháinig", "tagann", "tiocfaidh", "thagadh", "dhein", "rinne", "déanann"}

# from grammar_rules.py:3068 (verbatim)
_GO_NEXT = {"le", "faoi", "os", "amach", "isteach", "suas", "anuas", "síos", "aníos", "anonn", "abhaile", "féin", "ar fad", "siar", "soir", "ar"}

# from grammar_rules.py:3071 (verbatim)
def go_verb_nosubj_pairs(s):
    """Chuaigh amach / Chuaigh féin agus John / Téann ar fad: a motion verb directly followed by an adverb with no subject."""
    T = s.tokens
    out = []
    for t in T:
        if _lc(t) not in _GO_VERBS or t.upos not in ("VERB", "AUX"):
            continue
        if t.id != 1:
            continue
        n = _at(s, t.id + 1)
        if n is None or _lc(n) not in (_GO_NEXT - {"ar"}) | ({"ar"} if _lc(t) in ("tháinig", "tiocfaidh", "chuaigh", "téann", "rachaidh") else set()):
            continue
        if any(k.deprel.split(":")[0] in ("nsubj", "csubj", "expl") for k in T if k.head == t.id):
            continue
        out.append((t, n))
    return out

# from grammar_rules.py:3089 (verbatim)
def bi_nosubj_pred_msg(s, i):
    return f"'{i[0].form} {i[1].form} ...' needs a subject: '{i[0].form} sé {i[1].form} ...'."

# from grammar_rules.py:3098 (verbatim)
_TR={"faigh","feic","clois","déan","tabhair","cuir","spreag","soláthair","bris","scrúdaigh","urramaigh","togh","líon","cothaigh","cum","fág","caith","ciallaigh","cuimsigh","tóg","ól","ith","glac","cruthaigh","léigh","scríobh","díol","ceannaigh","bailigh","oscail","dún","buail","gearr","aimsigh","bunaigh","cosain"}

# from grammar_rules.py:3099 (verbatim)
def _tlem(v): return (v.lemma or v.form).lower()

# from grammar_rules.py:3100 (verbatim)
def trans_one_arg_pairs(s):
    T=s.tokens; out=[]
    for v in T:
        if v.upos!="VERB" or _tlem(v) not in _TR: continue
        pv=_at(s,v.id-1)
        if v.id != 1 or len(T) < 4 or _lc(v) in ("chonac", "chuala"): continue
        if _is_aut(v) or _synthetic2(v) or v.feats.get("Mood")=="Imp" or any(x.startswith("Imper") for x in getattr(v,"vslots",())): continue
        if _re.search(r"(íodh|mid|maid|íomar|fainn|imis|imid|eamar|amar|aíos|fí|tar|thar|tí)$",_lc(v)): continue
        ks=[k for k in T if k.head==v.id]
        dr=[k.deprel.split(":")[0] for k in ks]
        if any(k.upos=="PRON" and k.deprel.split(":")[0] in ("nsubj","expl") for k in ks): continue
        n=_at(s,v.id+1)
        if n is not None and n.upos=="PUNCT": continue
        if n is not None and (n.upos=="PRON" or _lc(n) in ("gach","cuid","do","a","mo","ár","aon","roinnt","cúpla")): continue
        if _re.search(r"(sa|se|sean|san)$",_lc(v)): continue
        if n is not None and (n.upos=="PROPN" or n.form[:1].isupper()): continue
        if "nsubj" in dr and any(d in ("obj","ccomp","xcomp","csubj","iobj") for d in dr): continue
        if any(d in ("ccomp","xcomp","csubj") for d in dr): continue
        out.append((v,n))
    return out

# from grammar_rules.py:3122 (verbatim)
def trans_one_arg_msg(s, i):
    return f"'{i[0].form}' needs a subject and an object: '{i[0].form} sé ...' (Fuair sí post ansin)."

# from grammar_rules.py:3722 (verbatim)
def bi_participle_no_subject_pairs(s):
    """Tá dearbhaithe / Tá sásta / Tá tar éis: an analytic bí form starting a clause and followed by a participle / -ta -te adjective or tar éis has no subject
    (bi_adjective_no_subject exempts -ta / -te so as to keep Tá ceaptha do ...; here the next word must not be do / de / ag / ar / le / ó)."""
    T = s.tokens
    out = []
    for k, t in enumerate(T[:-2]):
        if _lc(t) not in BI_ANALYTIC or not (k == 0 or T[k - 1].form == ","):
            continue
        if any(x.deprel.split(":")[0] in ("nsubj", "csubj", "expl") for x in T if x.head == t.id):
            continue
        n, m = T[k + 1], T[k + 2]
        if n.upos == "ADJ" and _lc(n).endswith(("ta", "te", "tha", "the")) and _lc(n) not in ("leath", "ceathrú") and _lc(m) not in ("do", "de", "ag", "ar", "le", "ó"):
            out.append((t, n))
        elif _lc(n) == "tar" and _lc(m) == "éis":
            out.append((t, n))
    return out

# from grammar_rules.py:3743 (verbatim)
def verb_subject_missing2_pairs(s):
    """verb_needs_subject without its present-tense blanket exemption: a sentence-initial analytic verb with an object and no subject (Dathaíonn na pictiúir for Dathaíonn siad na pictiúir).
    Only the synthetic endings are exempt (-ainn / -inn / -aimid / -imid / -amar / -íomar / -idís)."""
    T = s.tokens
    if not T:
        return []
    v = T[0]
    if not (_fin(v) and v.upos == "VERB") or _is_aut(v) or _synthetic2(v) or v.feats.get("Mood") not in ("Ind", "Cnd") or _lc(v) == (v.lemma or "").lower() or _lc(v) in BI_ANALYTIC:
        return []
    lw = _re.sub(r"(sa|se|sean|san)$", "", _lc(v))
    if _re.search(r"(íodh|mid|maid|mar|íomar|dar|tá|ta|íos|aíos|adh|ít|fad|fainn|ainn|inn|eainn|ámar|imse|amse|mse)$", lw) or lw in ("chonac", "dúrt", "chuala", "d'fhág"):
        return []
    ks = [k for k in T if k.head == v.id]
    if any(k.deprel.split(":")[0] in ("nsubj", "csubj", "expl") for k in ks):
        return []
    objs = [k for k in ks if k.deprel.split(":")[0] == "obj"]
    if objs and len(T) > v.id and _lc(T[v.id]) == "an" and objs[0].id == v.id + 2 and not any(k.deprel.split(":")[0] in ("obl", "iobj", "xcomp") and k.upos in ("NOUN", "PROPN", "PRON") for k in ks):
        return []                                              # [Irish BLiMP dev pair 48]: 'an NOUN' straight after the verb with no other argument is read as the subject of an intransitive
    return [(v, objs[0])] if objs else []

# from grammar_rules.py:4381 (verbatim)
def bi_ann_alone_pairs(s):
    """Bíonn ann: habitual bí needs a subject (Bíonn muid ann)."""
    T = s.tokens
    return [(T[0], T[1])] if 2 <= len(T) <= 4 and _lc(T[0]) in ("bíonn", "bhíonn", "bhíodh", "bíodh") and _lc(T[1]) == "ann" else []

# re-created: the message of rule pron.verb_needs_subject is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_verb_needs_subject_message = _m("'{a}' is an analytic form and needs its own subject (Glanfaidh mé mo sheomra); only imperatives and the autonomous form go without.")

# re-created: the message of rule pron.verb_needs_subject_present is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_verb_needs_subject_present_message = _m("'{a}' is an analytic form and needs its own subject (Glanfaidh mé mo sheomra); only imperatives and the autonomous form go without.")

# re-created: the message of rule pron.verb_obj_pronoun_no_subject is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_verb_obj_pronoun_no_subject_message = _m("'{a} {b}': after an analytic verb the subject pronoun is sé / sí / siad, not '{b}' ({a} sé / sí / siad ...).")

# from grammar_rules.py:3093 (verbatim: inline lambda, the find of rule copula.bi_nosubj_pred)
_copula_bi_nosubj_pred_find = lambda s: bi_nosubj_pred_pairs(s) + go_verb_nosubj_pairs(s)

# from grammar_rules.py:3740 (verbatim: inline lambda, the message of rule pron.bi_participle_no_subject)
_pron_bi_participle_no_subject_message = lambda s, i: f"'{i[0].form} {i[1].form} ...' has no subject: 'Tá sé / sí / mé ...' (Tá sé dearbhaithe; Tá mé tar éis cáca a dhéanamh)."

# from grammar_rules.py:4387 (verbatim: inline lambda, the message of rule clause.bi_ann_alone)
_clause_bi_ann_alone_message = lambda s, i: f"'{i[0].form} ann': a subject is needed: '{i[0].form} muid ann'."

# from rulebank.py:660 (verbatim: inline lambda, the message of rule verb.no_subject)
_verb_no_subject_message = lambda s, i: VR.no_subject_msg(s, i[0])

# re-created: the find of rule verb.no_subject is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_no_subject_find = violations(check_no_subject, None)


_M = dict(phenomenon='4_pronouns', status="migrated")
RULES = [
    dict(_M, id='clause.bi_ann_alone', level='hard', feature='subject_presence', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4381, message=grammar_rules.py:4387',
         statement='Bíonn ann needs a subject (Bíonn sé ann).',
         good={'text': '[Irish BLiMP dev pair 609]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 609]', 'split': 'dev'},
         check=rule('clause.bi_ann_alone', bi_ann_alone_pairs, _clause_bi_ann_alone_message)),
    dict(_M, id='copula.bi_nosubj_pred', level='hard', feature='subject_presence', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3093, message=grammar_rules.py:3089',
         statement='An analytic form of bí followed directly by ina / thíos / ag + a verbal noun / a go h- adverb has no subject.',
         good={'text': '[Irish BLiMP dev pair 247]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 247]', 'split': 'dev'},
         check=rule('copula.bi_nosubj_pred', _copula_bi_nosubj_pred_find, bi_nosubj_pred_msg)),
    dict(_M, id='pron.bi_adjective_no_subject', level='hard', feature='subject_presence', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1102, message=grammar_rules.py:1114',
         statement='An analytic bí form followed straight by an adjective has no subject (Tá sí tinn, not Tá tinn).',
         good={'text': 'Tá sí tinn.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá tinn.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('pron.bi_adjective_no_subject', bi_adj_pairs, bi_adj_msg)),
    dict(_M, id='pron.bi_needs_subject', level='hard', feature='subject_presence', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:430, message=grammar_rules.py:468',
         statement='An analytic form of bí needs its subject (Tá anseo anois; Bhí ag insint bréag); Níl ansin ach ... and Tá ag X idioms exempt.',
         good={'text': '[Irish BLiMP dev pair 245]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 245]', 'split': 'dev'},
         check=rule('pron.bi_needs_subject', bi_no_subject_pairs, bi_no_subject_msg)),
    dict(_M, id='pron.bi_participle_no_subject', level='hard', feature='subject_presence', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3722, message=grammar_rules.py:3740',
         statement='A clause-initial analytic bí form + a participle or tar éis needs a subject (Tá sé dearbhaithe).',
         good={'text': 'Tá sé dearbhaithe.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá dearbhaithe.', 'split': 'rule note (no dev pair)'},
         check=rule('pron.bi_participle_no_subject', bi_participle_no_subject_pairs, _pron_bi_participle_no_subject_message)),
    dict(_M, id='pron.cleft_needs_subject', level='hard', feature='subject_presence', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:472, message=grammar_rules.py:488',
         statement='After a prepositional focus the clause has its own subject.',
         good={'text': '[Irish BLiMP dev pair 251]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 251]', 'split': 'dev'},
         check=rule('pron.cleft_needs_subject', cleft_verb_last_pairs, cleft_verb_last_msg)),
    dict(_M, id='pron.transitive_one_argument', level='soft', feature='subject_presence', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3100, message=grammar_rules.py:3122',
         statement='A sentence-initial strictly transitive verb (fuair, rinne, thug, cuir ...) needs a subject.',
         good={'text': '[Irish BLiMP dev pair 126]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 126]', 'split': 'dev'},
         check=rule('pron.transitive_one_argument', trans_one_arg_pairs, trans_one_arg_msg)),
    dict(_M, id='pron.verb_needs_subject', level='hard', feature='subject_presence', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2597, message=grammar_rules.py:2533',
         statement='A sentence-initial analytic tensed verb (not imperative, autonomous or synthetic) needs a subject (Glanfaidh mé mo sheomra).',
         good={'text': '[Irish BLiMP dev pair 1]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 1]', 'split': 'dev'},
         check=rule('pron.verb_needs_subject', subj_missing_pairs, _pron_verb_needs_subject_message)),
    dict(_M, id='pron.verb_needs_subject_present', level='hard', feature='subject_presence', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:3743, message=grammar_rules.py:2533',
         statement='As verb_needs_subject, without its present-tense exemption: a sentence-initial analytic verb with an object needs a subject.',
         good={'text': '[Irish BLiMP dev pair 1]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 1]', 'split': 'dev'},
         check=rule('pron.verb_needs_subject_present', verb_subject_missing2_pairs, _pron_verb_needs_subject_present_message)),
    dict(_M, id='pron.verb_obj_pronoun_no_subject', level='hard', feature='subject_presence', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2899, message=grammar_rules.py:2533',
         statement='An analytic verb directly followed by é / í / iad has no subject (scríobh sí síos é).',
         good={'text': '[Irish BLiMP dev pair 286]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 286]', 'split': 'dev'},
         check=rule('pron.verb_obj_pronoun_no_subject', verb_obj_pron_pairs, _pron_verb_obj_pronoun_no_subject_message)),
    dict(_M, id='verb.no_subject', level='soft', feature='subject_presence', placement_confidence='low', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:660',
         statement='A sentence-initial finite verb needs a subject (Deir sé amach é).',
         good={'text': '[Irish BLiMP dev pair 126]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 126]', 'split': 'dev'},
         check=rule('verb.no_subject', _verb_no_subject_find, _verb_no_subject_message)),
]
