"""2_nouns_cases / adjective_agreement_singular: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import INTENSIFIER_NOUNS, LENITABLE, NONATTRIB, NUMERALS, _at, _attributive, _base, _fragment, _gender, _lc, _mut
from ga_helpers.grammar_rules import RESULTATIVE_VERBS, _base_form, _lenite
import ga_helpers.case_rules as CR


# from case_rules.py:77 (verbatim)
def adj_gender_pairs(s):
    out = []
    for n in s.tokens:
        a = _attributive(s, n, need_slots=False, allow_va=True)
        if a is not None and getattr(a, "isva", False) and _lc(n) in INTENSIFIER_NOUNS:
            continue           # dúnta, briste, caillte: verbal adjectives that are also adjectives agree like adjectives (textbook 13.4)
        if a is None:
            continue
        g = (n.nprof or {}).get("gender") if getattr(n, "nprof", None) else None
        sl = getattr(n, "nslots", frozenset())
        bad = {"plNom"} | ({"plGen"} if g == "fem" else set())               # fear is also a plural genitive: for a MASCULINE noun the adjective is unlenited in both readings, so it is still safe
        pa = _at(s, n.id - 1)
        if pa is not None and pa.upos == "DET" and _lc(pa) == "an":
            bad = bad - {"plGen"}                                        # an + a feminine noun is singular: a plural genitive would be na (an fhuinneog dhúnta)
        if not g or "sgNom" not in sl or sl & bad:
            continue                                             # a singular nominative; cailín / siopa (nominative = genitive) count; fir / báid (also plural) do not
        if "sgGen" in sl and g == "fem" and (n.deprel.startswith("nmod") or _lc(_at(s, n.id - 1)) == "na"):
            continue                                             # a feminine form that may be a genitive (na tine): the adjective would not be lenited
        p = _at(s, n.id - 1)
        pp = _at(s, n.id - 2)
        if _lc(p) == "na" or (_lc(p) in NUMERALS and p.upos != "PRON") or (_lc(p) == "a" and p.upos == "PART") or _lc(a) in ("céanna", "chéanna", "gcéanna"):
            continue
        h0 = s.head_of(n)
        if h0 is not None and n.deprel.split(":")[0] == "nsubj" and h0.lemma.lower() in ("bí", "tá") and not a.deprel.startswith("amod"):
            continue                                             # Tá an áit fíorshalach: the adjective is the predicate, so it is not lenited
        if _lc(p) in ("ag", "á"):
            continue                                             # ag obair déanach: the noun acts as a verbal noun and the 'adjective' is an adverb
        if n.deprel.startswith("nmod") and _lc(p) in ("an", "na") and pp is not None and pp.upos == "NOUN":
            continue                                             # a possessor ([Irish BLiMP dev pair 209]): a genitive, which adj_genitive checks                                             # not after na / a numeral / a vocative (a dhuine chóir); céanna has its own behaviour (an t-am céanna, an rud chéanna)
        if not _mut(a) or _mut(a)[1] not in LENITABLE:
            continue                                             # d t s are included: IDT lenites them after a feminine noun in 34 of 43 cases, even after a dental ending (acmhainn thábhachtach)
        out.append((n, a, g))
    return out

# from case_rules.py:112 (verbatim)
def adj_gender_ok(s, i):
    n, a, g = i
    return _mut(a)[0] == "lenition" if g == "fem" else _mut(a)[0] == "none"

# from case_rules.py:117 (verbatim)
def adj_gender_msg(s, i):
    n, a, g = i
    if g == "fem":
        return f"'{n.form}' is feminine, so the adjective after it is lenited: '{n.form} + lenited {a.form}' (bean mhór, not bean mór)."
    return f"'{n.form}' is masculine, so the adjective after it is not lenited or eclipsed: '{n.form} {_mut(a)[2] if len(_mut(a)) > 2 else a.form}' (fear mór, not fear mhór)."

# from case_rules.py:437 (verbatim)
def adj_gen_pairs(s):
    out = []
    frag = _fragment(s)
    for n in s.tokens:
        a = _attributive(s, n, need_slots=False)
        if a is None or not getattr(n, "nslots", None):
            continue
        g = _gender(n)
        if not g or (a.head != n.id and not frag):
            continue                                             # the adjective must modify THIS noun: in 'nós imeachta buiséadach' it belongs to nós (IDT: 97% with the head, 79% without); in a fragment the parse is unreliable, so adjacency
        by_form = n.nslots <= {"sgGen"}
        art, head = _at(s, n.id - 1), _at(s, n.id - 2)
        by_context = ("sgGen" in n.nslots and (n.deprel.startswith("nmod") or frag) and head is not None and head.upos == "NOUN" and _lc(art) == ("an" if g == "masc" else "na"))
        if not (by_form or by_context) or not _mut(a) or _mut(a)[1] not in LENITABLE:
            continue
        out.append((n, a, g))
    return out

# from case_rules.py:456 (verbatim)
def adj_gen_ok(s, i):
    n, a, g = i
    lenited = _mut(a)[0] == "lenition"
    if (g == "masc") != lenited:
        return False                                            # masculine genitive: lenited; feminine genitive: not
    sl = a.adjslots
    if g == "masc" and sl and all(x in ("sgGenFem", "sgVocFem") for x in sl):
        return False                                            # [Irish BLiMP dev pair 209]: the feminine genitive form after a masculine noun
    return True

# from case_rules.py:467 (verbatim)
def adj_gen_msg(s, i):
    n, a, g = i
    if g == "masc":
        return f"'{n.form}' is a masculine genitive: its adjective is lenited and has the masculine genitive form (cruth an hata mhóir)."
    return f"'{n.form}' is a feminine genitive: its adjective is not lenited (tús na teachtaireachta duaithne, dath na tine breátha)."

# from case_rules.py:748 (verbatim)
def adj_eclipsis_pairs(s):
    out = []
    for n in s.tokens:
        a = _at(s, n.id + 1)
        if (n.upos == "NOUN" and a is not None and a.upos == "ADJ" and a.deprel.split(":")[0] not in NONATTRIB and getattr(n, "nslots", None) and "sgNom" in n.nslots
                and not (n.nslots & {"plNom", "plGen"}) and _mut(a) and _mut(a)[0] == "eclipsis" and _lc(a).lstrip("n-") != "céanna" and _lc(a) != "gcéanna"):
            out.append((n, a))
    return out

# from case_rules.py:758 (verbatim)
def adj_eclipsis_msg(s, i):
    return f"An adjective after a singular noun is not eclipsed: '{i[0].form} {_base(i[1])}' (an madra uathúil, not n-uathúil)."

# from grammar_rules.py:2035 (verbatim)
def adj_ecl_after_uneclipsed_pairs(s):
    """[Irish BLiMP dev pair 198]: an adjective is not eclipsed after a noun that is not itself eclipsed (na dtonn dtréan: the noun is eclipsed, so the adjective is too). san am gcéanna is a fixed idiom. IDT: 1 (that idiom)."""
    out = []
    T = s.tokens
    for i, n in enumerate(T[:-1]):
        a = T[i + 1]
        if n.upos == "NOUN" and a.upos == "ADJ" and a.mutstate and a.mutstate[0] == "eclipsis" and not (n.mutstate and n.mutstate[0] == "eclipsis") and _lc(a) != "gcéanna":
            out.append((n, a))
    return out

# from grammar_rules.py:2046 (verbatim)
def adj_ecl_after_uneclipsed_msg(s, i):
    return f"'{i[0].form}' is not eclipsed, so the adjective after it is not either: '{i[0].form} {_base_form(i[1])}'."

# from grammar_rules.py:2064 (verbatim)
def adj_h_attr_pairs(s):
    """íocaíocht hollmhór: a word attached to a noun takes no h-prefix (ollmhór). Only where the h-less form is a known word and the h form is not attested (Hidrileictreach, halla are). Accepts the NOUN tag the parser gives hollmhór. IDT: 0."""
    return [(T_prev, t) for T_prev, t in zip(s.tokens, s.tokens[1:]) if T_prev.upos == "NOUN" and getattr(t, "hform_base_known", False) and t.head == T_prev.id]      # the parser may tag hollmhór a noun (nmod): attached to the noun before it is enough

# from grammar_rules.py:2069 (verbatim)
def adj_h_attr_msg(s, i):
    return f"No h-prefix on an adjective after '{i[0].form}': '{i[1].form[1:]}', not '{i[1].form}'."

# from grammar_rules.py:2073 (verbatim)
def adj_fem_unlenited_pairs(s):
    """bean bhreallánta, [Irish BLiMP dev pair 200]: an adjective that MODIFIES a feminine noun is lenited (DNTLS excepted). A predicate is not lenited (Tá an bhean ard), so only an attributive reading (amod) counts, and not
    after bí or a result verb. A person noun whose natural gender is masculine is not in this rule (the noun's own gender decides). IDT: 8 in 4,456 train+dev sentences, 0 in test: see the audit."""
    out = []
    T = s.tokens
    for i, n in enumerate(T[:-1]):
        a = T[i + 1]
        if n.upos != "NOUN" or a.upos != "ADJ" or getattr(a, "isva", False) or not a.form.isalpha() or a.deprel.split(":")[0] != "amod":
            continue
        if getattr(n, "isvn", False) or (i > 0 and _lc(T[i - 1]) in ("ag", "á")):
            continue                                            # ag obair déanach: a verbal noun, and déanach is an adverb ("late"), not an adjective describing it
        prof = getattr(n, "nprof", None) or {}
        sl = getattr(n, "nslots", frozenset()) or frozenset()
        c0 = a.form.lower()[:1]
        if not (prof.get("gender") == "fem" and "sgNom" in sl and not ({"sgGen", "plNom", "plGen"} & sl)) or c0 not in "bcdfgmpt":
            continue
        if n.form.lower()[-1:] in "dntls" and c0 in "dt":
            continue
        if not (a.mutstate and a.mutstate[0] == "none") or (i > 0 and T[i - 1].upos == "DET" and _lc(T[i - 1]) == "na"):
            continue
        head = s.head_of(n)
        if head is not None and (("bí" in (getattr(head, "vlemmas", ()) or ()) and n.deprel.split(":")[0] == "nsubj") or head.lemma.lower() in RESULTATIVE_VERBS or RESULTATIVE_VERBS & set(getattr(head, "vlemmas", ()) or ())):
            continue
        out.append((n, a))
    return out

# from grammar_rules.py:2100 (verbatim)
def adj_fem_unlenited_msg(s, i):
    return f"'{i[0].form}' is feminine, so an adjective that describes it is lenited: '{i[0].form} {_lenite(i[1].form)}'. (As a predicate it is not: Tá an bhean ard.)"

# from grammar_rules.py:3678 (verbatim)
def adj_masc_lenited_pairs(s):
    """CR.adj_gender skips verbal nouns, 'céanna' and adjectives the parser tags NOUN; this one takes them: a masculine singular-nominative
    noun (never also plural) followed directly by its own adjective with lenition is wrong. Genitive possessors, na / numerals / vocative a / ag,
    and a lenited noun (Ulster an chóras Ghaelach) are left out."""
    out = []
    for n in s.tokens:
        if n.upos != "NOUN" or not n.form.isalpha():
            continue
        a = _at(s, n.id + 1)
        if a is None or a.upos not in ("ADJ", "NOUN") or a.head != n.id or a.deprel.split(":")[0] not in ("amod", "nmod"):
            continue
        if a.upos == "NOUN" and (not getattr(a, "adjslots", None) or getattr(n, "isvn", False)):
            continue                                   # a genitive complement of a verbal noun (urramú chearta), not an adjective
        m = CR._mut(a)
        if not m or m[0] != "lenition" or m[1] not in CR.LENITABLE:
            continue
        g = (getattr(n, "nprof", None) or {}).get("gender")
        sl = getattr(n, "nslots", frozenset()) or frozenset()
        if g != "masc" or "sgNom" not in sl or "plNom" in sl:
            continue
        p = _at(s, n.id - 1)
        pp = _at(s, n.id - 2)
        if n.mutstate and n.mutstate[0] == "lenition" and p is not None and _lc(p) in ("an", "sa", "san", "den", "don", "ón", "faoin", "leis", "ag"):
            continue                                   # Ulster article + lenited noun (an chóras Ghaelach)
        if p is None or _lc(p) in ("na", "ag", "á", "a") or p.upos == "NUM" or (_lc(p) in CR.NUMERALS and p.upos != "PRON"):
            continue
        if "sgGen" in sl and n.deprel.startswith("nmod"):
            continue
        if n.deprel.startswith("nmod") and pp is not None and pp.upos == "NOUN":
            continue                                   # a possessor: a genitive, which lenites its adjective
        if _lc(n) in CR.INTENSIFIER_NOUNS or _lc(n) in ("taighde",) or _lc(p) in ("san", "sa"):
            continue
        if n.deprel.split(":")[0] in ("conj", "nmod") and p is not None and _lc(p) in ("an", "na") and not n.mutstate[0] == "eclipsis":
            continue                                   # an + noun inside a coordinated / possessor phrase may be a genitive (an teagmhálaí dhioplómaitiúil)
        out.append((n, a))
    return out

# from grammar_rules.py:3716 (verbatim: inline lambda, the message of rule noun.adj_masc_lenited)
_noun_adj_masc_lenited_message = lambda s, i: f"'{i[0].form}' is masculine, so the adjective after it is not lenited: '{i[0].form} {i[1].form}' should be unlenited (fear mór, not fear mhór; an t-am céanna, not am chéanna)."


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='noun.adj_ecl_after_uneclipsed', level='hard', feature='adjective_agreement_singular', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2035, message=grammar_rules.py:2046',
         statement='An adjective is not eclipsed after a noun that is not eclipsed.',
         good={'text': '[Irish BLiMP dev pair 198]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 198]', 'split': 'dev'},
         check=rule('noun.adj_ecl_after_uneclipsed', adj_ecl_after_uneclipsed_pairs, adj_ecl_after_uneclipsed_msg)),
    dict(_M, id='noun.adj_eclipsis', level='soft', feature='adjective_agreement_singular', placement_confidence='medium', origin='v1',
         moved_from='find=case_rules.py:748, message=case_rules.py:758',
         statement='An adjective after a singular noun is not eclipsed.',
         good={'text': '[Irish BLiMP dev pair 198]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 198]', 'split': 'dev'},
         check=rule('noun.adj_eclipsis', adj_eclipsis_pairs, adj_eclipsis_msg)),
    dict(_M, id='noun.adj_fem_unlenited', level='hard', feature='adjective_agreement_singular', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2073, message=grammar_rules.py:2100',
         statement='An attributive adjective after a feminine singular noun is lenited (bean bhreallánta).',
         good={'text': '[Irish BLiMP dev pair 197]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 197]', 'split': 'dev'},
         check=rule('noun.adj_fem_unlenited', adj_fem_unlenited_pairs, adj_fem_unlenited_msg)),
    dict(_M, id='noun.adj_gender', level='soft', feature='adjective_agreement_singular', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:77, holds=case_rules.py:112, message=case_rules.py:117',
         statement='After a singular nominative noun a feminine noun lenites its adjective, a masculine one does not (bean mhór, fear mór).',
         good={'text': '[Irish BLiMP dev pair 196]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 196]', 'split': 'dev'},
         check=rule('noun.adj_gender', adj_gender_pairs, adj_gender_msg, holds=adj_gender_ok)),
    dict(_M, id='noun.adj_genitive', level='soft', feature='adjective_agreement_singular', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:437, holds=case_rules.py:456, message=case_rules.py:467',
         statement='After a genitive singular noun the adjective is lenited if the noun is masculine, not if it is feminine.',
         good={'text': '[Irish BLiMP dev pair 208]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 208]', 'split': 'dev'},
         check=rule('noun.adj_genitive', adj_gen_pairs, adj_gen_msg, holds=adj_gen_ok)),
    dict(_M, id='noun.adj_h_attr', level='hard', feature='adjective_agreement_singular', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2064, message=grammar_rules.py:2069',
         statement='An adjective after a noun takes no h- prefix (íocaíocht ollmhór).',
         good={'text': '[Irish BLiMP dev pair 224]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 224]', 'split': 'dev'},
         check=rule('noun.adj_h_attr', adj_h_attr_pairs, adj_h_attr_msg)),
    dict(_M, id='noun.adj_masc_lenited', level='hard', feature='adjective_agreement_singular', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3678, message=grammar_rules.py:3716',
         statement='An adjective directly after a masculine singular nominative noun is not lenited.',
         good={'text': '[Irish BLiMP dev pair 199]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 199]', 'split': 'dev'},
         check=rule('noun.adj_masc_lenited', adj_masc_lenited_pairs, _noun_adj_masc_lenited_message)),
]
