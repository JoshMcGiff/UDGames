# API (api_version 2)

The same result comes back three ways: from Python, from the command line, and over HTTP.

```python
from udgames import check, info
result = check('ga', 'Tá Seán ag ólann tae.')      # a pack code, a pack folder, or a loaded LangPack
info('ga')['tiers']                               # ['early', 'middle', 'late']: the pack's difficulty tiers, easiest first
```

```
udgames check ga "Tá Seán ag ólann tae."        # prints the JSON; without the text it reads stdin
udgames serve ga [--host 127.0.0.1] [--port 8000] [--max-chars 10000]
```

`check` returns a plain dict, ready for `json.dumps`, as described in
[check-response.schema.json](check-response.schema.json):

```json
{
 "api_version": "2",
 "pack": "ga",
 "pack_version": "7d58ce89f0",
 "text": "Tá Seán ag ólann tae.",
 "verdict": "error",
 "flags": [
  {"rule": "clause.ag_finite", "level": "hard",
   "message": "'ag' takes a verbal noun, not the finite verb 'ólann' (Tá Seán ag ól; Tá sé á ól).",
   "tier": "middle",
   "explanation": "Ag / á / chun take a verbal noun, not a finite verb (ag ól, not ag ólann)."},
  {"rule": "clause.ag_present_form", "level": "hard",
   "message": "After 'ag' comes a verbal noun, not the present-tense form 'ólann' (Bíonn Cathal ag léamh nuachtáin).",
   "tier": "middle",
   "explanation": "Ag takes a verbal noun, not a present-tense form (ag léamh, not ag léann)."}
 ]
}
```

* `verdict` is `error` if any flag is `hard`, `hint` if all flags are `soft`, and `ok` if there are none.
* `flags` come in the order the pack's rules run. A rule that fails at two places is listed twice.
* `pack_version` is the pack's rules version, the same hash that `validate` and `looks.log` record.
* A text may hold several sentences; their flags come in one list. An empty or blank text gives `ok`.
* `message` is about this sentence: what is wrong here. `explanation` is about the rule: its one-sentence description,
  the same for every flag of that rule, for a game to show as feedback. It is `null` if the pack has none.
* `tier` is the rule's difficulty tier, one of the pack's tiers (`info()`, `GET /health`), or `null`. It comes from the
  pack's tiers file (`lang.yaml` `tiers:`; for ga, `langs/ga/tiers.yaml`), which gives a tier per phenomenon, with
  optional overrides per feature and per rule.

## Tiers and what a flag costs

The tiers are **assigned by the authors and have not been validated against learner data or reviewed by a teacher**. They are metadata: rule behaviour, the
flags, their levels and messages, and the reference baselines do not depend on them. The API reports the tier; the
game decides what a flag costs, from its `level` and its `tier` against the learner's level. One policy:

| flag | rule's tier at or below the learner's level | rule's tier above the learner's level |
|---|---|---|
| `hard` | an error: costs points, show `message` and `explanation` | a hint: no cost, show `explanation` |
| `soft` | a hint | not shown, or a hint |
| tier `null` | as the level alone says | as the level alone says |

## HTTP

`udgames serve <pack>` serves one pack. Two packs need two servers, because a pack's adapter may keep process-wide state.
The server binds to `127.0.0.1` unless `--host` says otherwise. It has no authentication, so put a proxy in front of
it before exposing it. Requests to one pack are checked one at a time.

| request | response |
|---|---|
| `POST /check` with `Content-Type: application/json` and a body per [check-request.schema.json](check-request.schema.json): `{"text": "..."}`, optionally `"pack": "ga"` | `200`, [check-response.schema.json](check-response.schema.json) |
| `GET /health` | `200`, [health-response.schema.json](health-response.schema.json): status, api_version, pack, pack_version, max_chars, tiers |
| anything else | an error, [error.schema.json](error.schema.json): `{"api_version": "2", "error": {"code": ..., "message": ...}}` |

| status | `error.code` | when |
|---|---|---|
| 400 | `bad_request` | the body is not UTF-8 JSON or not an object; `text` is missing or not a string; an unknown field |
| 400 | `wrong_pack` | `pack` is given and is not the pack this server checks |
| 404 | `not_found` | another path |
| 405 | `method_not_allowed` | `GET /check`, `POST /health` |
| 413 | `too_large` | `text` is longer than `--max-chars`, or the body is over 1 MB |
| 415 | `unsupported_media_type` | the Content-Type is not `application/json` |
| 500 | `internal` | the check failed. The client gets no traceback; the server's stderr has it |

```
curl -s -X POST http://127.0.0.1:8000/check -H "Content-Type: application/json" -d '{"text": "Tá Seán ag ólann tae."}'
```

## Parsing and the first request

A pack with `parser: {backend: native}` (ga) parses inside its adapter. ga looks a text up in its parse cache
(`data/parses_*.json`). It parses any other text live with Stanza's Irish model, which needs `stanza` installed. The
first request loads the pack's lexicon and takes a few seconds; later requests take milliseconds.

## Versioning

The schemas describe exactly what api_version 2 sends and accepts (`additionalProperties: false`). Any change to the
fields, including a new one, comes with a new `api_version`. Version 2 added `tier` and `explanation` to each flag and
`tiers` to `GET /health`; everything else is as in version 1. The flags themselves can change from one pack version
to the next; `pack_version` says which rules produced them.
