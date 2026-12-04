"""Shared fixtures. `toy_pack` builds a small declarative pack (pack_api 1) in a temporary folder: three pre-parsed sentences
(parser backend cache, so no parser is needed), one hard and one soft rule, a TSV benchmark, a gold treebank in data/."""
import hashlib, os, pickle, sys, textwrap
import pytest

RB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if RB not in sys.path: sys.path.insert(0, RB)

# (i, form, lemma, upos, xpos, deprel, head (0-based; the root points to itself), feats)
PARSES = {
    'these dog barks': [(0, 'these', 'this', 'DET', 'DT', 'det', 1, 'Number=Plur'), (1, 'dog', 'dog', 'NOUN', 'NN', 'nsubj', 2, 'Number=Sing'),
                        (2, 'barks', 'bark', 'VERB', 'VBZ', 'root', 2, '')],
    'these dogs bark': [(0, 'these', 'this', 'DET', 'DT', 'det', 1, 'Number=Plur'), (1, 'dogs', 'dog', 'NOUN', 'NNS', 'nsubj', 2, 'Number=Plur'),
                        (2, 'bark', 'bark', 'VERB', 'VBP', 'root', 2, '')],
    'very very good': [(0, 'very', 'very', 'ADV', 'RB', 'advmod', 2, ''), (1, 'very', 'very', 'ADV', 'RB', 'advmod', 2, ''),
                       (2, 'good', 'good', 'ADJ', 'JJ', 'root', 2, '')],
}
RULES = textwrap.dedent('''\
    - id: agreement.det_noun
      level: hard
      kind: relation
      match: {form_in: det_pl}
      target: next
      target_match: {tag: NN}
      flag: {always: true}
      msg: "'{self} {target}': a plural determiner before a singular noun"
    - id: style.very_very
      level: soft
      kind: sequence
      seq: [{form: very}, {form: very}]
      msg: "'very' twice"
    ''')
TREEBANK = textwrap.dedent('''\
    # sent_id = 1
    # text = these dogs bark
    1\tthese\tthis\tDET\tDT\tNumber=Plur\t2\tdet\t_\t_
    2\tdogs\tdog\tNOUN\tNNS\tNumber=Plur\t3\tnsubj\t_\t_
    3\tbark\tbark\tVERB\tVBP\t_\t0\troot\t_\t_

    ''')


def write_pack(d, lang_extra='', pack_api=1, data_files=None):
    """write the toy pack into folder d; data_files: the data: files list (default: the treebank, shipped with the pack)"""
    os.makedirs(os.path.join(d, 'rules'), exist_ok=True); os.makedirs(os.path.join(d, 'cache'), exist_ok=True)
    os.makedirs(os.path.join(d, 'data'), exist_ok=True)
    open(os.path.join(d, 'rules', 'agreement.yaml'), 'w', encoding='utf-8').write(RULES)
    pickle.dump(PARSES, open(os.path.join(d, 'cache', 'parses.pkl'), 'wb'))
    open(os.path.join(d, 'benchmark.tsv'), 'w', encoding='utf-8').write('phenomenon\tgood\tbad\tsplit\nagreement\tthese dogs bark\tthese dog barks\tdev\n')
    tb = TREEBANK.encode('utf-8'); open(os.path.join(d, 'data', 'tb.conllu'), 'wb').write(tb)
    if data_files is None:
        data_files = f"    - {{path: tb.conllu, source: pack, licence: CC0-1.0, sha256: {hashlib.sha256(tb).hexdigest()}}}\n"
    api = '' if pack_api is None else f'pack_api: {pack_api}\n'
    open(os.path.join(d, 'lang.yaml'), 'w', encoding='utf-8').write(
        f"{api}code: toy\nname: toy pack\nparser: {{backend: cache, cache: 'cache/*.pkl'}}\n"
        "benchmark: {format: tsv, path: benchmark.tsv}\ntreebank: {path: 'data/*.conllu', mode: gold}\n"
        "gate: {treebank_max_rate: 0.001, good_max_hits: 0}\nlists:\n  det_pl: [these, those]\n"
        f"data:\n  dir: data\n  files:\n{data_files}{lang_extra}")
    return d


@pytest.fixture
def toy_pack(tmp_path):
    return write_pack(str(tmp_path / 'toy'))


@pytest.fixture
def schemas():
    import json
    d = os.path.join(RB, 'docs', 'api')
    return {n[:-len('.schema.json')]: json.load(open(os.path.join(d, n), encoding='utf-8')) for n in os.listdir(d) if n.endswith('.schema.json')}
