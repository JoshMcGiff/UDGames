"""Golden test: langs/ga flags exactly what the original Irish bank flagged (langs/ga/baseline/, saved with `udgames flags`
from the original before it was moved): rule id, level and message, on all 1,510 dev and 4,910 IDT gold sentences.

The baseline is hashed (`udgames flags --hash`): every sentence and every message is stored as its sha256, so the repository
holds none of the benchmark or treebank text, and the comparison is still exact.

Data: IDT needs the fetched data (`udgames fetch-data ga`). Dev also needs Irish BLiMP and its parse caches, which are
distributed separately (lang.yaml data:, source: local); without them the dev tests are skipped. Only the 440 rules moved
from the original run (GA_ORIGINAL_ONLY=1), so rules added later do not show up as differences. Each split runs in its own
process, as `udgames equiv` does."""
import csv, hashlib, json, os, subprocess, sys
import pytest
from conftest import RB
from udgames import fetch
from udgames.core import LangPack
from udgames.equiv import compare

GA = os.path.join(RB, 'langs', 'ga')
BASE = os.path.join(GA, 'baseline')
pytestmark = pytest.mark.golden


def _ready():
    try: return not fetch.verify(LangPack(GA, load_code=False))
    except fetch.DataError: return False


def _has_benchmark():
    pk = LangPack(GA, load_code=False)
    return all(fetch.present(pk, p) for p in ('benchmark.tsv', 'parses_devtest.json', 'parses_val.json'))


needs_data = pytest.mark.skipif(not _ready(), reason='langs/ga data not fetched (udgames fetch-data ga)')
needs_benchmark = pytest.mark.skipif(not (_ready() and _has_benchmark()),
                                     reason='Irish BLiMP and its parse caches are distributed separately and not in langs/ga/data')


def _run(tmp_path, split, sentences, flagged, hard):
    out = tmp_path / f'ga_{split}.json'
    env = dict(os.environ, GA_ORIGINAL_ONLY='1', PYTHONIOENCODING='utf-8', PYTHONWARNINGS='ignore')
    subprocess.run([sys.executable, '-m', 'udgames', 'flags', GA, '--split', split, '--out', str(out)], cwd=RB, env=env, check=True)
    got = json.load(open(out, encoding='utf-8')); want = json.load(open(os.path.join(BASE, f'native_flags_{split}.json'), encoding='utf-8'))
    assert want.get('hashed'), 'the saved baseline must be the hashed form (it is versioned)'
    problems, diffs = compare(want, got, messages=True)
    assert problems == []
    assert diffs == [], f'{len(diffs)} sentences differ, e.g. {diffs[:3]}'
    items = got['items']
    assert (len(items), sum(bool(x['flags']) for x in items), sum(any(f[1] == 'hard' for f in x['flags']) for x in items)) == (sentences, flagged, hard)


@needs_data
def test_ga_matches_the_original_on_idt(tmp_path):
    _run(tmp_path, 'idt', 4910, 863, 224)


@needs_benchmark
def test_ga_matches_the_original_on_dev(tmp_path):
    _run(tmp_path, 'dev', 1510, 703, 557)


@needs_benchmark
def test_public_check_matches_the_baseline():
    """check(pack, text) gives, for dev sentences, exactly the flags the original saved for them (compared by hash)"""
    from udgames import check
    sha = lambda s: hashlib.sha256(s.encode('utf-8')).hexdigest()
    want = {x['text_sha256']: x['flags'] for x in json.load(open(os.path.join(BASE, 'native_flags_dev.json'), encoding='utf-8'))['items']}
    rows = [r for r in csv.DictReader(open(os.path.join(GA, 'data', 'benchmark.tsv'), encoding='utf-8'), delimiter='\t') if r['split'] == 'dev']
    texts = [t for r in rows for t in (r['bad'], r['good'])]
    sample = [t for t in texts if want.get(sha(t))][:15] + [t for t in texts if sha(t) in want and not want[sha(t)]][:5]
    assert len(sample) == 20
    for t in sample:
        r = check(GA, t)
        assert sorted([f['rule'], f['level'], sha(f['message'])] for f in r['flags']) == want[sha(t)], t
