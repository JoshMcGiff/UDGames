"""2_nouns_cases / adjective_agreement_plural: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
import re as _re
from ga_helpers.case_rules import LENITABLE, NONATTRIB, NUMERALS, _at, _attributive, _base, _gender, _lc, _mut
from ga_helpers.grammar_rules import _lenite, _na_valid


# from case_rules.py:124 (verbatim)
def adj_number_pairs(s):
    out = []
    for n in s.tokens:
        a = _attributive(s, n)
        if a is None or not getattr(n, "nslots", None):
            continue
        ns, asl = n.nslots, a.adjslots
        nsg = ns <= {"sgNom", "sgGen"} and "sgNom" in ns
        npl = (ns <= {"plNom", "plGen"} and "plNom" in ns) or (_lc(_at(s, n.id - 1)) == "na" and "plNom" in ns and "sgNom" not in ns)      # na cleití: sgGen is also possible, but IDT has 0 of 36 with a singular adjective
        asg = all(x.startswith("sg") for x in asl)
        apl = all(x.startswith("pl") for x in asl)
        p = _at(s, n.id - 1)
        pp = _at(s, n.id - 2)
        if p is not None and p.upos == "DET" and pp is not None and _lc(pp) == "agus":
            after = _at(s, a.id + 1)
            if after is None or after.form in (".", ",", ";", "?", "!", ":"):
                continue                                         # agus na páistí tinn: the textbook's agus + noun + predicate; a predicate adjective takes no plural form
        if _lc(p) in NUMERALS or (p is not None and p.upos == "NUM"):
            continue                                             # dhá chill leictreacha: a singular noun with a plural adjective is correct after a numeral
        if nsg and apl:
            out.append((n, a, "singular noun + plural adjective"))
        elif npl and asg:
            out.append((n, a, "plural noun + singular adjective"))
        elif (nsg and asg) or (npl and apl):
            out.append((n, a, "agree"))
        b = _at(s, a.id + 1)                                     # teidil ghearr mhíshásúla: a second adjective in the same phrase agrees too
        while b is not None and b.upos == "ADJ" and getattr(b, "adjslots", None) and b.deprel.split(":")[0] in ("amod", "conj") and b.head in (n.id, a.id) and not getattr(b, "isva", False):
            bsl = b.adjslots
            bsg, bpl = all(x.startswith("sg") for x in bsl), all(x.startswith("pl") for x in bsl)
            if nsg and bpl:
                out.append((n, b, "singular noun + plural adjective"))
            elif npl and bsg:
                out.append((n, b, "plural noun + singular adjective"))
            b = _at(s, b.id + 1)
    return out

# from case_rules.py:161 (verbatim)
def adj_number_ok(s, i):
    return i[2] == "agree"

# from case_rules.py:165 (verbatim)
def adj_number_msg(s, i):
    n, a, kind = i
    if kind.startswith("singular"):
        return f"'{n.form}' is singular, so its adjective is singular: '{a.form}' is a plural form (an léacht leadránach, not leadránacha)."
    return f"'{n.form}' is plural, so its adjective is plural (-a / -e): '{a.form}' is a singular form (tithe beaga, not tithe beag)."

# from case_rules.py:396 (verbatim)
def _slender_end(w):
    w = w.lower()
    i = len(w)
    while i > 0 and w[i - 1] not in "aeiouáéíóú":
        i -= 1
    if i == len(w):
        return "vowel"
    return "slender" if i > 0 and w[i - 1] in "eiéí" else "broad"

# from case_rules.py:406 (verbatim)
def adj_plural_lenition_pairs(s):
    out = []
    for n in s.tokens:
        a = _attributive(s, n, need_slots=False)
        if a is None or not getattr(n, "nslots", None):
            continue
        sl = n.nslots
        after_na = _lc(_at(s, n.id - 1)) == "na"
        plural = "plNom" in sl and (not (sl & {"sgNom", "sgGen"}) or (after_na and _gender(n) == "masc" and "sgNom" not in sl))      # fir / báid after na: a masculine noun after na is plural
        if not plural or (a.adjslots and not any(x.startswith("pl") for x in a.adjslots)):
            continue
        end = _slender_end(n.form)
        if not _mut(a) or _mut(a)[1] not in LENITABLE or (end == "slender" and _mut(a)[1] in "dts"):
            continue                                             # slender noun: d t s may be blocked by the dental rule, so only b c f g m p are expected lenited; otherwise any lenitable initial must be unlenited
        out.append((n, a, end))
    return out

# from case_rules.py:424 (verbatim)
def adj_plural_lenition_ok(s, i):
    n, a, end = i
    return _mut(a)[0] == "lenition" if end == "slender" else _mut(a)[0] == "none"

# from case_rules.py:429 (verbatim)
def adj_plural_lenition_msg(s, i):
    n, a, end = i
    if end == "slender":
        return f"A plural noun that ends in a slender consonant ('{n.form}') lenites its adjective: fir mhóra, báid mhaithe."
    return f"A plural noun that does not end in a slender consonant ('{n.form}') does not lenite its adjective (tithe beaga, na fabraicí briosca)."

# from case_rules.py:683 (verbatim)
def weak_eclipsis_pairs(s):
    out = []
    for n in s.tokens:
        a = _at(s, n.id + 1)
        if (n.upos == "NOUN" and a is not None and a.upos == "ADJ" and a.deprel.split(":")[0] not in NONATTRIB and getattr(n, "nslots", None) and "plNom" in n.nslots
                and "sgNom" not in n.nslots and _slender_end(n.form) == "vowel" and _mut(a) and _mut(a)[0] == "eclipsis"):
            out.append((n, a))
    return out

# from case_rules.py:693 (verbatim)
def weak_eclipsis_msg(s, i):
    return f"An adjective after a plural that ends in a vowel ('{i[0].form}') is not eclipsed (na líníochtaí earráideacha, not n-earráideacha)."

# from case_rules.py:716 (verbatim)
def plural_mutation_pairs(s):
    """A plural that ends in a vowel (na fabraicí, na sléibhte) is followed by an UNMUTATED adjective; a parser may tag that adjective as a noun (bhriosca, mhórga)."""
    out = []
    for n in s.tokens:
        w = _at(s, n.id + 1)
        if (n.upos == "NOUN" and w is not None and w.upos == "NOUN" and _mut(w) and getattr(n, "nslots", None) and not getattr(n, "isvn", False)
                and "plNom" in n.nslots and "sgNom" not in n.nslots and _slender_end(n.form) == "vowel" and _mut(w)[0] in ("lenition", "eclipsis")
                and w.form.replace("-", "").isalpha() and not w.form[:1].isupper() and (_mut(w)[1] in LENITABLE or _mut(w)[1] == "V")):      # a capital: a name (Chontae Chiarraí, Bhaile Átha Cliath) in the genitive
            out.append((n, w))
    return out

# from case_rules.py:728 (verbatim)
def plural_mutation_msg(s, i):
    return f"A plural that ends in a vowel ('{i[0].form}') is followed by an unmutated adjective: '{_base(i[1])}' (na fabraicí briosca, na sléibhte mórga)."

# from case_rules.py:732 (verbatim)
def invented_adj_pairs(s):
    out = []
    for a in s.tokens:
        w = a.form.lower()
        if a.upos == "ADJ" and w.isalpha() and len(w) > 5 and getattr(a, "bnm_unknown", False):
            for suf in ("acha", "cha"):
                if w.endswith(suf) and w[:-len(suf)] in getattr(a, "adj_bases", ()):
                    out.append((a, w[:-len(suf)]))
                    break
    return out

# from case_rules.py:744 (verbatim)
def invented_adj_msg(s, i):
    return f"'{i[0].form}' is not a word: it looks like the adjective '{i[1]}' + a plural ending, but '{i[1]}' is invariable (na puimcíní blasta)."

# from grammar_rules.py:2106 (verbatim)
NUMBER_WORDS = {"dhá", "trí", "ceithre", "cúig", "sé", "seacht", "ocht", "naoi", "deich"}

# from grammar_rules.py:2107 (verbatim)
INVARIABLE_ADJ = {"bainteach"}                                                       # sheirbhísí bainteach le: invariable before le

# from grammar_rules.py:2160 (verbatim)
def adj_plural_agree_pairs(s):
    """[Irish BLiMP dev pair 201], not lonrach: a weak plural noun (no singular reading) takes the plural adjective. Not after a numeral (dhá chill leictreacha), and bainteach is invariable before le. IDT: 4 in 4,456 train+dev (na ngunnaí mór ...), 1 in test."""
    out = []
    T = s.tokens
    for i, n in enumerate(T[:-1]):
        a = T[i + 1]
        if n.upos != "NOUN" or a.upos != "ADJ" or a.deprel.split(":")[0] != "amod" or getattr(a, "isva", False) or _lc(a) in INVARIABLE_ADJ:
            continue
        tsl, asl = set(getattr(n, "nslots", ()) or ()), set(getattr(a, "adjslots", ()) or ())
        prev = T[i - 1] if i > 0 else None
        if prev is not None and (prev.upos == "NUM" or _lc(prev) in NUMBER_WORDS):
            continue
        if tsl and tsl <= {"plNom", "plGen"} and asl and all(x.startswith("sg") for x in asl):
            out.append((n, a))
    return out

# from grammar_rules.py:2177 (verbatim)
def adj_plural_agree_msg(s, i):
    return f"'{i[0].form}' is plural, so the adjective is plural too: '{i[0].form} ...' (na réaltraí lonracha, not lonrach); '{i[1].form}' is the singular form."

# from grammar_rules.py:2181 (verbatim)
def adj_weak_plural_mutated_pairs(s):
    """na sléibhte móra, not mhóra: a weak plural (it ends in a vowel) does not lenite or eclipse its adjective. Only where the adjective's UNMUTATED form is a known word (thuasluaite is a word with its th). IDT: 0."""
    out = []
    T = s.tokens
    for i, n in enumerate(T[:-1]):
        a = T[i + 1]
        if n.upos != "NOUN" or a.upos != "ADJ" or a.deprel.split(":")[0] != "amod" or not a.form.isalpha():
            continue
        tsl = set(getattr(n, "nslots", ()) or ())
        if a.form.lower().startswith(("thuas", "thíos", "thiar", "thoir", "thuaidh", "theas")):
            continue                                            # thuasluaite: the th belongs to the word (thuas + luaite), it is not a lenition
        if tsl and tsl <= {"plNom", "plGen"} and n.form[-1:].lower() in "aeiouáéíóú" and a.mutstate and a.mutstate[0] in ("lenition", "eclipsis") and getattr(a, "mut_base_known", False):
            out.append((n, a))
    return out

# from grammar_rules.py:2197 (verbatim)
def adj_weak_plural_mutated_msg(s, i):
    return f"'{i[0].form}' is a plural that ends in a vowel, so its adjective is not mutated: '{getattr(i[1], 'mut_base', i[1].form)}' (na sléibhte móra)."

# from grammar_rules.py:2201 (verbatim)
def adj_slender_plural_unlenited_pairs(s):
    """[Irish BLiMP dev pair 202], not blasta: a plural that ends in a slender consonant lenites its adjective (na fir mhóra). After na, so that the masculine singular genitive is excluded. IDT: see the audit."""
    out = []
    T = s.tokens
    for i, n in enumerate(T[:-1]):
        a = T[i + 1]
        if i == 0 or _lc(T[i - 1]) != "na" or n.upos != "NOUN" or a.upos != "ADJ" or a.deprel.split(":")[0] != "amod" or getattr(a, "isva", False) or not a.form.isalpha():
            continue
        w, c0 = n.form.lower(), a.form.lower()[:1]
        if (_na_valid(n) == {"plNom"} and _re.search(r"[eiéí][^aeiouáéíóú]+$", w) and c0 in "bcdfgmpt" and a.mutstate and a.mutstate[0] == "none"
                and not (w[-1:] in "dntls" and c0 in "dt")):
            out.append((n, a))
    return out

# from grammar_rules.py:2216 (verbatim)
def adj_slender_plural_unlenited_msg(s, i):
    return f"'{i[0].form}' is a plural that ends in a slender consonant, so its adjective is lenited: '{i[0].form} {_lenite(i[1].form)}' (na fir mhóra)."


_M = dict(phenomenon='2_nouns_cases', status="migrated")
RULES = [
    dict(_M, id='noun.adj_number', level='soft', feature='adjective_agreement_plural', placement_confidence='medium', origin='v1',
         moved_from='find=case_rules.py:124, holds=case_rules.py:161, message=case_rules.py:165',
         statement='A singular noun takes a singular adjective, a plural noun a plural one.',
         good={'text': '[Irish BLiMP dev pair 183]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 183]', 'split': 'dev'},
         check=rule('noun.adj_number', adj_number_pairs, adj_number_msg, holds=adj_number_ok)),
    dict(_M, id='noun.adj_plural_agree', level='hard', feature='adjective_agreement_plural', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:2160, message=grammar_rules.py:2177',
         statement='A weak plural takes a plural adjective.',
         good={'text': '[Irish BLiMP dev pair 183]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 183]', 'split': 'dev'},
         check=rule('noun.adj_plural_agree', adj_plural_agree_pairs, adj_plural_agree_msg)),
    dict(_M, id='noun.adj_plural_lenition', level='soft', feature='adjective_agreement_plural', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:406, holds=case_rules.py:424, message=case_rules.py:429',
         statement='A plural noun ending in a slender consonant lenites its adjective (fir mhóra, báid mhaithe); other plurals do not.',
         good={'text': '[Irish BLiMP dev pair 202]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 202]', 'split': 'dev'},
         check=rule('noun.adj_plural_lenition', adj_plural_lenition_pairs, adj_plural_lenition_msg, holds=adj_plural_lenition_ok)),
    dict(_M, id='noun.adj_slender_plural_unlenited', level='hard', feature='adjective_agreement_plural', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2201, message=grammar_rules.py:2216',
         statement='Na + a plural ending in a slender consonant lenites the adjective.',
         good={'text': '[Irish BLiMP dev pair 202]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 202]', 'split': 'dev'},
         check=rule('noun.adj_slender_plural_unlenited', adj_slender_plural_unlenited_pairs, adj_slender_plural_unlenited_msg)),
    dict(_M, id='noun.adj_weak_plural_mutated', level='hard', feature='adjective_agreement_plural', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2181, message=grammar_rules.py:2197',
         statement='An adjective after a weak plural ending in a vowel is neither lenited nor eclipsed.',
         good={'text': '[Irish BLiMP dev pair 205]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 205]', 'split': 'dev'},
         check=rule('noun.adj_weak_plural_mutated', adj_weak_plural_mutated_pairs, adj_weak_plural_mutated_msg)),
    dict(_M, id='noun.invented_adj', level='hard', feature='adjective_agreement_plural', placement_confidence='medium', origin='v1',
         moved_from='find=case_rules.py:732, message=case_rules.py:744',
         statement='An invariable adjective takes no plural ending (blasta, not blastacha).',
         good={'text': '[Irish BLiMP dev pair 207]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 207]', 'split': 'dev'},
         check=rule('noun.invented_adj', invented_adj_pairs, invented_adj_msg)),
    dict(_M, id='noun.plural_mutation', level='soft', feature='adjective_agreement_plural', placement_confidence='high', origin='v1',
         moved_from='find=case_rules.py:716, message=case_rules.py:728',
         statement='A word right after a plural ending in a vowel is neither lenited nor eclipsed.',
         good={'text': '[Irish BLiMP dev pair 204]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 204]', 'split': 'dev'},
         check=rule('noun.plural_mutation', plural_mutation_pairs, plural_mutation_msg)),
    dict(_M, id='noun.weak_plural_eclipsis', level='soft', feature='adjective_agreement_plural', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:683, message=case_rules.py:693',
         statement='An adjective after a plural ending in a vowel is not eclipsed (na tithe beaga).',
         good={'text': 'Tá na tithe beaga ar an mbóthar.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Tá na tithe mbeaga ar an mbóthar.', 'split': 'constructed on the rule note (no dev pair)'},
         no_example='no sentence found that this rule flags: it needs an eclipsed attributive adjective tagged ADJ after a vowel-final plural, but the parser tags such words NOUN (nmod), which noun.plural_mutation covers; it fires on no dev or IDT sentence',
         check=rule('noun.weak_plural_eclipsis', weak_eclipsis_pairs, weak_eclipsis_msg)),
]
