"""09_island_effects / left_branch_coordination: a determiner cannot move without its noun (left branch condition); a wh-phrase cannot
move out of one conjunct only (coordinate structure constraint). Surface patterns on questions."""
from en_core.sentence import sent

AUXQ = {'did', 'does', 'do', 'had', 'has', 'have', 'was', 'were', 'is', 'are', 'can', 'could', 'will', 'would', 'should', 'might', 'may', 'must'}


def left_branch(T, pack):
    s = sent(T); out = []; n = s.n; ws = s.w
    if n < 4 or not s.q or ws[0] not in ('what', 'which', 'whose') or ws[1] not in AUXQ: return out
    j = n - 2
    if (T[j].tag in ('NN', 'NNS') or T[j].tag == 'NNP' and T[j].t.islower()) and (T[j - 1].pos in ('VERB', 'ADP') or s.verbal(j - 1)) and ws[j - 1] not in AUXQ:
        out.append(('island.left_branch', f"'{ws[0]} … {T[j].t}': the noun cannot be left behind when '{ws[0]}' moves"))
    for k in range(2, n - 3):
        if ws[k] == 'and' and T[k - 1].tag in ('NNS', 'NN') and (T[k - 2].pos in ('VERB', 'ADP') or s.verbal(k - 2)):
            out.append(('island.left_branch', f"'{ws[0]} … {T[k - 1].t}': the noun cannot be left behind when '{ws[0]}' moves"))
    return out


def coordinate_structure(T, pack):
    s = sent(T); out = []; n = s.n; ws = s.w
    if n < 5 or not s.q or ws[0] not in ('what', 'who', 'which', 'whom'): return out
    ks = [k for k in range(2, n - 2) if ws[k] == 'and']
    if not ks: return out
    k = ks[-1]; tail = T[k + 1:n - 1]
    if 1 <= len(tail) <= 3 and (T[k - 1].pos in ('VERB', 'ADP') or s.verbal(k - 1) or s.T[k - 1].tag == 'RP') and \
            sum(x.pos in ('NOUN', 'PROPN') for x in tail) == 1 and tail[-1].pos in ('NOUN', 'PROPN') and \
            not any(x.pos in ('VERB', 'AUX') or x.tag.startswith('VB') for x in tail):
        out.append(('island.coordinate_structure', f"'… {' '.join(ws[k - 1:k + 2])}': cannot extract from one conjunct only"))
    return out


RULES = [
    dict(id='island.left_branch', level='soft', phenomenon='09_island_effects', feature='left_branch_coordination', origin='y4', status='new',
         statement='Which / whose / what cannot move to the front without the noun they modify (*Which should Jesus visit senator?).',
         good={'text': 'Which senator should Jesus visit?', 'split': 'BLiMP dev'}, bad={'text': 'Which should Jesus visit senator?', 'split': 'BLiMP dev'},
         blimp=['left_branch_island_simple_question', 'left_branch_island_echo_question', 'coordinate_structure_constraint_complex_left_branch'],
         check=left_branch),
    dict(id='island.coordinate_structure', level='hard', phenomenon='09_island_effects', feature='left_branch_coordination', origin='y4', status='new',
         statement='A wh-phrase cannot be extracted from just one of two coordinated phrases (*Who might Keith climb up and Andrea?).',
         good={'text': 'Who should Keith and Andrea climb up?', 'split': 'BLiMP dev'}, bad={'text': 'Who might Keith climb up and Andrea?', 'split': 'BLiMP dev'},
         blimp=['coordinate_structure_constraint_object_extraction'], check=coordinate_structure),
]
