"""1_verbal_morphology / particles_dependent_forms: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _lc
from ga_helpers.grammar_rules import _LENITED_START, _fin
from ga_helpers.verb_rules import check_particle, check_particle_soft, violations
import ga_helpers.verb_rules as VR


# from grammar_rules.py:1118 (verbatim)
DEP_TRIG = {"ní", "níor", "nár", "an", "ar", "nach", "go", "gur", "ná", "cá", "cár", "a", "ina", "inar", "mura", "muna", "dá", "dhá", "sula", "cé", "cén", "nuair", "i", "ó", "má", "gan", "faoi", "ag",
            "de", "le", "lena", "do", "b'", "b’", "is", "ba", "ach", "agus", "nó", "cathain", "conas", "cad", "céard", "fá", "sa", "san", "ionas", "ós", "cha", "char", "chan", "dar", "dár", "faoina", "óna"}

# from grammar_rules.py:1122 (verbatim)
def dependent_alone_pairs(s):
    """Dhearna Seán obair / Faca Seán madra: dearna, faca, raibh, bhfuil ... are dependent forms, used only after ní, an, nach, go, a ... (IDT 635 after a trigger; the exceptions are muna, lena, dhá)."""
    out = []
    for p, v in zip([None] + list(s.tokens), s.tokens):
        if v.upos == "VERB" and getattr(v, "vslots", None) and v.form.isalpha():
            ds = {x.split("|")[1] for x in v.vslots if x.count("|") >= 2}
            if ds == {"Dep"} and (p is None or _lc(p) not in DEP_TRIG) and not getattr(v, "vskip", False):
                out.append((p, v))
    return out

# from grammar_rules.py:1133 (verbatim)
def dependent_alone_msg(s, i):
    return f"'{i[1].form}' is a dependent form: it is used only after ní, an, nach, go, a ... (Ní dhearna / An bhfaca), and on its own the independent form is used (Rinne, Chonaic)."

# from grammar_rules.py:1163 (verbatim)
TA_TRIG = {"ní": "níl", "an": "an bhfuil", "nach": "nach bhfuil", "go": "go bhfuil", "gur": "go bhfuil", "mura": "mura bhfuil", "muna": "muna bhfuil"}

# from grammar_rules.py:1166 (verbatim)
def ta_dependent_pairs(s):
    """Ní tá Seán tuirseach / An tá Seán / Sílim go tá: tá is the independent form; after ní, an, nach, go the dependent forms are níl / bhfuil. IDT: 0 cases."""
    return [(p, t) for p, t in zip(s.tokens, s.tokens[1:]) if _lc(p) in TA_TRIG and _lc(t) == "tá"]

# from grammar_rules.py:1171 (verbatim)
def ta_dependent_msg(s, i):
    return f"After '{i[0].form}' bí takes its dependent form: '{TA_TRIG[_lc(i[0])]}', not '{i[0].form} tá' (Níl Seán tuirseach; An bhfuil Seán tuirseach?; Sílim go bhfuil Úna tuirseach)."

# from grammar_rules.py:1885 (verbatim)
DEP_PAST = {"faca", "fhaca", "bhfaca", "raibh", "dearna", "dhearna", "ndearna", "bhfuil"}            # the forms that exist only after ní / nach / go / an: nach bhfaca, never nár fhaca

# from grammar_rules.py:1950 (verbatim)
def nar_dependent_irregular_pairs(s):
    """nár fhaca, níor raibh, níor dhearna: faca, raibh, dearna exist only as the dependent forms (ní fhaca, nach bhfaca, go raibh, an bhfaca). IDT: 0.
    (níor chonaic, níor dhúirt are independent forms with níor: heard in the dialects, and only a soft hint.)"""
    return [(p, w) for p, w in zip(s.tokens, s.tokens[1:]) if _lc(p) in ("níor", "nár") and w.form.lower() in DEP_PAST]

# from grammar_rules.py:1956 (verbatim)
def nar_dependent_irregular_msg(s, i):
    return f"'{i[1].form}' is a dependent form: it follows ní / nach / go / an, not '{i[0].form}' (ní fhaca mé, nach bhfaca mé; ní raibh, nach raibh)."

# from grammar_rules.py:4087 (verbatim)
_POS_BREAKERS = {"ní", "níor", "ná", "nach", "níl", "gan", "má", "dá", "mura", "sula", "an", "ar", "cá", "cad", "cén", "cé", "cathain", "conas", "riamh", "choíche", "ach", "is", "ba", "go", "nó", "agus", "le", "chomh", "níos", "ab", "arb", "ag"}

# from grammar_rules.py:4090 (verbatim)
def ar_bith_positive_pairs(s):
    """Chonaic mé duine ar bith: 'ar bith' needs a negative, a question or a condition (Ní fhaca mé duine ar bith)."""
    T = s.tokens
    L = [_lc(t) for t in T]
    if not L or L[-1] not in (".", "!") or any(t.form in ("?",) for t in T):
        return []
    for k in range(len(T) - 1):
        if L[k] == "ar" and L[k + 1] == "bith" and k >= 1 and T[0].upos == "VERB" and _fin(T[0]) and L[0] not in _POS_BREAKERS and L[0] not in ("tá", "bhí", "beidh"):
            if not any(x in _POS_BREAKERS for x in L[:k]) and "?" not in L and not any(x.startswith("n") and x in ("ní", "níor") for x in L):
                return [(T[k], T[k + 1])]
    return []

# from grammar_rules.py:4151 (verbatim)
def ar_conditional_pairs(s):
    """[Irish BLiMP dev pair 114] / Ar bhínn ...: 'ar' asks about the simple past (Ar cheannaigh tú?); the conditional and the past habitual take An + eclipsis ([Irish BLiMP dev pair 114])."""
    T = s.tokens
    out = []
    for k in range(len(T) - 1):
        a, b = T[k], T[k + 1]
        f = _lc(b)
        if _lc(a) == "ar" and (k == 0 or T[k - 1].upos == "PUNCT") and _LENITED_START.match(b.form) and f.isalpha() and len(f) > 5 \
                and f.endswith(("aínn", "ínn", "feá", "teá", "aidís", "ídís", "faimis", "fá", "tá")) and not f.endswith(("lá", "bhá")):
            out.append((a, b))
    return out

# from grammar_rules.py:4693 (verbatim)
def an_lenited_past_pairs(s):
    """[Irish BLiMP val pair 14]: 'an' (present / future question) does not lenite; a past question is 'Ar phléadáil tú...?'."""
    T = s.tokens
    out = []
    for k, (a, b) in enumerate(zip(T, T[1:])):
        if _lc(a) == "an" and k == 0 and b.upos in ("VERB", "NOUN") and getattr(b, "mutstate", None) and b.mutstate[0] == "lenition" and b.form.isalpha() and k + 2 < len(T) and T[k + 2].upos == "PRON":
            sl = set(getattr(b, "vslots", ()) or ()) or set(getattr(b, "vslots_any", ()) or ())
            if sl and any(x.startswith("Past") for x in sl) and not any(x.startswith(("Pres", "Fut")) for x in sl):
                out.append((a, b))
    return out

# from grammar_rules.py:4791 (verbatim)
def ar_b_apostrophe_pairs(s):
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "ar" and b.form.lower().startswith(("b'", "b’"))]

# from verb_rules.py:419 (verbatim)
NEG_WORDS = {"ní", "níor", "níl", "nach", "nár", "ná", "gan", "nílim", "mura", "muna", "má", "más", "dá", "cén", "cá", "cad", "cathain", "conas", "cé", "?"}

# from verb_rules.py:420 (verbatim)
NPI_ITEMS = {"mórán": "mórán needs a negative or a question (neart is the positive: Bhí neart daoine ann)",
             "riamh": "riamh (ever) needs a negative or a question"}

# from verb_rules.py:424 (verbatim)
def _neg_or_question(s):
    """A negative word, a question word / mark, a conditional, or the question particle An / Ar (a PART, or the first word: not the article an, not the preposition ar)."""
    for t in s.tokens:
        f = t.form.lower()
        if f in NEG_WORDS or (f in ("an", "ar") and (t.upos == "PART" or t.id == 1)):
            return True
    return False

# from verb_rules.py:433 (verbatim)
def npi_pairs(s):
    """Soft. mórán and riamh need a negative, a question or a conditional. Textbook rule; IDT has about 10% positive uses (mórán 3 of 31, riamh 3 of 36).
    A PPI too: uair amháin (once) does not go with a negative ([Irish BLiMP dev pair 155] uair amháin); IDT has 1 negative case in 2, so this part is thin."""
    neg = _neg_or_question(s)
    out = []
    low = [t.form.lower() for t in s.tokens]
    if not neg:
        out += [(t, t) for t in s.tokens if t.form.lower() in NPI_ITEMS]
        out += [(s.tokens[i], s.tokens[i]) for i in range(len(low) - 2) if low[i:i + 3] == ["ar", "chor", "bith"] or low[i:i + 4] == ["ar", "chor", "ar", "bith"]]
    if any(f in low for f in ("ní", "níor", "níl", "nach", "nár")):
        out += [(s.tokens[i], s.tokens[i]) for i in range(len(low) - 1) if low[i] == "uair" and low[i + 1] == "amháin"]
    return out

# from verb_rules.py:447 (verbatim)
def npi_msg(s, inst):
    if inst[0].form.lower() == "uair":
        return "uair amháin (once) is a positive expression: it does not go with a negative (Ní raibh siad in Albain riamh)."
    if inst[0].form.lower() == "ar":
        return "ar chor (ar) bith ('at all') needs a negative, a question or a conditional (Ní chuir sé glas air ar chor ar bith)."
    return NPI_ITEMS[inst[0].form.lower()] + "."

# from grammar_rules.py:4103 (verbatim: inline lambda, the message of rule question.ar_bith_positive)
_question_ar_bith_positive_message = lambda s, i: "'ar bith' is used in a negative, a question or a condition (Ní fhaca mé duine ar bith), not in a plain positive sentence."

# from grammar_rules.py:4164 (verbatim: inline lambda, the message of rule question.ar_conditional)
_question_ar_conditional_message = lambda s, i: f"'Ar {i[1].form}': a conditional or past habitual question takes 'An' + eclipsis (An gceaptá é?), not 'Ar'."

# from grammar_rules.py:4705 (verbatim: inline lambda, the message of rule v2.an_lenited_past)
_v2_an_lenited_past_message = lambda s, i: f"'An {i[1].form}': 'an' does not lenite; a question about the past starts 'Ar {i[1].form}'."

# from grammar_rules.py:4796 (verbatim: inline lambda, the message of rule v2.ar_b_apostrophe)
_v2_ar_b_apostrophe_message = lambda s, i: f"'ar {i[1].form}': after 'ar' the b'/d' is dropped (ar bhí, ar iriseoir)."

# from rulebank.py:636 (verbatim: inline lambda, the message of rule verb.particle)
_verb_particle_message = lambda s, i: VR.particle_msg(s, i[0])

# from rulebank.py:654 (verbatim: inline lambda, the message of rule verb.particle_dep_soft)
_verb_particle_dep_soft_message = lambda s, i: VR.particle_soft_msg(s, i[0])

# re-created: the find of rule verb.particle_dep_soft is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_particle_dep_soft_find = violations(check_particle_soft, None)

# re-created: the find of rule verb.particle is a closure made at verb_rules.py:557; calling the moved factory with the live closure values
_verb_particle_find = violations(check_particle, None)


_M = dict(phenomenon='1_verbal_morphology', status="migrated")
RULES = [
    dict(_M, id='polarity.npi', level='soft', feature='negation_polarity', placement_confidence='high', origin='v1',
         moved_from='find=verb_rules.py:433, message=verb_rules.py:447',
         statement='Mórán and riamh need a negative or a question.',
         good={'text': '[Irish BLiMP dev pair 154]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 154]', 'split': 'dev'},
         check=rule('polarity.npi', npi_pairs, npi_msg)),
    dict(_M, id='question.ar_bith_positive', level='hard', feature='negation_polarity', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4090, message=grammar_rules.py:4103',
         statement='Ar bith needs a negative, a question or a condition, not a plain positive sentence.',
         good={'text': '[Irish BLiMP dev pair 717]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 717]', 'split': 'dev'},
         check=rule('question.ar_bith_positive', ar_bith_positive_pairs, _question_ar_bith_positive_message)),
    dict(_M, id='clause.nar_dependent_irregular', level='hard', feature='particles_dependent_forms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1950, message=grammar_rules.py:1956',
         statement='Níor / nár + faca, raibh, dearna (dependent-only forms; nach bhfaca).',
         good={'text': '[Irish BLiMP dev pair 144]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 144]', 'split': 'dev'},
         check=rule('clause.nar_dependent_irregular', nar_dependent_irregular_pairs, nar_dependent_irregular_msg)),
    dict(_M, id='question.ar_conditional', level='hard', feature='particles_dependent_forms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4151, message=grammar_rules.py:4164',
         statement='A question with a conditional / past habitual verb starts An, not Ar.',
         good={'text': '[Irish BLiMP dev pair 114]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 114]', 'split': 'dev'},
         check=rule('question.ar_conditional', ar_conditional_pairs, _question_ar_conditional_message)),
    dict(_M, id='v2.an_lenited_past', level='hard', feature='particles_dependent_forms', placement_confidence='medium', origin='v2',
         moved_from='find=grammar_rules.py:4693, message=grammar_rules.py:4705',
         statement='An does not lenite; a question about the past starts Ar (Ar chuaigh tú?).',
         good={'text': '[Irish BLiMP dev pair 40]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 40]', 'split': 'dev'},
         check=rule('v2.an_lenited_past', an_lenited_past_pairs, _v2_an_lenited_past_message)),
    dict(_M, id='v2.ar_b_apostrophe', level='hard', feature='particles_dependent_forms', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4791, message=grammar_rules.py:4796',
         statement="After the particle ar the b' / d' is dropped (ar bhí, ar iriseoir).",
         good={'text': 'Ar iriseoir é?', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': "Ar b'iriseoir é?", 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.ar_b_apostrophe', ar_b_apostrophe_pairs, _v2_ar_b_apostrophe_message)),
    dict(_M, id='verb.dependent_alone', level='hard', feature='particles_dependent_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1122, message=grammar_rules.py:1133',
         statement='A dependent-only form (dearna, faca, raibh, bhfuil) needs a particle before it.',
         good={'text': '[Irish BLiMP dev pair 709]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 709]', 'split': 'dev'},
         check=rule('verb.dependent_alone', dependent_alone_pairs, dependent_alone_msg)),
    dict(_M, id='verb.particle', level='hard', feature='particles_dependent_forms', placement_confidence='low', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:636',
         statement='Níor / nár / ar need a past form; ní / an / nach / go need a non-past form or an irregular dependent form.',
         good={'text': '[Irish BLiMP dev pair 25]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 25]', 'split': 'dev'},
         check=rule('verb.particle', _verb_particle_find, _verb_particle_message)),
    dict(_M, id='verb.particle_dep_soft', level='soft', feature='particles_dependent_forms', placement_confidence='medium', origin='v1',
         moved_from='find=verb_rules.py:557, message=rulebank.py:654',
         statement='For abair / feic the standard dependent past is ní dúirt, ní fhaca (not níor dhúirt, níor chonaic).',
         good={'text': '[Irish BLiMP dev pair 41]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 41]', 'split': 'dev'},
         check=rule('verb.particle_dep_soft', _verb_particle_dep_soft_find, _verb_particle_dep_soft_message)),
    dict(_M, id='verb.ta_after_dependent', level='hard', feature='particles_dependent_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1166, message=grammar_rules.py:1171',
         statement='Ní tá / An tá / go tá: after ní, an, nach, go the dependent forms are níl / bhfuil.',
         good={'text': 'Níl Seán tuirseach.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Ní tá Seán tuirseach.', 'split': 'rule docstring (no dev pair)'},
         check=rule('verb.ta_after_dependent', ta_dependent_pairs, ta_dependent_msg)),
]
