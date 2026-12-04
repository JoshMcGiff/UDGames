"""The engine: loading a pack, pack_api, finding a pack by code, rule matching, the rules version."""
import os, shutil
import pytest
from conftest import PARSES, write_pack
from udgames.core import LangPack, Tok, check, resolve_pack
from udgames.validate import rules_hash


def toks(text):
    return [Tok.from_tuple(a) for a in PARSES[text]]


def test_loads_rules_and_lists(toy_pack):
    pk = LangPack(toy_pack)
    assert pk.code == 'toy' and [r['id'] for r in pk.rules] == ['agreement.det_noun', 'style.very_very']
    assert pk.rules[0]['family'] == 'agreement' and pk.lists['det_pl'] == {'these', 'those'}


@pytest.mark.parametrize('api', [None, 0, 2, "'1'"])          # "'1'": the string '1' in YAML, not the number
def test_refuses_other_pack_api(tmp_path, api):
    d = write_pack(str(tmp_path / 'p'), pack_api=api)
    with pytest.raises(ValueError, match='pack_api'): LangPack(d)


def test_resolve_by_code(tmp_path, monkeypatch):
    write_pack(str(tmp_path / 'langs' / 'toy'))
    monkeypatch.chdir(tmp_path)
    assert resolve_pack('toy') == str(tmp_path / 'langs' / 'toy')
    monkeypatch.chdir(os.path.dirname(str(tmp_path)))
    with pytest.raises(FileNotFoundError): resolve_pack('toy')
    monkeypatch.setenv('UDGAMES_PACKS', str(tmp_path / 'langs'))
    assert LangPack('toy').code == 'toy'


def test_relation_rule_hard(toy_pack):
    pk = LangPack(toy_pack)
    assert check(pk, toks('these dog barks')) == [('agreement.det_noun', 'hard', "'these dog': a plural determiner before a singular noun", 'agreement.det_noun')]
    assert check(pk, toks('these dogs bark')) == []


def test_sequence_rule_soft(toy_pack):
    assert check(LangPack(toy_pack), toks('very very good')) == [('style.very_very', 'soft', "'very' twice", 'style.very_very')]


def test_exempt(toy_pack):
    p = os.path.join(toy_pack, 'rules', 'agreement.yaml')
    s = open(p, encoding='utf-8').read().replace('  flag: {always: true}\n', '  flag: {always: true}\n  exempt: [{target: {form: dog}}]\n')
    open(p, 'w', encoding='utf-8').write(s)
    assert check(LangPack(toy_pack), toks('these dog barks')) == []


def test_duplicate_ids_refused(toy_pack):
    p = os.path.join(toy_pack, 'rules', 'more.yaml')
    open(p, 'w', encoding='utf-8').write('- {id: style.very_very, kind: sequence, seq: [{form: a}], msg: x}\n')
    with pytest.raises(ValueError, match='duplicate'): LangPack(toy_pack)


def test_yaml_boolean_refused(toy_pack):
    p = os.path.join(toy_pack, 'rules', 'more.yaml')
    open(p, 'w', encoding='utf-8').write('- {id: x.no, kind: sequence, seq: [{form: no}], msg: x}\n')       # unquoted no = False
    with pytest.raises(ValueError, match='quote it'): check(LangPack(toy_pack), toks('very very good'))


CR, LF = b'\r', b'\n'


def _endings(d, nl):
    """rewrite the pack's text files with line ending nl (LF or CR LF)"""
    for f in ('lang.yaml', os.path.join('rules', 'agreement.yaml')):
        p = os.path.join(d, f)
        b = open(p, 'rb').read().replace(CR + LF, LF)
        open(p, 'wb').write(b.replace(LF, nl))


def test_rules_version_ignores_line_endings_and_follows_rules(tmp_path, toy_pack):
    crlf = str(tmp_path / 'crlf'); shutil.copytree(toy_pack, crlf)
    _endings(toy_pack, LF); _endings(crlf, CR + LF)
    assert CR + LF in open(os.path.join(crlf, 'lang.yaml'), 'rb').read() and CR not in open(os.path.join(toy_pack, 'lang.yaml'), 'rb').read()
    lf = rules_hash(LangPack(toy_pack))
    assert rules_hash(LangPack(crlf)) == lf
    p = os.path.join(crlf, 'rules', 'agreement.yaml')
    open(p, 'wb').write(open(p, 'rb').read().replace(b"'very' twice", b"'very' two times"))
    assert rules_hash(LangPack(crlf)) != lf
