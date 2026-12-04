"""8_clause_structure_word_order / word_order: procedural rules (Python). Moved VERBATIM from the original Irish rule bank (provenance above each block;
RELINKED marks an import pointed at the pack's own copy); shared code is imported from helpers/<source module>.py.
Each rule is evaluated exactly like rulebank.evaluate (ga_helpers.rule). Maintained by hand: see langs/ga/README.md."""
from __future__ import annotations
from ga_helpers import rule
from ga_helpers.case_rules import _lc
from ga_helpers.clause_rules import reltemp_pairs, temporal_pairs, two_finite_pairs
from ga_helpers.grammar_rules import BI_ANALYTIC, _fin, _is_finite_verbish, _noun_tagged_finite, _verb_after
from ga_helpers.rulebank import _vocative, finite, wh_subject


# from clause_rules.py:166 (verbatim)
def temporal_ok(s, i):
    return i[2]

# from clause_rules.py:170 (verbatim)
def temporal_msg(s, i):
    return f"A style hint, not an error: place usually comes before time ('rithfidh mé ann anois'); '{i[1].form}' before the place is less usual but fine."

# from clause_rules.py:187 (verbatim)
def reltemp_msg(s, i):
    return f"In a relative clause a time adverb ('{i[1].form}') follows the verb: 'an duine a fheicim anois', not 'an duine anois a fheicim'."

# from clause_rules.py:307 (verbatim)
def two_finite_msg(s, i):
    return f"Two finite verbs in a row ('{i[0].form} {i[1].form}'): the second needs go / nach / a (Sílim go labhraíonn Liam Gaeilge)."

# from grammar_rules.py:1308 (verbatim)
def nominal_verb_pairs(s):
    """Seán d'ól bainne / Seán tá anseo / Mé chonaic Seán / agus Úna d'ith arán: Irish main clauses are verb-first; a name or pronoun directly before the finite verb (with no a, no comma)
    is wrong. IDT: 3 + 2, all a relative a / atá tagged as a pronoun or a speaker label in capitals (exempt)."""
    out = []
    T = s.tokens
    for i, t in enumerate(T):
        if not (i == 0 or _lc(T[i - 1]) in ("agus", "ach", "nó") or (T[i - 1].form == "," and not (i > 1 and _lc(T[i - 2]) == "a"))):
            continue                                            # after a comma too (Inné, mé bhí i Sligeach); a vocative (A Sheáin, ...) is exempt
        if not ((t.upos == "PROPN" and not t.form.isupper() and t.form.isalpha()) or (t.upos == "PRON" and _lc(t) in ("mé", "tú", "muid", "sibh"))):
            continue
        j = i + 1
        while j < len(T) and T[j].upos == "PROPN" and T[j].form.isalpha():
            j += 1                                              # Seán Ó Conaill
        v = T[j] if j < len(T) else None
        if v is not None and _lc(v) in ("d'", "d’") and j + 1 < len(T):
            v = T[j + 1]
        if (v is not None and v.upos == "VERB" and (_fin(v) or getattr(v, "vslots", None)) and not getattr(v, "isva", False) and _lc(v) not in ("atá", "ata") and v.lemma.lower() != "is"
                and v.feats.get("Mood") != "Imp" and _lc(t) not in ("a", "ar", "ina")):
            out.append((t, v))
        elif v is not None and v.upos == "NOUN" and v.form.islower() and _noun_tagged_finite(v) and _lc(t) not in ("a", "ar", "ina"):
            out.append((t, v))                                  # Máire léann leabhar: the parser tags léann, ól as nouns
    return out

# from grammar_rules.py:1332 (verbatim)
def nominal_verb_msg(s, i):
    return f"The verb comes first in an Irish clause: '{i[1].form} {i[0].form} ...', not '{i[0].form} {i[1].form}' (D'ól Seán bainne; Tá Seán anseo; Chonaic mé Seán)."

# from grammar_rules.py:1336 (verbatim)
def particle_np_verb_pairs(s):
    """Ní Seán ólann bainne / Nach Seán ólann: after ní, níor, nach, nár the verb comes next (Ní ólann Seán bainne). IDT: 0."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-2]):
        if _lc(t) in ("ní", "níor", "nach", "nár"):
            n1, n2 = T[i + 1], T[i + 2]
            if n1.upos in ("PROPN", "PRON") and _lc(n1) not in ("é", "í", "iad", "ea") and not _lc(n1).startswith("h") and n1.form.isalpha() and ((n2.upos == "VERB" and _fin(n2) and n2.lemma.lower() != "is" and not getattr(n2, "isva", False) and not _lc(n2).startswith(("atá", "ata"))) or (n2.upos == "NOUN" and n2.form.islower() and _noun_tagged_finite(n2))):      # Níor Seán ól bainne: ól tagged as a noun
                out.append((t, n1, n2))
    return out

# from grammar_rules.py:1348 (verbatim)
def particle_np_verb_msg(s, i):
    return f"After '{i[0].form}' the verb comes next: '{i[0].form} {i[2].form} {i[1].form} ...' (Ní ólann Seán bainne); a focus needs ní hé Seán a ólann."

# from grammar_rules.py:1414 (verbatim)
def an_name_verb_pairs(s):
    """An Seán ólann bainne?: after an a name needs the verb to be preceded by a / an é: An é Seán a ólann ...? IDT: 0 sentences start An + name + verb."""
    T = s.tokens
    if len(T) > 2 and _lc(T[0]) == "an" and T[1].upos == "PROPN" and T[1].form.isalpha() and not T[1].form.isupper() and T[2].upos == "VERB" and _fin(T[2]) and T[2].lemma.lower() != "is":
        return [(T[0], T[1], T[2])]
    return []

# from grammar_rules.py:1422 (verbatim)
def an_name_verb_msg(s, i):
    return f"After 'an' the verb comes next ('An ólann {i[1].form} ...?'); with the name first you need a pronoun and a: 'An é {i[1].form} a {i[2].form} ...?'."

# from grammar_rules.py:1458 (verbatim)
def object_after_pp_pairs(s):
    """[Irish BLiMP dev pair 455], not [Irish BLiMP dev pair 455]: a bare object comes before the prepositional phrase (verb, subject, object, adverbial). IDT: 0."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-4]):
        if _fin(t) and _lc(t) not in BI_ANALYTIC:
            sj, a, b, c = T[i + 1], T[i + 2], T[i + 3], T[i + 4]
            if (sj.upos in ("PRON", "PROPN") and a.upos == "ADP" and b.upos == "PROPN" and c.upos == "NOUN" and c.form.islower() and c.form.isalpha()
                    and not getattr(c, "isvn", False) and _lc(a) not in ("de", "ó") and not any(x.upos == "DET" for x in (b, c))):
                out.append((t, a, c))
    return out

# from grammar_rules.py:1471 (verbatim)
def object_after_pp_msg(s, i):
    return f"The object comes before the prepositional phrase: '{i[0].form} ... {i[2].form} {i[1].form} ...' (Cheannaigh siad carr i gConamara anuraidh)."

# from grammar_rules.py:1629 (verbatim)
COUNTED_UNITS = {"bliana", "bliain", "mhí", "mí", "seachtaine", "lá", "laethanta", "nóiméad", "nóiméid", "uair", "uaire", "euro", "punt", "pingin", "pingine", "troigh", "míle", "cent", "ceann", "duine"}      # sé = six

# from grammar_rules.py:1630 (verbatim)
REPORTING = {"dúirt", "deir", "arsa", "ar", "dúradh", "ars"}

# from grammar_rules.py:1652 (verbatim)
def pron3_verb_pairs(s):
    """Sé chuir litir / Sí d'ól bainne: a clause starting with sé, sí or siad is verb-first (D'ól sí bainne); with a focus it needs a (Sé a chuir litir). IDT: 0 of 4,456."""
    out = []
    T = s.tokens
    for i, t in enumerate(T):
        if (i == 0 or _lc(T[i - 1]) in ("agus", "ach", "nó") or T[i - 1].form == ",") and _lc(t) in ("sé", "sí", "siad") and _is_finite_verbish(_verb_after(T, i + 1)):
            out.append((t, _verb_after(T, i + 1)))
    return out

# from grammar_rules.py:1662 (verbatim)
def pron3_verb_msg(s, i):
    return f"The verb comes first in an Irish clause: '{i[1].form} {i[0].form} ...', not '{i[0].form} {i[1].form}' (D'ól sí bainne); a focus would need a: '{i[0].form} a {i[1].form}'."

# from grammar_rules.py:1666 (verbatim)
def adjacent_subject_pairs(s):
    """Mhol Seán sé Gaeilge: a name or noun subject followed directly by sé / sí / siad is two subjects (sé before a unit of count is the numeral six: Bhí Caitríona sé bliana). IDT: 1, the numeral."""
    out = []
    T = s.tokens
    for i, t in enumerate(T[:-2]):
        n1, n2 = T[i + 1], T[i + 2]
        if t.upos == "VERB" and _fin(t) and _lc(t) not in REPORTING and t.lemma.lower() != "is" and n1.upos in ("PROPN", "NOUN") and n1.form.isalpha() and _lc(n2) in ("sé", "sí", "siad") and n2.upos in ("PRON", "NUM", "X"):
            nxt = T[i + 3] if i + 3 < len(T) else None
            if _lc(n2) == "sé" and nxt is not None and (_lc(nxt) in COUNTED_UNITS or nxt.upos == "NUM" or (nxt.mutstate and nxt.mutstate[0] == "lenition")):
                continue
            out.append((n1, n2))
    return out

# from grammar_rules.py:1680 (verbatim)
def adjacent_subject_msg(s, i):
    return f"'{i[0].form} {i[1].form}': the subject is stated twice (a name and a pronoun); a clause has one subject: 'Mhol {i[0].form} Gaeilge'."

# from grammar_rules.py:4237 (verbatim)
_EMPH_PRON_INIT = {"mise", "tusa", "seisean", "sise", "sinne", "sibhse", "siadsan"}

# from grammar_rules.py:4339 (verbatim)
def emph_pron_verb_pairs(s):
    """Mise rinne é: an emphatic pronoun at the start does not take a bare verb after it (Rinne mise é / Is mise a rinne é)."""
    T = s.tokens
    return [(T[0], T[1])] if len(T) > 3 and _lc(T[0]) in _EMPH_PRON_INIT and T[1].upos == "VERB" and getattr(T[1], "vslots", None) and not _lc(T[1]).startswith("a") else []

# from rulebank.py:166 (verbatim)
def root_finite_verbs(s: Sent):
    return [t for t in s.tokens if t.deprel == "root" and finite(t)]

# from rulebank.py:386 (verbatim)
def _find_so(s):
    return [(sb, ob) for v in root_finite_verbs(s) for sb in s.children(v, "nsubj") for ob in s.children(v, "obj")]

# from rulebank.py:423 (verbatim)
FRONT_ADVERBS = {"anois", "inné", "inniu", "amárach", "anocht", "aréir", "anuraidh", "arís", "ansin", "anseo"}      # Inné, bhí mé ... : a fronted time adverb a parser may tag NOUN

# from rulebank.py:426 (verbatim)
def _find_pre_np(s):
    out = []
    for v in root_finite_verbs(s):
        for c in s.children(v):
            if (c.id < v.id and c.upos in ("NOUN", "PROPN", "PRON") and c.deprel in ("obl", "dep") and not s.children(c, "case") and c.form.lower() not in FRONT_ADVERBS
                    and not wh_subject(c) and c.feats.get("PronType") not in ("Dem", "Rel", "Int") and not _vocative(s, c)):
                out.append((v, c))
    return out

# from rulebank.py:526 (verbatim)
def _find_verb_final(s):
    """The root finite verb is the LAST word, with two or more content words before it (Den bhalla Síle Thit). Irish main clauses are
    verb-initial. A quotation tag ('... ' a deir sé) is excluded."""
    toks = [t for t in s.tokens if t.upos != "PUNCT"]
    out = []
    for v in root_finite_verbs(s):
        if any(t.form in (",", ";", ":") and t.id < v.id for t in s.tokens):
            continue                                            # Dá dtiocfadh sé, thuigfinn: a clause before a comma, then the main verb
        if toks and toks[-1].id == v.id:
            prev = s.by_id(v.id - 1)
            before = [t for t in toks if t.id < v.id and t.upos not in ("PART", "CCONJ", "SCONJ", "AUX", "DET", "ADP")]
            if len(before) >= 2 and not (prev and prev.upos == "PART"):
                out.append((before[0], v))
    return out

# from rulebank.py:549 (verbatim)
def _so_skip(s, i):
    """a fronted question word, a fronted phrase set off by a comma (Faraor, níor tháinig sí), or an object fronted before a negative particle (Focal níor labhair sé: textbook 5.4)"""
    sb, ob = i
    if wh_subject(sb) or wh_subject(ob):
        return "fronted question word"
    first = ob if ob.id < sb.id else sb
    nxt = s.tokens[first.id] if first.id < len(s.tokens) else None
    if nxt is not None and nxt.form == ",":
        return "a fronted phrase set off by a comma"
    if nxt is not None and nxt.form.lower() in ("ní", "níor", "nach", "nár", "ná") and first is ob:
        return "an object fronted before a negative particle"
    return None

# from grammar_rules.py:4345 (verbatim: inline lambda, the message of rule clause.emph_pron_verb)
_clause_emph_pron_verb_message = lambda s, i: f"'{i[0].form} {i[1].form}': verbs come first in Irish: 'Rinne {i[0].form} é' or 'Is {i[0].form} a rinne é'."

# from rulebank.py:565 (verbatim: inline lambda, the holds of rule order.vso.subject_before_object)
_order_vso_subject_before_object_holds = lambda s, i: i[0].id < i[1].id

# from rulebank.py:599 (verbatim: inline lambda, the message of rule order.verb_final)
_order_verb_final_message = lambda s, i: f"In Irish the verb comes first, not last: put '{i[1].form}' at the start of the clause."


_M = dict(phenomenon='8_clause_structure_word_order', status="migrated")
RULES = [
    dict(_M, id='clause.adjacent_subject_pronoun', level='hard', feature='word_order', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1666, message=grammar_rules.py:1680',
         statement='A verb takes one subject: a name or noun is not followed by another subject pronoun (Mhol Seán Gaeilge, not Mhol Seán sé Gaeilge).',
         good={'text': 'Mhol Seán Gaeilge.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Mhol Seán sé Gaeilge.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.adjacent_subject_pronoun', adjacent_subject_pairs, adjacent_subject_msg)),
    dict(_M, id='clause.an_name_verb', level='hard', feature='word_order', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1414, message=grammar_rules.py:1422',
         statement='The verb comes right after the question particle: An ólann Seán, not An Seán ólann.',
         good={'text': 'An ólann Seán tae?', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'An Seán ólann tae?', 'split': 'rule note (no dev pair)'},
         check=rule('clause.an_name_verb', an_name_verb_pairs, an_name_verb_msg)),
    dict(_M, id='clause.emph_pron_verb', level='hard', feature='word_order', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:4339, message=grammar_rules.py:4345',
         statement='Mise rinne é (VSO).',
         good={'text': '[Irish BLiMP dev pair 681]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 681]', 'split': 'dev'},
         check=rule('clause.emph_pron_verb', emph_pron_verb_pairs, _clause_emph_pron_verb_message)),
    dict(_M, id='clause.nominal_before_verb', level='hard', feature='word_order', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1308, message=grammar_rules.py:1332',
         statement="A name or pronoun directly before the finite verb at the start of a clause (Seán d'ól bainne, Mé chonaic Seán): verb-first.",
         good={'text': '[Irish BLiMP dev pair 336]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 336]', 'split': 'dev'},
         check=rule('clause.nominal_before_verb', nominal_verb_pairs, nominal_verb_msg)),
    dict(_M, id='clause.object_after_pp', level='hard', feature='word_order', placement_confidence='medium', origin='v1',
         moved_from='find=grammar_rules.py:1458, message=grammar_rules.py:1471',
         statement='After the verb and subject, a bare noun object comes before a prepositional phrase with a place name.',
         good={'text': '[Irish BLiMP dev pair 455]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 455]', 'split': 'dev'},
         check=rule('clause.object_after_pp', object_after_pp_pairs, object_after_pp_msg)),
    dict(_M, id='clause.particle_np_verb', level='hard', feature='word_order', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1336, message=grammar_rules.py:1348',
         statement='The verb comes right after ní / níor / nach / nár (Ní ólann Seán, not Ní Seán ólann).',
         good={'text': 'Ní ólann Seán tae.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Ní Seán ólann tae.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.particle_np_verb', particle_np_verb_pairs, particle_np_verb_msg)),
    dict(_M, id='clause.pron3_before_verb', level='hard', feature='word_order', placement_confidence='low', origin='v1',
         moved_from='find=grammar_rules.py:1652, message=grammar_rules.py:1662',
         statement='A clause does not start with sé / sí / siad + a finite verb: verb first (Chuir sé litir), or a focus with a (Sé a chuir).',
         good={'text': 'Chuir sé litir.', 'split': 'constructed on the rule note (no dev pair)'},
         bad={'text': 'Sé chuir litir.', 'split': 'rule note (no dev pair)'},
         check=rule('clause.pron3_before_verb', pron3_verb_pairs, pron3_verb_msg)),
    dict(_M, id='clause.relative_temporal', level='soft', feature='word_order', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:175, holds=clause_rules.py:166, message=clause_rules.py:187',
         statement='An duine a fheicim anois, not an duine anois a fheicim.',
         good={'text': '[Irish BLiMP dev pair 379]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 379]', 'split': 'dev'},
         check=rule('clause.relative_temporal', reltemp_pairs, reltemp_msg, holds=temporal_ok)),
    dict(_M, id='clause.temporal_order', level='hard', feature='word_order', placement_confidence='high', origin='v1',
         moved_from='find=clause_rules.py:150, holds=clause_rules.py:166, message=clause_rules.py:170',
         statement='Rithfidh mé ann anois, not rithfidh mé anois ann.',
         good={'text': '[Irish BLiMP dev pair 378]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 378]', 'split': 'dev'},
         check=rule('clause.temporal_order', temporal_pairs, temporal_msg, holds=temporal_ok)),
    dict(_M, id='clause.two_finite_verbs', level='hard', feature='word_order', placement_confidence='medium', origin='v1',
         moved_from='find=clause_rules.py:296, message=clause_rules.py:307',
         statement='Two finite verbs in a row (Sílim labhraíonn).',
         good={'text': '[Irish BLiMP dev pair 412]', 'split': 'dev'},
         bad={'text': '[Irish BLiMP dev pair 412]', 'split': 'dev'},
         check=rule('clause.two_finite_verbs', two_finite_pairs, two_finite_msg)),
    dict(_M, id='order.noun_before_verb', level='soft', feature='word_order', placement_confidence='low', origin='v1',
         moved_from='find=rulebank.py:426, message=string',
         statement='In a main clause the verb comes first; a noun or pronoun does not come before it (Rinne fear deas an ócáid).',
         good={'text': 'Rinne fear deas an ócáid.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'An ócáid rinne fear deas.', 'split': 'constructed on the rule message (no dev pair)'},
         check=rule('order.noun_before_verb', _find_pre_np, "A noun or pronoun comes before the verb. In an Irish main clause the verb usually comes first: Rinne fear deas an ócáid. (Time phrases such as 'An mhaidin sin' may come first.)")),
    dict(_M, id='order.verb_final', level='soft', feature='word_order', placement_confidence='low', origin='v1',
         moved_from='find=rulebank.py:526, message=rulebank.py:599',
         statement='An Irish main clause is verb-initial: the finite verb does not come last (Thit Síle den bhalla).',
         good={'text': 'Thit Síle den bhalla.', 'split': 'rule docstring (no dev pair)'},
         bad={'text': 'Den bhalla Síle thit.', 'split': 'rule docstring (no dev pair)'},
         no_example='no sentence found that this rule flags: it needs the sentence-final verb parsed as the root, but the parser makes such a verb a dependent (parataxis / acl) of the first noun; it fires on no dev sentence (2 IDT quotation tags)',
         check=rule('order.verb_final', _find_verb_final, _order_verb_final_message)),
    dict(_M, id='order.vso.subject_before_object', level='hard', feature='word_order', placement_confidence='low', origin='v1',
         moved_from='find=rulebank.py:386, holds=rulebank.py:565, skip=rulebank.py:549, message=string',
         statement='In a main clause the subject comes before the object (V-S-O).',
         good={'text': 'Thóg sí an carr.', 'split': 'constructed on the rule message (no dev pair)'},
         bad={'text': 'Thóg an carr sí.', 'split': 'constructed on the rule message (no dev pair)'},
         no_example='no sentence found that this rule flags: it needs an object parsed before the subject of the same verb, but the parser labels the first noun phrase after the verb nsubj and a later one obj; it fires on no dev sentence (1 IDT sentence)',
         check=rule('order.vso.subject_before_object', _find_so, 'In an Irish main clause the subject comes before the object (V-S-O).', holds=_order_vso_subject_before_object_holds, skip=_so_skip)),
]
