# langs/ga — the Irish rule bank as a modular udgames language pack

440 rules, filed by Irish BLiMP phenomenon. All the code is in this folder, and all the data it reads is in `data/`
(see "Data" below). The rules were moved from the original Irish rule bank (rulebank.py, grammar_rules.py,
lexicon_retag.py …) verbatim, and flag exactly what it flags. That was checked on all 1,510 dev sentences and all 4,910
IDT gold sentences (rule id, level and message), from a clean checkout with only fetched data (`tools/isolation_test.py`).

## Data

`udgames fetch-data ga` fills `data/` and checks every file against its sha256 in `lang.yaml`:

| file | source | licence |
|---|---|---|
| `ga_idt-ud-{train,dev,test}.conllu` | UD Irish-IDT r2.17 (downloaded) | CC BY-SA 3.0 |
| `bunamo_data/BuNaMo-master.zip` | BuNaMo, Foras na Gaeilge, at commit 335bb10 (downloaded) | ODbL 1.0; contents DbCL 1.0 |
| `bunamo_data/bunamo_index.json` | built from the zip by `adapter.prepare_data` | as BuNaMo |
| `benchmark.tsv` | Irish BLiMP, the minimal pairs (distributed separately; optional) | its own |
| `parses_devtest.json`, `parses_val.json` | Stanza parses of the benchmark sentences (distributed separately; optional) | as Irish BLiMP |
| `mutation_rules.tsv` | the hand-written mutation table (shipped with the pack) | MIT |

Irish BLiMP and its parses are not in this repository; the benchmark is available on request from josh.mcgiff@ul.ie. A small
number of short phrases and sentences from it remain in rule messages, retained verbatim from the original bank
(`tools/leak_check.py` lists them). Put the benchmark in `data/` by hand, or run
`udgames fetch-data ga --from <folder>`. Without them, ga still checks any text, parsing it live with Stanza, and still
runs on IDT; `validate` and the dev part of the golden test need them. `baseline/` holds the original bank's flags as
hashes only (`udgames flags --hash`).

The pack refuses to run on data that is missing or does not match. The IDT files are byte-identical to the ones the
original bank was measured on; the BuNaMo archive is a different download of the same commit (its top folder is named
after the commit), and the index built from it has exactly the same 42,832 entries.

## Layout

```
langs/ga/
  lang.yaml          benchmark, treebank, gate thresholds, data dir, word lists for YAML rules
  adapter.py         the Irish language services + the pipeline:
                       - a marked section: the Retagger (lexicon_retag.py moved verbatim): BuNaMo lookups, mutation state,
                         verb slots, noun case facts ... recorded on every token as attributes (t.mutstate, t.vslots, t.isvn, ...)
                       - glue: loads the rule files, runs every rule on every sentence, udgames lint
  sentence.py        the data model (Tok, Sent), the CoNLL-U reader, the Stanza parse + its JSON cache (from rulebank.py)
  helpers/
    __init__.py      rule(): how a Python rule is evaluated (find / skip / holds / message, as rulebank.evaluate)
    <module>.py      code shared by several rule files, one file per ORIGINAL module (case_rules.py, verb_rules.py, morph.py ...):
                     some names mean different things in different original modules, so they are not merged
  phenomena/<NN_name>/
    <feature>.py     the Python rules of one feature file (+ the code only they use)
    <feature>.yaml   window-pattern rules of the same feature file (udgames sequence rules; only 6 so far, in 9 and 10)
    README.md        table of the rules (statement, examples, level), made by tools/readme.py
  core/              rules that are not about one phenomenon (orthography, the mutation table, lexicon, parse sanity, label)
  mined/             72 word-order rules mined from IDT: mined.yaml (data) + mined.py (turns each row into a rule)
  data/              the data (above): fetched files (not versioned) + the parse caches and the mutation table
  registry.tsv       one row per rule: id, level, family, phenomenon, feature, file, placement_confidence, origin
  rule_order.txt     the order the rules run in (the original bank's order for the 440 original rules)
  tiers.yaml         difficulty tier per phenomenon, returned by the API with each flag (draft; assigned by the authors, not validated)
  baseline/          the original bank's flags on dev and IDT (udgames flags), the reference for udgames equiv
  tools/             gates.sh, check_examples.py, isolation_test.py, leak_check.py, readme.py, baselines/ ...
  phase0/            how the 440 rules were filed by phenomenon (mapping.py, review.md). Placement organises the code; it is
                     not evidence of which phenomenon a rule tests
```

Per sentence: text → `sentence.stanza_sents` (cached parse) → `Retagger.retag` (fixes UPOS with BuNaMo, records the token
attributes) → every rule in `rule_order.txt`. Treebank (gold) sentences: `sentence.read_conllu` → `Retagger.annotate`.
A failing instance of a `hard` rule is a fail; one of a `soft` rule is a hint. Both count as flagged in "both right".

Lines in the moved code that are not verbatim are marked with a comment that names the original:
`# RELINKED (was: import morph as MO)` points an import at the pack's own copy (`import ga_helpers.morph as MO`), and
`RELOCATED` marks the one path constant that points at `data/mutation_rules.tsv`. Every block keeps its provenance line
(`# from grammar_rules.py:176 (verbatim)`).

## How to add a rule

Write rules from **dev** only. Never look at val to make or tune a rule: every `--split val` run is logged in `looks.log`.

1. **Choose where it goes.** Pick the phenomenon folder and the feature file that fit (see each `phenomena/<NN>/README.md`).
   The id is `<family>.<name>`, e.g. `number.ceithre_lenition`. The family is the first part; `--families` filters on it.
2. **Add a row to `registry.tsv`** (tab-separated, in this column order):

       number.ceithre_lenition	hard	number	6_numbers	numerals	numerals	high	new

   `level` is `hard` or `soft`; `file` is the feature file's name without extension; `origin` is free text (the moved
   rules say `v1` or `v2`; use something like `new`).
3. **Append the id to `rule_order.txt`.** Order only changes the order of messages, not which sentences are flagged.
4. **Write the rule** in `phenomena/6_numbers/numerals.py` (Python) or `numerals.yaml` (YAML), with this metadata.
   The loader refuses a rule whose phenomenon, feature, file, level, placement_confidence or origin disagree with its row:

   ```python
   dict(id='number.ceithre_lenition', level='hard', phenomenon='6_numbers', feature='numerals',
        placement_confidence='high', origin='new', status='new',
        statement='After ceithre a noun is lenited (ceithre bhád).',          # one sentence, shown in the README table
        good={'text': 'Tá ceithre bhád ann.', 'split': 'constructed'},       # where the example comes from: 'dev' for a
        bad={'text': 'Tá ceithre bád ann.', 'split': 'constructed'},         # dev pair, else name the source; never val
        check=rule('number.ceithre_lenition', find, message, holds=holds)),  # append it to RULES
   ```

   * **Python** (`from ga_helpers import rule`): `find(sent)` returns the instances to check (tuples of tokens);
     `holds(sent, inst)` is true when the instance is correct; the rule flags every instance where it is false, with
     `message` (a string, or `message(sent, inst)`). The optional `skip(sent, inst)` returns a reason to ignore the
     instance. `sent.tokens` are 1-based (`t.id`); there are `sent.by_id(i)`, `sent.head_of(t)` and `sent.children(t, 'obj')`.
     Tokens have the UD fields (`form lemma upos feats head deprel`) and the Retagger's attributes; read optional ones with
     `getattr(t, 'mutstate', None)`. `udgames lint langs\ga` lists which rules read which of the 59 attributes.
     Shared code you need from another file: `from ga_helpers.case_rules import _lc, _at`.
     Some rule names get extra exemptions in `ga_helpers.grammar_rules.v2_exempt` (`helpers/__init__.py: V2_EXEMPT_NAMES`);
     a rule with such a name must be a Python rule.
   * **YAML**: the udgames rule kinds (`sequence`, `relation`, `sentence`; see the framework `README.md`) on the UD fields only
     (`form lemma upos dep feat ...`; `form_in` names a list under `lists:` in `lang.yaml`). The Retagger's attributes are
     not visible to YAML rules: a rule that needs them is a Python rule.
5. **Run the checks** (PowerShell, from `rb_framework/`):

       udgames lint langs\ga                                   # the rule file agrees with registry.tsv
       py langs\ga\tools\check_examples.py --phenomena 6_numbers   # the bad example is flagged, the good one is not
       udgames validate langs\ga --split dev --report dev_report.md   # dev numbers; the rule's hits on IDT gold
       bash langs/ga/tools/gates.sh                             # the original 440 rules still flag exactly what they did
       py langs\ga\tools\readme.py 6_numbers                    # rewrite phenomena/6_numbers/README.md

   The report's gate suggests `hard` only if the rule flags no good dev sentence and at most 0.1% of IDT gold sentences.
   The report gives counts per rule. To see the sentences, `udgames flags langs\ga --split dev --families number --out
   C:\full\path\flags.json` writes every flag (rule, level, message) per dev sentence, for one family; `--split idt` does
   the treebank. Give `--out` a full path.

## How to change or remove a rule

Edit it where it is. The equivalence gates in `tools/gates.sh` run only the rules with `status: migrated`. So a changed
original rule shows up as differences in `udgames equiv` (against `baseline/`). That is expected. Record the change in
the commit message, and keep the `moved_from` field as the pointer to the original. To remove a rule, delete it from
its file, from `registry.tsv` and from `rule_order.txt`.

## The gates

| tool | checks |
|---|---|
| `udgames lint langs\ga` | rule files vs registry; nothing in the pack imports or reaches the original bank |
| `udgames equiv baseline/native_flags_{split}.json langs/ga --split all --messages` | same flags as the original (set `GA_ORIGINAL_ONLY=1` once rules have been added) |
| `tools/isolation_test.py` | a clean checkout of the committed pack, with only its fetched data, flags exactly the baseline |
| `tools/check_examples.py` | each rule's bad example is flagged by it and its good example is not |

None of them needs the original bank: its flags are saved in `baseline/` (as hashes).

## Things to know

* **12 rules cannot be shown firing in udgames** (`no_example` in their metadata). The 5 `label.*` rules need the intended
  tense or lemma passed in with the sentence; `lexicon.unknown_word` runs only with `GA_STRICT_UNKNOWN=1`; and 6 rules
  need a parse this parser does not produce (each rule's `no_example` says which).
* **One import is left as it was:** `Retagger.__init__` imports `verb_lexicon` only when a `--verbs` list is given. The
  pack never gives one (`verbs_file=None`), so that module was not moved; `udgames lint` lists the line.
* In the moved `lexicon_retag._find`, `__file__` is now `adapter.py`. It looks in the working folder first, which the
  adapter sets to `data/` while the Retagger loads, so it finds `data/bunamo_data/`.
* Native quirks were kept, not fixed: `copula.copula_unemphatic_name` suggests "Is mése Máire"; `pron.tu_tu`'s own note
  example is excluded by its code; `ordinal_h` is defined twice, and the later definition is the live one.

## Using this layout for another language

Copy `lang.yaml`, the glue part of `adapter.py` (everything outside the marked section), `helpers/__init__.py` (`rule()`),
`registry.tsv` (header only), an empty `rule_order.txt` and the `phenomena/` folder scheme. Then replace the language-specific
parts:
* the marked section of `adapter.py`: your language services (what the rules read on each token);
* `sentence.py`: your parser, or keep the CoNLL-U reader and the Stanza call with your language's model;
* the `data:` dir in `lang.yaml`.

Rules that need only UD fields can be YAML from the start (`rb_framework/README.md`).
