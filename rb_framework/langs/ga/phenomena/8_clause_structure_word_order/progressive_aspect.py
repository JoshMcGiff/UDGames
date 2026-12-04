"""8_clause_structure_word_order / progressive_aspect: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.clause_rules import ag_vn_pairs
from ga_helpers.grammar_rules import _fin, _is_bi


# from clause_rules.py:138 (verbatim)
def ag_vn_ok(s, i):
    return bool(getattr(i[1], "isvn", False))

# from clause_rules.py:142 (verbatim)
def ag_vn_msg(s, i):
    if not getattr(i[1], "barevn", None):
        return ""
    vn = ", ".join(sorted(i[1].barevn)[:2])
    return f"After '{i[0].form}' a verbal noun is needed: '{i[1].form}' is the bare verb stem; its verbal noun is {vn} ('{i[0].form} {sorted(i[1].barevn)[0]}')."

# from grammar_rules.py:1037 (verbatim)
def perfect_vn_pairs(s):
    """Tá sí tar éis baint an fhéir, not *tar éis bhain: tar éis and i ndiaidh take a verbal noun."""
    out = []
    T = s.tokens
    for k in range(len(T) - 2):
        a, b, n = T[k], T[k + 1], T[k + 2]
        if n.form.lower() in ("d'", "d’") and k + 3 < len(T):
            n = T[k + 3]                                        # tar éis d'fhan
        if ((_lc(a) == "tar" and _lc(b) == "éis") or (_lc(a) == "i" and _lc(b) == "ndiaidh")) and n.upos == "VERB" and not getattr(n, "isvn", False):
            out.append((a, n))
    return out

# from grammar_rules.py:1050 (verbatim)
def perfect_vn_msg(s, i):
    return f"'{i[0].form} ...' (the perfect) takes a verbal noun, not the verb form '{i[1].form}': Tá sí tar éis baint an fhéir; Bhí sé i ndiaidh ní na gcupán."

# from grammar_rules.py:1186 (verbatim)
def bi_subject_verb_pairs(s):
    """Tá Seán ólann tae / Tá Seán ól ag tae: after bí + the subject the progressive is ag + a verbal noun. IDT: 0 (verb) + 1 (a typo)."""
    out = []
    for t in s.tokens:
        n1, n2 = _at(s, t.id + 1), _at(s, t.id + 2)
        if _is_bi(t) and n1 is not None and n2 is not None and n1.upos in ("PRON", "PROPN") and not getattr(n2, "isva", False) and not _is_bi(n2) and n2.form.isalpha():
            verb = n2.upos == "VERB" and (_fin(n2) or getattr(n2, "isvn", False)) and n2.feats.get("Mood") != "Imp"
            noun_vn = n2.upos == "NOUN" and getattr(n2, "isvn", False)
            if verb or noun_vn:
                out.append((t, n1, n2))
    return out

# from grammar_rules.py:1199 (verbatim)
def bi_subject_verb_msg(s, i):
    return f"After '{i[0].form} {i[1].form}' the progressive is ag + a verbal noun, not '{i[2].form}' on its own: '{i[0].form} {i[1].form} ag ...' (Tá Seán ag ól tae)."

# from grammar_rules.py:1203 (verbatim)
def ag_finite_pairs(s):
    """ag / á / chun take a verbal noun, not a finite verb (Tá Seán ag ólann). IDT: 0."""
    out = [(t, n) for t in s.tokens for n in [_at(s, t.id + 1)] if _lc(t) in ("ag", "á", "chun") and t.upos == "ADP" and n is not None and n.upos == "VERB" and _fin(n) and not getattr(n, "isvn", False) and not _is_bi(n)]
    seen = {id(x[1]) for x in out}
    for t in s.tokens:                                               # ag deir: the parser may give no Mood; BuNaMo lists the form as finite only (no verbal noun, no noun reading)
        n = _at(s, t.id + 1)
        if _lc(t) in ("ag", "á") and t.upos == "ADP" and n is not None and n.upos in ("VERB", "AUX") and id(n) not in seen and not getattr(n, "isvn", False) \
                and getattr(n, "vslots", None) and not getattr(n, "nslots", None) and not any(x.startswith("verbalNoun") for x in n.vslots) and not _is_bi(n):
            out.append((t, n))
    return out

# from grammar_rules.py:1215 (verbatim)
def ag_finite_msg(s, i):
    return f"'{i[0].form}' takes a verbal noun, not the finite verb '{i[1].form}' (Tá Seán ag ól; Tá sé á ól)."

# from grammar_rules.py:1219 (verbatim)
def ag_misuse_pairs(s):
    """ag never stands alone at the end (it is aige, aici ...); ag á is wrong (á already contains ag); tar éis / i ndiaidh take the verbal noun directly (not ag). IDT: 0."""
    out = []
    T = s.tokens
    for i, t in enumerate(T):
        n1, n2 = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) == "ag" and t.upos == "ADP" and i > 0 and (n1 is None or n1.form in ".?!;"):
            out.append((t, "end"))
        if _lc(t) == "ag" and n1 is not None and _lc(n1) == "á":
            out.append((t, "doubled"))
        if ((_lc(t) == "tar" and n1 is not None and _lc(n1) == "éis") or (_lc(t) == "i" and n1 is not None and _lc(n1) == "ndiaidh")) and n2 is not None and _lc(n2) == "ag":
            out.append((t, "perfect"))
    return out

# from grammar_rules.py:1234 (verbatim)
def ag_misuse_msg(s, i):
    return {"end": "'ag' cannot end a clause on its own (aige, aici, acu ...); here the verbal noun follows it: ag teacht.",
            "doubled": "'ag á' doubles the preposition: á already means ag + a (Tá sé á ól).",
            "perfect": "'tar éis' / 'i ndiaidh' take the verbal noun directly, without ag (Tá Pól tar éis fanacht)."}[i[1]]

# from grammar_rules.py:1511 (verbatim)
def ag_invented_vn_pairs(s):
    """ag seinnt ceoil: after ag the word is not a verbal noun: it is a known verb stem + t, but the standard verbal noun is another word (seinn -> seinm). IDT: 1 (the Ulster form seinnt)."""
    return [(p, t) for p, t in zip(s.tokens, s.tokens[1:]) if _lc(p) in ("ag", "á") and getattr(t, "vn_t", None)]

# from grammar_rules.py:1516 (verbatim)
def ag_invented_vn_msg(s, i):
    verb, vn = i[1].vn_t
    return f"'{i[1].form}' is not the verbal noun of '{verb}': after ag the verbal noun is '{vn}' (ag {vn})."

# from grammar_rules.py:1713 (verbatim)
def tar_eis_finite_pairs(s):
    """Tá Pól tar éis ghlan seomra: after tar éis comes a verbal noun (tar éis seomra a ghlanadh), not a lenited finite past form. IDT: 0 (tar éis theacht, tar éis dhúnadh are verbal nouns and are exempt)."""
    out = []
    for a, b, c in zip(s.tokens, s.tokens[1:], s.tokens[2:]):
        if _lc(a) == "tar" and _lc(b) == "éis" and c.upos in ("NOUN", "ADJ", "X", "VERB") and c.form.isalpha() and not getattr(c, "isvn", False) and c.mutstate and c.mutstate[0] == "lenition":
            sl = getattr(c, "vslots", None) or getattr(c, "vslots_any", None) or ()
            if any(x.startswith("Past|Indep") and not x.endswith("Auto") for x in sl):
                out.append((b, c))
    return out

# from grammar_rules.py:1724 (verbatim)
def tar_eis_finite_msg(s, i):
    return f"After 'tar éis' comes a verbal noun, not the finite past form '{i[1].form}' (Tá sé tar éis an seomra a ghlanadh)."

# from grammar_rules.py:1828 (verbatim)
def ag_present_form_pairs(s):
    """Bíonn Cathal ag léann nuachtáin: after ag the progressive needs a verbal noun (ag léamh); a present-tense form (léann, fanann) that is not a verbal noun is a finite verb, even where the word is also a noun (léann = learning). IDT: 0."""
    out = []
    for p, w in zip(s.tokens, s.tokens[1:]):
        if _lc(p) == "ag" and w.form.isalpha() and w.form.islower() and len(w.form) > 4 and w.form.lower().endswith(("ann", "íonn")) and not getattr(w, "isvn", False):
            sl = getattr(w, "vslots", None) or getattr(w, "vslots_any", None) or ()
            if any(x.split("|")[0] in ("Pres", "PresCont") and "Indep" in x for x in sl):
                out.append((p, w))
    return out

# from grammar_rules.py:1839 (verbatim)
def ag_present_form_msg(s, i):
    return f"After 'ag' comes a verbal noun, not the present-tense form '{i[1].form}' (Bíonn Cathal ag léamh nuachtáin)."

# from grammar_rules.py:4297 (verbatim)
def ag_imper_form_pairs(s):
    """ag caoinigh: after ag the verbal noun is needed (ag caoineadh), not an imperative form (caoinigh)."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        sl = set(getattr(b, "vslots", ()) or ()) or set(getattr(b, "vslots_any", ()) or ())
        if _lc(a) == "ag" and b.upos in ("VERB", "NOUN") and not getattr(b, "isvn", False) and b.form.isalpha() and ((sl and all(x.startswith("Imper") for x in sl)) or (_lc(b).endswith(("igh", "aigh")) and getattr(b, "unknown_word", False))):
            out.append((a, b))
    return out

# from grammar_rules.py:4308 (verbatim: inline lambda, the message of rule clause.ag_imper_form)
_clause_ag_imper_form_message = lambda s, i: f"'ag {i[1].form}': ag needs the verbal noun, '{i[1].form}' is an imperative form."


_M = dict(phenomenon='8_clause_structure_word_order', status="migrated")
RULES = [
    dict(_M, id='clause.ag_finite', level='hard', feature='progressive_aspect', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1203, message=grammar_rules.py:1215',
         statement='Ag / á / chun take a verbal noun, not a finite verb (ag ól, not ag ólann).',
         good={'text': 'Tá Seán ag ól.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá Seán ag ólann.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.ag_finite', ag_finite_pairs, ag_finite_msg)),
    dict(_M, id='clause.ag_imper_form', level='hard', feature='progressive_aspect', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4297, message=grammar_rules.py:4308',
         statement='Ag + imperative form.',
         good={'text': '[Irish BLiMP dev pair 700]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 700]', 'split': 'dev'},
         check=rule('clause.ag_imper_form', ag_imper_form_pairs, _clause_ag_imper_form_message)),
    dict(_M, id='clause.ag_invented_vn', level='hard', feature='progressive_aspect', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1511, message=grammar_rules.py:1516',
         statement='Ag + an unknown word that is a known verb stem + t whose real verbal noun is another word (ag seinnt, not ag seinm).',
         good={'text': '[Irish BLiMP dev pair 382]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 382]', 'split': 'dev'},
         check=rule('clause.ag_invented_vn', ag_invented_vn_pairs, ag_invented_vn_msg)),
    dict(_M, id='clause.ag_misuse', level='hard', feature='progressive_aspect', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1219, message=grammar_rules.py:1234',
         statement='Ag does not stand at the end, before á, or after tar éis / i ndiaidh (tar éis ithe).',
         good={'text': 'Tá sé tar éis ithe.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá sé tar éis ag ithe.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('clause.ag_misuse', ag_misuse_pairs, ag_misuse_msg)),
    dict(_M, id='clause.ag_present_form', level='hard', feature='progressive_aspect', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1828, message=grammar_rules.py:1839',
         statement='Ag takes a verbal noun, not a present-tense form (ag léamh, not ag léann).',
         good={'text': 'Tá sé ag léamh.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá sé ag léann.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.ag_present_form', ag_present_form_pairs, ag_present_form_msg)),
    dict(_M, id='clause.ag_verbal_noun', level='soft', feature='progressive_aspect', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:126, holds=clause_rules.py:138, message=clause_rules.py:142',
         statement='Ag / á + a verbal noun, not the bare stem (ag imirt, not ag imir).',
         good={'text': '[Irish BLiMP dev pair 381]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 381]', 'split': 'dev'},
         check=rule('clause.ag_verbal_noun', ag_vn_pairs, ag_vn_msg, holds=ag_vn_ok)),
    dict(_M, id='clause.bi_subject_verb', level='hard', feature='progressive_aspect', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1186, message=grammar_rules.py:1199',
         statement='Bí + subject + a verb / verbal noun with no ag (Tá Seán ólann tae, Tá Seán ól ag tae).',
         good={'text': '[Irish BLiMP dev pair 697]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 697]', 'split': 'dev'},
         check=rule('clause.bi_subject_verb', bi_subject_verb_pairs, bi_subject_verb_msg)),
    dict(_M, id='clause.tar_eis_finite', level='hard', feature='progressive_aspect', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1713, message=grammar_rules.py:1724',
         statement='Tar éis takes a verbal noun (tar éis an doras a dhúnadh), not a finite past form.',
         good={'text': 'Tá sí tar éis an doras a dhúnadh.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Tá sí tar éis dhún an doras.', 'split': 'rule docstring (no dev pair)'},
         check=rule('clause.tar_eis_finite', tar_eis_finite_pairs, tar_eis_finite_msg)),
    dict(_M, id='verb.perfect_verbal_noun', level='hard', feature='progressive_aspect', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1037, message=grammar_rules.py:1050',
         statement='Tar éis / i ndiaidh take a verbal noun (Tá sí tar éis baint an fhéir).',
         good={'text': '[Irish BLiMP dev pair 709]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 709]', 'split': 'dev'},
         check=rule('verb.perfect_verbal_noun', perfect_vn_pairs, perfect_vn_msg)),
]
