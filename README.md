# UDGames

A language-independent rule bank for minimal-pair grammar checking over Universal Dependencies, with two language packs:

- **Irish (`ga`)**: 440 rules filed by Irish BLiMP phenomenon, each flag carrying a difficulty tier and an explanation.
- **English (`en`)**: 46 rules filed by BLiMP linguistic feature.

Everything is in [`rb_framework/`](rb_framework/); its [README](rb_framework/README.md) has the full documentation.

## Quick start

Python 3.10 or later.

```
cd rb_framework
pip install ".[stanza]"            # the engine + Stanza, to parse new text
udgames fetch-data ga              # UD Irish-IDT and BuNaMo, downloaded and checked against their sha256
udgames check ga "Tá mé ag ithe an úll."
```

`udgames check` prints a JSON object: a verdict (`ok`, `hint` or `error`) and each flag's rule, level, message, tier and
explanation. The first check downloads Stanza's Irish model. The same is available from Python
(`from udgames import check`) and over HTTP (`udgames serve ga`).

Tests: `pip install ".[test]"`, `udgames fetch-data ga`, then `python -m pytest`.

## Data

No data is redistributed. Every file a pack reads is listed in its `lang.yaml` with its source, licence and sha256, and
`udgames fetch-data` downloads it. The Irish BLiMP benchmark is not in this repository; it is available on request
(see [`rb_framework/langs/ga/README.md`](rb_framework/langs/ga/README.md)). Without it the Irish pack still checks any
text and runs on the IDT treebank.

## Licence

The code and the rules are MIT ([`rb_framework/LICENSE`](rb_framework/LICENSE)). Data keeps its own licence (listed in
each pack's `lang.yaml`).

## Citation

[citation to be added]
