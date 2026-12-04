"""9_questions_negations / wh_and_indirect_questions: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.clause_rules import wh_ok, wh_pairs
from ga_helpers.grammar_rules import _fin


# from clause_rules.py:452 (verbatim)
def wh_msg(s, i):
    return f"'{i[0].form} ...' has no verb or copula: a question word needs one in its clause (Cé go raibh fadhb acu liom ...; Cén fáth a bhfuil ...)."

# from grammar_rules.py:162 (verbatim)
def wh_finite_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) in ("cé", "cad", "céard", "cathain", "goidé") and _fin(n) and n.lemma.lower() not in ("bí", "is") and _lc(n) not in ("tá", "bhfuil", "raibh", "bhí", "beidh", "bheadh", "atá", "ea"):
            out.append((t, n))
    return out

# from grammar_rules.py:171 (verbatim)
def wh_finite_msg(s, i):
    return f"After '{i[0].form}' the rest of the question is a relative clause introduced by 'a': 'Cé a {i[1].form} ...?', 'Cad a dúirt siad?'."

# from grammar_rules.py:684 (verbatim)
def tag_pol_pairs(s):
    T = s.tokens
    out = []
    if not T or T[-1].form != "?":
        return out
    for k, t in enumerate(T):
        if t.form == "," and 1 <= len(T) - k - 1 <= 4 and _lc(T[k + 1]) in ("an", "ar", "nach", "nár"):
            neg_main = any(_lc(x) in ("ní", "níor", "níl", "ná") for x in T[:k])
            tag_neg = _lc(T[k + 1]) in ("nach", "nár")
            if neg_main == tag_neg:
                out.append((T[k + 1], T[k]))
    return out

# from grammar_rules.py:698 (verbatim)
def tag_pol_msg(s, i):
    return f"A tag question has the opposite polarity to the statement: an affirmative statement takes 'nach / nár', a negative one 'an / ar' (Imríonn siad go maith, nach n-imríonn?)."

# from grammar_rules.py:702 (verbatim)
def _qa(s):
    """(question tokens, answer tokens) if this sentence is the answer to a question (the previous sentence, or the text before a '?')"""
    prev = getattr(s, "prev", None)
    if prev is not None and prev.tokens and prev.tokens[-1].form == "?" and 0 < len(s.tokens) <= 5:
        return prev.tokens, s.tokens
    T = s.tokens
    for k, t in enumerate(T):
        if t.form == "?" and 0 < len(T) - k - 1 <= 5:
            return T[:k + 1], T[k + 1:]
    return None

# from grammar_rules.py:714 (verbatim)
def answer_pairs(s):
    qa = _qa(s)
    if not qa:
        return []
    q, a = qa
    a = [x for x in a if x.upos != "PUNCT"]
    if not q or not a or _lc(q[0]) not in ("an", "ar", "nach", "nár") or len(q) < 2:
        return []
    qv = q[1]
    kind = "bi" if (qv.upos == "VERB" and ("bí" in getattr(qv, "vlemmas", ()) or qv.lemma.lower() == "bí")) or _lc(qv) in ("bhfuil", "raibh", "mbeidh", "mbeadh", "mbíonn") else ("verb" if qv.upos == "VERB" else "copula")
    first, second = _lc(a[0]), (_lc(a[1]) if len(a) > 1 else "")
    if first == "sea":
        return [(a[0], "sea")]
    if first == "ní" and second == "hea" and kind in ("bi", "verb"):
        return [(a[0], kind)]
    if kind == "bi" and _lc(qv) == "raibh" and first in ("tá", "níl", "beidh", "bíonn"):
        return [(a[0], "bi_tense")]
    if kind == "bi" and _lc(qv) == "bhfuil" and first in ("bhí", "beidh", "raibh"):
        return [(a[0], "bi_tense")]
    if kind == "bi" and _lc(qv) in ("mbeidh", "mbeadh") and first in ("tá", "níl", "bhí"):
        return [(a[0], "bi_tense")]
    if first in ("tá", "níl") and kind != "bi":
        return [(a[0], kind)]
    if first == "is" and kind in ("bi", "verb"):
        return [(a[0], kind)]
    return []

# from grammar_rules.py:742 (verbatim)
def answer_msg(s, i):
    if i[1] == "sea":
        return "Irish has no word for yes: the answer repeats the verb of the question (An labhraíonn sí Gaeilge? Labhraíonn.)."
    if i[1] == "bi_tense":
        return "The answer repeats the tense of the question: An raibh sé ann? Bhí / Ní raibh.  An bhfuil sé ann? Tá / Níl.  An mbeidh sé ann? Beidh / Ní bheidh."
    return {"bi": "A question with 'bí' is answered with Tá / Níl (An bhfuil sé ag cur báistí? Níl.).", "verb": "A question with an ordinary verb is answered by repeating the verb (Ar chuir sí glaoch ort? Níor chuir.).",
            "copula": "A copula question is answered with Is ea / Ní hea / Is maith liom (An maith leat piotsa? Is maith liom.)."}[i[1]]

# from grammar_rules.py:4044 (verbatim)
def cen_fath_no_particle_pairs(s):
    """Cén fáth tháinig tú? needs a particle: Cén fáth ar tháinig tú? (a bhfuil / nach / go also take one)."""
    T = s.tokens
    return [(b, c) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "cén" and _lc(b) == "fáth" and c.upos == "VERB" and _fin(c)]

# from grammar_rules.py:4916 (verbatim)
def question_after_noun_pairs(s):
    """[Irish BLiMP val pair 175] cé raibh tinn: a question word cannot follow a noun to link a clause; the relative is 'a'."""
    T = s.tokens
    out = []
    for k, (a, b, c) in enumerate(zip(T, T[1:], T[2:])):
        if k >= 1 and a.upos == "NOUN" and _lc(b) in ("cé", "cá") and c.upos == "VERB" and _lc(a) not in ("fhios", "fios") and (T[k - 1].upos == "DET" or _lc(T[k - 1]) in ("faoin", "den", "don", "ón", "sa", "leis", "an", "na")):
            out.append((a, b))
    return out

# from grammar_rules.py:4050 (verbatim: inline lambda, the message of rule question.cen_fath_no_particle)
_question_cen_fath_no_particle_message = lambda s, i: f"'Cén fáth {i[1].form}': a particle is needed: 'Cén fáth ar {i[1].form}' (Cén fáth ar tháinig tú?)."

# from grammar_rules.py:4926 (verbatim: inline lambda, the message of rule v2.question_word_after_noun)
_v2_question_word_after_noun_message = lambda s, i: f"'{i[0].form} {i[1].form}': a noun + question word cannot introduce a clause; use the relative 'a'."


_M = dict(phenomenon='9_questions_negations', status="migrated")
RULES = [
    dict(_M, id='question.answer_form', level='hard', feature='answers_and_tags', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:714, message=grammar_rules.py:742',
         statement='A yes/no question is answered by repeating its verb (Is ea / Ní hea for the copula), not with Sea, nor with Tá / Níl for a verb other than bí.',
         good={'text': '[Irish BLiMP dev pair 365]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 365]', 'split': 'dev'},
         check=rule('question.answer_form', answer_pairs, answer_msg)),
    dict(_M, id='question.tag_polarity', level='hard', feature='answers_and_tags', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:684, message=grammar_rules.py:698',
         statement='A tag question has the opposite polarity to its statement.',
         good={'text': '[Irish BLiMP dev pair 352]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 352]', 'split': 'dev'},
         check=rule('question.tag_polarity', tag_pol_pairs, tag_pol_msg)),
    dict(_M, id='clause.wh_needs_verb', level='hard', feature='wh_and_indirect_questions', placement_confidence='low', origin='v1',
         moved_from='find=clause_rules.py:433, holds=clause_rules.py:445, message=clause_rules.py:452',
         statement='A clause-initial question word needs a verb, copula or verbal noun in its clause.',
         good={'text': '[Irish BLiMP dev pair 436]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 436]', 'split': 'dev'},
         check=rule('clause.wh_needs_verb', wh_pairs, wh_msg, holds=wh_ok)),
    dict(_M, id='question.cen_fath_no_particle', level='hard', feature='wh_and_indirect_questions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4044, message=grammar_rules.py:4050',
         statement='Cén fáth takes a particle before a finite verb (Cén fáth ar tháinig tú?).',
         good={'text': 'Cén fáth ar tháinig tú?', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Cén fáth tháinig tú?', 'split': 'rule note (no dev pair)'},
         check=rule('question.cen_fath_no_particle', cen_fath_no_particle_pairs, _question_cen_fath_no_particle_message)),
    dict(_M, id='question.wh_needs_a', level='soft', feature='wh_and_indirect_questions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:162, message=grammar_rules.py:171',
         statement='After cé / cad / céard / cathain / goidé, a finite verb other than bí / is is introduced by the relative particle a (Cad a dúirt siad?).',
         good={'text': 'Cad a dúirt siad?', 'split': 'rule message (no dev pair)'},
         bad={'text': 'Cad dúirt siad?', 'split': 'constructed from the rule message (no dev pair)'},
         check=rule('question.wh_needs_a', wh_finite_pairs, wh_finite_msg)),
    dict(_M, id='v2.question_word_after_noun', level='hard', feature='wh_and_indirect_questions', placement_confidence='high', origin='v2',
         moved_from='find=grammar_rules.py:4916, message=grammar_rules.py:4926',
         statement='A question word (cé, cá) cannot link a clause to a noun; the relative particle a does.',
         good={'text': '[Irish BLiMP dev pair 363]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 363]', 'split': 'dev'},
         check=rule('v2.question_word_after_noun', question_after_noun_pairs, _v2_question_word_after_noun_message)),
]
