"""en_core: the shared code of the English rules (langs/en). The adapter registers this folder as the package `en_core`.

  lexicon.py    the lexicon: mined treebank counts, VerbNet, Open English WordNet, curated closed classes (read from data/ only)
  sentence.py   the sentence view + the analyses several feature files share (gaps, fillers, islands, subjects, irregular forms)
  verbnet.py    builds data/derived/verbnet.json from the pinned VerbNet archive (adapter.prepare_data)
  mine.py       builds data/derived/mined.json from the pinned UD treebanks (adapter.prepare_data)
  curated.yaml  closed grammatical classes from reference grammars (part of the code)"""
