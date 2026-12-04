"""An Gramadoir as a baseline: run it on every sentence of a split, map its messages to flagged / not flagged, write the results CSVs.

    py gramadoir_baseline.py                                    # dev (the default)
    py gramadoir_baseline.py --ids <folder>\\blimp_devtest.tsv     # the original pair ids
    py gramadoir_baseline.py --type-stats                       # dev only: how often each message type fires on good / bad sentences
    py gramadoir_baseline.py --split val                        # only when asked; logged in langs/ga/looks.log

Two mappings, two CSVs (out/gramadoir_<mode>_<split>.csv, the columns of common.py):
    all       a sentence is flagged if Gramadoir gives it any message at all (unknown words, rare words, spelling, grammar)
    grammar   flagged only by messages whose type is 'grammar' in gramadoir_types.tsv (mutations, agreement, case, the
              article, verb forms ...), not by lexical ones (unknown / non-standard / rare word, spelling, foreign-looking letters)
gramadoir_types.tsv is the fixed type mapping. It classes every message type in Gramadoir's catalogue by what the type
means; the few whose meaning is mixed were decided by reading their dev hits (--type-stats). It was decided from dev
only and is not changed after a val run. A type that is not in it counts under 'all' and not under 'grammar', and is
reported as unmapped.

The local Perl module (cpanm Lingua::GA::Gramadoir; 0.70 on CPAN) runs every sentence, one by one, offline: no sentence
leaves the machine (the web service at cadhan.com is not used). Each sentence is checked on its own; typographic quotes
are sent as ' and " because Gramadoir 0.70 reads ISO-8859-1 (11 dev and 2 val sentences have them). Answers are cached
in out/gramadoir_cache.json, keyed by Gramadoir version and sentence.
"""
import argparse, collections, html, json, os, re, shutil, subprocess, sys
import common

PERL_DRIVER = os.path.join(common.HERE, 'gramadoir_batch.pl')
TYPES = os.path.join(common.HERE, 'gramadoir_types.tsv')
CACHE = os.path.join(common.OUT, 'gramadoir_cache.json')


def find_perl(given):
    """the first perl that can load Lingua::GA::Gramadoir: --perl, else perl on PATH, else Strawberry Perl's default place
    (Git for Windows ships a perl without the module)"""
    ok = lambda p: p and os.path.exists(p) and subprocess.run([p, '-MLingua::GA::Gramadoir', '-e1'], capture_output=True).returncode == 0
    if given:
        if ok(given): return given
        sys.exit(f'{given} cannot load Lingua::GA::Gramadoir (cpanm Lingua::GA::Gramadoir)')
    for p in (shutil.which('perl'), r'C:\Strawberry\perl\bin\perl.exe'):
        if ok(p): return p
    sys.exit('no perl with Lingua::GA::Gramadoir: install it (cpanm Lingua::GA::Gramadoir) or pass --perl')


def run_gramadoir(perl, sentences):
    """-> (version, [[error dict]] one list per sentence); one Perl process for all of them"""
    p = subprocess.run([perl, PERL_DRIVER], input='\n'.join(sentences) + '\n', capture_output=True, text=True, encoding='utf-8')
    if p.returncode or 'END' not in p.stdout.splitlines()[-1:]:
        sys.exit(f'gramadoir_batch.pl failed (exit {p.returncode}):\n{p.stderr[-2000:]}')
    version, out = None, []
    for line in p.stdout.splitlines():
        tag, _, rest = line.partition('\t')
        if tag == 'VERSION': version = rest
        elif tag == 'SENT': out.append([])
        elif tag == 'ERR': out[-1].append(parse_error(rest))
    if len(out) != len(sentences): sys.exit(f'gramadoir_batch.pl answered {len(out)} sentences, not {len(sentences)}')
    return version, out


def parse_error(xml):
    a = {k: html.unescape(v) for k, v in re.findall(r'(\w+)="([^"]*)"', xml)}
    rid = a.get('ruleId', '').split('/', 1)[-1]                         # Lingua::GA::Gramadoir/BACHOIR{go dti an}
    return dict(type=re.match(r'[^{]*', rid).group(0), rule=rid, msg=a.get('msg', ''), context=a.get('context', ''),
                offset=int(a.get('contextoffset', -1)), length=int(a.get('errorlength', 0)))


def check_contexts(sentences, answers):
    """Gramadoir echoes the sentence it checked: it must be the one we sent (else the encoding went wrong)"""
    norm = lambda s: re.sub(r'\s+', ' ', s).strip()
    bad = [(s, e['context']) for s, es in zip(sentences, answers) for e in es if norm(e['context']) not in norm(s)]
    if bad: sys.exit(f'{len(bad)} errors whose context is not the sentence sent, e.g. {bad[0]!r}: check the input encoding')


QUOTES = str.maketrans({'‘': "'", '’': "'", '“': '"', '”': '"'})


def errors_for(perl, sentences):
    """Gramadoir 0.70 works in ISO-8859-1: a typographic quote (the only characters beyond it in the benchmark) would reach it
    as '?', so quotes are sent as ' and " (the CSV keeps the original sentence)"""
    sentences = [s.translate(QUOTES) for s in sentences]
    bad = sorted({ch for s in sentences for ch in s if ord(ch) > 255})
    if bad: sys.exit(f'characters Gramadoir cannot read (beyond ISO-8859-1): {bad}')
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {'_version': None, 'sentences': {}}
    todo = sorted({s for s in sentences if s not in cache['sentences']})
    if todo:
        version, ans = run_gramadoir(perl, todo)
        if cache['_version'] not in (None, version):                                 # another Gramadoir: start the cache again
            todo = sorted(set(sentences)); version, ans = run_gramadoir(perl, todo); cache = {'_version': None, 'sentences': {}}
        check_contexts(todo, ans)
        cache['_version'] = version; cache['sentences'].update(zip(todo, ans))
        os.makedirs(common.OUT, exist_ok=True); json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    return cache['_version'], [cache['sentences'][s] for s in sentences]


def read_types():
    m = {}
    for line in open(TYPES, encoding='utf-8'):
        if line.startswith('#') or not line.strip(): continue
        c = line.rstrip('\n').split('\t')
        if c[0] == 'type': continue
        m[c[0]] = c[1]
    if set(m.values()) - {'grammar', 'lexical'}: sys.exit(f'{TYPES}: classes must be grammar or lexical')
    return m


def type_stats(pairs, eg, eb):
    """per message type: in how many pairs it fires on the bad sentence, on the good one, and a few dev examples"""
    st = collections.defaultdict(lambda: dict(bad=0, good=0, only_bad=0, ex=[]))
    for p, g, b in zip(pairs, eg, eb):
        tg, tb = {e['type'] for e in g}, {e['type'] for e in b}
        for t in tb: st[t]['bad'] += 1
        for t in tg: st[t]['good'] += 1
        for t in tb - tg: st[t]['only_bad'] += 1
        for e in b:
            if len(st[e['type']]['ex']) < 6: st[e['type']]['ex'].append(f"{p['ph']}: {e['rule']}: {e['msg']}  <<{e['context'][e['offset']:e['offset'] + e['length']]}>>")
    return st


def main():
    common.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--split', default='dev', choices=['dev', 'val'])
    ap.add_argument('--ids', help="test_pairs.py-style TSV of the split, for the original pair ids (see common.load_pairs)")
    ap.add_argument('--perl', help='perl with Lingua::GA::Gramadoir (default: Strawberry Perl, then perl on PATH)')
    ap.add_argument('--type-stats', action='store_true', help='dev only: print each message type\'s hits on good and bad sentences, and exit')
    ap.add_argument('--out-dir', default=common.OUT)
    a = ap.parse_args()
    if a.type_stats and a.split != 'dev': sys.exit('--type-stats is for dev only: the type mapping is decided from dev')
    pairs = common.load_pairs(a.split, a.ids)
    sents = [p['good'] for p in pairs] + [p['bad'] for p in pairs]
    version, errs = errors_for(find_perl(a.perl), sents)
    eg, eb = errs[:len(pairs)], errs[len(pairs):]
    if a.type_stats:
        types = read_types() if os.path.exists(TYPES) else {}
        for t, s in sorted(type_stats(pairs, eg, eb).items(), key=lambda kv: -kv[1]['bad']):
            print(f"\n{t:14} {types.get(t, '(unmapped)'):9} bad {s['bad']:4}  good {s['good']:4}  bad only {s['only_bad']:4}")
            for x in s['ex']: print('    ' + x)
        return
    types = read_types()
    unmapped = collections.Counter(e['type'] for es in errs for e in es if e['type'] not in types)
    meta = dict(system=None, split=a.split, gramadoir=f'Lingua::GA::Gramadoir {version}', options='input_encoding utf-8, interface en, '
                'fix_spelling 0, use_ignore_file 0; each sentence checked alone', types_file=os.path.basename(TYPES),
                types_sha256=common.sha256_file(TYPES), ids=os.path.basename(a.ids) if a.ids else None, unmapped=dict(unmapped))
    for mode in ('all', 'grammar'):
        keep = (lambda e: True) if mode == 'all' else (lambda e: types.get(e['type']) == 'grammar')
        rows = []
        for p, g, b in zip(pairs, eg, eb):
            for expect, es in (('clean', g), ('flag', b)):
                k = [e for e in es if keep(e)]
                rows.append(common.row(p, expect, 'fail' if k else 'pass', fired='; '.join(dict.fromkeys('gramadoir.' + e['type'] for e in k)),
                                       why=k[0]['msg'] if k else '', trace=' | '.join(f"{e['rule']}: {e['msg']}" for e in es)))
        system = f'gramadoir-{version}-{mode}'
        path = os.path.join(a.out_dir, f'gramadoir_{mode}_{a.split}.csv')
        common.write_csv(path, rows, dict(meta, system=system, mode=mode))
        common.finish(path, system, a.split, extra=[f'unmapped message types (counted under all, not grammar): {dict(unmapped)}'] if unmapped else [])
        print(f'\nwrote {path}\n')


if __name__ == '__main__':
    main()
