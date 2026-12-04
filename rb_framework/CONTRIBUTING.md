# Adding a language
1. `udgames new <code>`; edit `lang.yaml` (parser, benchmark path, UD treebank path). List every data file under `data:` with a
   pinned source URL, its licence and its sha256, then `udgames fetch-data <code>` (`docs/language-pack-spec.md`, "Data"). Paths are
   relative to the pack folder.
2. Parse once: any sentence missing from `cache/*.pkl` is parsed by the backend and cached (spaCy or Stanza; or point `cache` at your own parses, rows `(i, text, lemma, upos, xpos, deprel, head0, "Feat=Val|...")`).
3. `udgames validate langs/<code> --split dev` — read the per-phenomenon table; pick a phenomenon at 0%.
4. Write rules in `rules/<family>.yaml` from **dev pairs only**. Start declarative; use a plugin only when you need clause-level logic.
5. Re-run `validate`; check the gate column. A rule that hits good sentences or the treebank is demoted to soft — fix or exempt it.
6. Run `--split test` freely; run `--split val` as rarely as possible (each look is logged in `looks.log`).
7. Report: per-phenomenon table, both-right with CI, hard-only column, treebank flag rate, val look count, rules version hash.
Before a pull request: `python -m pytest` (with the data of every pack that has a golden test fetched).
Language-specific features (lexicon lookups, morphology) go in `adapter.py` (`feat(tok, name, T, pack)`, `chain_break`), never in the engine.
