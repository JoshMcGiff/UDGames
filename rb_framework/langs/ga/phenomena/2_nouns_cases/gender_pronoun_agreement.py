"""2_nouns_cases / gender_pronoun_agreement: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc, pronoun_gender_pairs


# from case_rules.py:384 (verbatim)
def pronoun_gender_ok(s, i):
    n, p, g = i
    return (g == "masc") == (_lc(p) == "é")

# from case_rules.py:389 (verbatim)
def pronoun_gender_msg(s, i):
    n, p, g = i
    want = "é" if g == "masc" else "í"
    return f"'{n.form}' is {g}, so the pronoun is '{want}', not '{p.form}' (Is siopa é sin; Ba fhótaisintéis í sin; Sin í an fhadhb)."

# from grammar_rules.py:1979 (verbatim)
PERSON_NOUNS = {"duine", "bean", "fear", "cailín", "buachaill", "páiste", "leanbh", "gasúr", "mac", "iníon", "cara", "garda", "sagart", "máistir", "múinteoir", "dochtúir", "altra", "file", "rí",
                "banríon", "deartháir", "deirfiúr", "athair", "máthair", "col", "uncail", "aintín", "cousin", "leaid", "girseach", "stócach", "seanduine", "seanbhean"}

# from grammar_rules.py:1981 (verbatim)
PERSON_SUFFIXES = ("óir", "eoir", "aire", "ire", "aí", "ín", "ach")                       # múinteoir, scríbhneoir, amhránaí, cailín: a person's natural gender may override the noun's (Is múinteoir í sin)

# from grammar_rules.py:1984 (verbatim)
def copula_pron_gender_pairs(s):
    """Is siopa é sin / Is cailteanas í sin: after is / ba + a bare noun, the pronoun before sin / seo agrees with the noun (é masculine, í feminine). Not for nouns that name a person (Is múinteoir í sin: a woman),
    not for the cleft Is é an chaoi (é is neuter there: IDT shows it). IDT: 0 mismatches in 7 cases."""
    out = []
    T = s.tokens
    for i, c in enumerate(T[:-3]):
        n, p, d = T[i + 1], T[i + 2], T[i + 3]
        if _lc(c) not in ("is", "ba") or n.upos != "NOUN" or _lc(p) not in ("é", "í") or _lc(d) not in ("sin", "seo", "siúd"):
            continue
        prof = getattr(n, "nprof", None) or {}
        g, sl = prof.get("gender"), getattr(n, "nslots", frozenset()) or frozenset()
        w = _lc(n)
        if g not in ("masc", "fem") or "sgNom" not in sl or w in PERSON_NOUNS or w.endswith(PERSON_SUFFIXES):
            continue
        if (g == "masc" and _lc(p) == "í") or (g == "fem" and _lc(p) == "é"):
            out.append((n, p))
    return out

# from grammar_rules.py:2003 (verbatim)
def copula_pron_gender_msg(s, i):
    want = "é" if (getattr(i[0], "nprof", None) or {}).get("gender") == "masc" else "í"
    return f"'{i[0].form}' is {'masculine' if want == 'é' else 'feminine'}, so the pronoun is '{want}', not '{i[1].form}' (Is {i[0].form} {want} sin)."

# from grammar_rules.py:2117 (verbatim)
def copula_np_pron_gender_pairs(s):
    """[Irish BLiMP dev pair 163]: the pronoun before sin agrees with the HEAD noun of the predicate (dleacht, feminine), whatever genitive or adjective follows it. Only with sin / siúd (Is ... é seo is the neuter: IDT 1 of 15). Person nouns exempt."""
    out = []
    T = s.tokens
    for i, c in enumerate(T[:-3]):
        if _lc(c) not in ("is", "ba") or T[i + 1].upos != "NOUN":
            continue
        h, j = T[i + 1], i + 2
        while j < len(T) and j < i + 5 and T[j].upos in ("NOUN", "ADJ") and T[j].head == h.id:
            j += 1
        if j + 1 >= len(T) or _lc(T[j]) not in ("é", "í") or _lc(T[j + 1]) not in ("sin", "siúd") or j == i + 2:
            continue                                            # j == i + 2: no modifier, the plain pattern (copula_pron_gender) covers it
        prof = getattr(h, "nprof", None) or {}
        g, sl, w = prof.get("gender"), getattr(h, "nslots", frozenset()) or frozenset(), _lc(h)
        if g not in ("masc", "fem") or "sgNom" not in sl or w in PERSON_NOUNS or w.endswith(PERSON_SUFFIXES):
            continue
        if (g == "masc" and _lc(T[j]) == "í") or (g == "fem" and _lc(T[j]) == "é"):
            out.append((h, T[j]))
    return out

# from grammar_rules.py:2138 (verbatim)
def copula_np_pron_gender_msg(s, i):
    want = "é" if (getattr(i[0], "nprof", None) or {}).get("gender") == "masc" else "í"
    return f"The pronoun agrees with '{i[0].form}', which is {'masculine' if want == 'é' else 'feminine'}: '{want} sin', not '{i[1].form} sin'."

# from grammar_rules.py:3202 (verbatim)
def fronted_pron_gender_pairs(s):
    T = s.tokens
    out = []
    if len(T) < 6:
        return out
    last = [t for t in T if t.upos != "PUNCT"][-1] if any(t.upos != "PUNCT" for t in T) else None
    if last is None or _lc(last) not in ("é", "í") or last.upos != "PRON":
        return out
    a, b, c = T[0], _at(s, 2), _at(s, 3)
    if a is None or b is None or c is None:
        return out
    if _lc(a) in ("mo", "do", "a", "ár", "bhur", "an", "na") and b.upos == "NOUN" and c.form == ",":
        g = (getattr(b, "nprof", None) or {}).get("gender")
        sl = getattr(b, "nslots", frozenset())
        if g in ("masc", "fem") and "sgNom" in sl and getattr(b, "nfull", False):
            want = "í" if g == "fem" else "é"
            if _lc(last) != want:
                out.append((b, last))
    return out

# from grammar_rules.py:3224 (verbatim: inline lambda, the message of rule pron.fronted_pronoun_gender)
_pron_fronted_pronoun_gender_message = lambda s, i: f"'{i[0].form}' is {'feminine' if _lc(i[1]) == 'é' else 'masculine'}, so the pronoun that picks it up is '{'í' if _lc(i[1]) == 'é' else 'é'}', not '{i[1].form}'."


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='noun.copula_np_pron_gender', level='hard', feature='gender_pronoun_agreement', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2117, message=grammar_rules.py:2138',
         statement='Is / ba + a noun with a genitive or adjective + é / í + sin: the pronoun agrees with the head noun.',
         good={'text': '[Irish BLiMP dev pair 163]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 163]', 'split': 'dev'},
         check=rule('noun.copula_np_pron_gender', copula_np_pron_gender_pairs, copula_np_pron_gender_msg)),
    dict(_M, id='noun.copula_pron_gender', level='hard', feature='gender_pronoun_agreement', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:1984, message=grammar_rules.py:2003',
         statement='Is / ba + a bare noun + é / í + sin / seo: the pronoun agrees with the noun (Is siopa é sin).',
         good={'text': '[Irish BLiMP dev pair 159]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 159]', 'split': 'dev'},
         check=rule('noun.copula_pron_gender', copula_pron_gender_pairs, copula_pron_gender_msg)),
    dict(_M, id='noun.pronoun_gender', level='soft', feature='gender_pronoun_agreement', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:366, holds=case_rules.py:384, message=case_rules.py:389',
         statement="The pronoun of a copula identification agrees with the noun's gender (is siopa é sin, ba deacracht í sin).",
         good={'text': '[Irish BLiMP dev pair 159]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 159]', 'split': 'dev'},
         check=rule('noun.pronoun_gender', pronoun_gender_pairs, pronoun_gender_msg, holds=pronoun_gender_ok)),
    dict(_M, id='pron.fronted_pronoun_gender', level='hard', feature='gender_pronoun_agreement', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3202, message=grammar_rules.py:3224',
         statement="A fronted noun and the é / í that resumes it agree in gender (Mo theanga, is í m'arm-sa í).",
         good={'text': '[Irish BLiMP dev pair 165]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 165]', 'split': 'dev'},
         check=rule('pron.fronted_pronoun_gender', fronted_pron_gender_pairs, _pron_fronted_pronoun_gender_message)),
]
