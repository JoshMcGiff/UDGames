"""09_island_effects / islands: a wh-filler cannot be linked to a gap inside an island (an adjunct clause, a relative clause, an embedded
question, a gerund or clausal subject). The gap search is shared with 07_filler_gap_dependency (en_core.sentence.wh_filler_problems)."""
from en_core.sentence import sent, wh_filler_problems


def island_gap(T, pack):
    s = sent(T)
    return [('island.island_gap', f"'{s.T[f].t}' can only be linked to a gap inside an island ({isl}: '{w}')")
            for f, kind, isl, w in wh_filler_problems(s) if kind == 'island']


RULES = [
    dict(id='island.island_gap', level='soft', phenomenon='09_island_effects', feature='islands', origin='y4', status='new',
         statement='A wh-phrase cannot be extracted out of an island: an adjunct clause, a relative clause, an embedded question or a subject.',
         good={'text': 'Who should Derek hug after shocking Richard?', 'split': 'BLiMP dev'},
         bad={'text': 'Who should Derek hug Richard after shocking?', 'split': 'BLiMP dev'},
         blimp=['adjunct_island', 'complex_NP_island', 'wh_island', 'sentential_subject_island'], check=island_gap),
]
