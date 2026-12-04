"""02_argument_structure / missing_argument: an obligatory object or prepositional object is missing, and nothing (a wh-word, a
relative clause, a tough adjective, a passive ...) could stand for it. The same gaps inside a 'that' complement clause are filed under
07_filler_gap_dependency (gap_in_that_clause); en_core.sentence.unlicensed_gaps finds both."""
from en_core.sentence import sent, unlicensed_gaps


def missing_object(T, pack):
    return [('argstr.missing_object', f"'{w}' needs an object here") for i, k, w, that in unlicensed_gaps(sent(T)) if k == 'obj' and not that]


def stranded_preposition(T, pack):
    return [('argstr.stranded_preposition', f"'{w}' has no object and nothing it could refer back to")
            for i, k, w, that in unlicensed_gaps(sent(T)) if k == 'p' and not that]


RULES = [
    dict(id='argstr.missing_object', level='soft', phenomenon='02_argument_structure', feature='missing_argument', origin='y4', status='new',
         statement='A verb that needs an object (reveal, conceal, astound) cannot end its clause without one, unless a wh-word, relative clause or similar stands for it.',
         good={'text': 'Travis is touring.', 'split': 'BLiMP dev'}, bad={'text': 'Travis is revealing.', 'split': 'BLiMP dev'},
         blimp=['drop_argument', 'inchoative', 'intransitive'], check=missing_object),
    dict(id='argstr.stranded_preposition', level='soft', phenomenon='02_argument_structure', feature='missing_argument', origin='y4', status='new',
         statement='A preposition cannot be left without its object unless something earlier in the sentence (a wh-word, a relative clause) stands for it.',
         good={'text': 'Noah approached.', 'split': 'BLiMP dev'}, bad={'text': 'Noah works with.', 'split': 'BLiMP dev'},
         blimp=['drop_argument', 'intransitive'], check=stranded_preposition),
]
