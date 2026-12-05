# UDGames

<div align="center">

<a href="https://www.youtube.com/watch?v=aaBEIFi4cAw"><img src="https://img.youtube.com/vi/aaBEIFi4cAw/maxresdefault.jpg" alt="UDTelephone demo video" width="80%"></a>

**[▶️ Watch the demo video](https://www.youtube.com/watch?v=aaBEIFi4cAw)** &nbsp;·&nbsp; **[🎮 Download UDTelephone v1.0.0](https://github.com/JoshMcGiff/UDTelephone/releases/tag/v1.0.0)**

</div>

A language-independent rule bank for minimal-pair grammar checking over Universal Dependencies, with two language packs:

- **Irish (`ga`)**: 440 rules filed by Irish BLiMP phenomenon, each flag carrying a difficulty tier and an explanation.
- **English (`en`)**: 46 rules filed by BLiMP linguistic feature.

Everything is in [`rb_framework/`](rb_framework/); its [README](rb_framework/README.md) has the full documentation.

## Overview

<div align="center">
  <img src="./readme_assets/udgames_framework.png" alt="The UDGames framework: language packs, the check pipeline, and how UDTelephone uses it" width="100%">
</div>

UDGames is used by the language-learning game [UDTelephone](https://github.com/JoshMcGiff/UDTelephone) (server: [UDTelephone-server](https://github.com/JoshMcGiff/UDTelephone-server)).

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
