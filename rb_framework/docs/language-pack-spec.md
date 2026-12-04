# Language pack specification (pack_api 1)

A language pack is one folder that the engine can load, validate and run. This document is the contract between the
engine and a pack. `langs/en` (feature-organised YAML + Python rules over Stanza parses, run by its adapter) and `langs/ga` (a pack that runs its own rules) are
the two reference packs.

## Versioning

`lang.yaml` must start with `pack_api: 1`. The engine refuses a pack with any other value, or none.
`pack_api` changes when this contract changes in a way that breaks a pack. Adding an optional key or hook does not
change it.

## Folder layout

```
langs/<code>/
  lang.yaml        required: the pack's configuration (below)
  rules/*.yaml     declarative rules, one file per family (optional)
  plugins.py       Python functions named by `plugin:` rules (optional)
  adapter.py       language services and hooks (optional; see "Adapter hooks")
  data/            the pack's data: only fetched, verified files and files shipped with the pack (see "Data")
  cache/           parser output kept between runs (generated; not versioned)
  looks.log        every val run is appended here (generated; versioned)
```

**Paths.** Every path in `lang.yaml` is relative to the pack folder. The engine does not search the working folder
or the folders above the pack. A released pack contains no absolute path.

## lang.yaml

| key | required | meaning |
|---|---|---|
| `pack_api` | yes | `1` |
| `code` | yes | the pack's code, e.g. `ga`; rule flags and reports carry it |
| `name` | no | a human-readable name |
| `parser` | yes | `{backend: spacy, model: ...}`, `{backend: stanza, lang: ..., package: ..., no_ssplit: true, batch: 2000}` (`package`: a Stanza model package; `no_ssplit`: each text is one sentence; `batch` > 1: parse that many texts per Stanza call, default 1), `{backend: cache}` (parses only from `cache:`), or `{backend: native}` (the adapter parses; see `native_check`). `cache:` is a glob of pickled parses |
| `benchmark` | yes | minimal pairs: `{format: blimp_jsonl, path: <folder of *.jsonl>}` or `{format: tsv, path: <file>, good:, bad:, phenomenon:, split_col:}` (column names; defaults `good`, `bad`, `phenomenon`, `split`) |
| `treebank` | yes | `{path: <glob or list of globs>, mode: gold \| predicted, min_len: 3, max_len: 60}`. `gold` uses the CoNLL-U annotation; `predicted` re-parses the text |
| `gate` | no | `{treebank_max_rate: 0.001, good_max_hits: 0, min_bad_hits: 2}`: when the report suggests `hard` |
| `data` | yes | the data the pack reads (see "Data") |
| `lists` | no | word lists and value maps that rules name (`form_in`, `lemma_in`, `{list: ...}`) |
| `tag_number` | no | XPOS → `sg` / `pl`, when the parser's UD `Number` is unreliable |
| `rule_dirs` | no | extra folders or files hashed into the rules version (packs that keep rules outside `rules/`) |
| `families`, `phenomena` | no | run only these rule families / phenomena by default |
| `tiers` | no | a YAML file of difficulty tiers (below): metadata the API returns with each flag; no effect on the rules |

A pack may add keys of its own. The engine ignores keys it does not know.

**Benchmark splits.** If a TSV benchmark has no `split` column, the split comes from each pair's index within its
phenomenon: index mod 4 = 0 or 1 is `dev`, 2 is `test` and 3 is `val`. `val` is held out. Write rules from `dev`
only. Every `--split val` run of `validate` or `flags` is appended to `looks.log`.

## Data

Everything a pack reads that is not code is listed in `lang.yaml` under `data:`, with where it comes from, its
licence and its sha256:

```yaml
data:
  dir: data                         # relative to the pack; default data
  files:
    - path: ga_idt-ud-train.conllu  # relative to dir; no '..'
      source: https://raw.githubusercontent.com/UniversalDependencies/UD_Irish-IDT/r2.17/ga_idt-ud-train.conllu
      licence: CC BY-SA 3.0
      sha256: 4d3bc888ae5ca154ca13ce2605eb13e0460890f0dd194968042676291e0bcea8
    - path: blimp.zip               # a zip: unpack extracts the matching members, by file name, into dir/to
      source: https://github.com/alexwarstadt/blimp/archive/<commit>.zip
      licence: CC BY 4.0
      sha256: ...
      unpack: {members: 'blimp-*/data/*.jsonl', to: blimp}
    - path: bunamo_data/bunamo_index.json      # built by the pack's adapter.prepare_data(pack)
      derived_from: bunamo_data/BuNaMo-master.zip
      licence: ODbL 1.0
    - path: parses_devtest.json     # shipped with the pack (versioned in data/)
      source: pack
      licence: ...
      sha256: ...
```

* `source` is one of three things:
  * a URL: `fetch-data` downloads it;
  * `pack`: the file is versioned with the pack;
  * `local`: someone puts the file there by hand, and `fetch-data` only verifies it.
* `licence` is required on every file. `sha256` is required on every file except a derived one.
* Pin a URL to a fixed version (a release tag or a commit), never to a branch.
* `optional: true` marks a file the pack can run without. An optional file that is absent is not a problem; one that
  is present must still match its sha256. Example: a benchmark distributed separately, which only `validate` needs.
* A derived file has no `sha256`, because it may record when it was built. It must be built only from files that do
  have one. A pack that lists derived files defines `adapter.prepare_data(pack)`.
* The pack reads data **only** from `dir`, and must refuse to run on data that is missing or does not match. An
  adapter calls `udgames.fetch.require(pack)` before it loads anything.
* Fetched files are not versioned. Add them to `data/.gitignore`. Do not version data whose licence does not allow
  redistribution. A reference result made on such data can be versioned as `udgames flags --hash`, which stores only
  sha256 hashes of the texts and messages.

`udgames fetch-data <code>` downloads every file that is missing or does not match its sha256, and refuses a
download that does not match (nothing is kept). It then unpacks, calls `prepare_data`, and verifies everything.
`--from <folder>` copies the files from a local folder instead, with the same checks. That is how a file with
`source: local` gets in. `--check` only verifies, and lists absent optional files.
`fetch-data` reads `lang.yaml` without loading the pack's code, so it works before the pack's own dependencies are
installed.

## Rules

Declarative rules (`rules/<family>.yaml`) and their token constraints are described in `README.md`. Each rule has:
* an `id`, unique within the pack;
* a `level`, `hard` or `soft`;
* a `kind`, which is `relation`, `sequence` or `sentence`; a rule with `plugin: <fn>` has no `kind`.

A `plugin` function in `plugins.py` is called as `fn(T, pack)` and returns `[(rule_id, message), ...]`.

Tokens (`udgames.core.Tok`) have these fields:

| field | meaning |
|---|---|
| `i` | 0-based index |
| `t` | form |
| `l` | lemma |
| `pos` | UPOS |
| `tag` | XPOS |
| `dep` | relation |
| `h` | 0-based head index; the root points to itself |
| `feats` | dict of UD features |

## Adapter hooks

`adapter.py` is optional. The engine calls these functions if the adapter defines them:

| hook | called for | returns |
|---|---|---|
| `feat(tok, name, T, pack)` | the value of feature `name` for a token, before `lists` / `tag_number` / UD features | a value, or `None` to fall through |
| `chain_break(a, b, T, pack)` | whether the noun-phrase chain between tokens `a` and `b` is broken | bool |
| `native_check(x, pack)` | the pack runs all its rules itself; `x` is a text (when `parser.backend` is `native`) or an item of `load_gold` | `[(rule_id, level, message, rule_id), ...]` |
| `load_gold(pack, files)` | treebank sentences in `mode: gold`, in the form `native_check` takes | a list |
| `prepare_data(pack)` | `fetch-data`, after downloading: build the derived data files | nothing |
| `rule_info(pack)` | the API: every rule's phenomenon, feature and explanation (one sentence), for packs whose rules are not YAML | `{rule_id: {phenomenon, feature, explanation}}` |
| `lint(pack)` | `udgames lint`: the pack checks itself | nothing (prints) |

A pack with `native_check` replaces the engine's rule matching. Its rules need not be YAML (see `langs/ga/README.md`).
It must still return flags in the form above, with `level` set to `hard` or `soft`.

## Tiers

`lang.yaml` `tiers: tiers.yaml` names a file of difficulty tiers. The public API returns each flag's tier, so a game
can weigh a flag by the learner's level. Rule behaviour does not depend on it.

```yaml
tiers: [early, middle, late]        # the tier names, easiest first
phenomena: {1_verbal_morphology: early, 2_nouns_cases: late, core: null}
features: {relative_clauses: late}  # optional, overrides the phenomenon
rules: {copula.bi_cleft: late}      # optional, overrides both; null = no tier
```

A rule's tier is its entry under `rules`, else its feature's, else its phenomenon's, else none (`null`). A YAML rule
gives its phenomenon and feature as `phenomenon:` / `feature:` (the family by default); a pack whose rules are not YAML
gives them through `adapter.rule_info`. Say how the tiers were assigned: they are a claim about learners.

## Rules version

`validate` and `flags` record a version hash, which is also logged with every val run. It covers:
* the rules;
* `plugins.py`, `adapter.py` and `lang.yaml`;
* the `.py`, `.yaml` and `.tsv` files under each folder named in `rule_dirs`, and each file named there.

Fetched data is covered by its sha256 in `lang.yaml`.
