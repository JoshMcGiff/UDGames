"""langs/ga's structure, without its data: lang.yaml, the registry, the rule order and the rule files agree."""
import os
import pytest
from conftest import RB
from udgames import fetch
from udgames.core import LangPack

GA = os.path.join(RB, 'langs', 'ga')


@pytest.fixture(scope='module')
def ga():
    return LangPack(GA)


def test_data_section(ga):
    d, files = fetch.spec(ga)
    assert d == os.path.join(GA, 'data')
    urls = [f['source'] for f in files if f.get('source', '').startswith('http')]
    assert urls and all('/master' not in u and '/main' not in u for u in urls)          # pinned, not a branch
    assert all(f.get('licence') for f in files)


def test_registry_order_and_rule_files(ga):
    A = ga.adapter
    reg = A.read_registry(ga); order = A.read_order(ga)
    assert len(reg) == 440 and len(order) == len(set(order)) and set(order) == set(reg)
    specs = A.load_rule_files(ga, reg)
    assert set(specs) == set(reg)
    assert {s['level'] for s in specs.values()} == {'hard', 'soft'}
    assert sum(s['level'] == 'hard' for s in specs.values()) == sum(r['level'] == 'hard' for r in reg.values())


def test_no_original_bank_imports(ga):
    assert [x for x in ga.adapter.original_imports(ga) if 'verb_lexicon' not in x[2]] == []


def test_paths_relative(ga):
    assert not os.path.isabs(ga.cfg['treebank']['path']) and not os.path.isabs(ga.cfg['benchmark']['path'])
