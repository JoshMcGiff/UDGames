"""4_pronouns / prepositions: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.clause_rules import prep_pron_msg as _clause_rules_prep_pron_msg, prep_pron_pairs as _clause_rules_prep_pron_pairs
from ga_helpers.grammar_rules import BARE_PRON, VOWEL, _eclipse


# from case_rules.py:537 (verbatim except 1 RELINKED import: the pack's copy of the module)
def ag_name_pairs(s):
    out = []
    for p in s.tokens:
        w = _at(s, p.id + 1)
        if _lc(p) == "ag" and p.upos == "ADP" and w is not None and w.upos == "PROPN" and w.form.isalpha():
            import ga_helpers.morph as MO  # RELINKED (was: import morph as MO)
            kind, _init, base = MO.ortho_mutation(w.form)
            if kind == "lenition" and base[:1] in "bcdfgmpst":
                w.spelled_base = base
                out.append((p, w))
    return out

# from case_rules.py:550 (verbatim)
def ag_name_msg(s, i):
    return f"'ag' does not lenite a name: 'ag {(getattr(i[1], 'spelled_base', '') or i[1].form).capitalize()}' (Tá sí ag Cróinín), not 'ag {i[1].form}'."

# from clause_rules.py:354 (verbatim)
def prep_pron_ok(s, i):
    return i[1].mutstate[0] != "eclipsis"

# from grammar_rules.py:109 (verbatim)
INFLECT = {"ag", "ar", "as", "chuig", "de", "do", "faoi", "i", "in", "le", "ó", "roimh", "thar", "trí", "um"}

# from grammar_rules.py:113 (verbatim)
def prep_pron_pairs(s):
    out = []
    for t in s.tokens:
        n, m = _at(s, t.id + 1), _at(s, t.id + 2)
        if _lc(t) in INFLECT and t.upos == "ADP" and n is not None and _lc(n) in BARE_PRON and n.upos == "PRON" and not (m is not None and (getattr(m, "isvn", False) or _lc(m) in ("a", "d'", "do"))) and not (t.id > 1 and _lc(_at(s, t.id - 1)) in ("b'", "ba", "is", "níor")):      # ar é a scor / in é (the copula) are not a preposition + pronoun
            out.append((t, n))
    return out

# from grammar_rules.py:122 (verbatim)
def prep_pron_msg(s, i):
    return f"'{i[0].form}' + a pronoun is one inflected word, a prepositional pronoun: not '{i[0].form} {i[1].form}' (agam, ort, leis, uaim ...)."

# from grammar_rules.py:2055 (verbatim)
def ag_name_lenited_pairs(s):
    """ag Gráinne, not ag Ghráinne: ag does not lenite. Only where the unmutated form is a known word, so ag Charlie and ag Cheltenham are not touched. IDT: 0."""
    return [(p, w) for p, w in zip(s.tokens, s.tokens[1:]) if _lc(p) == "ag" and p.upos == "ADP" and w.upos == "PROPN" and getattr(w, "name_base_known", False)]

# from grammar_rules.py:2060 (verbatim)
def ag_name_lenited_msg(s, i):
    return f"'ag' does not lenite the name that follows: 'ag {i[1].form[0]}{i[1].form[2:]}' (ag Gráinne), not 'ag {i[1].form}'."

# from grammar_rules.py:2222 (verbatim)
NON_H_PREPOSITIONS = {"trí", "ag", "ar", "faoi", "ó", "roimh", "thar", "chuig", "um", "as"}          # none of these puts an h on a vowel (le and go do)

# from grammar_rules.py:2225 (verbatim)
def le_h_name_pairs(s):
    """Béidh sé le hÁine, not le Áine: le puts an h on a vowel-initial name. Only names BuNaMo knows (le Anthony is an English name). IDT: 0."""
    return [(p, w) for p, w in zip(s.tokens, s.tokens[1:]) if _lc(p) == "le" and p.upos == "ADP" and w.upos == "PROPN" and w.form.isalpha() and w.form[:1].isupper() and w.form[:1].lower() in VOWEL
            and getattr(w, "name_known", False)]

# from grammar_rules.py:2231 (verbatim)
def le_h_name_msg(s, i):
    return f"'le' puts an h before a vowel: 'le h{i[1].form}' (le hÁine, not le Áine)."

# from grammar_rules.py:2235 (verbatim)
def i_name_eclipsis_pairs(s):
    """Tá sí i mBoisnia, not i Boisnia: i eclipses a place name (b c d f g p t). IDT: 2 in 4,910 (the Latin title Fasti, one in test)."""
    return [(p, w) for p, w in zip(s.tokens, s.tokens[1:]) if _lc(p) == "i" and p.upos == "ADP" and w.upos == "PROPN" and w.form.isalpha() and len(w.form) > 2 and w.form[:1].isupper()
            and not w.form.isupper() and w.form[:1].lower() in "bcdfgpt" and w.form[1:2].lower() != "h"]

# from grammar_rules.py:2241 (verbatim)
def i_name_eclipsis_msg(s, i):
    return f"After 'i' a place name is eclipsed (urú): 'i {_eclipse(i[1].form)}' (i mBoisnia, i gCorcaigh)."

# from grammar_rules.py:2245 (verbatim)
def stray_h_name_pairs(s):
    """[Irish BLiMP dev pair 273], not trí hÁine: only le, go, na and a (her) put an h on a vowel; trí, ag, ar, faoi, ó, roimh, thar, chuig, um, as do not. Only where the h-less name is known (ó Henrik, ó Hamburg are foreign). IDT: 0."""
    return [(p, w) for p, w in zip(s.tokens, s.tokens[1:]) if _lc(p) in NON_H_PREPOSITIONS and p.upos == "ADP" and w.upos in ("PROPN", "NOUN") and getattr(w, "hname_base_known", False)]

# from grammar_rules.py:2250 (verbatim)
def stray_h_name_msg(s, i):
    return f"'{i[0].form}' does not put an h before a vowel: '{i[0].form} {i[1].form[1:]}' (only le, go, na and a (her) do)."

# from grammar_rules.py:2549 (verbatim)
LEN_PREPS = {"ar", "de", "do", "faoi", "mar", "ó", "roimh", "thar", "trí", "um"}

# from grammar_rules.py:2552 (verbatim)
def prep_name_len_pairs(s):
    """Thug sé bronntanas do Mháire, not do Máire: ar de do faoi mar ó roimh thar trí um lenite a name BuNaMo (or the supplementary list) knows. IDT 1 of 4,456 (do Foinse)."""
    out = []
    for p, w in zip(s.tokens, s.tokens[1:]):
        f = w.form
        if _lc(p) in LEN_PREPS and p.upos == "ADP" and w.upos == "PROPN" and getattr(w, "name_known", False) and f.isalpha() and f[:1].isupper() and not f.isupper() and len(f) > 2 \
                and f[:1].lower() in "bcdfgmpst" and f[1:2].lower() != "h" and not (f[:1].lower() == "s" and f[1:2].lower() in "cmpt"):
            out.append((p, w))
    return out

# from grammar_rules.py:2563 (verbatim)
def prep_name_len_msg(s, i):
    return f"'{i[0].form}' lenites the name that follows: '{i[0].form} {i[1].form[0]}h{i[1].form[1:]}' ({i[0].form} Mháire), not '{i[0].form} {i[1].form}'."

# from grammar_rules.py:2567 (verbatim)
def chuig_name_pairs(s):
    """chuig / as do not lenite a name: chuig Máire, not chuig Mháire. Only where the unlenited form is a known name. IDT 0."""
    return [(p, w) for p, w in zip(s.tokens, s.tokens[1:]) if _lc(p) in ("chuig", "as") and p.upos == "ADP" and w.upos == "PROPN" and getattr(w, "name_base_known", False)]

# from grammar_rules.py:2572 (verbatim)
def chuig_name_msg(s, i):
    return f"'{i[0].form}' does not lenite the name that follows: '{i[0].form} {i[1].form[0]}{i[1].form[2:]}', not '{i[0].form} {i[1].form}'."

# from grammar_rules.py:4483 (verbatim)
def i_prep_prep_pairs(s):
    """[Irish BLiMP dev pair 482]: 'i' needs a noun phrase; it cannot be followed by another preposition (don, den, ón, faoin...)."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "i" and _lc(b) in ("don", "den", "ón", "faoin")]

# from grammar_rules.py:4908 (verbatim)
def i_go_pairs(s):
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "i" and _lc(b) in ("go", "gur")]

# from grammar_rules.py:4489 (verbatim: inline lambda, the message of rule prep.i_prep_prep)
_prep_i_prep_prep_message = lambda s, i: f"'i {i[1].form}': 'i' must be followed by a noun phrase (i dteach, in áit), not another preposition."

# from grammar_rules.py:4913 (verbatim: inline lambda, the message of rule v2.i_go)
_v2_i_go_message = lambda s, i: f"'i {i[1].form}': 'i' needs a noun phrase (i gceart), not a particle."


_M = dict(phenomenon='4_pronouns', status="migrated")
RULES = [
    dict(_M, id='clause.prep_pronoun_no_eclipsis', level='hard', feature='prepositions', placement_confidence='low', origin='v1',
         moved_from='find=clause_rules.py:344, holds=clause_rules.py:354, message=clause_rules.py:358',
         statement='A prepositional pronoun (leis, liom ...) does not eclipse the next word.',
         good={'text': '[Irish BLiMP dev pair 385]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 385]', 'split': 'dev'},
         check=rule('clause.prep_pronoun_no_eclipsis', _clause_rules_prep_pron_pairs, _clause_rules_prep_pron_msg, holds=prep_pron_ok)),
    dict(_M, id='noun.ag_name', level='soft', feature='prepositions', placement_confidence='low', origin='v1',
         moved_from='find=case_rules.py:537, message=case_rules.py:550',
         statement='Ag does not lenite a name (ag Cróinín, not ag Chróinín).',
         good={'text': '[Irish BLiMP dev pair 186]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 186]', 'split': 'dev'},
         check=rule('noun.ag_name', ag_name_pairs, ag_name_msg)),
    dict(_M, id='noun.ag_name_lenited', level='hard', feature='prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2055, message=grammar_rules.py:2060',
         statement='Ag does not lenite a name (ag Gráinne, not ag Ghráinne).',
         good={'text': '[Irish BLiMP dev pair 187]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 187]', 'split': 'dev'},
         check=rule('noun.ag_name_lenited', ag_name_lenited_pairs, ag_name_lenited_msg)),
    dict(_M, id='noun.chuig_name_lenited', level='hard', feature='prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2567, message=grammar_rules.py:2572',
         statement='Chuig / as do not lenite a name (chuig Máire, not chuig Mháire).',
         good={'text': 'Scríobh mé chuig Máire.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Scríobh mé chuig Mháire.', 'split': 'rule note (no dev pair)'},
         check=rule('noun.chuig_name_lenited', chuig_name_pairs, chuig_name_msg)),
    dict(_M, id='noun.i_name_eclipsis', level='hard', feature='prepositions', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2235, message=grammar_rules.py:2241',
         statement='I eclipses a place name beginning with b c d f g p t (i mBoisnia).',
         good={'text': '[Irish BLiMP dev pair 274]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 274]', 'split': 'dev'},
         check=rule('noun.i_name_eclipsis', i_name_eclipsis_pairs, i_name_eclipsis_msg)),
    dict(_M, id='noun.le_h_name', level='hard', feature='prepositions', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:2225, message=grammar_rules.py:2231',
         statement='Le puts h- before a vowel-initial name (le hÁine).',
         good={'text': '[Irish BLiMP dev pair 272]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 272]', 'split': 'dev'},
         check=rule('noun.le_h_name', le_h_name_pairs, le_h_name_msg)),
    dict(_M, id='noun.prep_name_lenition', level='hard', feature='prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:2552, message=grammar_rules.py:2563',
         statement='Ar / de / do / faoi / mar / ó / roimh / thar / trí / um lenite a following name (do Phádraig).',
         good={'text': 'Thug mé é do Phádraig.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Thug mé é do Pádraig.', 'split': 'constructed on the rule note (no dev pair)'},
         check=rule('noun.prep_name_lenition', prep_name_len_pairs, prep_name_len_msg)),
    dict(_M, id='noun.stray_h_name', level='hard', feature='prepositions', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:2245, message=grammar_rules.py:2250',
         statement='Trí / ag / ar / faoi / ó / roimh / thar / chuig / um / as put no h- on a name (trí Áine).',
         good={'text': '[Irish BLiMP dev pair 273]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 273]', 'split': 'dev'},
         check=rule('noun.stray_h_name', stray_h_name_pairs, stray_h_name_msg)),
    dict(_M, id='prep.i_prep_prep', level='hard', feature='prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4483, message=grammar_rules.py:4489',
         statement='I is not followed directly by another preposition (i don).',
         good={'text': '[Irish BLiMP dev pair 482]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 482]', 'split': 'dev'},
         check=rule('prep.i_prep_prep', i_prep_prep_pairs, _prep_i_prep_prep_message)),
    dict(_M, id='pron.prep_bare_pronoun', level='hard', feature='prepositions', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:113, message=grammar_rules.py:122',
         statement='An inflecting preposition + a pronoun is one prepositional-pronoun word (agam, ort).',
         good={'text': 'Tá airgead agam.', 'split': 'rule note (no dev pair)'},
         bad={'text': 'Tá airgead ag mé.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('pron.prep_bare_pronoun', prep_pron_pairs, prep_pron_msg)),
    dict(_M, id='v2.i_go', level='hard', feature='prepositions', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4908, message=grammar_rules.py:4913',
         statement='I needs a noun phrase (i gceart), not a particle such as go.',
         good={'text': 'Rinne sé i gceart é.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Rinne sé i go maith é.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.i_go', i_go_pairs, _v2_i_go_message)),
]
