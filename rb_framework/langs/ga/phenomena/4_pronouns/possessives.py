"""4_pronouns / possessives: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import _at, _lc, _mut
from ga_helpers.grammar_rules import VOWEL, VOWELS, _m


# from grammar_rules.py:126 (verbatim)
def poss_elision_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) in ("mo", "do") and t.upos in ("DET", "PRON") and n is not None and n.form.isalpha() and n.form[:1].lower() in VOWEL:
            out.append((t, n))
    return out

# from grammar_rules.py:135 (verbatim)
def poss_elision_msg(s, i):
    return f"Before a vowel 'mo' and 'do' lose their vowel: \"{_lc(i[0])[0]}'{i[1].form}\" (m'athair, d'iníon)."

# from grammar_rules.py:943 (verbatim)
def poss_h_pairs(s):
    out = []
    ctx = list(s.tokens) + (list(s.prev.tokens) if getattr(s, "prev", None) is not None else [])
    fem = any(_lc(t) in ("sí", "í") and t.upos == "PRON" for t in ctx)
    masc = any(_lc(t) in ("sé", "é") and t.upos == "PRON" for t in ctx)
    if not fem or masc:
        return out
    for p, n in zip(s.tokens, s.tokens[1:]):
        m = _mut(n)
        if _lc(p) == "a" and p.upos in ("DET", "PRON") and n.upos in ("NOUN", "PROPN") and m and m[0] == "none" and m[1] == "V" and n.form.isalpha() and n.form[:1].islower():
            out.append((p, n))
    return out

# from grammar_rules.py:957 (verbatim)
def poss_h_msg(s, i):
    return f"The context is about a woman, so the possessive 'a' is 'her': it puts an h before a vowel: 'a h{i[1].form}' (a hathair, a hanam)."

# from grammar_rules.py:2468 (verbatim)
def do_vowel_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "do" and t.upos in ("ADP", "DET") and n is not None and n.upos == "NOUN" and n.form[:1] in VOWELS:
            out.append((t, n))
    return out

# from grammar_rules.py:2477 (verbatim)
def do_vowel_name_pairs(s):
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "do" and t.upos in ("ADP", "DET") and n is not None and (n.upos == "PROPN" or n.form[:1].isupper()) and n.form[:1].lower() in VOWELS and n.form.isalpha():
            out.append((t, n))
    return out

# from grammar_rules.py:2623 (verbatim)
_POSS_ADP = {"óna", "lena", "trína", "fána", "ina", "dóna"}

# from grammar_rules.py:2624 (verbatim)
_POSS_FIXED = {"diaidh", "dhiaidh", "coinne", "choinne", "gá", "ghá", "measc", "mheasc", "lár", "láthair", "ionad", "áit"}

# from grammar_rules.py:2627 (verbatim)
def _clause_head(s, t):
    cur = t
    for _ in range(12):
        h = s.head_of(cur)
        if h is None or h.id == cur.id:
            return None
        if h.upos == "VERB" or h.deprel == "root":
            return h
        cur = h
    return None

# from grammar_rules.py:2639 (verbatim)
def poss_gender_pairs(s):
    out = []
    for p in s.tokens:
        lw = _lc(p)
        if not ((lw == "a" and p.upos == "DET") or lw in _POSS_ADP):
            continue
        n = _at(s, p.id + 1)
        if n is None or n.upos != "NOUN" or not n.form.isalpha() or getattr(n, "mutstate", None) is None or _lc(n) in _POSS_FIXED:
            continue
        ms = n.mutstate
        h = _clause_head(s, n)
        if h is None:
            continue
        subj = [k for k in s.tokens if k.head == h.id and k.deprel.split(":")[0] == "nsubj" and _lc(k) in ("sé", "sí")]
        if len(subj) != 1:
            continue
        c0 = n.form[:1].lower()
        if _lc(subj[0]) == "sé" and ms[0] == "none" and c0 in "bcdfgmpt" and n.form[1:2].lower() != "h":
            out.append((p, n))
        elif _lc(subj[0]) == "sí" and ms[0] == "lenition":
            out.append((p, n))
    return out

# from grammar_rules.py:3851 (verbatim)
_AR_FUSED = {"inár", "lenár", "trínár", "dár", "ónár", "fúinár", "faoinár", "sónár", "chuinár", "dónár", "tharnár", "thríd ár"}

# from grammar_rules.py:3852 (verbatim)
_LEN_START = _re.compile(r"^(bh(?!f)|ch|dh|fh|gh|mh|ph|sh|th)", _re.I)

# from grammar_rules.py:3855 (verbatim)
def ar_fused_lenition_pairs(s):
    """inár bhosca / lenár bhfear: after a preposition fused with ár (inár, lenár, trínár, dár ...) the next word is eclipsed, not lenited."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if _lc(a) in _AR_FUSED and b.upos in ("NOUN", "PROPN", "ADJ") and _LEN_START.match(b.form):
            out.append((a, b))
    return out

# re-created: the message of rule pron.do_before_vowel is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_do_before_vowel_message = _m("'do' becomes d' before a vowel (d'oifig, d'Eoin), not '{a} {b}'.")

# re-created: the message of rule pron.do_before_vowel_name is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_do_before_vowel_name_message = _m("'do' becomes d' before a vowel (d'oifig, d'Eoin), not '{a} {b}'.")

# re-created: the message of rule pron.possessor_gender is a closure made at grammar_rules.py:2533; calling the moved factory with the live closure values
_pron_possessor_gender_message = _m("'{a} {b}': his (sé) lenites the noun (a mháthair), her (sí) does not (a máthair); check whose it is.")

# from grammar_rules.py:3865 (verbatim: inline lambda, the message of rule noun.ar_fused_lenition)
_noun_ar_fused_lenition_message = lambda s, i: f"After '{i[0].form}' (with ár 'our') the next word is eclipsed, not lenited: '{i[1].form}' (inár gcéilí, lenár n-aimsir)."


_M = dict(phenomenon='4_pronouns', status="migrated")
RULES = [
    dict(_M, id='noun.ar_fused_lenition', level='hard', feature='possessives', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:3855, message=grammar_rules.py:3865',
         statement='Inár / lenár / trínár / dár eclipse the next word (inár ngairdín), not lenite it.',
         good={'text': '[Irish BLiMP dev pair 258]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 258]', 'split': 'dev'},
         check=rule('noun.ar_fused_lenition', ar_fused_lenition_pairs, _noun_ar_fused_lenition_message)),
    dict(_M, id='pron.do_before_vowel', level='hard', feature='possessives', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2468, message=grammar_rules.py:2533',
         statement="Do becomes d' before a vowel-initial common noun (d'oifig).",
         good={'text': '[Irish BLiMP dev pair 257]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 257]', 'split': 'dev'},
         check=rule('pron.do_before_vowel', do_vowel_pairs, _pron_do_before_vowel_message)),
    dict(_M, id='pron.do_before_vowel_name', level='soft', feature='possessives', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2477, message=grammar_rules.py:2533',
         statement="Do becomes d' before a vowel-initial name (d'Eoin).",
         good={'text': "Thug mé é d'Eoin.", 'split': 'rule note (no dev pair)'},
         bad={'text': 'Thug mé é do Eoin.', 'split': 'rule note (no dev pair)'},
         check=rule('pron.do_before_vowel_name', do_vowel_name_pairs, _pron_do_before_vowel_name_message)),
    dict(_M, id='pron.possessive_elision', level='hard', feature='possessives', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:126, message=grammar_rules.py:135',
         statement="Mo / do lose the vowel before a vowel (m'athair, d'iníon).",
         good={'text': '[Irish BLiMP dev pair 257]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 257]', 'split': 'dev'},
         check=rule('pron.possessive_elision', poss_elision_pairs, poss_elision_msg)),
    dict(_M, id='pron.possessive_h_feminine', level='soft', feature='possessives', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:943, message=grammar_rules.py:957',
         statement='A woman is the context, so possessive a + vowel takes h (a hathair).',
         good={'text': '[Irish BLiMP dev pair 254]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 254]', 'split': 'dev'},
         check=rule('pron.possessive_h_feminine', poss_h_pairs, poss_h_msg)),
    dict(_M, id='pron.possessor_gender', level='soft', feature='possessives', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:2639, message=grammar_rules.py:2533',
         statement='A / óna / lena / trína + a noun, when the clause subject is sé: lenition expected; when sí: none (óna mháthair, trína feabhas). 9 of 134 testable gold.',
         good={'text': '[Irish BLiMP dev pair 260]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 260]', 'split': 'dev'},
         check=rule('pron.possessor_gender', poss_gender_pairs, _pron_possessor_gender_message)),
]
