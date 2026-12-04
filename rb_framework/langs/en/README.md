# langs/en — the English rule bank as a udgames language pack

46 rules, filed by feature: the 13 linguistic features of BLiMP (Warstadt et al. 2020) and 4 features beyond BLiMP that
matter for learners' English. All the code is in this folder. All the data it reads is in `data/`, fetched from pinned
sources and built locally (see "Data"). Nothing is redistributed with the pack.

## Data

`udgames fetch-data en` fills `data/`: it downloads each file from its pinned source, checks it against its sha256 in
`lang.yaml`, unpacks it, then builds `data/derived/` with `adapter.prepare_data`. The pack refuses to run on data that
is missing or does not match.

| file | source (pinned) | licence | used for |
|---|---|---|---|
| `blimp.zip` → `blimp/*.jsonl` | BLiMP, commit 3e56b06 | CC BY 4.0 | the benchmark (dev / test / val) |
| `en_ewt-ud-{train,dev,test}.conllu` | UD English-EWT, commit 491be06 | CC BY-SA 4.0 | train: mining; dev + test: the gate |
| `en_gum-ud-{train,dev,test}.conllu` | UD English-GUM, commit 8e16838 | CC BY 4.0 (most documents) | train + dev: mining (entity types → animacy); test: the gate |
| `verbnet.zip` → `verbnet3.4/*.xml` | VerbNet 3.4, github.com/cu-clear/verbnet commit ae8e9cf | VerbNet licence (free use with attribution) | verb frames, selectional restrictions |
| `english-wordnet-2024.xml.gz` | Open English WordNet 2024 release | CC BY 4.0 | verb frames, noun lexfiles + hypernyms |
| `names.zip` → `names/*.txt` | NLTK names corpus (Kantrowitz & Ross 1991), nltk_data commit 550b662 | see its README | is a proper name a person, its gender |
| `derived/mined.json` | built from EWT train + GUM train/dev (`core/mine.py`) | as the treebanks | verb valency, passives, particles, subject animacy, adjective + infinitive classes |
| `derived/verbnet.json` | built from VerbNet (`core/verbnet.py`) | as VerbNet | per-verb facts |
| `derived/wn/wn.db` | built from the OEWN release (the `wn` package) | CC BY 4.0 | the WordNet database `en_core.lexicon` queries |

The treebanks are pinned to the commits the lexicon was developed on, which are later than UD r2.17. With r2.17, a few verbs
get different counts (e.g. *crash*), and 19 of the 100,469 dev and test sentences are flagged differently.
`core/curated.yaml` is part of the code (MIT): closed grammatical classes from reference grammars (Huddleston & Pullum 2002,
Postal 1974, Levin 1993), never taken from BLiMP's vocabulary.

Install: `pip install ".[en]"` (Stanza, lemminflect, wn); Stanza downloads its English models on first use. The parser runs
batched on a GPU when there is one (`parser: batch: 2000`); parses are cached in `cache/stanza.pkl` (not versioned).

## Layout

```
langs/en/
  lang.yaml        parser (Stanza), benchmark, gate treebank, data (source, licence, sha256), word lists for the YAML rules
  adapter.py       loads the rule files and runs them (native_check), feature hooks for YAML rules (feat, chain_break),
                   rule_info (the API's explanations), prepare_data (builds data/derived/), lint
  core/            the package en_core: code several features share, and the lexicon
    lexicon.py     tiers: mined counts -> VerbNet -> Open English WordNet -> curated classes; an unknown word never fires a rule
    sentence.py    the sentence view; gaps, fillers, islands (shared by argument structure, filler-gap and islands); subjects
    mine.py, verbnet.py   build data/derived/ (prepare_data)
    curated.yaml   closed classes (raising / control / tough / ECM predicates, optional-object verbs ...)
  phenomena/<NN_feature>/
    <file>.py      RULES = [dict(metadata, check=fn)], fn(T, pack) -> [(rule_id, message)]
    <file>.yaml    metadata + a udgames rule spec (relation / sequence / sentence), run by udgames.core.run_rule
    README.md      the feature's rules: statement, example pair, BLiMP paradigms, dev scores (tools/readme.py; do not edit)
  tools/           devtool.py (dev error analysis), readme.py, check_examples.py
  looks.log        every val look
```

| | feature | rules | files |
|---|---|---|---|
| 01 | anaphor_agreement | 1 | reflexive_agreement.py |
| 02 | argument_structure | 6 | transitivity.py, passive.py, missing_argument.py |
| 03 | binding | 4 | reflexive_case.py, cleft_reflexive.py |
| 04 | control_raising | 4 | expletive_subjects.py, tough_raising.py |
| 05 | determiner_noun_agreement | 2 | determiner_number.yaml |
| 06 | ellipsis | 2 | nbar_ellipsis.yaml |
| 07 | filler_gap_dependency | 2 | filler_gap.py |
| 08 | irregular_forms | 4 | participles.py |
| 09 | island_effects | 3 | islands.py, left_branch_coordination.py |
| 10 | npi_licensing | 1 | npi.py |
| 11 | quantifiers | 2 | quantifiers.yaml |
| 12 | s_selection | 1 | animacy.py |
| 13 | subject_verb_agreement | 1 | subject_verb.py |
| 14 | articles (beyond BLiMP) | 5 | articles.yaml |
| 15 | verb_forms (beyond BLiMP) | 4 | verb_forms.yaml |
| 16 | pronoun_case (beyond BLiMP) | 3 | pronoun_case.yaml |
| 17 | comparison (beyond BLiMP) | 1 | comparison.yaml |

Two analyses are shared across features and split by where the error is. A gap that nothing licenses is
`argstr.missing_object` / `argstr.stranded_preposition` in a plain clause, and `fillergap.gap_in_that_clause` inside a *that*
complement clause. A wh-filler with no gap it can reach is `fillergap.no_gap` when there is no gap at all, and
`island.island_gap` when its only gaps are inside islands.

**Adding a rule.** Put it in the feature file it belongs to, or in a new `<file>.py` / `<file>.yaml` in the feature's folder. Give it
every metadata field: id (`<family>.<name>`), level, phenomenon (= the folder), feature (= the file stem), origin, status,
statement, good / bad examples, blimp. Then:
`udgames lint langs/en`, `py langs/en/tools/check_examples.py` (the examples must behave as documented),
`py langs/en/tools/readme.py --json dev.json`, and `udgames validate langs/en --split dev`. Write rules from dev only.

## Protocol and results

BLiMP is split by item index within each paradigm: dev = index mod 4 in {0, 1} (33,500 pairs), test = 2 (16,750),
val = 3 (16,750; held out, every look logged in `looks.log`). "Both right" = the good sentence is not flagged and the bad one is.
**The gate**: a rule that fires on a good dev sentence, or on more than 0.1% of the held-out treebank sentences (EWT dev + test,
GUM test, re-parsed), is `soft` (a hint); otherwise `hard` (an error).

Dev and test together form the development set (50,250 pairs). Before val look #4, the gate was also run on test; it made two
rules soft: `verbform.to_inflected` (one good test sentence) and `ellipsis.adjective_without_noun` (0.11% of the treebank).

| split | both right | 95% CI | good flagged |
|---|---|---|---|
| dev + test | 87.0% (43,701 / 50,250) | 86.7–87.3 | 1,328 (2.6%) |
| val (look #4, version ee4586fc6f) | 86.6% (14,502 / 16,750) | 86.1–87.1 | 455 (2.7%) |

On the gate treebank (4,670 real sentences), hard rules flag 0.28% of sentences and any rule (hard or soft) flags 5.5%.

By BLiMP feature (both right, good flagged):

| feature | paradigms | dev + test | val (95% CI) |
|---|---|---|---|
| quantifiers | 4 | 99.5% (0.5%) | 99.5% (98.8–99.8) (0.5%) |
| determiner_noun_agreement | 8 | 96.8% (1.1%) | 96.5% (95.5–97.2) (1.2%) |
| subject_verb_agreement | 6 | 91.0% (2.6%) | 90.8% (89.2–92.2) (3.1%) |
| npi_licensing | 7 | 90.6% (2.2%) | 89.9% (88.4–91.3) (2.0%) |
| anaphor_agreement | 2 | 89.3% (1.3%) | 89.4% (86.4–91.8) (1.2%) |
| binding | 7 | 89.3% (3.0%) | 89.1% (87.6–90.5) (3.2%) |
| irregular_forms | 2 | 88.7% (0.2%) | 88.8% (85.7–91.3) (0.4%) |
| island_effects | 8 | 88.0% (4.7%) | 87.8% (86.3–89.2) (5.0%) |
| filler_gap_dependency | 7 | 86.3% (5.1%) | 86.7% (85.0–88.2) (5.1%) |
| ellipsis | 2 | 86.0% (3.7%) | 80.8% (77.1–84.0) (3.6%) |
| control_raising | 5 | 84.8% (0.7%) | 83.7% (81.5–85.6) (0.6%) |
| argument_structure | 7 | 74.2% (3.6%) | 75.6% (73.5–77.6) (3.3%) |
| s-selection | 2 | 35.1% (0.7%) | 28.8% (25.0–32.9) (1.2%) |

The weakest features depend on lexical semantics (which verbs want a human agent, which take an object), where the lexicon
deliberately stays silent on words it does not know.

**Where this pack comes from.** It was developed in an earlier (private) development repository. It moved here with
the same lexicon data and the same rules, split by feature. Checked on all 100,469 dev and test sentences (rule level and
message per sentence), the pack differs from the original only in two deliberate ways:
* `article.numeral_singular_noun` is soft. The dev gate said soft, but the original's gate script missed the rule.
* 2 sentences are no longer flagged by `binding.reflexive_subject`. The original's subject-verb rule rewrote a token's tag,
  which later rules then saw, so the result depended on rule order. The pack reads tags without changing them.

**Known BLiMP quirks the rules do not bend to** (they follow English grammar instead):
* some good sentences of distractor_agreement_relative_clause have agreement errors inside the relative clause
  ("Those girls that distracts Julia aren't …");
* some ellipsis_n_bar good sentences contain "five dirty chair";
* "There continues to be …" is marked bad, although *continue* is a raising verb.
