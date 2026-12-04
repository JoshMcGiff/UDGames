# Baselines for the Irish pack

Each script runs a system on one split of Irish BLiMP (`--split dev`, the default, or `--split val`) and writes a
results CSV to `out/`. Every CSV has the columns of `test_pairs.py --out`, one row per sentence, so one scorer
(`common.score`, using `udgames.validate`'s `wilson` and `report`) scores them all.

| script | system | CSVs |
|---|---|---|
| `rulebank_csv.py` | this pack (the reference: it reproduces `udgames validate`'s numbers) | `rulebank_<split>.csv` |
| `gramadoir_baseline.py` | An Gramadóir 0.70, local Perl module, every message / grammar-type messages only | `gramadoir_all_<split>.csv`, `gramadoir_grammar_<split>.csv` |
| `llm_baseline.py` | a Hugging Face Llama-3-8B as a judge, fixed prompt `prompts/llm_judge.yaml`, temperature 0 | `llm_single_<split>.csv`, `llm_forced_<split>.csv` |
| `score.py` | rescores any of these CSVs and prints one comparison table | |

**Scores.** These are the same as `udgames validate`'s:
- **both right:** the bad sentence is flagged and the good one is not.
- **hard-only both right:** the same, but counting only `fail` verdicts.
- **good flagged:** false alarms.

Each is given with a Wilson 95% interval. The forced-choice LLM task also reports BLiMP accuracy over all 2N
presentations, its order bias, and how often the unconstrained greedy token was a label.

**Fixed before any val run.** These are decided on dev only and are not changed after a val run:
- the prompt file, whose sha256 goes into each run's `.meta.json`;
- the Gramadóir type mapping, `gramadoir_types.tsv`: grammar is a message about a word in its context, and lexical is
  a message about a word on its own. The file explains how the mixed types were decided.

A `--split val` run is a look at val: it is logged in `langs/ga/looks.log`. `--type-stats` and `--limit` are refused
on val.

**Pair ids.** By default a pair's id is `<split>:<row>`. With `--ids`, a script uses the original ids from a
`test_pairs.py`-style TSV of the same split (`blimp_devtest.tsv` for dev, `blimp_split_val.tsv` for val), so the CSVs
join `pair_review.tsv` and the rule bank's older CSVs. The script checks that the TSV holds the same pairs in the same
order.

**Requirements.**
- Gramadóir: Perl with `cpanm Lingua::GA::Gramadoir`. No sentence is sent to the web service.
- LLM: `torch`, `transformers`, and `bitsandbytes` for `--quant 8bit` (the default; fits a 16 GB GPU). You also need
  access to the gated `meta-llama` models on Hugging Face.

**Data.** `out/` holds benchmark sentences, and git ignores it. Never commit it, and never paste examples from it into
these files.
