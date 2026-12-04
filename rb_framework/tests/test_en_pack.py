"""langs/en's structure (without its data): lang.yaml pins every file, every rule is filed by feature with complete metadata, the
feature READMEs list every rule. With the data (udgames fetch-data en): every rule's documented example pair behaves as documented."""
import os
import pytest
from conftest import RB
from udgames import fetch
from udgames.core import LangPack

EN = os.path.join(RB, 'langs', 'en')
pytest.importorskip('lemminflect')            # the rule modules import it (pip install ".[en]")
pytest.importorskip('yaml')


@pytest.fixture(scope='module')
def en():
    return LangPack(EN)


def test_data_section(en):
    d, files = fetch.spec(en)
    assert d == os.path.join(EN, 'data')
    urls = [f['source'] for f in files if f.get('source', '').startswith('http')]
    assert urls and all('/master' not in u and '/main' not in u and '/heads/' not in u for u in urls)      # pinned, not a branch
    assert all(f.get('licence') for f in files)
    assert {f['path'] for f in files if 'derived_from' in f} == {'derived/mined.json', 'derived/verbnet.json', 'derived/wn/wn.db'}
    assert not any(f.get('source') == 'pack' for f in files)                       # nothing redistributed with the pack


def test_rule_files_by_feature(en):
    specs = en.adapter.load_rule_files(en)                                         # raises on missing / mismatched metadata
    assert len(specs) == len({s['id'] for s in specs}) == 46
    phs = sorted({s['phenomenon'] for s in specs})
    assert len(phs) == 17 and phs[0] == '01_anaphor_agreement' and phs[-1] == '17_comparison'
    assert {s['level'] for s in specs} == {'hard', 'soft'}
    for s in specs:
        assert s['id'].split('.')[0] and s['statement'].endswith(('.', ')')) and s['good']['text'] != s['bad']['text']


def test_feature_readmes_list_every_rule(en):
    for s in en.adapter.load_rule_files(en):
        readme = open(os.path.join(EN, 'phenomena', s['phenomenon'], 'README.md'), encoding='utf-8').read()
        assert f"| {s['id']} |" in readme, f"{s['id']} missing from {s['phenomenon']}/README.md (py langs/en/tools/readme.py)"


def test_rule_info_needs_no_data(en):
    info = en.adapter.rule_info(en)
    assert len(info) == 46 and all(v['explanation'] and v['phenomenon'] and v['feature'] for v in info.values())


def test_paths_relative(en):
    assert not os.path.isabs(en.cfg['benchmark']['path'])
    assert not any(os.path.isabs(p) for p in en.cfg['treebank']['path'])


needs_data = pytest.mark.skipif(bool(fetch.verify(LangPack(EN, load_code=False))), reason='langs/en data not fetched (udgames fetch-data en)')


@needs_data
def test_examples_behave_as_documented():
    pytest.importorskip('stanza'); pytest.importorskip('wn')
    import importlib.util
    spec = importlib.util.spec_from_file_location('en_check_examples', os.path.join(EN, 'tools', 'check_examples.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    bad, n = m.problems()
    assert n == 46 and bad == []
