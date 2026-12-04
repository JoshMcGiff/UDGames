"""03_binding / cleft_reflexive: a reflexive focused in a cleft must be bound inside the cleft clause (reconstruction)."""
from en_core.sentence import sent, REFL, NEG_PART


def subject_cleft_reflexive(T, pack):
    """It's himself that attacked X: the reflexive is focus of a cleft whose gap is the SUBJECT, so it has no antecedent"""
    s = sent(T); out = []
    for i in range(s.n - 3):
        if s.w[i] == 'it' and s.T[i + 1].l.lower() == 'be' and s.w[i + 2] in REFL and s.w[i + 3] in ('that', 'who', 'which'):
            j = i + 4
            while j < s.n and (s.w[j] in NEG_PART or s.T[j].pos == 'ADV'): j += 1
            if j < s.n and (s.T[j].pos in ('VERB', 'AUX') or s.T[j].tag.startswith('VB')):
                out.append(('binding.subject_cleft_reflexive', f"'it is {s.T[i + 2].t} that {s.T[j].t} …': the reflexive has no antecedent (subject cleft)"))
    return out


RULES = [
    dict(id='binding.subject_cleft_reflexive', level='hard', phenomenon='03_binding', feature='cleft_reflexive', origin='y4', status='new',
         statement='A reflexive focused in an it-cleft needs its antecedent in the cleft clause, so the cleft gap cannot be the subject.',
         good={'text': "It's himself that this cashier attacked.", 'split': 'BLiMP dev'}, bad={'text': "It's himself that attacked this cashier.", 'split': 'BLiMP dev'},
         blimp=['principle_A_reconstruction'], check=subject_cleft_reflexive),
]
