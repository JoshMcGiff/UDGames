"""8_clause_structure_word_order / adverbial_clauses: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from ga_helpers import rule
from ga_helpers.case_rules import _at, _lc
from ga_helpers.clause_rules import causal_pairs
from ga_helpers.grammar_rules import _LENITED_START, _fin, _is_bi, _tenses


# from clause_rules.py:204 (verbatim)
def causal_ok(s, i):
    nxt = i[1]
    return not (nxt.upos == "VERB" and getattr(nxt, "vslots", None))

# from clause_rules.py:209 (verbatim)
def causal_msg(s, i):
    return f"'{i[0].form}' introduces a clause with go / gur / nach / nár: '{i[0].form} go {i[1].form}' (not '{i[0].form} {i[1].form}')."

# from grammar_rules.py:1274 (verbatim)
def nuair_a_pairs(s):
    """Nuair thagann sé: nuair is followed by a (nuair a thagann). IDT: the exceptions are nuair atá (a relative form of tá) and about 1 typo."""
    return [(t, n) for t in s.tokens for n in [_at(s, t.id + 1)] if _lc(t) == "nuair" and n is not None and n.upos == "VERB" and _fin(n) and not _is_bi(n) and _lc(n) not in ("atá", "ata") and n.form.isalpha()]

# from grammar_rules.py:1279 (verbatim)
def nuair_a_msg(s, i):
    return f"'nuair' is followed by the relative a: 'nuair a {i[1].form}' (Nuair a thagann sé)."

# from grammar_rules.py:1283 (verbatim)
def da_future_pairs(s):
    """Dá dtiocfaidh sé: dá takes the conditional or the past subjunctive, never the future or the present. IDT: 0."""
    out = []
    for t in s.tokens:
        n = _at(s, t.id + 1)
        if _lc(t) == "dá" and t.upos in ("SCONJ", "PART") and n is not None and n.upos == "VERB" and getattr(n, "vslots", None):
            ts = _tenses(n)
            if ts and ts <= {"Fut", "Pres", "PresCont"} and not ts & {"Cond", "Past", "PastCont", "Subj"}:
                out.append((t, n))
    return out

# from grammar_rules.py:1295 (verbatim)
def da_future_msg(s, i):
    return f"'dá' ('if') takes the conditional (Dá dtiocfadh sé), not the future '{i[1].form}'."

# from grammar_rules.py:1454 (verbatim)
SUB_EARLIER = {"go", "gur", "nach", "nár", "a", "má", "dá", "mura", "muna", "nuair", "ó", "sula", "cé", "mar", "ionas", "óir", "ós", "os", "toisc", "cén", "cad", "céard", "cá", "cathain", "cár", "ina", "inar", "lena", "dar", "is"}

# from grammar_rules.py:1475 (verbatim)
def agus_orphan_pairs(s):
    """Bhí mé tuirseach, agus go raibh ...: agus + go / nach / nár / gur coordinates a subordinate clause, so an earlier one must exist. IDT: about 1 of 4,456 (a relative clause tagged as a preposition)."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-2]):
        if _lc(t) == "agus" and i > 0 and _lc(T[i + 1]) in ("go", "nár", "nach", "gur"):
            n2 = T[i + 2]
            if not (n2.upos == "VERB" or (n2.upos == "ADJ" and _lc(T[i + 1]) in ("nár", "nach"))):
                continue                                        # go minic, go háirithe: adverbs
            if any((_lc(x) in SUB_EARLIER and x.upos in ("PART", "SCONJ", "PRON", "ADV", "AUX")) or _lc(x) == "chomh" for x in T[:i]):
                continue
            out.append((t, T[i + 1]))
    return out

# from grammar_rules.py:1490 (verbatim)
def agus_orphan_msg(s, i):
    return f"'agus {i[1].form} ...' needs an earlier '{i[1].form}' clause to coordinate with; here a main clause comes before: use a connecting verb or a concessive (bíodh is go ...)."

# from grammar_rules.py:3795 (verbatim)
def toisc_ni_pairs(s):
    """toisc ní ... : toisc is followed by 'nach' / 'nár' for a negative clause, not 'ní' / 'níor'."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "toisc" and _lc(b) in ("ní", "níor")]

# from grammar_rules.py:3804 (verbatim)
def suil_is_go_pairs(s):
    """ag súil is go ... : after 'ag' it is 'ag súil go'; bare adverbial 'súil is go' (hoping that) is fine, so 'ag' must precede."""
    T = s.tokens
    return [(a, b) for p, a, b, c in zip(T, T[1:], T[2:], T[3:]) if _lc(p) == "ag" and _lc(a) == "súil" and _lc(b) == "is" and _lc(c) == "go"]

# from grammar_rules.py:3899 (verbatim)
def gan_ann_ach_pairs(s):
    """[Irish BLiMP dev pair 437] : 'ann' does not stand between gan and ach; it comes after the noun (gan ach duine ann), while other prepositional pronouns do come first (gan uirthi ach ...)."""
    T = s.tokens
    return [(a, b) for a, b, c in zip(T, T[1:], T[2:]) if _lc(a) == "gan" and _lc(b) == "ann" and _lc(c) == "ach"]

# from grammar_rules.py:4035 (verbatim)
def nuair_no_particle_pairs(s):
    """nuair d'fhill mé / nuair bhí sé: nuair takes the particle a (nuair a d'fhill mé; nuair a bhí sé)."""
    T = s.tokens
    return [(a, b) for a, b in zip(T, T[1:]) if _lc(a) == "nuair" and ((b.upos == "VERB" and _fin(b) and _LENITED_START.match(b.form)) or _lc(b).startswith("d'"))]

# from grammar_rules.py:4761 (verbatim)
def sula_tense_pairs(s):
    """sula + non-past; sular + past. 'sula' is for present / future / conditional, 'sular' for the past."""
    T = s.tokens
    out = []
    for a, b in zip(T, T[1:]):
        if b.upos not in ("VERB", "NOUN") or not b.form.isalpha():
            continue
        sl = set(getattr(b, "vslots", ()) or ()) or set(getattr(b, "vslots_any", ()) or ())
        if not sl or getattr(b, "isvn", False):
            continue
        if getattr(b, "mutstate", None) and b.mutstate[0] == "eclipsis":
            continue
        if _lc(a) == "sula" and all(x.startswith(("Past", "Imper")) for x in sl) and any(x.startswith("Past") for x in sl):
            out.append((a, b))
        if _lc(a) == "sular" and not any(x.startswith("Past") for x in sl):
            out.append((a, b))
    return out

# from grammar_rules.py:4783 (verbatim)
def comma_is_go_pairs(s):
    T = s.tokens
    return [(b, c) for a, b, c in zip(T, T[1:], T[2:]) if a.upos == "PUNCT" and _lc(b) == "is" and _lc(c) == "go"]

# from grammar_rules.py:3801 (verbatim: inline lambda, the message of rule clause.toisc_ni)
_clause_toisc_ni_message = lambda s, i: f"After 'toisc' a negative clause takes 'nach' / 'nár', not '{i[1].form}' (toisc nach ndearna sí aon obair)."

# from grammar_rules.py:3810 (verbatim: inline lambda, the message of rule clause.suil_is_go)
_clause_suil_is_go_message = lambda s, i: "'súil is go' is not used: ag súil go bhfeicfinn é."

# from grammar_rules.py:3905 (verbatim: inline lambda, the message of rule clause.gan_ann_ach)
_clause_gan_ann_ach_message = lambda s, i: "'gan ann ach X' is not used: put 'ann' after the noun (gan ach duine ann)."

# from grammar_rules.py:4041 (verbatim: inline lambda, the message of rule clause.nuair_no_particle)
_clause_nuair_no_particle_message = lambda s, i: f"'nuair {i[1].form}': nuair takes the particle a: 'nuair a {i[1].form}'."

# from grammar_rules.py:4780 (verbatim: inline lambda, the message of rule v2.sula_sular)
_v2_sula_sular_message = lambda s, i: f"'{i[0].form} {i[1].form}': 'sula' goes with a present / future / conditional verb; 'sular' with a past verb."

# from grammar_rules.py:4788 (verbatim: inline lambda, the message of rule v2.comma_is_go)
_v2_comma_is_go_message = lambda s, i: "', is go': 'is go' needs a word before it (bíodh is go, ionann is, cé is go)."


_M = dict(phenomenon='8_clause_structure_word_order', status="migrated")
RULES = [
    dict(_M, id='clause.agus_orphan_subordinate', level='hard', feature='adverbial_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1475, message=grammar_rules.py:1490',
         statement='Agus + go / nach / nár / gur + a verb (or an adjective after nár / nach) with no earlier subordinate clause.',
         good={'text': '[Irish BLiMP dev pair 434]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 434]', 'split': 'dev'},
         check=rule('clause.agus_orphan_subordinate', agus_orphan_pairs, agus_orphan_msg)),
    dict(_M, id='clause.causal_go', level='hard', feature='adverbial_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:192, holds=clause_rules.py:204, message=clause_rules.py:209',
         statement='Toisc / de bharr / ó tharla / os rud é + go / gur / nach / nár, not a bare verb.',
         good={'text': '[Irish BLiMP dev pair 424]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 424]', 'split': 'dev'},
         check=rule('clause.causal_go', causal_pairs, causal_msg, holds=causal_ok)),
    dict(_M, id='clause.da_future', level='hard', feature='adverbial_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1283, message=grammar_rules.py:1295',
         statement='Dá takes the conditional (dá dtiocfadh), not a future or present form.',
         good={'text': 'Dá dtiocfadh sé, bheinn sásta.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Dá dtiocfaidh sé, bheinn sásta.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.da_future', da_future_pairs, da_future_msg)),
    dict(_M, id='clause.gan_ann_ach', level='hard', feature='adverbial_clauses', placement_confidence='high', origin='v1',
         moved_from='find=grammar_rules.py:3899, message=grammar_rules.py:3905',
         statement='The idiom is gan ach X ann, not gan ann ach X.',
         good={'text': '[Irish BLiMP dev pair 437]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 437]', 'split': 'dev'},
         check=rule('clause.gan_ann_ach', gan_ann_ach_pairs, _clause_gan_ann_ach_message)),
    dict(_M, id='clause.nuair_needs_a', level='hard', feature='adverbial_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1274, message=grammar_rules.py:1279',
         statement='Nuair takes the particle a before a finite verb (nuair a thagann).',
         good={'text': 'Bím sásta nuair a thagann sé.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Bím sásta nuair thagann sé.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.nuair_needs_a', nuair_a_pairs, nuair_a_msg)),
    dict(_M, id='clause.nuair_no_particle', level='hard', feature='adverbial_clauses', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:4035, message=grammar_rules.py:4041',
         statement="Nuair + verb with no particle a (nuair d'fhill mé -> nuair a d'fhill mé).",
         good={'text': "nuair a d'fhill mé", 'split': 'rule note (no dev pair)'},
         bad={'text': "nuair d'fhill mé", 'split': 'rule note (no dev pair)'},
         check=rule('clause.nuair_no_particle', nuair_no_particle_pairs, _clause_nuair_no_particle_message)),
    dict(_M, id='clause.suil_is_go', level='hard', feature='adverbial_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3804, message=grammar_rules.py:3810',
         statement='Ag súil is go (bare súil is go is fine).',
         good={'text': '[Irish BLiMP dev pair 398]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 398]', 'split': 'dev'},
         check=rule('clause.suil_is_go', suil_is_go_pairs, _clause_suil_is_go_message)),
    dict(_M, id='clause.toisc_ni', level='hard', feature='adverbial_clauses', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:3795, message=grammar_rules.py:3801',
         statement='Toisc + ní / níor (should be nach / nár).',
         good={'text': '[Irish BLiMP dev pair 705]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 705]', 'split': 'dev'},
         check=rule('clause.toisc_ni', toisc_ni_pairs, _clause_toisc_ni_message)),
    dict(_M, id='v2.comma_is_go', level='hard', feature='adverbial_clauses', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4783, message=grammar_rules.py:4788',
         statement='Is go needs a word before it (bíodh is go, ionann is, cé is go).',
         good={'text': 'Tháinig sé, bíodh is go raibh an lá fuar.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Tháinig sé, is go raibh an lá fuar.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.comma_is_go', comma_is_go_pairs, _v2_comma_is_go_message)),
    dict(_M, id='v2.sula_sular', level='hard', feature='adverbial_clauses', placement_confidence='low', origin='v2',
         moved_from='find=grammar_rules.py:4761, message=grammar_rules.py:4780',
         statement='Sula goes with a present / future / conditional verb, sular with a past verb.',
         good={'text': 'Ith do dhinnéar sula n-imíonn tú.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Ith do dhinnéar sular imíonn tú.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('v2.sula_sular', sula_tense_pairs, _v2_sula_sular_message)),
]
