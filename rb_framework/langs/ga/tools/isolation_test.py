"""The pack runs from a clean checkout with nothing but its own code and its fetched data, and flags exactly what the original
bank did.

    py langs/ga/tools/isolation_test.py [--keep]      (from rb_framework/; needs git; reads nothing outside the isolated tree)

1. builds an isolated tree in a temporary folder: the COMMITTED rb_framework (git archive HEAD), and nothing else. There is
   nothing next to it, so neither the original bank's Python files nor its data folder exist there.
2. fills the pack's data folder with `fetch-data ga --from <this checkout's langs/ga/data>`: every file is checked against
   its sha256 in lang.yaml (the same check as a download from the source URLs), and the BuNaMo index is rebuilt.
3. runs `flags langs/ga` on dev and on IDT inside it, in a child process with two guards:
       * a finder first on sys.meta_path refuses any import of an original-bank module (rulebank, grammar_rules,
         lexicon_retag, case_rules, morph, verb_rules, bunamo_explore, ...), whatever is on sys.path;
       * an audit hook refuses opening any file in this repository (the original bank if present, this checkout's
         rb_framework and its data): the run can only read the isolated tree.
   Any refusal, even one the code catches, fails the test.
4. compares the two dumps with the flags saved from the original bank (baseline/native_flags_{dev,idt}.json):
   rule id + level + message, sentence by sentence (equiv). Exit 0 only if nothing differs."""
import argparse, os, runpy, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.abspath(os.path.join(HERE, '..')); RB = os.path.abspath(os.path.join(GA, '..', '..'))
ORIGINAL = {'rulebank', 'grammar_rules', 'lexicon_retag', 'case_rules', 'clause_rules', 'verb_rules', 'copula_rules', 'noun_rules',
            'label_rules', 'mutation_rules', 'orth_rules', 'morph', 'bunamo_explore', 'verb_lexicon'}
PKG = 'udgames'                      # the engine package (python -m PKG)


def child(root, split, out, repo):
    hits = []; repo = os.path.normcase(os.path.abspath(repo))

    class Refuse:
        def find_spec(self, name, path=None, target=None):
            if name.split('.')[0] in ORIGINAL:
                hits.append(f'import {name}'); raise ImportError(f'ISOLATION: import of the original module {name!r} refused')
            return None

    def audit(ev, args):
        if ev == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)):
            p = os.path.normcase(os.path.abspath(os.fsdecode(args[0])))
            if p == repo or p.startswith(repo + os.sep):
                hits.append(f'open {p}'); raise PermissionError(f'ISOLATION: opening {p} refused')

    sys.meta_path.insert(0, Refuse()); sys.addaudithook(audit)
    os.chdir(root); sys.path.insert(0, root)
    sys.argv = [PKG, 'flags', os.path.join(root, 'langs', 'ga'), '--split', split, '--out', out]
    try: runpy.run_module(PKG, run_name='__main__', alter_sys=True)
    except SystemExit as e:
        if e.code not in (None, 0): raise
    finally:
        if hits: print('ISOLATION BREACHED:', hits[:10], file=sys.stderr); os._exit(3)
    loaded = sorted(n for n in sys.modules if n.split('.')[0] in ORIGINAL)
    print(f'[{split}] run inside the isolated tree: original-bank modules loaded: {loaded or "none"}; refused imports / opens: 0')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--keep', action='store_true'); ap.add_argument('--child', nargs=4)
    a = ap.parse_args()
    if a.child: return child(*a.child)
    tmp = tempfile.mkdtemp(prefix='ga_isolated_')
    top = os.path.abspath(subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=RB, capture_output=True, text=True, check=True).stdout.strip())
    rel = os.path.relpath(RB, top).replace(os.sep, '/')
    head = subprocess.run(['git', 'log', '--oneline', '-1'], cwd=RB, capture_output=True, text=True, check=True).stdout.strip()
    arc = subprocess.run(['git', 'archive', '--format=tar', 'HEAD', rel], cwd=top, capture_output=True, check=True).stdout
    import io, tarfile                                        # not the tar command: Windows' tar mangles non-ASCII names (7_copula_bí)
    with tarfile.open(fileobj=io.BytesIO(arc)) as tf: tf.extractall(tmp, filter='data')
    root = os.path.join(tmp, rel)
    print(f'isolated tree: {tmp}')
    print(f'  {rel} = {head}; next to it: {sorted(x for x in os.listdir(tmp) if x != os.path.basename(rel)) or "nothing"}')
    env0 = dict(os.environ, PYTHONWARNINGS='ignore', PYTHONIOENCODING='utf-8')
    r = subprocess.run([sys.executable, '-m', PKG, 'fetch-data', 'ga', '--from', os.path.join(GA, 'data')], cwd=root, env=env0)
    if r.returncode != 0: raise SystemExit('fetch-data in the isolated tree failed')
    env = dict(os.environ, PYTHONWARNINGS='ignore', PYTHONIOENCODING='utf-8')
    ok = True
    # dev needs Irish BLiMP and its parses, which are distributed separately: without them in this checkout's data, IDT only
    splits = ['dev', 'idt'] if all(os.path.isfile(os.path.join(GA, 'data', f)) for f in ('benchmark.tsv', 'parses_devtest.json', 'parses_val.json')) else ['idt']
    if splits == ['idt']: print('  no Irish BLiMP in langs/ga/data (distributed separately): IDT only')
    for sp in splits:
        out = os.path.join(tmp, f'ga_flags_{sp}.json')
        p = subprocess.run([sys.executable, os.path.abspath(__file__), '--child', root, sp, out, top], env=env, stderr=subprocess.PIPE, text=True, encoding='utf-8')
        if p.returncode != 0: print(p.stderr[-2000:]); raise SystemExit(f'[{sp}] isolated run failed (exit {p.returncode})')
    r = subprocess.run([sys.executable, '-m', PKG, 'equiv', os.path.join(GA, 'baseline', 'native_flags_{split}.json'),
                        os.path.join(tmp, 'ga_flags_{split}.json'), '--split', 'all' if len(splits) == 2 else 'idt', '--messages'], cwd=RB, env=env)
    ok = r.returncode == 0
    if not a.keep: shutil.rmtree(tmp, ignore_errors=True)
    print(f"isolation test: {'PASS' if ok else 'FAIL'} (a clean checkout with fetched data vs the flags the original bank produced)")
    sys.exit(0 if ok else 1)


if __name__ == '__main__': main()
