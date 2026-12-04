"""4_pronouns / pronoun_forms: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.grammar_rules import _fin, _is_aut, _m, _synthetic2


# from grammar_rules.py:27 (verbatim)
def pron_s_pairs(s):
    """Chonaic mé iad, not *Chonaic mé siad: sé / sí / siad only as the subject right after a tensed verb."""
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _lc(t) in ("sé", "sí", "siad") and t.upos == "PRON" and t.deprel.split(":")[0] in ("obj", "obl", "iobj", "nmod") and not (p is not None and (_fin(p) or p.upos == "AUX" or _is_aut(p) or p.upos == "VERB" or p.form == "/")):      # a verb in front (even an autonomous / unknown-mood one, ní ligeadh siad) or a slash alternative (sé / sí)
            out.append((t,))
    return out

# from grammar_rules.py:37 (verbatim)
def pron_s_msg(s, i):
    return f"'{i[0].form}' is only the subject right after a tensed verb; elsewhere it is '{ {'sé': 'é', 'sí': 'í', 'siad': 'iad'}[_lc(i[0])] }' (Chonaic mé iad)."

# from grammar_rules.py:41 (verbatim)
def _synthetic(v):
    """the verb form carries its own person (-im, -imid, -tá ...): any reading with a person slot"""
    return any(x.split("|")[-1] in ("Sg1", "Sg2", "Sg3", "Pl1", "Pl2", "Pl3") for x in getattr(v, "vslots", ()))

# from grammar_rules.py:46 (verbatim)
def pron_nonsubj_pairs(s):
    """Tá sí, not *Tá í: é / í / iad are not the subject right after a tensed verb."""
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _lc(t) in ("é", "í", "iad") and t.upos == "PRON" and t.deprel.split(":")[0] == "nsubj" and _fin(p) and not _is_aut(p) and p.lemma.lower() != "is" and not _synthetic(p):      # An gceaptá é: é is the object
            out.append((p, t))
    return out

# from grammar_rules.py:56 (verbatim)
def pron_nonsubj_msg(s, i):
    return f"The subject right after the tensed verb '{i[0].form}' is '{ {'é': 'sé', 'í': 'sí', 'iad': 'siad'}[_lc(i[1])] }', not '{i[1].form}' (Tá sí anseo)."

# from grammar_rules.py:60 (verbatim)
def thu_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _lc(t) == "thú" and t.upos == "PRON" and t.deprel.split(":")[0] == "nsubj" and _fin(p):
            out.append((p, t))
    return out

# from grammar_rules.py:69 (verbatim)
def thu_msg(s, i):
    return f"The subject right after the tensed verb '{i[0].form}' is 'tú', not 'thú' (Feicfidh tú ar ball iad)."

# from grammar_rules.py:73 (verbatim)
UNSTRESSED_SUBJ = {"mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad"}

# from grammar_rules.py:76 (verbatim)
def coord_pron_pairs(s):
    """Tá seisean agus Caitríona anseo / Chuaigh mise agus ise: two separate individuals each get an augmented pronoun; the second 3rd-person form is ise, eisean, iadsan."""
    out = []
    for t in s.tokens:
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) in UNSTRESSED_SUBJ and t.upos == "PRON" and t.deprel.split(":")[0] == "nsubj" and n is not None and _lc(n) == "agus" and m is not None and m.upos in ("NOUN", "PROPN") \
                and _lc(_at(s, t.id + 3) or t) != "féin":
            out.append((t, "bare"))
        p = _at(s, t.id - 1)
        if _lc(t) in ("sise", "seisean", "siadsan") and p is not None and _lc(p) == "agus":
            out.append((t, "second"))
    return out

# from grammar_rules.py:90 (verbatim)
def coord_pron_msg(s, i):
    if i[1] == "second":
        return f"After 'agus' the second conjunct takes 'ise / eisean / iadsan', not '{i[0].form}' (Chuaigh mise agus ise chuig an léacht)."
    return f"In a coordination of two individuals the pronoun is augmented: 'mise / tusa / seisean / sise ... agus ...' or with 'féin', not '{i[0].form} agus ...'."

# from grammar_rules.py:545 (verbatim)
def _main_tense(s, skip):
    for t in s.tokens:
        if t is skip:
            continue
        if _lc(t) in ("ba", "b'", "níor") and t.id <= 3 and not (_at(s, t.id - 1) is not None and _at(s, t.id - 1).upos == "NOUN"):
            return "past"
        if _lc(t) == "is" and t.id <= 2:
            return "present"
        if _fin(t) and t.deprel == "root":
            ts = {x.split("|")[0] for x in getattr(t, "vslots", ())}
            nxt = _at(s, t.id + 1)
            if "Imper" in ts and t.id == 1 and nxt is not None and (nxt.upos in ("ADP", "ADV", "PART") or (nxt.upos == "PRON" and _lc(nxt) in ("ort", "air", "uirthi"))) and not any(x.startswith("Past|Indep") and "Imper" not in x for x in ()):
                return "present"                                # Cuir ort an hata: an imperative has no subject right after it (cuir is also a past form)                                # Cuir ort an hata ...: an imperative (cuir is also a dependent past form)
            if ts & {"Past", "PastCont", "Cond"} and not ts & {"Pres", "PresCont", "Fut", "Imper"}:
                return "past"
            if ts & {"Pres", "PresCont", "Fut", "Imper"} and not ts & {"Past", "PastCont", "Cond"}:
                return "present"
    return None

# from grammar_rules.py:565 (verbatim)
def rel_cop_tense_pairs(s):
    """an fear ba láidre (main clause past) / an hata is fearr (present): the relative copula agrees in tense with the main clause."""
    out = []
    for n, r_, a in zip(s.tokens, s.tokens[1:], s.tokens[2:]):
        if n.upos == "NOUN" and _lc(r_) in ("is", "ba") and a.upos == "ADJ" and _lc(a) not in ("é", "í", "ea") and r_.deprel.split(":")[0] != "punct":
            mt = _main_tense(s, r_)
            if mt == "past" and _lc(r_) == "is":
                rv = next((x for x in s.tokens if _fin(x) and x.deprel == "root"), None)
                ts = {x.split("|")[0] for x in getattr(rv, "vslots", ())} if rv is not None else set()
                if "Cond" in ts and not ts & {"Past", "PastCont"}:
                    continue                                   # [Irish BLiMP dev pair 284]: after a conditional both is and ba are fine
            if (mt == "past" and _lc(r_) == "is") or (mt == "present" and _lc(r_) == "ba"):
                out.append((n, r_, a))
    return out

# from grammar_rules.py:581 (verbatim)
def rel_cop_tense_msg(s, i):
    return f"The copula in a relative clause agrees in tense with the main clause: '{'ba' if _lc(i[1]) == 'is' else 'is'}' here, not '{i[1].form}' (Ba é Brian an fear ba láidre; Cuir ort an hata is fearr leat)."

# from grammar_rules.py:2384 (verbatim)
def _iscop(t):
    return t is not None and t.upos == "AUX" and (t.lemma or "").lower() == "is"

# from grammar_rules.py:2388 (verbatim)
def _nominal_next(s, t):
    """Bhuail í Seán inné: a noun / pronoun follows the pronoun, so it stands where the subject should (the parse may call it an object). IDT 0."""
    n = _at(s, t.id + 1)
    return n is not None and (n.upos in ("NOUN", "PROPN") or (n.upos == "PRON" and _lc(n) in ("mé", "tú", "sé", "sí", "muid", "sinn", "sibh", "siad", "é", "í", "iad")))

# from grammar_rules.py:2400 (verbatim)
def pron_obj_as_subj_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _lc(t) in ("é", "í", "iad") and t.upos == "PRON" and p is not None and _fin(p) and p.upos == "VERB" and not _is_aut(p) and not _synthetic2(p) \
                and p.feats.get("Mood") in ("Ind", "Cnd") and p.lemma.lower() != "is" and (t.deprel.split(":")[0] not in ("obj", "iobj", "obl", "nmod") or _nominal_next(s, t)) \
                and not (_at(s, p.id - 1) is not None and _lc(_at(s, p.id - 1)) in ("a", "ar", "nach", "nár", "go", "gur", "ní", "níor", "is", "ba")):      # ní intriailte é: the copula, not a tensed verb      # a thóg iad: a relative, the pronoun is the object
            out.append((p, t))
    return out

# from grammar_rules.py:2412 (verbatim)
def s_after_cop_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _lc(t) in ("sé", "sí", "siad") and t.upos == "PRON" and p is not None and _iscop(p) and _lc(p) in ("is", "ba", "ní", "níor", "nach", "gur", "arb", "nár"):
            out.append((p, t))
        elif _lc(t) in ("sé", "sí", "siad") and t.upos == "PRON" and t.deprel.split(":")[0] in ("nsubj", "csubj") and any(_iscop(c) for c in s.tokens if c.head == t.head and c.deprel == "cop"):
            cops = [c for c in s.tokens if c.head == t.head and c.deprel == "cop" and c.id < t.id]
            between = s.tokens[cops[-1].id:t.id - 1] if cops else []
            if not any(x.upos == "PRON" and _lc(x) in ("é", "í", "iad") for x in between):      # Is iad mo chairde siad: the second pronoun may be siad once é / í / iad has come first
                out.append((t, t))
    return out

# from grammar_rules.py:2427 (verbatim)
def thu_cop_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _lc(t) == "thú" and t.upos == "PRON" and _iscop(p):
            out.append((p, t))
    return out

# from grammar_rules.py:2437 (verbatim)
def tu_obj_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _lc(t) == "tú" and t.upos == "PRON" and t.deprel.split(":")[0] in ("obj", "iobj", "obl", "nmod") and p is not None and not (_fin(p) or _iscop(p)) and not _lc(p).endswith("n"):
            out.append((p, t))
    return out

# from grammar_rules.py:2447 (verbatim)
def tu_tu_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        nx = _at(s, t.id + 1)
        if _lc(t) == "tú" and p is not None and _lc(p) == "tú" and t.upos == "PRON" and not (nx is not None and _lc(nx) == "féin"):
            out.append((p, t))
    return out

# from grammar_rules.py:2458 (verbatim)
def s_emph_obj_pairs(s):
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if _lc(t) in ("seisean", "sise", "siadsan") and t.upos == "PRON" and t.deprel.split(":")[0] in ("obj", "iobj") and not (p is not None and (_fin(p) or _iscop(p) or _lc(p) == "agus")):      # a cuid sise: possessor emphasis
            out.append((p if p is not None else t, t))
    return out

# from grammar_rules.py:2809 (verbatim)
def bi_obj_pronoun_pairs(s):
    """Tá í / Atá í / Bhí iad: after an analytic form of bí the subject is sé / sí / siad, never é / í / iad (IDT: 0)."""
    out = []
    for t in s.tokens:
        p = _at(s, t.id - 1)
        if t.upos == "PRON" and _lc(t) in ("é", "í", "iad") and p is not None and _lc(p) in ("tá", "bhí", "atá", "beidh", "bheidh", "níl", "raibh", "bhfuil", "fuil", "bhíonn", "bíonn", "bhíodh", "bheadh", "bhíomar"):
            n = _at(s, t.id + 1)
            if n is not None and _lc(n) in ("seo", "sin", "siúd", "féin", "fhéin"):
                continue
            out.append((p, t))
    return out

# from grammar_rules.py:4053 (verbatim)
def fhein_lenited_pairs(s):
    """mé fhéin / léi fhéin: féin is never lenited."""
    return [(t,) for t in s.tokens if _lc(t) == "fhéin"]

# re-created: the message of rule pron.bi_object_pronoun is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_bi_object_pronoun_message = _m("After '{a}' the subject pronoun is sé / sí / siad, not '{b}' (Tá sí, not Tá í).")

# re-created: the message of rule pron.pron_obj_as_subj is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_pron_obj_as_subj_message = _m("After the tensed verb '{a}' the subject is sé / sí / siad (or a noun), never '{b}' (Tá sí anseo; Bhuail Seán í).")

# re-created: the message of rule pron.s_after_cop is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_s_after_cop_message = _m("In a copula sentence the pronoun is é / í / iad (Is sagart é, Is iad mo chairde), not '{b}'.")

# re-created: the message of rule pron.s_emph_object is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_s_emph_object_message = _m("'{b}' is a subject form; as an object it is eisean / ise / iadsan.")

# re-created: the message of rule pron.thu_after_cop is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_thu_after_cop_message = _m("After is the form is 'tú' (Is tú an múinteoir), not 'thú'.")

# re-created: the message of rule pron.tu_object is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_tu_object_message = _m("As an object 'thú' is the usual form (Mhol sé thú); 'tú' follows an inflected verb or is.")

# re-created: the message of rule pron.tu_tu is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_tu_tu_message = _m("Two subject pronouns in a row ('{a} {b}'): the second is thú (Nigh tú thú féin).")

# from grammar_rules.py:4058 (verbatim: inline lambda, the message of rule pron.fhein_lenited)
_pron_fhein_lenited_message = lambda s, i: "'féin' is never lenited: 'mé féin', 'léi féin', not 'fhéin'."


_M = dict(phenomenon='4_pronouns', status="migrated")
RULES = [
    dict(_M, id='pron.bi_object_pronoun', level='hard', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2809, message=grammar_rules.py:2533',
         statement='The subject pronoun after bí is sé / sí / siad, not é / í / iad (Tá sí, not Tá í).',
         good={'text': 'Tá sí sásta.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá í sásta.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('pron.bi_object_pronoun', bi_obj_pronoun_pairs, _pron_bi_object_pronoun_message)),
    dict(_M, id='pron.coordinated_pronoun', level='hard', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:76, message=grammar_rules.py:90',
         statement='Two individuals in a coordination each get an augmented pronoun (seisean agus Caitríona); the second third-person form is ise / eisean / iadsan.',
         good={'text': 'Tá seisean agus Caitríona anseo.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Tá sé agus Caitríona anseo.', 'split': 'rule docstring (no dev pair)'},
         check=rule('pron.coordinated_pronoun', coord_pron_pairs, coord_pron_msg)),
    dict(_M, id='pron.fhein_lenited', level='soft', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4053, message=grammar_rules.py:4058',
         statement='Féin is never lenited (mé féin, not mé fhéin).',
         good={'text': 'mé féin', 'split': 'rule note (no dev pair)'},
         bad={'text': 'mé fhéin', 'split': 'rule note (no dev pair)'},
         check=rule('pron.fhein_lenited', fhein_lenited_pairs, _pron_fhein_lenited_message)),
    dict(_M, id='pron.pron_obj_as_subj', level='hard', feature='pronoun_forms', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2400, message=grammar_rules.py:2533',
         statement='After a tensed verb the subject is sé / sí / siad or a noun, not é / í / iad.',
         good={'text': '[Irish BLiMP dev pair 286]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 286]', 'split': 'dev'},
         check=rule('pron.pron_obj_as_subj', pron_obj_as_subj_pairs, _pron_pron_obj_as_subj_message)),
    dict(_M, id='pron.pronoun_s_form', level='hard', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:27, message=grammar_rules.py:37',
         statement='Sé / sí / siad are only the subject right after a tensed verb; elsewhere é / í / iad (Chonaic mé iad).',
         good={'text': 'Chonaic mé iad.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Chonaic mé siad.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('pron.pronoun_s_form', pron_s_pairs, pron_s_msg)),
    dict(_M, id='pron.pronoun_subject_form', level='soft', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:46, message=grammar_rules.py:56',
         statement='The subject right after a tensed verb is sé / sí / siad, not é / í / iad (Tá sí).',
         good={'text': 'Beidh siad anseo amárach.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Beidh iad anseo amárach.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('pron.pronoun_subject_form', pron_nonsubj_pairs, pron_nonsubj_msg)),
    dict(_M, id='pron.s_after_cop', level='hard', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2412, message=grammar_rules.py:2533',
         statement='In a copula clause the pronoun is é / í / iad (Is sagart é), not sé / sí / siad.',
         good={'text': '[Irish BLiMP dev pair 661]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 661]', 'split': 'dev'},
         check=rule('pron.s_after_cop', s_after_cop_pairs, _pron_s_after_cop_message)),
    dict(_M, id='pron.s_emph_object', level='hard', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2458, message=grammar_rules.py:2533',
         statement='Seisean / sise / siadsan are subject forms; as an object they are eisean / ise / iadsan.',
         good={'text': 'Chonaic mé eisean.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Chonaic mé seisean.', 'split': 'rule note (no dev pair)'},
         check=rule('pron.s_emph_object', s_emph_obj_pairs, _pron_s_emph_object_message)),
    dict(_M, id='pron.thu_after_cop', level='hard', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2427, message=grammar_rules.py:2533',
         statement='After is / ba the form is tú (Is tú), not thú.',
         good={'text': '[Irish BLiMP dev pair 240]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 240]', 'split': 'dev'},
         check=rule('pron.thu_after_cop', thu_cop_pairs, _pron_thu_after_cop_message)),
    dict(_M, id='pron.thu_subject', level='hard', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:60, message=grammar_rules.py:69',
         statement='Only tú is the subject right after a tensed verb, not thú.',
         good={'text': '[Irish BLiMP dev pair 507]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 507]', 'split': 'dev'},
         check=rule('pron.thu_subject', thu_pairs, thu_msg)),
    dict(_M, id='pron.tu_object', level='soft', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2437, message=grammar_rules.py:2533',
         statement='As an object the usual form is thú (Mhol sé thú); tú follows an inflected verb or is.',
         good={'text': 'Mhol an príomhoide thú.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Mhol an príomhoide tú.', 'split': 'rule note (no dev pair)'},
         check=rule('pron.tu_object', tu_obj_pairs, _pron_tu_object_message)),
    dict(_M, id='pron.tu_tu', level='hard', feature='pronoun_forms', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2447, message=grammar_rules.py:2533',
         statement='Two subject pronouns in a row (tú tú): the second is thú.',
         good={'text': 'Chonaic tú thú sa scáthán.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Chonaic tú tú sa scáthán.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('pron.tu_tu', tu_tu_pairs, _pron_tu_tu_message)),
    dict(_M, id='pron.relative_copula_tense', level='hard', feature='relative_pronouns', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:565, message=grammar_rules.py:581',
         statement='A relative copula agrees in tense with the main clause (an fear ba láidre / an hata is fearr).',
         good={'text': '[Irish BLiMP dev pair 281]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 281]', 'split': 'dev'},
         check=rule('pron.relative_copula_tense', rel_cop_tense_pairs, rel_cop_tense_msg)),
]
