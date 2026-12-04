# udgames — a language-independent rule bank for minimal-pair grammar checking

One folder per language. Rules are declarative YAML over Universal Dependencies, split by family; Python is an escape hatch, not the default.
`udgames validate` runs the same protocol for every language: benchmark dev/test/val split → hard/soft gate against a UD treebank → one report.

```
langs/<code>/
  lang.yaml        pack_api, parser backend, benchmark, treebank, gate thresholds, word lists, data (source, licence, sha256)
  rules/*.yaml     one file per family (agreement, mutation, npi, word_order, ...)
  adapter.py       optional: language-specific feature hooks (feat, chain_break)
  plugins.py       optional: procedural rules, same return contract
  data/            the pack's data: fetched and verified by fetch-data (not versioned), or shipped with the pack
  looks.log        every val look is appended automatically (rules version, score)
```
The full contract between the engine and a pack is `docs/language-pack-spec.md`.

## Install
```
pip install .                    # from this folder; Python 3.10+, needs only PyYAML
pip install ".[stanza]"          # + live parsing with Stanza (ga: any text that is not in its parse cache)
pip install ".[en]"              # + what langs/en needs (Stanza, lemminflect, wn); then: udgames fetch-data en
udgames fetch-data ga            # then run from the folder that holds langs/ (or set UDGAMES_PACKS to it)
```
Tests:
```
pip install ".[test]"
udgames fetch-data ga            # the golden test needs it; it is skipped without
python -m pytest                 # unit tests (a small throw-away pack) + the golden test: langs/ga against langs/ga/baseline
```
The golden test runs on IDT with the fetched data alone; its dev part also needs Irish BLiMP and its parses (distributed
separately), and is skipped without them. CI (`.github/workflows/ci.yml`) runs the tests on Linux with Python 3.10 to
3.12 and on Windows with 3.12. CI has no Irish BLiMP, so it runs the IDT golden test and the isolation test
(`langs/ga/tools/isolation_test.py`) on IDT only; run both locally with the benchmark for dev too.

The package is the engine only. A language pack is a folder, named by its path or by its code (`langs/<code>` under
the working folder, or under `$UDGAMES_PACKS`). `python -m udgames ...` works without installing.

## Commands
```
udgames new <code>                       scaffold a pack
udgames fetch-data <code>                download the pack's data into langs/<code>/data and verify every sha256
udgames lint langs/<code>                load + check every rule
udgames validate langs/<code> --split dev|test|val [--report r.md] [--json r.json]
udgames check <code> "text"               the JSON result for one text: flags with level, message, tier, explanation (docs/api/)
udgames serve <code> [--port 8000]       the same over HTTP: POST /check, GET /health
```
From Python: `from udgames import check; check('ga', 'Tá Seán ag ólann tae.')` returns that JSON object as a dict
(`docs/api/check-response.schema.json`).
Val is the held-out split (index mod 4 == 3 within each benchmark file; dev = 0,1; test = 2). Write rules from dev only. Every val run is logged.

## Rule kinds
**relation** — pick tokens by `match`, move to a `target` (self | head | next | prev | np_head_right | child), test `target_match`, then `flag`:
`{incompatible: true, feature: Number, self: {list: det_number}, pairs: [[sg, pl]]}` or `{always: true}`.
**sequence** — consecutive token constraints; items may carry `opt: true` / `repeat: true`. `{self}` = first token, `{target}` = last matched.
**sentence** — `first:` constraint + `contains:` sequence anywhere.
**plugin** — `plugin: fn_name` → `fn(T, pack) -> [(sub_id, message)]` from `plugins.py`.

## Token constraints (all keys optional, all must hold)
`upos tag dep lemma form form_in lemma_in form_re lemma_re feat not prev next sentence_final`
`form_in` / `lemma_in` name a list in `lang.yaml`. `feat: {Number: sg}` goes through `pack.feat`: adapter → `lists` (irregular_plural/irregular_singular/number_ambiguous) → `tag_number` → UD morph.
`exempt:` is a list of `{self|target|before_self|after_self|after_target: constraint}`; a rule is skipped if any entry fully matches. **Quote 'no', 'yes', 'on', 'off'** (YAML booleans) — the loader raises if you forget.

## The gate
For every rule the validator counts hits on benchmark good sentences and on treebank sentences, and suggests `hard` only if good hits ≤ `good_max_hits` and treebank rate ≤ `treebank_max_rate`; otherwise `soft` (⚠ in the report). Hard = fail; soft = "uncertain/hint". Both count as flagged in both-right.

## Status of the packs in this repo
- **en**: the English bank, 46 rules filed by feature: the 13 BLiMP linguistic features + 4 beyond BLiMP (articles, verb
  forms, pronoun case, comparison). 27 rules are Python, 19 YAML; the adapter runs both on Stanza parses. Its lexicon is
  built at fetch time from pinned sources (UD EWT + GUM counts, VerbNet 3.4, Open English WordNet 2024, the NLTK names
  list). BLiMP dev 87.1%, test 86.7% (val: see `langs/en/looks.log`). Layout, data and results: `langs/en/README.md`.
- **ga**: the whole Irish bank (440 rules), filed by Irish BLiMP phenomenon. Its language services (BuNaMo, mutation
  state, verb slots) are in `adapter.py`, and the rules are moved verbatim from the original Python. It flags exactly what
  the original does on all 1,510 dev and 4,910 IDT gold sentences (`langs/ga/baseline/`), with the original's Python files unavailable.
  434 rules are Python and 6 are YAML. Layout and how to add a rule: `langs/ga/README.md`.

A pack whose rules need more than UD fields can run them itself: its `adapter.py` defines `native_check(text, pack)` (and
`load_gold` for treebank sentences), and the engine uses that instead of `rules/*.yaml` (en, ga).

## Licence
The code and the rules are MIT (`LICENSE`), including the mined rules and the mutation table of the Irish pack.

No data is redistributed. Every data file a pack reads is listed in its `lang.yaml` with its source, licence and
sha256, and lives in the pack's `data/` folder, which is not versioned:
* fetched from its source by `udgames fetch-data`: the UD treebanks (CC BY-SA / CC BY), BuNaMo (ODbL / DbCL), English BLiMP (CC BY),
  VerbNet 3.4, Open English WordNet 2024 (CC BY), the NLTK names corpus;
* built locally from fetched files by the pack (`derived_from`, also not versioned): BuNaMo's index; the English lexicon
  (treebank counts, VerbNet facts, the OEWN database);
* distributed separately (`source: local`): Irish BLiMP and the Stanza parses of its sentences. Put them in
  `langs/ga/data/` by hand, or `udgames fetch-data ga --from <folder>`.

**Irish BLiMP.** The full benchmark is not in this repository; it is available on request from josh.mcgiff@ul.ie.
Rule examples taken from it are shown as `[Irish BLiMP dev pair N]`. A small number of short phrases and sentences
from Irish BLiMP remain in rule messages: they are retained verbatim from the original rule bank, so that the pack's
output stays exactly the original's. `langs/ga/tools/leak_check.py` lists each of them (61, with the reason) and fails
on any other benchmark text in the repository.

The saved reference flags in `langs/ga/baseline/` hold no sentence or message text, only sha256 hashes, plus rule ids
and levels (`udgames flags --hash`).
