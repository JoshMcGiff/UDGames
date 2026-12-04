"""8_clause_structure_word_order / verbal_nouns: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re as _re
import re
from ga_helpers.case_rules import _lc
from ga_helpers.clause_rules import inf_a_pairs, toisc_a_pairs, vslot_pairs


# from clause_rules.py:58 (verbatim)
def inf_a_ok(s, i):
    if getattr(i[1], "lenvn", False) and not getattr(i[1], "isvn", False):
        return False
    return i[1].mutstate[0] == "lenition"

# from clause_rules.py:64 (verbatim)
def inf_a_msg(s, i):
    return f"'a' before a verbal noun lenites it: 'a {i[1].form}' should be lenited (a dhul, a bheith, a chur)."

# from clause_rules.py:216 (verbatim)
VSLOT_EXEMPT = {"té"}                                            # an té = the one who: BuNaMo lists it only as a verb; 15 of 15 cases in IDT

# from clause_rules.py:236 (verbatim)
def vslot_ok(s, i):
    return bool(getattr(i[0], "isnoun", False)) or i[0].form.lower() in VSLOT_EXEMPT           # excused only by a NOUN reading (an bord, an cuir); an adjective reading is no excuse (an dathaigh)

# from clause_rules.py:240 (verbatim)
def vslot_msg(s, i):
    return f"'{i[0].form}' is a verb form, but a noun is needed here (a verbal noun such as the one BuNaMo lists for it)."

# from clause_rules.py:245 (verbatim)
def invented_pairs(s):
    return [(t,) for t in s.tokens if t.upos in ("NOUN", "VERB") and getattr(t, "inv", None) and not (t.form[:1].isupper() and t.id > 1)]

# from clause_rules.py:249 (verbatim)
def invented_msg(s, i):
    verb, vn = i[0].inv
    if vn is None:
        return f"'{i[0].form}' is not a word: it looks like the noun '{verb}' + the verbal-noun ending -iú, but '{verb}' is not a verb."
    return f"'{i[0].form}' is not a word: it looks like the verbal noun of '{verb}', whose verbal noun is '{vn}'."

# from clause_rules.py:267 (verbatim)
def toisc_a_ok(s, i):
    w = i[1]
    return bool(getattr(w, "isvn", False) or getattr(w, "lenvn", False)) or not getattr(w, "vslots", None)

# from clause_rules.py:272 (verbatim)
def toisc_a_msg(s, i):
    return f"After 'toisc a' a verbal noun is needed (toisc a bheith ag obair), not the finite verb '{i[1].form}'; with a finite verb use 'toisc go' ."

# from grammar_rules.py:1557 (verbatim)
def inf_a_vn_pairs(s):
    """chun cupán a bhriseadh: after chun / le / gan + an object the infinitive a lenites the verbal noun and adds no h: not a mbriseadh, a hiarraidh (possessive a is a DET before a noun: a gcuid). IDT: 0 of 126."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-1]):
        n = T[i + 1]
        if _lc(t) == "a" and i >= 2 and _lc(T[i - 2]) in ("chun", "le", "gan", "do") and T[i - 1].upos == "NOUN" and T[i - 1].feats.get("Number") != "Plur" and n.form.isalpha() and getattr(n, "isvn", False) and n.mutstate and n.mutstate[0] in ("eclipsis", "h-prefix"):
            out.append((t, n))                                  # a plural noun before a makes it the possessive "their" (le fir a mbeith), which does eclipse
    return out

# from grammar_rules.py:1568 (verbatim)
def inf_a_vn_msg(s, i):
    return f"After the infinitive 'a' the verbal noun is lenited, not eclipsed and with no h: 'a {i[1].mutbase if getattr(i[1], 'mutbase', None) else i[1].form}' -> lenition (chun cupán a bhriseadh; chun airgead a iarraidh)."

# from grammar_rules.py:1587 (verbatim)
def gan_finite_pairs(s):
    """D'imigh sé gan d'fhan: gan is followed by a verbal noun or a noun, never d' + a finite verb. (gan d'fheidhm is gan + de + a noun, so the word after d' must have a past verb reading and no noun reading.) IDT: 0."""
    out = []
    for p, w, x in zip(s.tokens, s.tokens[1:], s.tokens[2:]):
        if _lc(p) == "gan" and p.upos == "ADP" and w.form.lower() in ("d'", "d’") and x.form.isalpha():
            sl = getattr(x, "vslots", None) or getattr(x, "vslots_any", None) or ()
            if any(y.startswith("Past|") for y in sl) and getattr(x, "lex", None) != "NOUN" and not getattr(x, "isvn", False):
                out.append((p, x))
    return out

# from grammar_rules.py:1598 (verbatim)
def gan_finite_msg(s, i):
    return f"After 'gan' comes a verbal noun or a noun ('gan fanacht'), not a finite verb: '{i[1].form}'."

# from grammar_rules.py:1772 (verbatim)
def verb_after_article_pairs(s):
    """Bhí an téigh deacair / Bhí an ith tapa: a word that is only a verb (no noun, verbal noun or participle reading) directly after an / na is not a noun: use the verbal noun (an dul, an t-ithe).
    A VERB-tagged word must be a bare stem; a NOUN-tagged one too, and not an -adh / -eadh / -áil form (tuaradh, saighdeadh are nouns BuNaMo lacks). IDT: 0."""
    out = []
    T = s.tokens
    for i, (p, v) in enumerate(zip(T, T[1:])):
        if not (p.upos == "DET" and _lc(p) in ("an", "na") and v.form.isalpha() and v.form.islower() and not getattr(v, "isnoun", False) and not getattr(v, "isvn", False) and not getattr(v, "isva", False)):
            continue
        before = T[i - 1] if i > 0 else None
        if before is None or before.upos not in ("VERB", "AUX", "ADP"):
            continue                                            # an at the start of a clause, after nó / agus or a vocative is the QUESTION PARTICLE that the parser tags DET (nó an ólfá crúiscín?)
        sl = getattr(v, "vslots", None) if v.upos == "VERB" else (getattr(v, "vslots_any", None) if v.upos == "NOUN" else None)
        if not sl:
            continue
        if any(x.split("|")[0] in ("Cond", "Fut", "Pres", "PresCont", "PastCont") for x in sl if x not in ("verbalNoun", "verbalAdjective")):
            continue                                            # only a bare stem is a verb mistaken for a verbal noun; ólfá, rithfeá are finite forms
        if v.upos == "NOUN" and v.form.lower().endswith(STEM_ENDINGS_EXCLUDED):
            continue
        if not any(x.startswith("Imper") for x in sl):
            continue                                            # a verb taken for a verbal noun is a bare IMPERATIVE stem (ith, clois, téigh); an té has only a subjunctive reading and is a noun
        out.append((p, v))
    return out

# from grammar_rules.py:1796 (verbatim)
def verb_after_article_msg(s, i):
    return f"After '{i[0].form}' a noun is needed, but '{i[1].form}' is only a verb form: use its verbal noun (Bhí an dul deacair, not an téigh)."

# from grammar_rules.py:1802 (verbatim)
STEM_ENDINGS_EXCLUDED = ("adh", "eadh", "amh", "eamh", "ú", "iú", "áil", "int", "acht", "ach")

# from grammar_rules.py:1843 (verbatim)
def go_lenited_vn_pairs(s):
    """toisc go bheith anseo: go takes a clause (go raibh), never a lenited verbal noun; the infinitive is toisc a bheith. IDT: 0."""
    return [(p, w) for p, w in zip(s.tokens, s.tokens[1:]) if _lc(p) == "go" and p.upos in ("PART", "SCONJ") and getattr(w, "isvn", False) and w.mutstate and w.mutstate[0] == "lenition"]

# from grammar_rules.py:1848 (verbatim)
def go_lenited_vn_msg(s, i):
    return f"'go {i[1].form}': go introduces a clause (go raibh ...), not a verbal noun. Use 'a {i[1].form}' (toisc a bheith anseo)."

# from grammar_rules.py:1960 (verbatim)
def vn_obj_tprefix_pairs(s):
    """ag glanadh an tseomra, not an seomra: the object of a verbal noun is genitive, and a masculine genitive beginning with s + vowel / l / n / r takes a t-prefix after an. IDT: see the audit."""
    out = []
    T = s.tokens
    for i, v in enumerate(T[:-2]):
        a, n = T[i + 1], T[i + 2]
        if (getattr(v, "isvn", False) and v.upos == "NOUN" and i > 0 and _lc(T[i - 1]) in ("ag", "á", "chun", "le", "ar", "i", "do") and a.upos == "DET" and _lc(a) == "an"
                and n.upos == "NOUN" and not getattr(n, "isvn", False) and _re.match(r"^s[aeiouáéíóúlnr]", n.form.lower()) and n.form.isalpha()
                and (getattr(n, "nprof", None) or {}).get("gender") == "masc" and n.mutstate and n.mutstate[0] == "none"):
            out.append((v, n))
    return out

# from grammar_rules.py:1973 (verbatim)
def vn_obj_tprefix_msg(s, i):
    return f"After the verbal noun '{i[0].form}' the object is genitive, and a masculine genitive beginning with s takes a t-prefix after 'an': 'an t{i[1].form}' (ag glanadh an tseomra)."

# from grammar_rules.py:4428 (verbatim)
def go_vn_pairs(s):
    """Lean ort go trádáil: go is not followed by a verbal noun (ag trádáil, a thrádáil)."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "go" and b.upos == "NOUN" and getattr(b, "isvn", False) and b.form.isalpha() and _lc(b)[-3:] in ("áil", "ail", "iú", "adh", "eadh", "mh", "ú")]

# from grammar_rules.py:4753 (verbatim)
def toisc_vn_pairs(s):
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "toisc" and _lc(b) in ("bheith", "dul", "teacht", "rá", "fáil", "déanamh")]

# from grammar_rules.py:4822 (verbatim)
def vn_expected_pairs(s):
    """ag tnúth lena shroich / ag bris: after ag / lena / á a verbal noun is needed (shroicheadh, briseadh); a bare verb stem is not."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if _lc(a) in ("ag", "lena", "á") and b.upos in ("VERB", "NOUN") and b.form.isalpha() and b.form.islower() and not (getattr(b, "mutstate", None) and b.mutstate[0] == "eclipsis") and not re.search(r"(adh|eadh|áil|ú|iú|úint|int|ing|ach)$", b.form.lower()):
            ak = set(getattr(b, "vslots_any", ()) or ()) or set(getattr(b, "vslots", ()) or ())
            if ak and "verbalNoun" not in ak and not getattr(b, "isvn", False) and all(x.startswith(("Imper", "Past")) for x in ak) and not (getattr(b, "nprof", None) or {}).get("gender") and getattr(b, "lex", None) != "NOUN":
                out.append((a, b))
    return out

# from grammar_rules.py:4434 (verbatim: inline lambda, the message of rule clause.go_vn)
_clause_go_vn_message = lambda s, i: f"'go {i[1].form}': a verbal noun does not follow 'go'; use ag / a / chun / le / gan ('ag {i[1].form}')."

# from grammar_rules.py:4758 (verbatim: inline lambda, the message of rule v2.toisc_vn)
_v2_toisc_vn_message = lambda s, i: f"'toisc {i[1].form}': 'toisc' takes 'a' before a verbal noun (toisc a bheith)."

# from grammar_rules.py:4834 (verbatim: inline lambda, the message of rule v2.vn_expected)
_v2_vn_expected_message = lambda s, i: f"'{i[0].form} {i[1].form}': a verbal noun is needed here, not the verb stem '{i[1].form}'."


_M = dict(phenomenon='8_clause_structure_word_order', status="migrated")
RULES = [
    dict(_M, id='clause.gan_finite', level='hard', feature='verbal_nouns', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1587, message=grammar_rules.py:1598',
         statement="Gan takes a verbal noun or a noun, not d' + a finite past verb (gan fanacht).",
         good={'text': "D'imigh sé gan fanacht.", 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': "D'imigh sé gan d'fhan.", 'split': 'rule note (no dev pair)'},
         check=rule('clause.gan_finite', gan_finite_pairs, gan_finite_msg)),
    dict(_M, id='clause.go_lenited_vn', level='hard', feature='verbal_nouns', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1843, message=grammar_rules.py:1848',
         statement='Go takes a clause; before a verbal noun the infinitive particle is a (toisc a bheith).',
         good={'text': "D'fhan sé sa bhaile toisc a bheith tinn.", 'split': 'rule note (no dev pair)'},
         bad={'text': "D'fhan sé sa bhaile toisc go bheith tinn.", 'split': 'rule note (no dev pair)'},
         check=rule('clause.go_lenited_vn', go_lenited_vn_pairs, go_lenited_vn_msg)),
    dict(_M, id='clause.go_vn', level='soft', feature='verbal_nouns', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4428, message=grammar_rules.py:4434',
         statement='Go + verbal noun.',
         good={'text': '[Irish BLiMP dev pair 701]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 701]', 'split': 'dev'},
         check=rule('clause.go_vn', go_vn_pairs, _clause_go_vn_message)),
    dict(_M, id='clause.inf_a_lenition', level='hard', feature='verbal_nouns', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:40, holds=clause_rules.py:58, message=clause_rules.py:64',
         statement='A + a verbal noun is lenited (a dhul, a bheith).',
         good={'text': '[Irish BLiMP dev pair 404]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 404]', 'split': 'dev'},
         check=rule('clause.inf_a_lenition', inf_a_pairs, inf_a_msg, holds=inf_a_ok)),
    dict(_M, id='clause.inf_a_vn_mutation', level='hard', feature='verbal_nouns', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1557, message=grammar_rules.py:1568',
         statement='After chun / le / gan + an object, the infinitive a lenites the verbal noun, never eclipses it (chun doras a bhriseadh).',
         good={'text': 'Tháinig sé chun doras a bhriseadh.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Tháinig sé chun doras a mbriseadh.', 'split': 'rule docstring (no dev pair)'},
         check=rule('clause.inf_a_vn_mutation', inf_a_vn_pairs, inf_a_vn_msg)),
    dict(_M, id='clause.invented_vn', level='soft', feature='verbal_nouns', placement_confidence='high', origin='v1',
         moved_from='find=clause_rules.py:245, message=clause_rules.py:249',
         statement='An unknown word = a known verb stem + -iú / -ú / -áil whose real verbal noun is another word (cinniú, snámháil): rare in.',
         good={'text': '[Irish BLiMP dev pair 383]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 383]', 'split': 'dev'},
         check=rule('clause.invented_vn', invented_pairs, invented_msg)),
    dict(_M, id='clause.toisc_a', level='hard', feature='verbal_nouns', placement_confidence='high', origin='v1',
         moved_from='find=clause_rules.py:257, holds=clause_rules.py:267, message=clause_rules.py:272',
         statement='Toisc a + a finite verb: toisc a takes a verbal noun (toisc a bheith); no cases in.',
         good={'text': '[Irish BLiMP dev pair 403]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 403]', 'split': 'dev'},
         check=rule('clause.toisc_a', toisc_a_pairs, toisc_a_msg, holds=toisc_a_ok)),
    dict(_M, id='clause.verb_after_article', level='hard', feature='verbal_nouns', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:1772, message=grammar_rules.py:1796',
         statement='An / na + a VERB-tagged word that is only a verb (Bhí an téigh deacair): use the verbal noun.',
         good={'text': '[Irish BLiMP dev pair 388]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 388]', 'split': 'dev'},
         check=rule('clause.verb_after_article', verb_after_article_pairs, verb_after_article_msg)),
    dict(_M, id='clause.verb_in_noun_slot', level='soft', feature='verbal_nouns', placement_confidence='high', origin='v1',
         moved_from='find=clause_rules.py:219, holds=clause_rules.py:236, message=clause_rules.py:240',
         statement='A word that BuNaMo knows ONLY as a verb form, tagged NOUN after an / na or as subject / object (an léigh sin).',
         good={'text': '[Irish BLiMP dev pair 388]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 388]', 'split': 'dev'},
         check=rule('clause.verb_in_noun_slot', vslot_pairs, vslot_msg, holds=vslot_ok)),
    dict(_M, id='clause.vn_obj_tprefix', level='hard', feature='verbal_nouns', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1960, message=grammar_rules.py:1973',
         statement='After a verbal noun, an + a masculine noun beginning s + vowel / l / n / r takes t- (ag cur an tsalainn, ag glanadh an tseomra).',
         good={'text': 'Tá sé ag cur an tsalainn ar an mbia.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá sé ag cur an salainn ar an mbia.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('clause.vn_obj_tprefix', vn_obj_tprefix_pairs, vn_obj_tprefix_msg)),
    dict(_M, id='v2.toisc_vn', level='hard', feature='verbal_nouns', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4753, message=grammar_rules.py:4758',
         statement='Toisc takes a before a verbal noun (toisc a bheith).',
         good={'text': "D'fhan sé sa bhaile toisc a bheith tinn.", 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': "D'fhan sé sa bhaile toisc bheith tinn.", 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.toisc_vn', toisc_vn_pairs, _v2_toisc_vn_message)),
    dict(_M, id='v2.vn_expected', level='hard', feature='verbal_nouns', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4822, message=grammar_rules.py:4834',
         statement='After ag / lena / á a verbal noun is needed, not a bare verb stem (lena shroicheadh).',
         good={'text': 'Táim ag tnúth lena shroicheadh.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Táim ag tnúth lena shroich.', 'split': 'rule docstring (no dev pair)'},
         check=rule('v2.vn_expected', vn_expected_pairs, _v2_vn_expected_message)),
]
