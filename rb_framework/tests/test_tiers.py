"""Difficulty tiers and rule explanations in the public API (api_version 2): metadata only, the flags do not change."""
import os
import pytest
jsonschema = pytest.importorskip('jsonschema')
from conftest import RB, write_pack
from udgames import api, check, info
from udgames.core import LangPack
from udgames.serve import make_server


def tiered_pack(tmp_path, tiers_yaml, name='p'):
    d = write_pack(str(tmp_path / name), lang_extra='tiers: tiers.yaml\n')
    p = os.path.join(d, 'rules', 'agreement.yaml'); s = open(p, encoding='utf-8').read()
    s = s.replace("- id: agreement.det_noun\n", "- id: agreement.det_noun\n  phenomenon: agreement\n  statement: A plural determiner needs a plural noun.\n")
    s = s.replace("- id: style.very_very\n", "- id: style.very_very\n  phenomenon: style\n")
    open(p, 'w', encoding='utf-8').write(s)
    open(os.path.join(d, 'tiers.yaml'), 'w', encoding='utf-8').write(tiers_yaml)
    return d


def test_tier_and_explanation(tmp_path, schemas):
    d = tiered_pack(tmp_path, 'tiers: [early, late]\nphenomena: {agreement: early, style: late}\n')
    r = check(d, 'these dog barks'); jsonschema.validate(r, schemas['check-response'])
    assert r['flags'][0]['tier'] == 'early' and r['flags'][0]['explanation'] == 'A plural determiner needs a plural noun.'
    r = check(d, 'very very good')
    assert (r['flags'][0]['tier'], r['flags'][0]['explanation']) == ('late', None)
    assert info(d)['tiers'] == ['early', 'late']


def test_overrides_and_null(tmp_path):
    d = tiered_pack(tmp_path, 'tiers: [early, middle, late]\nphenomena: {agreement: early, style: middle}\n'
                              'features: {agreement: late}\nrules: {style.very_very: null}\n')
    assert check(d, 'these dog barks')['flags'][0]['tier'] == 'late'          # feature (the family here) over phenomenon
    assert check(d, 'very very good')['flags'][0]['tier'] is None             # a rule entry of null: no tier, on purpose


def test_tiers_do_not_change_flags(tmp_path, toy_pack):
    d = tiered_pack(tmp_path, 'tiers: [early, late]\nphenomena: {agreement: early, style: late}\n')
    for t in ('these dog barks', 'very very good', 'these dogs bark'):
        strip = lambda r: [(f['rule'], f['level'], f['message']) for f in r['flags']]
        assert strip(check(d, t)) == strip(check(toy_pack, t)) and check(d, t)['verdict'] == check(toy_pack, t)['verdict']


@pytest.mark.parametrize('bad, match', [('tiers: []\n', 'distinct'), ('tiers: [a, a]\n', 'distinct'),
                                        ('tiers: [early]\nphenomena: {agreement: hard}\n', 'not in')])
def test_bad_tiers_file(tmp_path, bad, match):
    d = tiered_pack(tmp_path, bad)
    with pytest.raises(ValueError, match=match): api.read_tiers(LangPack(d))


def test_health_lists_tiers(tmp_path, schemas):
    import json, threading, urllib.request
    d = tiered_pack(tmp_path, 'tiers: [early, late]\nphenomena: {agreement: early}\n')
    srv = make_server(d, port=0, log=False); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        body = json.loads(urllib.request.urlopen(f'http://127.0.0.1:{srv.server_address[1]}/health', timeout=30).read())
    finally: srv.shutdown(); srv.server_close()
    jsonschema.validate(body, schemas['health-response'])
    assert body['tiers'] == ['early', 'late'] and body['api_version'] == '2'


def test_ga_every_rule_has_an_explanation_and_tiers_cover_the_phenomena():
    ga = LangPack(os.path.join(RB, 'langs', 'ga'))
    tiers, table = api._info(ga)
    assert tiers == ['early', 'middle', 'late'] and len(table) == 440
    assert all(r['explanation'] and '[Irish BLiMP' not in r['explanation'] for r in table.values())
    phen = ga.adapter.rule_info(ga)
    for rid, r in table.items():
        if phen[rid]['phenomenon'] in ('core', 'mined'): assert r['tier'] is None, rid
        else: assert r['tier'] in tiers, rid
