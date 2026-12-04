# Phase 0: rule -> (phenomenon, feature) mapping (approved, with review decisions applied)

**This mapping organises the code. It is not a result**: the dev hits behind it are weak (1-5 pairs for most rules) and do not show which rules test which phenomenon. Do not report it as evidence.

440 rules. Evidence = dev pairs where the rule flags the bad sentence and not the good one (rb dev split, labels from features_dev.csv + features_test.csv; val never read).

| confidence | rules |
|---|---|
| medium | 130 |
| low (id+message only) | 121 |
| fixed (mined) | 72 |
| high | 52 |
| low (against dev evidence) | 45 |
| fixed (cross-cutting) | 20 |

| placement_confidence | rules |
|---|---|
| low | 166 |
| high | 144 |
| medium | 130 |

## Files (rules per file; features with < 3 rules share a sibling file and keep their feature name in metadata)

| phenomenon | file | rules | features in file | v2 | hard/soft |
|---|---|---|---|---|---|
| 1_verbal_morphology | d_prefix | 7 | d_prefix | 2 | 7/0 |
| 1_verbal_morphology | particles_dependent_forms | 10 | negation_polarity, particles_dependent_forms | 2 | 8/2 |
| 1_verbal_morphology | subject_suffixes | 4 | subject_suffixes | 0 | 4/0 |
| 1_verbal_morphology | verb_forms | 10 | tense_mood_choice, verb_forms | 1 | 7/3 |
| 1_verbal_morphology | verb_mutation | 7 | verb_mutation | 0 | 6/1 |
| 2_nouns_cases | adjective_agreement_plural | 8 | adjective_agreement_plural | 0 | 4/4 |
| 2_nouns_cases | adjective_agreement_singular | 7 | adjective_agreement_singular | 0 | 4/3 |
| 2_nouns_cases | gender_pronoun_agreement | 4 | gender_pronoun_agreement | 0 | 3/1 |
| 2_nouns_cases | genitive_misplaced | 10 | genitive_misplaced | 0 | 9/1 |
| 2_nouns_cases | genitive_plural | 6 | genitive_plural | 1 | 4/2 |
| 2_nouns_cases | genitive_required | 11 | genitive_required | 0 | 3/8 |
| 2_nouns_cases | nominative_number | 6 | abstract_nouns, nominative_number | 1 | 5/1 |
| 2_nouns_cases | prenominal_adjectives | 4 | prenominal_adjectives | 0 | 3/1 |
| 2_nouns_cases | vocative_and_dative | 6 | vocative_and_dative | 1 | 5/1 |
| 3_adjectives_comparison | comparison | 11 | adjective_predicates, comparison | 1 | 7/4 |
| 4_pronouns | possessives | 6 | possessives | 0 | 3/3 |
| 4_pronouns | prepositions | 11 | prepositions | 1 | 10/1 |
| 4_pronouns | progressive_possessive | 3 | progressive_possessive | 0 | 2/1 |
| 4_pronouns | pronoun_forms | 13 | pronoun_forms, relative_pronouns | 0 | 10/3 |
| 4_pronouns | pronoun_position | 5 | pronoun_position | 0 | 5/0 |
| 4_pronouns | subject_presence | 11 | subject_presence | 0 | 9/2 |
| 5_articles_determiners | article_in_prepositions | 7 | article_in_prepositions | 1 | 5/2 |
| 5_articles_determiners | article_mutation | 6 | article_mutation | 0 | 5/1 |
| 5_articles_determiners | definite_article | 12 | definite_article, determiners | 0 | 5/7 |
| 6_numbers | numerals | 9 | numerals | 1 | 4/5 |
| 6_numbers | ordinals | 4 | ordinals | 0 | 2/2 |
| 7_copula_bí | clefts_and_omission | 7 | clefts_and_omission | 1 | 7/0 |
| 7_copula_bí | copula_forms | 9 | copula_forms | 2 | 5/4 |
| 7_copula_bí | copula_idioms | 4 | copula_idioms | 0 | 4/0 |
| 7_copula_bí | is_vs_ta | 11 | is_vs_ta | 1 | 8/3 |
| 8_clause_structure_word_order | adverbial_clauses | 10 | adverbial_clauses | 2 | 10/0 |
| 8_clause_structure_word_order | complementizers_go_gur | 8 | complementizers_go_gur | 2 | 6/2 |
| 8_clause_structure_word_order | coordination | 4 | coordination | 0 | 3/1 |
| 8_clause_structure_word_order | progressive_aspect | 9 | progressive_aspect | 0 | 8/1 |
| 8_clause_structure_word_order | relative_clauses | 13 | relative_clauses | 0 | 9/4 |
| 8_clause_structure_word_order | verbal_adjectives | 6 | verbal_adjectives | 0 | 4/2 |
| 8_clause_structure_word_order | verbal_nouns | 12 | verbal_nouns | 2 | 9/3 |
| 8_clause_structure_word_order | word_order | 13 | word_order | 0 | 10/3 |
| 9_questions_negations | wh_and_indirect_questions | 9 | answers_and_tags, wh_and_indirect_questions | 1 | 7/2 |
| 10_discourse_sentence_types | clefts_focus | 6 | clefts_focus | 0 | 3/3 |
| 10_discourse_sentence_types | reported_speech | 4 | reported_speech | 1 | 4/0 |
| 11_adverbs_modifiers | adverb_position | 6 | adverb_position | 1 | 3/3 |
| 11_adverbs_modifiers | degree_and_evaluative | 7 | degree_and_evaluative | 0 | 3/4 |
| 11_adverbs_modifiers | directional | 3 | directional | 0 | 3/0 |
| 11_adverbs_modifiers | go_adverbs | 9 | go_adverbs | 2 | 8/1 |
| core | label | 5 | label | 0 | 5/0 |
| core | lexicon | 3 | lexicon | 0 | 1/2 |
| core | mutation | 4 | mutation | 0 | 1/3 |
| core | orthography | 4 | orthography | 0 | 4/0 |
| core | parse | 4 | parse | 0 | 0/4 |
| mined | mined | 72 | mined | 0 | 0/72 |

## Ambiguous or cross-phenomenon rules (81)

Listed if: the proposal goes against the dev majority, the dev hits span two phenomena (second >= 25%), or the home is a judgement call (note).

| rule | level | origin | proposed home | dev evidence (phenomenon:hits) | why / alternative |
|---|---|---|---|---|---|
| order.adjective_before_noun_unattached | soft | v1 | 2_nouns_cases/prenominal_adjectives (prenominal_adjectives) | 3:1 | adjective-before-noun order; its one hit also fires on the good sentence |
| parse.sole_verb_loose | soft | v1 | core/parse (parse) | 7:1 8:1 | dev hits span phenomena |
| parse.verb_attached_oddly | soft | v1 | core/parse (parse) | 1:1 8:1 | dev hits span phenomena |
| mutation.rule_table | hard | v1 | core/mutation (mutation) | 1:75 8:29 4:22 10:9 9:8 5:4 7:4 2:2 11:2 6:1 | one table spanning all phenomena -> core/mutation + data/mutation_rules.tsv |
| mutation.rule_table_soft | soft | v1 | core/mutation (mutation) | 6:13 1:12 3:4 4:3 8:3 9:1 2:1 | as mutation.rule_table |
| verb.particle | hard | v1 | 1_verbal_morphology/particles_dependent_forms (particles_dependent_forms) | 1:18 8:14 9:6 7:2 10:2 | particle + verb-form agreement fires wherever a particle occurs (1:18, 8:14 subordinate, 9:6 questions); the mechanism is verb morphology. Alternative: split by particle context |
| verb.optative | hard | v1 | 1_verbal_morphology/verb_forms (tense_mood_choice) | 1:3 9:1 | dev hits span phenomena |
| verb.say_ni | hard | v1 | 10_discourse_sentence_types/reported_speech (reported_speech) | 1:1 | complementizer after a verb of saying = reported speech (10); benchmark pair labelled 1/NPI |
| polarity.npi | soft | v1 | 1_verbal_morphology/particles_dependent_forms (negation_polarity) | 1:3 8:1 | dev hits span phenomena |
| verb.bare_stem_np | soft | v1 | 1_verbal_morphology/verb_mutation (verb_mutation) | 1:1 11:1 | dev hits span phenomena |
| verb.eclipsis_no_trigger | hard | v1 | 1_verbal_morphology/verb_mutation (verb_mutation) | 8:6 1:4 9:2 | verb eclipsis without a trigger; hits in 8 are subordinate clauses with a mis-eclipsed verb. Alternative: 8/complementizers_go_gur |
| verb.no_subject | soft | v1 | 4_pronouns/subject_presence (subject_presence) | 1:2 | missing-subject check; dev hits are imperative pairs |
| noun.article_na | soft | v1 | 5_articles_determiners/definite_article (definite_article) | 2:1 5:1 | dev hits span phenomena |
| noun.neart_genitive | hard | v1 | 2_nouns_cases/genitive_required (genitive_required) | 1:1 | genitive after neart; one hit in a pair labelled 1/NPI |
| noun.adj_number | soft | v1 | 2_nouns_cases/adjective_agreement_plural (adjective_agreement_plural) | 2:4 5:2 8:1 | dev hits span phenomena |
| noun.quantity_genitive | soft | v1 | 2_nouns_cases/genitive_required (genitive_required) | 1:1 | genitive after a quantity noun; one hit in a pair labelled 1/NPI |
| noun.possessor_genitive | soft | v1 | 2_nouns_cases/genitive_required (genitive_required) | 8:1 | possessor genitive; one incidental hit in 8 |
| noun.ag_name | soft | v1 | 4_pronouns/prepositions (prepositions) | 2:2 | kept with the other preposition+name rules in 4/prepositions; evidence 2/Dative |
| noun.demonstrative_article | hard | v1 | 2_nouns_cases/nominative_number (abstract_nouns) | 2:1 | article with seo/sin: 2/Abstract nouns (evidence) vs 5/determiners |
| noun.hprefix | soft | v1 | core/mutation (mutation) | 2:1 | as adverb.stray_h |
| noun.dental_after_an | hard | v1 | 5_articles_determiners/article_mutation (article_mutation) | 2:1 | article-triggered mutation: 5 vs 2 (dev pairs are genitive-singular items) |
| noun.tprefix_genitive | hard | v1 | 5_articles_determiners/article_mutation (article_mutation) | 2:2 | as noun.dental_after_an |
| noun.adj_eclipsis | soft | v1 | 2_nouns_cases/adjective_agreement_singular (adjective_agreement_singular) | 2:1 1:1 | dev hits span phenomena |
| noun.tprefix_stray | soft | v1 | 5_articles_determiners/article_mutation (article_mutation) | 2:1 | as noun.dental_after_an |
| copula.leis_name | hard | v1 | 7_copula_bí/clefts_and_omission (clefts_and_omission) | 7:2 | leis vs le before a name: 7 (evidence, cleft context) vs 4 prepositions |
| pron.thu_subject | hard | v1 | 4_pronouns/pronoun_forms (pronoun_forms) | 1:1 | tú vs thú as subject; one hit in a verb pair |
| discourse.say_needs_go | hard | v1 | 10_discourse_sentence_types/reported_speech (reported_speech) | 8:1 | say-verb complement: 10 reported speech vs 8 complement clauses (benchmark has both) |
| pron.relative_copula_tense | hard | v1 | 4_pronouns/pronoun_forms (relative_pronouns) | 4:2 | one-rule feature; could join 7/copula_forms |
| adverb.stray_h | soft | v1 | core/mutation (mutation) | 4:4 11:2 2:1 5:1 | h-prefix with no trigger is cross-cutting: core/mutation (evidence spread 2,4,5,11) |
| adverb.stray_lenition | soft | v1 | 11_adverbs_modifiers/degree_and_evaluative (degree_and_evaluative) | 1:1 4:1 7:1 11:1 | dev hits spread over 4 phenomena; rule is about degree adverbs + adjective |
| determiner.an_plural_adjective | hard | v1 | 5_articles_determiners/definite_article (definite_article) | 5:2 8:1 | dev hits span phenomena |
| pron.subject_after_adverb | hard | v1 | 4_pronouns/pronoun_position (pronoun_position) | 4:1 11:1 | dev hits span phenomena |
| verb.dependent_alone | hard | v1 | 1_verbal_morphology/particles_dependent_forms (particles_dependent_forms) | 8:1 | dependent form without a particle; one hit in 8 |
| lexicon.no_valid_ending | hard | v1 | core/lexicon (lexicon) | 1:3 6:1 | dev hits span phenomena |
| clause.say_np_verb | hard | v1 | 10_discourse_sentence_types/reported_speech (reported_speech) | 1:1 | say-verb complement: 10 vs 8 |
| clause.go_regular_past | hard | v1 | 8_clause_structure_word_order/complementizers_go_gur (complementizers_go_gur) | 1:2 8:1 10:1 | go/gur choice: 8 complementizers vs 1 particles (dev evidence leans 1) |
| clause.nominal_before_verb | hard | v1 | 8_clause_structure_word_order/word_order (word_order) | 7:1 8:1 | dev hits span phenomena |
| clause.gur_bi_form | hard | v1 | 8_clause_structure_word_order/complementizers_go_gur (complementizers_go_gur) | 7:1 8:1 | go/gur choice: 8 vs 7 |
| noun.adj_ecl_after_uneclipsed | hard | v1 | 2_nouns_cases/adjective_agreement_singular (adjective_agreement_singular) | 2:1 1:1 | dev hits span phenomena |
| noun.ag_name_lenited | hard | v1 | 4_pronouns/prepositions (prepositions) | 2:1 | as noun.ag_name |
| noun.adj_fem_unlenited | hard | v1 | 2_nouns_cases/adjective_agreement_singular (adjective_agreement_singular) | 2:1 11:1 | dev hits span phenomena |
| noun.le_h_name | hard | v1 | 4_pronouns/prepositions (prepositions) | 4:1 | preposition + name mutation: benchmark files these under 4 (simple prepositions); siblings ag_name* evidence 2/Dative |
| discourse.nar_lenition | soft | v1 | 7_copula_bí/copula_forms (copula_forms) | 10:1 4:1 | copula nár/níor lenition: 7 copula forms vs 10 clefts |
| compare.copula_order | soft | v1 | 3_adjectives_comparison/comparison (adjective_predicates) | 3:5 | one-rule feature (3/adjective_predicates) |
| pron.s_after_cop | hard | v1 | 4_pronouns/pronoun_forms (pronoun_forms) | 7:1 | sé vs é after the copula: 4 pronoun forms vs 7 copula |
| pron.thu_after_cop | hard | v1 | 4_pronouns/pronoun_forms (pronoun_forms) | 3:1 | pronoun form after the copula: 4 vs 3/7 |
| pron.verb_needs_subject | hard | v1 | 4_pronouns/subject_presence (subject_presence) | 1:7 4:2 | fires on malformed-verb pairs (parser sees no subject); rule is about a missing subject pronoun |
| noun.bare_possessor_genitive | soft | v1 | 2_nouns_cases/genitive_required (genitive_required) | 1:1 8:1 | possessor genitive; hits incidental (1, 8) |
| determiner.na_before_vowel | hard | v1 | 5_articles_determiners/article_mutation (article_mutation) | 2:3 5:1 | article form: 5 vs 2 (dev pairs are genitive items) |
| clause.ccomp_no_particle | soft | v1 | 8_clause_structure_word_order/complementizers_go_gur (complementizers_go_gur) | 10:1 | general complementiser rule (any verb), so 8 not 10 (review decision) |
| pron.verb_obj_pronoun_no_subject | hard | v1 | 4_pronouns/subject_presence (subject_presence) | 4:1 8:1 | dev hits span phenomena |
| noun.noun_noun_nominative | soft | v1 | 2_nouns_cases/genitive_required (genitive_required) | 2:1 9:1 8:1 | noun + noun genitive; hits spread 2, 8, 9 |
| pron.transitive_one_argument | soft | v1 | 4_pronouns/subject_presence (subject_presence) | 1:2 4:1 | same as verb_needs_subject |
| noun.cen_genitive | hard | v1 | 2_nouns_cases/genitive_misplaced (genitive_misplaced) | - | Cén + genitive: 2 case vs 9 wh-questions |
| determiner.na_singular_noun | hard | v1 | 5_articles_determiners/definite_article (definite_article) | 2:3 5:1 | article number: 5 vs 2 (dev pairs are genitive-plural items) |
| determiner.an_unlenited_plural | soft | v1 | 5_articles_determiners/definite_article (definite_article) | 5:3 2:1 | dev hits span phenomena |
| noun.gen_modifier_nominative | soft | v1 | 2_nouns_cases/genitive_required (genitive_required) | 8:1 | genitive modifier; one incidental hit in 8 |
| pron.verb_needs_subject_present | hard | v1 | 4_pronouns/subject_presence (subject_presence) | 1:8 4:2 | same as verb_needs_subject |
| clause.cleft_missing_copula | hard | v1 | 7_copula_bí/clefts_and_omission (clefts_and_omission) | 8:2 | missing Is in a cleft: 7 vs 8 (dev pairs labelled Basic VSO) |
| noun.article_dental_lenited | hard | v1 | 5_articles_determiners/article_mutation (article_mutation) | 2:1 | as noun.dental_after_an |
| question.ar_bith_positive | hard | v1 | 1_verbal_morphology/particles_dependent_forms (negation_polarity) | 8:1 | ar bith is a polarity item (1/negation_polarity) vs 9; one hit in 8 |
| question.ar_conditional | hard | v1 | 1_verbal_morphology/particles_dependent_forms (particles_dependent_forms) | 1:1 | question particle by tense: 1 particles (with verb.particle) vs 9 yes/no |
| noun.sa_unlenited | soft | v1 | 5_articles_determiners/article_in_prepositions (article_in_prepositions) | 4:2 10:1 | sa + noun: 5 article in prepositions vs 4 (benchmark label "Simple prepositions w/ an Alt") |
| copula.is_maithe | hard | v1 | 7_copula_bí/copula_idioms (copula_idioms) | 4:1 11:1 | copula idiom is maith; hits 4 and 11, one each |
| verb.subj_only | hard | v1 | 1_verbal_morphology/verb_forms (verb_forms) | 8:1 | subjunctive-only form; one hit in 8 |
| clause.nach_lenited | soft | v1 | 8_clause_structure_word_order/complementizers_go_gur (complementizers_go_gur) | 10:1 | nach is a particle/complementiser: 8 (review decision; dev hit 10) |
| prep.i_prep_prep | hard | v1 | 4_pronouns/prepositions (prepositions) | 11:1 | preposition rule; one dev hit in 11/time-place |
| clause.bare_adj_noun | hard | v1 | 11_adverbs_modifiers/go_adverbs (go_adverbs) | 11:1 | unclear statement; follows its one dev hit (11) |
| v2.an_lenited_past | hard | v2 | 1_verbal_morphology/particles_dependent_forms (particles_dependent_forms) | 1:1 | as question.ar_conditional |
| v2.go_copula_pred | hard | v2 | 8_clause_structure_word_order/complementizers_go_gur (complementizers_go_gur) | - | code fires on any go + copula predicate, only the message mentions saying verbs: stays 8 |
| v2.question_word_after_noun | hard | v2 | 9_questions_negations/wh_and_indirect_questions (wh_and_indirect_questions) | 9:3 | evidence 9/Indirect questions; content is a missing relative a (8) |
| clause.two_finite_verbs | hard | v1 | 8_clause_structure_word_order/word_order (word_order) | 8:2 9:1 | dev hits span phenomena |
| clause.vn_pronoun_object | hard | v1 | 4_pronouns/progressive_possessive (progressive_possessive) | 8:2 | 4 progressive possessive (pronoun object of VN) vs 8 verbal nouns (evidence) |
| clause.prep_pronoun_no_eclipsis | hard | v1 | 4_pronouns/prepositions (prepositions) | 8:1 | 4 prepositional pronouns vs 8 (one dev hit) |
| clause.ce_noun | hard | v1 | 9_questions_negations/wh_and_indirect_questions (wh_and_indirect_questions) | 9:1 8:1 | dev hits span phenomena |
| clause.wh_needs_verb | hard | v1 | 9_questions_negations/wh_and_indirect_questions (wh_and_indirect_questions) | 8:1 | wh-word needs a verb: 9 (content) vs 8 (one dev hit) |
| clause.maith_le | hard | v1 | 7_copula_bí/copula_idioms (copula_idioms) | 8:1 | copula idiom is maith le; one hit in 8 |
| clause.bi_noun_predicate | hard | v1 | 7_copula_bí/is_vs_ta (is_vs_ta) | 7:2 8:1 | dev hits span phenomena |
| clause.is_pron_noun | hard | v1 | 7_copula_bí/is_vs_ta (is_vs_ta) | 8:1 | is é + bare noun is a copula predicate (7); one hit in 8 |
| clause.time_tense | soft | v1 | 1_verbal_morphology/verb_forms (tense_mood_choice) | 8:2 | tense vs time adverb; dev hits are incidental clause pairs |
| orthography.impossible_mutation | hard | v1 | core/orthography (orthography) | 1:9 4:5 2:1 5:1 8:1 | dev hits span phenomena |

## Placed by id and message only: no discriminating dev hit (121)

order.vso.subject_before_object, order.noun_before_verb, order.adjective_before_noun_lexicon, order.verb_final, noun.article_possessed, noun.prep_genitive, noun.weak_plural_eclipsis, pron.pronoun_s_form, pron.pronoun_subject_form, pron.coordinated_pronoun, pron.cleft_pronoun_copula, pron.prep_bare_pronoun, pron.ag_possessive_vn, question.ca_a, question.wh_needs_a, number.numeral_noun_number, number.numeral_adjective, number.an_ordinal_t, number.an_chead, number.ceathair_noun, compare.chomh_le, discourse.cleft_needs_a, discourse.go_is_gur, adverb.place_before_time, adverb.is_minic_go, adverb.an_lenited_adjective, pron.bi_name_predicate, verb.faigh_eclipsis, pron.bi_adjective_no_subject, verb.ta_after_dependent, clause.ag_finite, clause.ag_misuse, clause.nuair_needs_a, clause.da_future, clause.particle_np_verb, clause.indirect_relative_resumptive, clause.an_name_verb, clause.agus_ag_no_subject, adverb.stray_h_verb, clause.inf_a_vn_mutation, clause.gan_finite, clause.independent_bi_indirect, clause.pron3_before_verb, clause.adjacent_subject_pronoun, clause.relative_a_missing, clause.tar_eis_finite, clause.double_resumptive, clause.np_verb_after_conj, clause.ag_present_form, clause.go_lenited_vn, noun.vn_genitive_proper, clause.va_fem_unlenited, clause.invented_va_attr, clause.vn_obj_tprefix, pron.subject_after_time_adverb, noun.prep_name_lenition, noun.chuig_name_lenited, pron.tu_object, pron.tu_tu, pron.s_emph_object, pron.do_before_vowel_name, determiner.uncontracted_prep_article, determiner.uncontracted_prep_rel, determiner.sa_before_vowel, determiner.sa_plural, verb.autonomous_with_subject, verb.d_missing_relative, noun.adjective_before_noun_any, determiner.na_lenited, pron.bi_object_pronoun, clause.go_for_relative, compare.comp_correlative, compare.is_maith_e_a, noun.gen_before_inf_a, noun.cen_genitive, noun.gen_object_of_verb, noun.gen_after_verb, noun.gen_after_numeral, noun.gen_after_sin, noun.gen_poss_after_verb, noun.gen_conjunct, noun.gen_poss_object, noun.gen_vn_noun_modifier, noun.gen_conjunct_mirror, pron.bi_participle_no_subject, adverb.go_before_adverb, adverb.ro_separate, copula.bi_noun_pronoun, numbers.bliana_after_decade, clause.rel_particle_missing, clause.nuair_no_particle, question.cen_fath_no_particle, pron.fhein_lenited, copula.bi_emph_pp_possession, copula.copula_unemphatic_name, noun.eclipsing_adp_an_lenited, v2.unknown_superlative (v2), v2.d_before_nonpast (v2), v2.n_hyphen_consonant (v2), v2.num_wrong_mutation (v2), v2.ag_d_apostrophe (v2), v2.toisc_vn (v2), v2.sula_sular (v2), v2.comma_is_go (v2), v2.ar_b_apostrophe (v2), v2.go_copula_pred (v2), v2.go_lenited_word (v2), v2.vn_expected (v2), v2.complement_no_particle (v2), v2.ata_lenition (v2), v2.is_iomai_plural (v2), v2.is_minic_mid (v2), v2.go_adverb_missing (v2), v2.deanai_bare (v2), v2.i_go (v2), v2.is_incomplete (v2), v2.niorbh_no_lenition (v2), v2.copula_pron_adverb (v2), v2.don_masc_s (v2), clause.agus_pronoun, clause.neg_h
