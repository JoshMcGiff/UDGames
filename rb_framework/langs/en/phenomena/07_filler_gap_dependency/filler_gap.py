"""07_filler_gap_dependency / filler_gap: a filler (wh-word) needs a gap, and a gap needs a filler.
  fillergap.no_gap              a wh-phrase whose clause has every argument filled (*figured out who X appreciate Steve)
  fillergap.gap_in_that_clause  a gap inside a 'that' complement clause, where nothing can fill it (*remembered that the actors conceal __)
A wh-filler whose only gaps are inside islands is 09_island_effects (island_gap); en_core.sentence finds both."""
from en_core.sentence import sent, wh_filler_problems, unlicensed_gaps


def no_gap(T, pack):
    s = sent(T)
    return [('fillergap.no_gap', f"'{s.T[f].t}' has no gap to fill: every argument after it is already present")
            for f, kind, isl, w in wh_filler_problems(s) if kind == 'no_gap']


def gap_in_that_clause(T, pack):
    out = []
    for i, k, w, that in unlicensed_gaps(sent(T)):
        if not that: continue
        out.append(('fillergap.gap_in_that_clause', f"'{w}' needs an object here" if k == 'obj' else f"'{w}' has no object and nothing it could refer back to"))
    return out


RULES = [
    dict(id='fillergap.no_gap', level='soft', phenomenon='07_filler_gap_dependency', feature='filler_gap', origin='y4', status='new',
         statement='A wh-word (who, what) moved to the front of its clause leaves a gap: the clause cannot also have that argument filled.',
         good={'text': 'Mark figured out that most governments appreciate Steve.', 'split': 'BLiMP dev'},
         bad={'text': 'Mark figured out who most governments appreciate Steve.', 'split': 'BLiMP dev'},
         blimp=['wh_vs_that_no_gap', 'wh_vs_that_no_gap_long_distance', 'wh_questions_object_gap', 'wh_questions_subject_gap',
                'wh_questions_subject_gap_long_distance'], check=no_gap),
    dict(id='fillergap.gap_in_that_clause', level='soft', phenomenon='07_filler_gap_dependency', feature='filler_gap', origin='y4', status='new',
         statement="A 'that' complement clause is complete: it cannot have an object gap or a stranded preposition (only a wh-clause can).",
         good={'text': 'A lady has remembered who the actors conceal.', 'split': 'BLiMP dev'},
         bad={'text': 'A lady has remembered that the actors conceal.', 'split': 'BLiMP dev'},
         blimp=['wh_vs_that_with_gap', 'wh_vs_that_with_gap_long_distance'], check=gap_in_that_clause),
]
