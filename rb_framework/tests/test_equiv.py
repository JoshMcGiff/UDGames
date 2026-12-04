"""rb equiv: comparing two flag dumps, and using a saved dump in place of a pack."""
import json
import pytest
from udgames.equiv import _run_child, collect, compare


def dump(items, split='dev'):
    return {'pack': 'x', 'version': '0' * 10, 'split': split, 'families': None, 'phenomena': None,
            'items': [{'key': k, 'text': t, 'flags': f} for k, t, f in items]}


A = dump([('dev:0:good', 'a', []), ('dev:0:bad', 'b', [['r.one', 'hard', 'm1']])])


def test_identical():
    assert compare(A, A, messages=True) == ([], [])


def test_level_difference():
    B = dump([('dev:0:good', 'a', []), ('dev:0:bad', 'b', [['r.one', 'soft', 'm1']])])
    problems, diffs = compare(A, B)
    assert problems == [] and len(diffs) == 1 and diffs[0][0] == 'dev:0:bad'


def test_message_only_with_messages():
    B = dump([('dev:0:good', 'a', []), ('dev:0:bad', 'b', [['r.one', 'hard', 'other']])])
    assert compare(A, B)[1] == [] and len(compare(A, B, messages=True)[1]) == 1


def test_count_matters():
    B = dump([('dev:0:good', 'a', []), ('dev:0:bad', 'b', [['r.one', 'hard', 'm1'], ['r.one', 'hard', 'm1']])])
    assert len(compare(A, B)[1]) == 1


def test_input_mismatch():
    B = dump([('dev:0:good', 'a', []), ('dev:0:bad', 'not b', [])])
    assert compare(A, B)[0] and compare(A, dump([('dev:0:good', 'a', [])]))[0]


def test_saved_dump_in_place_of_a_pack(tmp_path):
    p = tmp_path / 'f_dev.json'; p.write_text(json.dumps(A), encoding='utf-8')
    assert _run_child(str(tmp_path / 'f_{split}.json'), 'dev', None, None) == A
    with pytest.raises(RuntimeError, match='split'): _run_child(str(p), 'idt', None, None)
    with pytest.raises(RuntimeError, match='filters'): _run_child(str(p), 'dev', ['verb'], None)


def test_collect_on_a_pack(toy_pack):
    D = collect(toy_pack, 'dev')
    assert [x['key'] for x in D['items']] == ['dev:0:good', 'dev:0:bad'] and 'path' not in D
    assert D['items'][1]['flags'] == [['agreement.det_noun', 'hard', "'these dog': a plural determiner before a singular noun"]]
    T = collect(toy_pack, 'idt')
    assert len(T['items']) == 1 and T['items'][0]['flags'] == []


def test_hashed_dump_holds_no_text_and_compares_exactly():
    from udgames.equiv import hash_dump
    H = hash_dump(A)
    assert H['hashed'] and hash_dump(H) is H
    assert 'm1' not in json.dumps(H) and '"b"' not in json.dumps(H)
    assert compare(H, A, messages=True) == ([], []) and compare(A, H, messages=True) == ([], [])
    B = dump([('dev:0:good', 'a', []), ('dev:0:bad', 'b', [['r.one', 'hard', 'm2']])])
    assert compare(H, B)[1] == [] and len(compare(H, B, messages=True)[1]) == 1
    assert compare(H, dump([('dev:0:good', 'a', []), ('dev:0:bad', 'c', [])]))[0]       # a different sentence: input problem
