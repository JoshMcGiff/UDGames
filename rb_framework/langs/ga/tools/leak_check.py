"""Search a repository for Irish BLiMP text (the benchmark is shared on request only and must not be published).

    py langs/ga/tools/leak_check.py [--repo DIR] [--benchmark FILE] [--git-objects]      (needs the benchmark, which is not in the repo)

Searches every file git would publish (tracked, plus untracked files that are not ignored), and with --git-objects every
object in the repository's object store (all blobs, trees and commit messages, reachable or not), for:
  sample     20 distinctive benchmark sentences (long, with rare words), sampled reproducibly (seed 20261127)
  sentence   every benchmark sentence (good and bad, all splits) of 3+ words, in full
  fragment   every run of 5 consecutive words of a benchmark sentence (a partial quote in a comment or a message)
Matching ignores case and runs of spaces.

ALLOW lists the hits that are kept on purpose: text in the rule messages, retained verbatim from the original bank so that
the pack's output stays exactly the original's (decision of 2026-11-27). An entry is (kind, file, sha256 of the benchmark
sentence the hit comes from, reason); it holds no benchmark text. In --git-objects mode a blob is matched by its path in
the commits (HEAD and earlier versions of the same file), so an allowed text is allowed only in the file it is allowed
in; a blob in no commit cannot be allowed. Any hit not in ALLOW fails the check (exit 1);
entries that no longer match are listed, so the allowlist can be pruned."""
import argparse, collections, csv, hashlib, os, random, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GA = os.path.abspath(os.path.join(HERE, '..'))

PHRASE = 'short phrase in a message'
VERBATIM = 'whole sentence retained verbatim from the original bank so equivalence stays exact'
DATA = 'idiom used as rule data'
ALLOW = [
    ('sentence' , 'rb_framework/langs/ga/data/mutation_rules.tsv', '9e53642bf0b940c85984be4b4f132f2d6237b505507084e15ca6f0f4b2058606', PHRASE),
    ('fragment' , 'rb_framework/langs/ga/phenomena/10_discourse_sentence_types/clefts_focus.yaml', '71ec55cb93d81045150410e3980adfde1e0d914f7162d67de35b0a1b0251a7d2', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/10_discourse_sentence_types/clefts_focus.yaml', '5059fc1827035754bb7ed663e336105c5e24ea41b2753fa37315f11d9a4895da', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/11_adverbs_modifiers/adverb_position.py', '1c4b759fba4c6a50e5f214aab56eb5038f822d4091adf29473669f8abe8b7698', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/11_adverbs_modifiers/adverb_position.py', 'b64889a058f761b64ecf8d83c945d861f69e8aba62ee6b7fc0618c087e524ae0', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/11_adverbs_modifiers/adverb_position.py', '82bf39bb28407a645ad34335b95e1357c353f0e44dfa5546a642787e0ec27fd6', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/11_adverbs_modifiers/directional.py', 'b431dfb2291a8299c202b0652ac2c99b255fc7fc1363ce3c18df6809eb81f59a', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/11_adverbs_modifiers/go_adverbs.py', 'ac2045403323a732ade5390797bfdfb9675cf8b63953c2e9201099f14709fd95', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/1_verbal_morphology/particles_dependent_forms.py', '702919c6d222cd429e4a5c4dc6f42b1dd67454a3e85e2cffaf8468ff06ffdf99', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/1_verbal_morphology/particles_dependent_forms.py', '2cc12a287699c7f0d4c769551c594c3d8e40f0dfe3b14c6e29b6ca0c46566322', PHRASE),
    ('fragment' , 'rb_framework/langs/ga/phenomena/1_verbal_morphology/verb_forms.py', 'fde5481ca91a0aa099d7398e23e3514f1a971336eb19ba65cd9595e8e7ac59b4', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_plural.py', '490ea6b7f35c2bcd1498f90ee248de106e9ba816d48e9fd7e8342d0e5abacd9c', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_plural.py', '4a23e35a5208bf64d755e9acb216b93d81d4ee2d44006f05e0562a7cabf1e2c2', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_plural.py', '5137f3724be86ad8c8421087aeb0a903bbc06087c38e82b7921b6328717d96e7', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_plural.py', '7d1fc54ab2fbb06f8681db9f9245c48879dfc3e6115dbbb2b063373f45f36a15', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_plural.py', 'b5eaf9fc4a2f37614997a93f20e1a958f3fa482e0ff893395b3bedfe6b9b6c69', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_plural.py', 'c4313f19bd5413c53272d2590e5c9aeeb63eeb6aaa5be1f64390fa8993c6bab8', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_singular.py', '287e13447893c4597720ef6f2507c52ae09ec71e8212c0fe19bd093bc246ca4a', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_singular.py', 'aeb6e9302fb6356dfc3666c9df9796bde511313276ecb48d843cf37b3e602ab8', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/adjective_agreement_singular.py', 'b03930910f4afba4d8ce7367ff13005b4e8f4aed01c903a60b7d3dae71c66c41', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/gender_pronoun_agreement.py', '13722dcd5a38b72642e876195b1e8b3fd229bb0d8e382723eaf47ced100c3485', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/genitive_plural.py', '18cd3750f4094dee3ccdaeee342acb548f6868fe255ddc518e1d10a722d40ed2', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/genitive_plural.py', '4f23b80121051142ac8bbd47658fd28f4a06a66f8210eb02c17d5d30f08f2e8a', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/vocative_and_dative.py', 'a6d167a2e4f37b1be2f3d8d2e6c31ccf54fecfa1c508128c9ca91f1a31257d52', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/2_nouns_cases/vocative_and_dative.py', 'c007da95dcbb12b7e512f5008207038419ad6bbb1fc852e320329ba6f8d3a217', PHRASE),
    ('fragment' , 'rb_framework/langs/ga/phenomena/3_adjectives_comparison/comparison.py', '1e6aa8d44d3c4824381201e3600830e4fb00f2370a528fc89d2c7954adae6e46', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/3_adjectives_comparison/comparison.py', '2dbea27fd01421710be8eeeff96e06bdab31fa5f9f035af0ad16ab4509f2ab83', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/3_adjectives_comparison/comparison.py', '2e4f7bdcf85d63126b56c40109ac06054b0fdaf8d95b50f24e54c8c423907b1a', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/4_pronouns/pronoun_forms.py', '26763ba0759456d0d2b4149f9dcddcedcd075188b58b25369c8710e7bf37293f', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/4_pronouns/pronoun_forms.py', '2e7eadc2ceb9ad357d18f75618c7db132b795746556d80cee08b049d0a0e1339', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/4_pronouns/pronoun_position.py', 'e36e13afcf0f42ed4157345c668800f85887fadcc262b96edaf425faa058db02', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/4_pronouns/subject_presence.py', '1b3dc3854bc73dddef38f5c8f6c53e2ac9420ce83819048bab26abde002b0fd4', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/4_pronouns/subject_presence.py', '6a6eec1b8da51d34856041d957d5c8cedc9e6bf9d076501e3d66a4b7800ec1e4', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/5_articles_determiners/article_mutation.py', '8eb7434600e3c8af5c55fdd86b34f97328541632ee737a3232d280ffd1e43b1e', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/5_articles_determiners/definite_article.py', '512ed2221db9fb6fd841ae4bb45d1ecd82b4c517ba51e7af2e36fc215a52f5da', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/6_numbers/numerals.py', '1adedb5f50f36f011747f05637332551f2d2dc0f0c9b2f8d0e4cf095db3e78ef', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/7_copula_bí/clefts_and_omission.py', '8b2543ca170959f1c7df5e42f52b76eb4885c2bc32369ba760898c0b5b12815a', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/7_copula_bí/clefts_and_omission.py', 'f52796f727b04ba1351ef05798e4b9a8adf64e8d2b8fdd3fd128c30c16e008da', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/7_copula_bí/copula_forms.py', '969c96af09d8bc37d034d97d07412b69ae1ec0cb8f5dd4e12e20a69214aa4cb4', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/7_copula_bí/copula_forms.py', 'ec09cc824b55d3fc7d43c3c2d8c61592f56c2e0154c09a8913e0f2716dea11e0', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/7_copula_bí/copula_forms.py', '3c16d85bf7113adff2beac4196c94021b8b24b19e732f708aaf4dfc020249d79', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/7_copula_bí/copula_forms.py', '4a29882e1bba9a9b883c42ea4c259074c8885b84a052e344fef2e835546c5c35', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/7_copula_bí/copula_forms.py', '5f1a85db9286ec3a6ce7fdf31bc1b2c5ad068b981eb8485fe5cdbb159a443f28', PHRASE),
    ('sentence' , 'rb_framework/langs/ga/phenomena/7_copula_bí/copula_forms.py', 'b712440d58091089e533b9bb78eba3d772265d9143e5dd291c8041fc7a6f07ff', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/7_copula_bí/is_vs_ta.py', '25d16f69805f6793689f6beef85ecf5eb233d4fcb0b648d6b8fa9bcfb651df6d', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/7_copula_bí/is_vs_ta.py', '6aac55bd55b5342cf2e03f4093bab4054fc2ce001f378b8cbbafe3d3c6af8165', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/7_copula_bí/is_vs_ta.py', 'ebba28cb3da6d3b91bd8f72fc41a2dd531dc75e6a248b16b216ec0a1908ba95b', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/8_clause_structure_word_order/complementizers_go_gur.py', 'e849ab6fa66c6a582b014f24ba8cd556d5f74e70ea81d8afb6ae0dafe5f5e005', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/8_clause_structure_word_order/relative_clauses.py', '81ec6b8c616a67918194be90494e40cad68e706785b50d63da79a58606487faa', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/8_clause_structure_word_order/verbal_nouns.py', 'c6cb43a6f6fbbcb38a52416146edaf05242d2320380eec62dfac87bfc2b5b1b2', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/8_clause_structure_word_order/word_order.py', '49a4cfdae8352c15548ad877749e4cd0b508fdd50c8a47a8ecc98e73c5be71b3', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/8_clause_structure_word_order/word_order.py', 'cbb2d056511db2c1e7c564afef3e72c7a10edc8d3be2af376507bfe5e8edd6ae', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.py', '258511d88b0b02d5d61e55ea05875cd82dd0b651aed162b46af9071946077b90', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.py', '3da6c7b5eb7063c3a451cb11bf5a0522ddadc1552d546a3b04ad2192fbd9807c', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.py', '46776b0b19660cf127b3fcb4e184ccbf68a419ee3f2f0ab02eb087ed46a7a13b', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.py', '4beb70dacc5b534022a5d9e5bf7ca237355429be71f3165c6518b12f8ffe27f2', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.py', 'c4e6b68e5ccc502f30afeda0a113c03cd62d5150c54d40a513a9a7858b00b176', VERBATIM),
    ('sample'   , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.py', '424c1d296291c9385d1858c8ddf575b807aebb55dbb1417b0ddf848042f51c68', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.py', '7b29b5b496ddcc06256e75382981fd970499a37ccaf02ad7cda453a5a0f5a6f2', VERBATIM),
    ('fragment' , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.yaml', 'c4e6b68e5ccc502f30afeda0a113c03cd62d5150c54d40a513a9a7858b00b176', VERBATIM),
    ('sentence' , 'rb_framework/langs/ga/phenomena/9_questions_negations/wh_and_indirect_questions.yaml', 'a03b7f09013e08175f000b7192a409413d06e3aacebbd7c5c06f9a8173f9c275', PHRASE),
]


def norm(s): return re.sub(r'\s+', ' ', s).strip().lower()


def words(s): return re.findall(r"[\w'’-]+", s.lower())


def sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()


def load(benchmark):
    rows = list(csv.DictReader(open(benchmark, encoding='utf-8'), delimiter='\t'))
    sents = sorted({r[k].strip() for r in rows for k in ('good', 'bad') if len(r[k].split()) >= 3})
    freq = collections.Counter(w for s in sents for w in set(words(s)))
    distinctive = sorted((s for s in sents if len(s.split()) >= 6), key=lambda s: (sum(freq[w] for w in words(s)) / len(words(s)), s))
    sample = random.Random(20261127).sample(distinctive[:200], 20)
    grams = {}
    for s in sents:
        w = words(s)
        for i in range(len(w) - 4): grams.setdefault(' '.join(w[i:i + 5]), s)
    return sample, sents, grams


def published_files(repo):
    out = subprocess.run(['git', '-c', 'core.quotepath=off', 'ls-files', '-co', '--exclude-standard', '-z'], cwd=repo, capture_output=True, check=True).stdout
    return [f for f in out.decode('utf-8').split('\0') if f]


def git_objects(repo):
    """-> [(type, name, text)] for every object in the store; a blob is named by its path(s) in any commit (git blob <oid> if none)"""
    paths = collections.defaultdict(set)              # blob -> its paths in any commit (an older version of a file is that file)
    for c in subprocess.run(['git', 'rev-list', '--all'], cwd=repo, capture_output=True, check=True, text=True).stdout.split():
        tree = subprocess.run(['git', '-c', 'core.quotepath=off', 'ls-tree', '-r', '-z', c], cwd=repo, capture_output=True, check=True).stdout.decode('utf-8')
        for e in tree.split('\0'):
            if e: meta, path = e.split('\t', 1); paths[meta.split()[2]].add(path)
    ids = subprocess.run(['git', 'cat-file', '--batch-all-objects', '--batch-check=%(objectname) %(objecttype)'], cwd=repo, capture_output=True, check=True, text=True).stdout.split('\n')
    out = []
    for line in ids:
        if not line: continue
        oid, typ = line.split()
        data = subprocess.run(['git', 'cat-file', '-p' if typ == 'tree' else typ, oid], cwd=repo, capture_output=True, check=True).stdout
        text = data.decode('utf-8', 'replace')
        if typ == 'blob' and paths.get(oid):
            for p in sorted(paths[oid]): out.append((typ, p, text))
        else: out.append((typ, f'git {typ} {oid[:12]}', text))
    return out


def search(name, text, sample, sents, grams, hits):
    """append (kind, name, line, shown text, the benchmark sentence it comes from)"""
    t = norm(text); lines = text.split('\n')
    def line_of(needle):
        for k, l in enumerate(lines, 1):
            if needle in norm(l) or needle in ' '.join(words(l)): return k
        return '?'
    for s in sample:
        if norm(s) in t: hits.append(('sample', name, line_of(norm(s)), s, s))
    for s in sents:
        if norm(s) in t and s not in sample: hits.append(('sentence', name, line_of(norm(s)), s, s))
    tw = ' '.join(words(text)); seen = set()
    for g, s in grams.items():
        if g in tw and s not in seen and not any(h[4] == s and h[1] == name for h in hits):
            seen.add(s); hits.append(('fragment', name, line_of(g), f'{g!r}  (from: {s})', s))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--repo', default=os.path.abspath(os.path.join(GA, '..', '..', '..')))
    ap.add_argument('--benchmark', default=os.path.join(GA, 'data', 'benchmark.tsv')); ap.add_argument('--git-objects', action='store_true')
    ap.add_argument('--show-sample', action='store_true'); ap.add_argument('--show-allowed', action='store_true'); a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    if not os.path.isfile(a.benchmark): raise SystemExit(f'{a.benchmark}: the benchmark is needed to search for it (it is not in the repository)')
    sample, sents, grams = load(a.benchmark)
    if a.show_sample:
        for s in sample: print('  sample:', s)
    allow = {(k, f, h): r for k, f, h, r in ALLOW}
    if len(allow) != len(ALLOW): raise SystemExit('ALLOW has duplicate entries')
    hits = []; n = 0
    for f in published_files(a.repo):
        try: text = open(os.path.join(a.repo, f), encoding='utf-8').read()
        except (UnicodeDecodeError, OSError): continue
        n += 1; search(f, text, sample, sents, grams, hits)
    print(f'{n} files git would publish in {a.repo}; {len(sents)} benchmark sentences, {len(grams)} 5-word runs, 20 sampled sentences')
    groups = [('files', hits)]
    if a.git_objects:
        objs = git_objects(a.repo); oh = []
        for typ, name, text in objs: search(name, text, sample, sents, grams, oh)
        print(f'{len({o[1] if o[0] != "blob" else o[1] for o in objs})} git objects searched '
              f'({", ".join(f"{v} {k}s" for k, v in collections.Counter(t for t, _, _ in objs).items())}; blobs named by their path in any commit)')
        groups.append(('git objects', oh))
    bad = 0
    for label, hs in groups:
        new = [h for h in hs if (h[0], h[1], sha(h[4])) not in allow]; ok = len(hs) - len(new)
        used = {(h[0], h[1], sha(h[4])) for h in hs}
        print(f'[{label}] {len(hs)} hits: {ok} allowed ({", ".join(f"{v} {k}" for k, v in collections.Counter(allow[(h[0], h[1], sha(h[4]))] for h in hs if (h[0], h[1], sha(h[4])) in allow).items()) or "-"}), {len(new)} NOT allowed')
        for k, name, line, shown, _ in new: print(f'  NEW {k} {name}:{line}: {shown}')
        if a.show_allowed:
            for k, name, line, shown, _ in hs:
                if (k, name, sha(_)) in allow: print(f'  allowed {k} {name}:{line}  ({allow[(k, name, sha(_))]})')
        unused = [e for e in ALLOW if (e[0], e[1], e[2]) not in used]
        if unused: print(f'  {len(unused)} allowlist entries match nothing here (can be removed): ' + '; '.join(f'{e[1]} {e[2][:12]}' for e in unused))
        bad += len(new)
    print('leak check: ' + ('CLEAN (every hit is on the allowlist)' if not bad else f'FAIL ({bad} hits not on the allowlist)'))
    sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
