"""Irish pack (langs/ga): the Irish language services and the pipeline that runs the rules. Needs no code from the original rule bank.

This file has two parts:
  * the section between the BEGIN / END markers: lexicon_retag.py moved VERBATIM (the Retagger: BuNaMo lookups, mutation
    state, verb slots ... recorded on every token), with provenance above each block. Maintained by hand like the rest.
  * the hand-written glue around it: loading the rule files, the pipeline, udgames lint.

Pipeline per sentence (the same as the original bank, test_pairs.py --retag --prior):
    text -> ga_sentence.stanza_sents (JSON parse cache) -> Retagger.retag        gold treebank Sent -> Retagger.annotate
then every rule runs, in the original order (rule_order.txt). sentence.py holds the data model (Tok, Sent), the CoNLL-U
reader and the Stanza parse, moved verbatim from rulebank.py.

The data (read only, never code) comes only from this pack's data/ folder, as lang.yaml `data:` lists it (source, licence,
sha256): bunamo_data/, the IDT treebank (the prior: ga_idt-ud-train.conllu), the Stanza parse caches and the mutation table.
`udgames fetch-data ga` downloads and verifies it; the pack refuses to run on data that does not match.

registry.tsv (generated from phase0/mapping.py) files all 440 rules under phenomenon / feature / file; --phenomena and
--families filter on it.

Rule files (one per feature file listed in the registry):
  phenomena/<NN_name>/<file>.yaml | core/<file>.yaml | mined/<file>.yaml
      a YAML list; each rule = metadata (below) + a udgames rule spec (kind / seq / match / flag / msg, the framework README.md),
      evaluated on a token view of the retagged sentence (udgames.core.run_rule).
  phenomena/<NN_name>/<file>.py | core/<file>.py | mined/<file>.py
      RULES = [dict(<metadata>, check=fn)], fn(sent, pack) -> [(rule_id, message), ...]: one entry per failing instance
      (the plugin contract); sent is the retagged Sent (ga_sentence.Sent).
  metadata: id (without 'ga.'), level (hard|soft), phenomenon, feature, placement_confidence, origin (v1|v2),
      status (migrated = moved from the original bank; new = added since), statement, good, bad (examples, with their split).
Loading checks every rule file against the registry: id known, same phenomenon / feature / file / level.
`udgames lint langs\\ga` runs those checks, and lists anything that still reaches code outside the pack.
"""
import csv, glob, importlib.util, os, sys, yaml
_HERE = os.path.dirname(os.path.abspath(__file__))
_S = {}
_RULE_DIRS = ('phenomena', 'core', 'mined')


def _load_module(name, path, package_dir=None):
    """import a file of this pack under a fixed module name (registered in sys.modules, as an import would)"""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path, submodule_search_locations=[package_dir] if package_dir else None)
        m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return sys.modules[name]


# helpers/ is importable as ga_helpers before the moved section, which may import from it
_load_module('ga_helpers', os.path.join(_HERE, 'helpers', '__init__.py'), os.path.join(_HERE, 'helpers'))


# ==== BEGIN code moved from the original bank's lexicon_retag.py (verbatim; provenance above each block) ====
import collections
import pathlib
import sys


# from lexicon_retag.py:15 (verbatim)
def _find(name, want_dir=False):
    """Look for bunamo_explore.py / bunamo_data in this folder, its parent, and the sibling folders."""
    here = pathlib.Path(__file__).resolve().parent
    bases = [pathlib.Path.cwd(), here, here.parent] + sorted(p for p in here.parent.iterdir() if p.is_dir())
    for base in bases:
        p = base / name
        if (p.is_dir() if want_dir else p.is_file()):
            return p
    return None

# from lexicon_retag.py:26 (verbatim)
VOWELS = "aeiouáéíóú"

# from lexicon_retag.py:29 (verbatim)
def cluster(w):
    """First sound of a (base) word: vowel -> 'V', sC clusters kept, otherwise the first letter. Same as in mine_mutation_rules.py."""
    w = w.lower()
    if not w:
        return None
    if w[0] in VOWELS:
        return "V"
    if w[0] == "s" and len(w) > 1 and w[1] in "cmpt":
        return "s" + w[1]
    return w[0]

# from lexicon_retag.py:41 (verbatim)
def resolve_file(path):
    """Return an existing path: the one given, or a file of that name in this folder, its parent or a sibling folder."""
    path = pathlib.Path(path)
    if path.is_file():
        return path
    found = _find(path.name)
    if found is None:
        sys.exit(f"Cannot find {path.name}. Put it in this folder, or download it:\n"
                 f'  Invoke-WebRequest "https://raw.githubusercontent.com/UniversalDependencies/UD_Irish-IDT/r2.17/{path.name}" -OutFile {path.name}')
    print(f"(using {found})")
    return found

# from lexicon_retag.py:54 (verbatim except 2 RELINKED imports: the pack's copy of the module)
def load_bunamo():
    """Return (bunamo_explore module, loaded BuNaMo database), finding the files even if they live in a sibling folder."""
    try:
        import ga_helpers.bunamo_explore as B  # RELINKED (was: import bunamo_explore as B)
    except ModuleNotFoundError:
        f = _find("bunamo_explore.py")
        if f is None:
            sys.exit("Cannot find bunamo_explore.py. Copy it into this folder.")
        sys.path.insert(0, str(f.parent))
        import ga_helpers.bunamo_explore as B  # RELINKED (was: import bunamo_explore as B)
        print(f"(using {f})")
    data = _find("bunamo_data", want_dir=True)
    cache = str(data) if data else "bunamo_data"            # if missing, bunamo_explore downloads it (about 16 MB)
    if data:
        print(f"(using BuNaMo data in {data})")
    return B, B.load(cache)

# from lexicon_retag.py:71 (verbatim)
RETAGGABLE = {"NOUN", "ADJ", "ADP", "X"}                    # not ADV: gold adverbs (ais, timpeall, fiú, fosta) were being retagged as nouns/adjectives          # never touch verbs, pronouns, particles, punctuation or names (PROPN)

# from lexicon_retag.py:73 (verbatim)
EXCEPTIONS = {"leor", "éigin", "móide"}

# from lexicon_retag.py:78 (verbatim)
VERB_STOPLIST = {"é", "hé", "tar", "thar", "té", "deara", "ndeara"}

# from lexicon_retag.py:79 (verbatim)
MOOD_OF_SLOT = (("Imper", "Imp"), ("Cond", "Cnd"), ("Subj", "Sub"))

# from lexicon_retag.py:84 (verbatim)
VERB_PARTICLES = {"ní", "níor", "nár", "nach", "go", "gur", "má", "mura", "muna", "dá", "ná", "cá"}

# from lexicon_retag.py:85 (verbatim)
CLOSED_CLASSES = {"ADP", "DET", "PART", "CCONJ", "SCONJ", "PRON", "AUX"}

# from lexicon_retag.py:88 (verbatim)
BUILTIN_FUNCTION_FORMS = {"faoin", "ón", "den", "don", "sa", "san", "leis", "tríd", "ar", "ag", "le", "de", "do", "faoi", "i", "in", "ó", "go",
                          "chun", "trí", "thar", "roimh", "idir", "gan", "mar", "um", "as", "ach", "agus", "nó", "is", "ba", "ní", "nach", "an", "na",
                          "ionann", "hionann"}      # is / ní hionann: a copula predicate, not in BuNaMo (found by the IDT audit)

# from lexicon_retag.py:94 (verbatim)
SUPP_NAMES = frozenset("aoife úna siobhán caitríona deirdre róisín clíona méabh nuala mairéad eibhlín sinéad eimear pádraig cathal fiachra séamas diarmuid conchúr cormac darragh eoghan niall pól mícheál domhnall lorcán ciarán seosamh tomás ciarraí mumhan".split())

# from lexicon_retag.py:97 (verbatim except 9 RELINKED imports: the pack's copy of the module)
class Retagger:
    def __init__(self, prior_conllu=None, prior_min_n=5, prior_purity=95.0, infer_unknown=True, verbs_file=None):
        self.infer_unknown = infer_unknown      # morph.py: read the tense of a verb BuNaMo does not have from its ending (False = the behaviour before morph.py)
        """prior_conllu: optional treebank file (the TRAINING split). A form that is >= 95% NOUN or ADJ there, with >= 5
        occurrences, gets that class when BuNaMo alone is ambiguous (e.g. mór: adjective, noun AND verb in BuNaMo)."""
        _, db = load_bunamo()
        self.db = db
        self.verb_list_stats = None
        if verbs_file not in (None, False):            # a verb list is used ONLY when a path is given explicitly (never auto-discovered: a stray verbs.json must not change a result)
            vpath = None
            try:
                vpath = resolve_file(verbs_file)
            except BaseException:
                vpath = None
            if not vpath or not pathlib.Path(vpath).exists():
                sys.exit(f"--verbs {verbs_file}: that file was not found (looked in the current folder and next to the scripts). Check the name and extension (.txt or .json).")
            try:
                import verb_lexicon as VL
            except ImportError:
                sys.exit("--verbs needs verb_lexicon.py in the same folder as the other scripts.")
            lemmas, vst = VL.load_lemmas(vpath)
            self.verb_list_stats = VL.add_verbs(self.db, lemmas)
            print(f"(verb list {pathlib.Path(vpath).name}: {vst['single_word']} lemmas, {self.verb_list_stats['new']} new to BuNaMo)")
        self._slot_cache = {}
        self._mut_cache = {}
        self._prof_cache = {}
        self._auto_cache = {}
        self._vn_cache = {}
        self._past_cache = {}
        self._vslot_cache = {}
        self._vany_cache = {}
        self._sg1_cache = {}
        self._vlem_cache = {}
        self._vinfo_cache = {}
        self._vidx = None
        self._morph = None
        self._verb_cache = {}
        self._vctx_cache = {}
        self.prior = {}
        self.prior_vocab = set()
        self.function_forms = set(BUILTIN_FUNCTION_FORMS)
        self.lemma_override = {"atáthar": "bí"}      # the relative autonomous present of tá (an gcósta atáthar in ann ...): standard, not in BuNaMo (found by the IDT audit)
        if prior_conllu:
            prior_conllu = resolve_file(prior_conllu)
            counts = collections.defaultdict(collections.Counter)
            vlem = collections.defaultdict(collections.Counter)
            for line in pathlib.Path(prior_conllu).read_text(encoding="utf-8").splitlines():
                c = line.split("\t")
                if len(c) == 10 and c[0].isdigit():
                    counts[c[1].lower()][c[3]] += 1
                    if c[3] == "VERB":
                        vlem[c[1].lower()][c[2].lower()] += 1
            # forms whose TREEBANK lemma is a different verb from the one BuNaMo gives (atá = bí, not aslaigh): the verb checks skip them
            for form, lc in vlem.items():
                n = sum(lc.values())
                top, k = lc.most_common(1)[0]
                if n >= 3 and k / n >= 0.9 and top not in {x.lower() for x in self.verb_lemmas(form)}:
                    self.lemma_override[form] = top
            self.prior_vocab = {f for f in counts if f.isalpha()}
            for form, cnt in counts.items():
                n = sum(cnt.values())
                if n >= 3 and sum(cnt[c] for c in CLOSED_CLASSES) / n >= 0.9:
                    self.function_forms.add(form)
                for cls in ("ADJ", "NOUN"):
                    if n >= prior_min_n and 100 * cnt[cls] / n >= prior_purity:
                        self.prior[form] = cls
        self.pos = collections.defaultdict(set)           # lowercased written form -> set of BuNaMo parts of speech
        for e in db.entries:
            for slot, form, extra in e["forms"]:
                self.pos[form.lower()].add(e["pos"])

    def lexicon_class(self, form: str):
        if form.lower() in EXCEPTIONS:
            return None
        p = self.pos.get(form.lower())
        if p == {"adjective"}:
            return "ADJ"
        if p == {"noun"}:
            return "NOUN"
        # BuNaMo is silent or ambiguous: use the treebank prior, but only if BuNaMo allows that class
        cls = self.prior.get(form.lower())
        if cls == "ADJ" and p and "adjective" in p:
            return "ADJ"
        if cls == "NOUN" and p and "noun" in p:
            return "NOUN"
        return None

    def noun_slots(self, form: str):
        """The BuNaMo noun slots (sgNom, sgGen, plNom, plGen) this written form can have, after removing a mutation."""
        key = form.lower()
        if key not in self._slot_cache:
            self._slot_cache[key] = {f[0] for m in self.db.lookup(form) if m["entry"]["pos"] == "noun" for f in m["forms"]}
        return self._slot_cache[key]

    def finite_verb_mood(self, form: str):
        """Mood (Ind/Imp/Cnd/Sub) if BuNaMo knows the written form ONLY as finite verb forms (no noun, adjective, verbal noun or
        verbal adjective reading), else None."""
        key = form.lower()
        if key in VERB_STOPLIST:
            return None
        if key not in self._verb_cache:
            reads = self.db.lookup(form)
            slots = {f[0] for m in reads for f in m["forms"]}
            ok = bool(reads) and all(m["entry"]["pos"] == "verb" for m in reads) and bool(slots) and not (slots & {"verbalNoun", "verbalAdjective"})
            mood = "Ind"
            if ok:
                for prefix, m_ in MOOD_OF_SLOT:
                    if any(sl.startswith(prefix) for sl in slots) and not any(sl.startswith(("Past", "Pres", "Fut")) for sl in slots):
                        mood = m_
            self._verb_cache[key] = mood if ok else None
        return self._verb_cache[key]

    def mutation_reading(self, form: str):
        """(state, base form) read from BuNaMo: state is none / lenition / eclipsis / h-prefix / t-prefix and base is the written form
        with that mutation removed. None if BuNaMo does not know the form, or if it is ambiguous (valid both as written and as a
        mutated form)."""
        key = form.lower()
        if key in self._mut_cache:
            return self._mut_cache[key]
        reads = self.db.lookup(form)
        fallback = False
        if not reads and key.startswith("ts") and len(key) > 3:        # tsráid: BuNaMo does not strip 'ts', so try without the t
            reads, fallback = self.db.lookup(form[1:]), True
        states = set()
        for m in reads:
            via = m["via"]
            if fallback:
                states.add(("t-prefix", form[1:].lower()))
            elif via == "as written":
                states.add(("none", key))
            elif via.startswith("read as:"):
                kind = via[len("read as: "):].split(" (")[0].split(" removed")[0].strip()
                base = via.rsplit(" → ", 1)[-1].lower()
                if kind.startswith("d'"):
                    continue                                              # d' + vowel is elision, not a mutation
                states.add(({"n-prefix": "eclipsis"}.get(kind, kind), base))
        kinds = {st for st, _ in states}
        out = None
        if len(kinds) == 1:
            out = (next(iter(kinds)), sorted(b for _, b in states)[0])
        self._mut_cache[key] = out
        return out

    def verb_autonomous(self, form: str) -> bool:
        """True if every verb reading of the form is an autonomous (impersonal) form: tugadh, cuireadh, tugtar."""
        key = form.lower()
        if key not in self._auto_cache:
            reads = [m for m in self.db.lookup(form) if m["entry"]["pos"] == "verb"]
            self._auto_cache[key] = bool(reads) and all(any(f[0].endswith("Auto") for f in m["forms"]) for m in reads)
        return self._auto_cache[key]

    def verb_past_independent(self, form: str) -> bool:
        """True if a reading of the form (mutated or not) is a past independent form (Past|Indep): coill / choill, buail / bhuail. The independent
        past is lenited, so the unlenited stem after no particle is a missing lenition, unless it is an imperative."""
        key = form.lower()
        if key not in self._past_cache:
            self._past_cache[key] = any(m["entry"]["pos"] == "verb" and any(f[0].startswith(("Past|Indep", "PastCont|Indep")) for f in m["forms"])
                                        for m in self.db.lookup(form))
        return self._past_cache[key]

    BI_NEG = {"níl": "Pres|Indep|Base", "nílim": "Pres|Indep|Sg1", "nílimid": "Pres|Indep|Pl1", "níltear": "Pres|Indep|Auto"}   # missing from BuNaMo (user's table for bí)

    def verb_slots(self, form: str):
        """All BuNaMo slots (Past|Indep|Base ...) the written form has, over its verb readings. Empty = not a known verb form."""
        key = form.lower()
        if key in self.BI_NEG:
            return frozenset({self.BI_NEG[key]})
        if key not in self._vslot_cache:
            self._vslot_cache[key] = frozenset(f[0] for m in self.db.lookup(form) if m["entry"]["pos"] == "verb" for f in m["forms"])
        return self._vslot_cache[key]

    def verb_lemmas(self, form: str):
        key = form.lower()
        if key in self.BI_NEG:
            return frozenset({"bí"})
        if key not in self._vlem_cache:
            self._vlem_cache[key] = frozenset(m["entry"]["lemma"] for m in self.db.lookup(form) if m["entry"]["pos"] == "verb")
        return self._vlem_cache[key]

    def lemma_forms(self, lemma, tenses, auto=False):
        """Every form of a lemma in the given tense(s): BuNaMo's paradigm if it knows the lemma (irregular verbs too), else generated from the regular endings (morph.py)."""
        import ga_helpers.morph as MO  # RELINKED (was: import morph as MO)
        import ga_helpers.verb_rules as VR2  # RELINKED (was: import verb_rules as VR2)
        if self._vidx is None:
            self._vidx = VR2.VerbIndex(self.db)
        par = self._vidx.paradigm.get(lemma)
        if par:
            return {f for (t, p), fs in par.items() if t in tenses and ((p == "Auto") == auto) for f in fs}
        if self._morph is None:
            self._morph = MO.Morph(self.db.entries, VR2.IRREGULAR)
        return self._morph.generate(lemma, tenses, auto)

    VN_SUFFIXES = ("iú", "ú", "áil")             # -adh / -eadh / -amh / -t are also autonomous-verb and noun endings: in IDT every hit with them (deonadh, héilítear) was a correct word
    DIALECT_VN = {"seinnt", "reachtáil", "ransáil"}      # attested in IDT: a dialect verbal noun (ag seinnt) and spelling variants (reachtáil for reáchtáil, ransáil for ransú), not inventions

    def _ensure_vn_of(self):
        if getattr(self, "_vn_of", None) is None:
            self._vn_of = collections.defaultdict(set)
            for e in self.db.entries:
                if e["pos"] == "verb":
                    for sl, fm, _ in e["forms"]:
                        if sl == "verbalNoun":
                            self._vn_of[e["lemma"]].add(fm.casefold())

    def invented_vn(self, form):
        """For a word BuNaMo does not know: (verb, its real verbal noun) if the word is that verb's stem + a verbal-noun suffix but the verb's real verbal noun is another word
        (cinniú: cinn + iú, but the verbal noun of cinn is cinneadh; snámháil: snámh + áil, the verbal noun is snámh)."""
        w = form.lower()
        if len(w) < 6 or any(c.isupper() for c in form[1:]) or not w.isalpha() or w in self.DIALECT_VN:
            return None                                          # a capital at the start is allowed here (the RULE skips a capitalised word that is not sentence-initial: a name)
        self._ensure_vn_of()
        for suf in self.VN_SUFFIXES:
            if w.endswith(suf):
                base = w[:-len(suf)]
                for lem in (base, base + "aigh", base + "igh"):
                    if self._vn_of.get(lem) and w not in self._vn_of[lem]:
                        return lem, sorted(self._vn_of[lem])[0]
        if w.endswith("iú"):                       # anáiliú = the noun anáil + iú: no verb anáil, so there is no real verbal noun to point to (IDT: 0 such words in 1256 unknown nouns)
            if getattr(self, "_noun_lemmas", None) is None:
                self._noun_lemmas = {e["lemma"].casefold() for e in self.db.entries if e["pos"] == "noun"}
            if w[:-2] in self._noun_lemmas and not self._vn_of.get(w[:-2]):
                return w[:-2], None
        return None

    def _adj_lemmas(self):
        if getattr(self, "_adj_lemma_set", None) is None:
            self._adj_lemma_set = frozenset(e["lemma"].lower() for e in self.db.entries if e["pos"] == "adjective")
        return self._adj_lemma_set

    def masc_nominative(self, form):
        """does this form have a MASCULINE singular-nominative reading? (t-prefix on a vowel after an needs one: an t-uisce yes; an t-ime no: ime is a genitive / a feminine)"""
        for m in self.db.lookup(form):
            e = m["entry"]
            if e["pos"] == "noun" and e["attrs"].get("gender") == "masc" and any(f[0] == "sgNom" for f in m["forms"]):
                return True
        return False

    def positive_gradable(self, form):
        """the positive form of an adjective whose paradigm also has a graded (comparative) form: mór (mó), maith (fearr) ... not allowed after níos"""
        w = form.lower()
        adj = [m for m in self.db.lookup(w) if m["entry"]["pos"] == "adjective"]
        if not adj:
            return False
        here_pos = any(f[1] == w and f[0] != "graded" for m in adj for f in m["forms"])
        here_graded = any(f[1] == w and f[0] == "graded" for m in adj for f in m["forms"])
        return here_pos and not here_graded and any(f[0] == "graded" for m in adj for f in m["entry"]["forms"])      # the ENTRY's paradigm, not just the matched forms

    def graded_of(self, form):
        """the comparative BuNaMo lists for this adjective: maith -> fearr, sean -> sine, gar -> gaire"""
        w = form.lower()
        for m in self.db.lookup(w):
            if m["entry"]["pos"] == "adjective":
                g = [f[1] for f in m["entry"]["forms"] if f[0] == "graded"]
                if g:
                    return g[0]
        return None

    def graded_only(self, form):
        """every adjective reading of the form is a graded (comparative) one: níos láidre, is géire (go + this form is wrong: go minicí)"""
        w = form.lower()
        forms = [f[0] for m in self.db.lookup(w) if m["entry"]["pos"] == "adjective" for f in m["forms"] if f[1] == w]
        return bool(forms) and all(x == "graded" for x in forms)

    def fada_fix(self, form):
        """a word BuNaMo does not know that becomes a BuNaMo word when ONE vowel gets its fada (tríu -> tríú): the missing fada"""
        w = form.lower()
        if len(w) < 3 or len(w) > 14 or not w.isalpha() or self.db.lookup(w):
            return None
        for i, ch in enumerate(w):
            if ch in "aeiou":
                cand = w[:i] + "áéíóú"["aeiou".index(ch)] + w[i + 1:]
                if self.db.lookup(cand):
                    return cand
        return None

    def verb_only(self, form):
        """BuNaMo knows the form, and only as a verb form (láidrí, minicí)"""
        r = self.db.lookup(form.lower())
        return bool(r) and all(m["entry"]["pos"] == "verb" for m in r)

    def near(self, w):
        """known words one letter away from w (same first letter): a typo (déanamah -> déanamh)"""
        AL = "aábcdeéfghiíjklmnoóprstuúvwxyz"
        sp = [(w[:i], w[i:]) for i in range(len(w) + 1)]
        cands = ({a + b[1:] for a, b in sp if b} | {a + b[1] + b[0] + b[2:] for a, b in sp if len(b) > 1} | {a + c + b[1:] for a, b in sp if b for c in AL} | {a + c + b for a, b in sp for c in AL})
        return sorted(c for c in cands if (c in self.pos or c in self.prior_vocab) and c[:1] == w[:1] and len(c) >= 4)[:2]

    LENITING_PREFIXES = ("droch", "fíor", "corr", "mí", "ró", "comh", "leath")      # IDT: droch- 6/6, mí- 12/12, ró- 10/10, comh- 68/69 (the one exception starts with s), fíor- 11/12 (s)

    def prefix_issue(self, form):
        """(prefix, rest, lenited) when an UNKNOWN word is one of these prefixes + a known word whose first letter (b c d f g m p) should have been lenited: fíordeas -> fíordheas."""
        w = form.lower()
        if len(w) < 6 or not w.isalpha() or self.db.lookup(w):
            return None
        for pre in self.LENITING_PREFIXES:
            if w.startswith(pre) and len(w) > len(pre) + 2:
                rest = w[len(pre):]
                if (rest[0] in "bcdfgmp" or (pre == "leath" and rest[0] in "st" and rest[1] in "aeiouáéíóúlnr")) and rest[1] != "h" and (self.db.lookup(rest) or (pre == "leath" and len(rest) >= 5)):
                    return pre, rest, pre + rest[0] + "h" + rest[1:]
        return None

    def noun_case_facts(self, form):
        """(slots, case, distinct_gen, lemmas) for a NOUN form: every BuNaMo slot of its noun readings (sgNom, sgGen, plNom, plGen); 'nom' / 'gen' if only one of the two cases is possible;
        distinct_gen = the noun has a genitive that differs from its nominative (so the case is VISIBLE: not cailín, fáinne, balla); the noun lemmas."""
        key = form.lower()
        cache = self.__dict__.setdefault("_ncf_cache", {})
        if key in cache:
            return cache[key]
        reads = self.db.lookup(form)
        if not reads and key.startswith("ts") and len(key) > 3:
            reads = self.db.lookup(form[1:])
        slots, lemmas, distinct = set(), set(), False
        for m in reads:
            e = m["entry"]
            if e["pos"] != "noun":
                continue
            lemmas.add(e["lemma"].lower())
            slots |= {f[0] for f in m["forms"]}
            for num in ("sg", "pl"):                               # compare the genitive with the nominative of the SAME number (bean / mná; fear / fir): mná is also the plural nominative
                noms = {f[1].lower() for f in e["forms"] if f[0] == num + "Nom"}
                gens = {f[1].lower() for f in e["forms"] if f[0] == num + "Gen"}
                if noms and gens and not (gens & noms):
                    distinct = True
        nom = any(x.endswith("Nom") for x in slots)
        gen = any(x.endswith("Gen") for x in slots)
        case = "nom" if nom and not gen else ("gen" if gen and not nom else None)
        cache[key] = (frozenset(slots), case, distinct, frozenset(lemmas))
        return cache[key]

    def adj_slots(self, form):
        """every BuNaMo slot of the adjective readings of a form (sgNom, plNom, sgGenFem ...)"""
        key = form.lower()
        cache = self.__dict__.setdefault("_adj_cache", {})
        if key not in cache:
            cache[key] = frozenset(f[0] for m in self.db.lookup(form) if m["entry"]["pos"] == "adjective" for f in m["forms"])
        return cache[key]

    def nominal_facts(self, form):
        """(isvn, isva, isadj, barevn): the word is a verbal noun of some verb (imirt); a verbal adjective (briste); also an ordinary ADJECTIVE entry (briste, phósta: these lenite as
        adjectives); and barevn = the verbal noun(s) of a verb whose BARE STEM this word is, when the word is not itself a verbal noun (imir -> {imirt}: ag imir is wrong, ag imirt is right)."""
        reads = self.db.lookup(form)
        vr = [m for m in reads if m["entry"]["pos"] == "verb"]
        if not vr:
            lenvn = False
            f0 = form[:1].lower()
            if f0 in "bcdfgmpst" and len(form) > 2 and form[1].lower() != "h":
                lenvn = any(m["entry"]["pos"] == "verb" and m.get("via") == "as written" and any(f[0] == "verbalNoun" for f in m["forms"]) for m in self.db.lookup(form[0] + "h" + form[1:], demutate=False))
            return False, False, any(m["entry"]["pos"] == "adjective" for m in reads), frozenset(), lenvn, (None if reads else self.invented_vn(form)), any(m["entry"]["pos"] == "noun" for m in reads)
        isvn = any(f[0] == "verbalNoun" for m in vr for f in m["forms"])
        isva = any(f[0] == "verbalAdjective" for m in vr for f in m["forms"])
        isadj = any(m["entry"]["pos"] == "adjective" for m in reads)
        barevn = frozenset()
        if not isvn and any(f[0] in ("Imper|Sg2", "Past|Indep|Base", "Past|Dep|Base") for m in vr for f in m["forms"]):
            self._ensure_vn_of()
            barevn = frozenset(v for m in vr for v in self._vn_of.get(m["entry"]["lemma"], ()))
        return isvn, isva, isadj, barevn, False, None, any(m["entry"]["pos"] == "noun" for m in reads)

    def verb_any(self, form: str):
        """(verb slots, has a non-verb reading) for a written form, whatever the parser tagged it."""
        key = form.lower()
        if key in self.BI_NEG:
            return (frozenset({self.BI_NEG[key]}), False)
        if key not in self._vany_cache:
            reads = self.db.lookup(form)
            vs = frozenset(f[0] for m in reads if m["entry"]["pos"] == "verb" for f in m["forms"])
            self._vany_cache[key] = (vs, any(m["entry"]["pos"] != "verb" for m in reads))
        return self._vany_cache[key]

    def verb_sg1(self, form: str):
        """Present-tense synthetic 1sg forms of the verb(s) this analytic present form belongs to (Folcann -> folcaim)."""
        key = form.lower()
        if key not in self._sg1_cache:
            import ga_helpers.verb_rules as VR  # RELINKED (was: import verb_rules as VR)
            if self._vidx is None:
                self._vidx = VR.VerbIndex(self.db)
            out = set()
            for m in self.db.lookup(form):
                if m["entry"]["pos"] == "verb":
                    out |= self._vidx.paradigm.get(m["entry"]["lemma"], {}).get(("PresCont", "Sg1"), set())
            self._sg1_cache[key] = sorted(out)
        return self._sg1_cache[key]

    def verb_form_info(self, form: str):
        """For a form that is not a known verb form: {'kind': 'nonverb'} if BuNaMo knows it as something else (a noun, an adjective), else
        {'kind': 'invalid', lemma, ending, slot, suggest} when a known verb stem + a known ending explains it, else {'kind': 'unknown'}."""
        key = form.lower()
        if key in ("nílim", "nílimid", "nílid"):                 # dialect forms of níl mé / níl muid / níl siad: not in BuNaMo
            return {"kind": "nonverb"}
        if key not in self._vinfo_cache:
            info = None
            if not self.verb_slots(form):
                if self.db.lookup(form):
                    info = {"kind": "nonverb"}
                else:
                    import ga_helpers.verb_rules as VR  # RELINKED (was: import verb_rules as VR)
                    if self._vidx is None:
                        self._vidx = VR.VerbIndex(self.db)
                    info = {"kind": "unknown"}
                    for cand in VR.demutations(form):
                        ex = self._vidx.explain_unknown(cand)
                        if ex and not cand.lower().endswith(("áil", "aigh", "igh")):      # bhacáil, chicáil, dhúbáil, ghealaigh: a verb in -áil / -aigh / -igh (its past 3sg is its lemma), not an ill-formed inflection of bac / cic / dúb
                            info = dict(ex, kind="invalid")
                            break
                    if info["kind"] == "unknown" and self.infer_unknown:
                        # no BuNaMo stem explains it: read it the way a learner does (morph.py): the ENDING gives tense and person, the STEM must agree with it
                        # (caol le caol; 1st conjugation = one syllable), the START (mutation) is read from the spelling
                        import ga_helpers.morph as MO  # RELINKED (was: import morph as MO)
                        if self._morph is None:
                            import ga_helpers.verb_rules as VR2  # RELINKED (was: import verb_rules as VR2)
                            self._morph = MO.Morph(self.db.entries, VR2.IRREGULAR)
                        st, ini, base = MO.ortho_mutation(form)
                        hyp = self._morph.analyse(base)
                        if hyp and "slots" in hyp:
                            info = {"kind": "inferred", "slots": hyp["slots"], "stem": hyp["stem"], "ending": hyp["ending"], "conj": hyp["conj"], "mut": (st, ini, base)}
                        elif hyp and "violation" in hyp:
                            info = {"kind": "harmony", "why": hyp["violation"], "stem": hyp["stem"], "ending": hyp["ending"], "conj": hyp["conj"]}
            self._vinfo_cache[key] = info
        return self._vinfo_cache[key]

    def verb_is_vn(self, form: str) -> bool:
        """True if BuNaMo lists the form among the verbal nouns of a verb (céasadh, imirt): it may be a NOUN in context."""
        key = form.lower()
        if key not in self._vn_cache:
            self._vn_cache[key] = any(f[0] == "verbalNoun" for m in self.db.lookup(form) if m["entry"]["pos"] == "verb" for f in m["forms"])
        return self._vn_cache[key]

    def mutation_state(self, form: str):
        """(state, first sound of the base form), or None (unknown or ambiguous)."""
        r = self.mutation_reading(form)
        return None if r is None else (r[0], cluster(r[1]))

    def noun_complete(self, form: str):
        """True if BuNaMo lists all four slots (sgNom, sgGen, plNom, plGen) for a noun reading of the form: then a slot the form does not match is a real absence, not a gap in the lexicon."""
        key = form.lower()
        cache = self.__dict__.setdefault("_ncomp_cache", {})
        if key not in cache:
            reads = self.db.lookup(form)
            if not reads and key.startswith("ts") and len(key) > 3:
                reads = self.db.lookup(form[1:])
            cache[key] = any(m["entry"]["pos"] == "noun" and {f[0] for f in m["entry"]["forms"]} >= {"sgNom", "sgGen", "plNom", "plGen"} for m in reads)
        return cache[key]

    def noun_profile(self, form: str):
        """{'gender': masc/fem, 'number': sg/pl, 'case': nom/gen} for a noun form, from BuNaMo, keeping only what is UNAMBIGUOUS
        (madra is both nominative and genitive, so no 'case'). None if BuNaMo has no noun reading."""
        key = form.lower()
        if key in self._prof_cache:
            return self._prof_cache[key]
        genders, numbers, cases, nom_numbers = set(), set(), set(), set()
        reads = self.db.lookup(form)
        if not reads and key.startswith("ts") and len(key) > 3:          # tsráid: BuNaMo does not strip 'ts'
            reads = self.db.lookup(form[1:])
        for m in reads:
            e = m["entry"]
            if e["pos"] != "noun":
                continue
            if e["attrs"].get("gender"):
                genders.add(e["attrs"]["gender"])
            for f in m["forms"]:
                if f[0][:2] in ("sg", "pl"):
                    numbers.add(f[0][:2])
                    cases.add(f[0][2:].lower())
                    if f[0].endswith("Nom"):
                        nom_numbers.add(f[0][:2])
        prof = {k: next(iter(v)) for k, v in (("gender", genders), ("number", numbers), ("case", cases), ("nom_number", nom_numbers)) if len(v) == 1}
        prof["cases_all"] = frozenset(cases)                   # every case any noun reading of the form has
        self._prof_cache[key] = prof or None
        return self._prof_cache[key]

    def verb_in_verb_context(self, form: str):
        """Mood if EVERY BuNaMo reading of the form is a verb reading and at least one is a FINITE slot (not only verbal noun / verbal adjective).
        Weaker than finite_verb_mood: used only right after a particle that demands a verb (ní, go, nach ...), where a verbal noun is impossible."""
        key = form.lower()
        if key in VERB_STOPLIST:
            return None
        if key not in self._vctx_cache:
            reads = self.db.lookup(form)
            slots = {f[0] for m in reads for f in m["forms"]}
            finite = {x for x in slots if x not in ("verbalNoun", "verbalAdjective")}
            ok = bool(reads) and all(m["entry"]["pos"] == "verb" for m in reads) and bool(finite)
            mood = "Ind"
            if ok:
                for prefix, m_ in MOOD_OF_SLOT:
                    if any(sl.startswith(prefix) for sl in finite) and not any(sl.startswith(("Past", "Pres", "Fut")) for sl in finite):
                        mood = m_
            self._vctx_cache[key] = mood if ok else None
        return self._vctx_cache[key]

    def annotate(self, sent):
        """Record on each token what the lexicon says (UPOS is not changed):
             t.lex  'ADJ' / 'NOUN' / None : the form's certain class
             t.nom  True / False / None   : can the form be a NOMINATIVE noun form? (False = known only as genitive, e.g. fiáin)
        """
        for t in sent.tokens:
            skip = t.form[:1].isupper() and t.id > 1 and not (t.id > 1 and sent.by_id(t.id - 1) is not None and sent.by_id(t.id - 1).form.lower() in ("d'", "d’") and t.upos == "VERB")
            t.lex = None if skip else self.lexicon_class(t.form)
            sl = set() if skip else self.noun_slots(t.form)
            t.nom = None if not sl else any(x.endswith("Nom") for x in sl)
            t.mutstate = None if (skip or t.upos in ("PUNCT", "SYM", "NUM", "X")) else self.mutation_state(t.form)
            t.mut_ortho = False
            if t.mutstate is None and not skip and t.upos in ("PROPN", "NOUN", "ADJ") and t.lex is None and t.form.replace("-", "").isalpha() and len(t.form) > 2:
                import ga_helpers.morph as _MO                                     # a name or a word BuNaMo does not have (Áine, Boisnia, Ghearmáin, gheit): the mutation is read from the spelling  # RELINKED (was: import morph as _MO)
                kind, init, base = _MO.ortho_mutation(t.form)
                t.mutstate = (kind, cluster(base) if base else init)
                t.mut_ortho = True
            t.nprof = self.noun_profile(t.form) if (not skip and t.upos == "NOUN") else None
            t.nfull = (not skip and t.upos == "NOUN") and self.noun_complete(t.form)
            t.adjprior = self.prior.get(t.form.lower()) == "ADJ"                     # the treebank usually tags this form ADJ (Eorpach), whatever BuNaMo or the parser say here
            if not skip and t.upos in ("NOUN", "ADJ", "VERB", "PROPN", "X") and t.form.replace("-", "").isalpha():                  # t-urlacain, n-úirinéal; a parser may tag a noun as ADJ / VERB
                t.nslots, t.ncase, t.ngen, t.nlemmas = self.noun_case_facts(t.form)
            else:
                t.nslots, t.ncase, t.ngen, t.nlemmas = frozenset(), None, False, frozenset()
            t.adjslots = self.adj_slots(t.form) if (not skip and t.upos in ("ADJ", "NOUN") and t.form.isalpha()) else frozenset()       # a parser tags móra, chiúin as nouns in a fragment: the adjective readings are kept for them too
            t.bnm_unknown = bool(t.upos == "ADJ" and t.form.isalpha() and not self.db.lookup(t.form))
            t.adj_bases = (self._adj_lemmas() if t.bnm_unknown else frozenset())
            t.bnm_pos = frozenset(m["entry"]["pos"] for m in self.db.lookup(t.form)) if (not skip and t.form.isalpha() and t.upos in ("ADJ", "NOUN", "VERB", "PROPN", "X", "ADV")) else frozenset()
            t.pos_gradable = bool(not skip and t.id > 1 and t.form.isalpha() and sent.tokens[t.id - 2].form.lower() == "níos" and self.positive_gradable(t.form))
            t.pos_gradable_any = bool(not skip and t.form.isalpha() and t.upos in ("ADJ", "NOUN") and self.positive_gradable(t.form))
            t.gradedform = self.graded_of(t.form) if t.pos_gradable_any else None
            t.isgraded = bool(not skip and t.form.isalpha() and any(f[1] == t.form.lower() and f[0] == "graded" for m in self.db.lookup(t.form.lower()) if m["entry"]["pos"] == "adjective" for f in m["forms"]))
            t.graded_only = bool(not skip and t.id > 1 and t.form.isalpha() and sent.tokens[t.id - 2].form.lower() == "go" and self.graded_only(t.form))
            t.verb_only_after_nios = bool(not skip and t.id > 1 and t.form.isalpha() and sent.tokens[t.id - 2].form.lower() == "níos" and self.verb_only(t.form))
            t.imper_only = bool(not skip and t.id > 1 and t.form.isalpha() and sent.tokens[t.id - 2].form.lower() in ("an", "a", "ag", "á", "chun") and self.verb_only(t.form.lower())
                                and set(self.verb_slots(t.form.lower())) == {"Imper|Sg2"})
            t.unknown_word, t.did_you_mean = False, None
            if (not skip and t.upos not in ("PROPN", "X", "NUM", "SYM", "PUNCT") and t.form.isalpha() and len(t.form) >= 3 and not t.form.isupper()):
                _w = t.form.lower()
                _bases = {_w}
                if len(_w) > 2 and _w[1] == "h" and _w[0] in "bcdfgmpst":
                    _bases.add(_w[0] + _w[2:])
                for _pre, _rep in (("mb", "b"), ("gc", "c"), ("nd", "d"), ("bhf", "f"), ("ng", "g"), ("bp", "p"), ("dt", "t")):
                    if _w.startswith(_pre):
                        _bases.add(_rep + _w[len(_pre):])
                if _w[:2] in ("n-", "t-", "h-"):
                    _bases.add(_w[2:])
                elif _w[0] in "nth" and len(_w) > 2 and _w[1] in "aeiouáéíóú":
                    _bases.add(_w[1:])
                if not any(_b in self.pos or _b in self.prior_vocab or _b in self.function_forms or self.db.lookup(_b) for _b in _bases):
                    t.unknown_word = True                               # in neither BuNaMo nor the treebank vocabulary
                    t.did_you_mean = self.near(_w) if len(_w) >= 5 else None
            t.ail_stem_known = False
            if t.unknown_word and t.upos == "VERB":                     # Mholáil, Thuigeáil: -áil / -eáil on the stem of a verb I know (a verbal noun used as a verb); Stapláil: a new loan verb
                _b = t.form.lower().replace("-", "")
                if len(_b) > 2 and _b[1] == "h" and _b[0] in "bcdfgmpst":
                    _b = _b[0] + _b[2:]
                for _suf in ("eáil", "áil"):
                    if _b.endswith(_suf) and len(_b) > len(_suf) + 1 and self.verb_lemmas(_b[:-len(_suf)]):
                        t.ail_stem_known = True
            t.pn_gen = None
            if t.upos == "PROPN" and t.form.isalpha() and t.form[:1].isupper():
                t.pn_gen = self._proper_genitives(t.form) or None          # a language or place BuNaMo lists: its genitive is known
            t.va_t = self.invented_va(t.form) if (t.form.isalpha() and t.form.islower() and t.upos in ("NOUN", "ADJ", "VERB", "X")) else None
            t.name_base_known = False
            if t.upos == "PROPN" and t.form.isalpha() and t.form[:2].lower() in ("bh", "ch", "dh", "fh", "gh", "mh", "ph", "sh", "th"):
                _bn = (t.form[0] + t.form[2:]).lower()
                t.name_base_known = bool(self.db.lookup(_bn) or _bn in self.prior_vocab or _bn in SUPP_NAMES)          # Sheán -> Seán, Chróinín -> Cróinín; Charlie -> Carlie is not a word (db.lookup undoes mutations, so the written form cannot be tested with it)
            _hw = t.form.lower()
            t.hform_base_known = bool(t.upos in ("ADJ", "NOUN", "X") and t.form.isalpha() and t.form.islower() and len(_hw) > 3 and _hw[0] == "h" and _hw[1] in "aeiouáéíóú" and _hw not in self.prior_vocab and _hw not in self.pos
                                      and (self.db.lookup(_hw[1:]) or _hw[1:] in self.prior_vocab))
            t.mut_base_known, t.mut_base = False, None
            if t.upos == "ADJ" and t.form.isalpha() and t.form[:1].islower():
                import ga_helpers.morph as _MO  # RELINKED (was: import morph as _MO)
                _k, _i, _b = _MO.ortho_mutation(t.form)
                if _k in ("lenition", "eclipsis"):
                    t.mut_base = _b
                    t.mut_base_known = bool(self.db.lookup(_b.lower()) or _b.lower() in self.prior_vocab)          # mhóra -> móra is a word; thuasluaite -> tuasluaite is not, so the th belongs to the word
            t.name_known = bool(t.upos == "PROPN" and t.form.isalpha() and (self.db.lookup(t.form.lower()) or t.form.lower() in SUPP_NAMES))                       # Áine yes; Úna, Boisnia, Anthony no
            t.hname_base_known = bool(t.upos in ("PROPN", "NOUN") and t.form.isalpha() and len(t.form) > 3 and t.form[0].lower() == "h" and t.form[1].lower() in "aeiouáéíóú" and self.db.lookup(t.form[1:].lower()))
            t.vn_t = None
            if t.form.isalpha() and t.form.islower() and t.form.endswith("t") and len(t.form) > 5 and t.form.lower() not in self.pos and not self.db.lookup(t.form.lower()) and t.upos in ("NOUN", "VERB", "X"):      # seinnt: a known verb stem + t, but the standard verbal noun is another word (seinm)
                self._ensure_vn_of()
                for _lem in self.verb_lemmas(t.form[:-1]):
                    if self._vn_of.get(_lem) and t.form.lower() not in self._vn_of[_lem]:
                        t.vn_t = (_lem, sorted(self._vn_of[_lem])[0])
                        break
            t.fada_fix = self.fada_fix(t.form) if (not skip and t.upos in ("NOUN", "ADJ", "X") and t.form[:1].islower()) else None
            t.masc_nom = self.masc_nominative(t.form) if (t.upos == "NOUN" and t.form[:2].lower() == "t-") else True
            t.prefix_issue = self.prefix_issue(t.form) if (not skip and t.upos in ("NOUN", "ADJ", "VERB") and t.form.isalpha() and not (t.form[:1].isupper() and t.id > 1)) else None
            rd = None if skip else self.mutation_reading(t.form)
            t.mutbase = rd[1] if rd else None
            t.vauto = (not skip) and t.upos == "VERB" and self.verb_autonomous(t.form)
            t.vvn = (not skip) and t.upos == "VERB" and self.verb_is_vn(t.form)
            t.vpast = (not skip) and t.upos == "VERB" and self.verb_past_independent(t.form)
            t.vskip = t.form.lower() in self.lemma_override
            t.vslots = self.verb_slots(t.form) if (not skip and t.upos == "VERB") else frozenset()
            t.vlemmas = self.verb_lemmas(t.form) if (not skip and t.upos == "VERB") else frozenset()
            t.vexact = bool(not skip and t.upos == "VERB" and t.form.isalpha() and any(self.db.entries[ei]["pos"] == "verb" for ei, _ in self.db.by_form.get(t.form.casefold(), [])))      # listed as written (gheobhaidh): not a mutation
            t.vslots_any = self.verb_slots(t.form) if (not skip and t.upos in ("NOUN", "ADJ", "X") and t.form.isalpha() and t.form.islower()) else frozenset()       # the verb readings of a word the parser tagged as a noun (ól, léann)
            t.emph_synth = False
            if t.upos == "VERB" and not skip:                           # Táimse, Bímse, chuaigh mise: a synthetic form + the emphatic suffix -se / -sa / -ne / -san / -sean
                fl = t.form.lower()
                for suf in ("sean", "san", "se", "sa", "ne"):
                    if fl.endswith(suf) and len(fl) - len(suf) >= 3:
                        vs2 = self.verb_slots(fl[:-len(suf)])
                        if vs2 and any(not x.endswith("Base") and x not in ("verbalNoun", "verbalAdjective") for x in vs2):
                            t.emph_synth = True
                            break
            closed = t.upos in CLOSED_CLASSES or t.form.lower() in self.function_forms       # thar, mar, faoi ...: never read as a verb form
            t.aslots, t.anonverb = (self.verb_any(t.form) if not (skip or closed) else (frozenset(), False))
            t.isvn, t.isva, t.isadj, t.barevn, t.lenvn, t.inv, t.isnoun = self.nominal_facts(t.form) if not (skip or closed or not t.form.isalpha()) else (False, False, False, frozenset(), False, None, False)
            t.vprefix = None
            if not skip and not closed and not t.aslots and not t.anonverb and t.form.isalpha() and not t.form.isupper() and (t.upos == "VERB" or t.id == 1 or (t.id > 1 and sent.tokens[t.id - 2].form.lower() in ("an", "ní", "níor", "nár", "ar", "nach", "go", "gur", "ná", "d'", "agus", "nó", "ach", ","))):
                import ga_helpers.verb_rules as VR  # RELINKED (was: import verb_rules as VR)
                if self._vidx is None:
                    self._vidx = VR.VerbIndex(self.db)
                for cand in VR.demutations(t.form):
                    t.vprefix = self._vidx.prefix_lemma(cand)
                    if t.vprefix:
                        break
            t.vinferred = False
            vi = t.vinfo = self.verb_form_info(t.form) if (not skip and t.upos == "VERB") else None
            if not skip and t.upos == "VERB" and not t.vslots and vi and vi.get("kind") == "inferred":
                t.vslots = t.aslots = frozenset(vi["slots"])             # an unknown verb: the tense and person come from its ending
                t.vinferred = True
                if t.mutstate is None:
                    t.mutstate, t.mutbase = vi["mut"][:2], vi["mut"][2]  # ... and the mutation from its spelling
            t.vsg1 = self.verb_sg1(t.form) if (not skip and t.upos == "VERB" and any(x.startswith("PresCont") and x.endswith("Base") for x in t.vslots)) else []

    FIN_ENDINGS = ("ann", "eann", "íonn", "aíonn", "aidh", "idh", "faidh", "fidh", "fadh", "feadh", "eoidh", "óidh", "eodh", "ódh", "aim", "eaim", "ím", "aíom")      # not -adh / -eadh (a verbal noun and an autonomous form share them: ag buaileadh)

    def _finite_only(self, form):
        """a word BuNaMo knows ONLY as a finite present / future / conditional verb form (dúnann, stopann, fanann)"""
        return bool(form.isalpha() and form.islower() and len(form) > 4 and form.lower().endswith(self.FIN_ENDINGS) and self.finite_verb_mood(form))

    def _proper_genitives(self, form):
        import ast
        gens = set()
        for m in self.db.lookup(form.lower()) or []:
            e = m["entry"]
            if e["pos"] != "noun":
                continue
            forms = e["forms"]
            if isinstance(forms, str):
                try:
                    forms = ast.literal_eval(forms)
                except Exception:
                    continue
            if form.lower() in {f[1].lower() for f in forms if f[0] == "sgNom"}:
                gens |= {f[1].lower() for f in forms if f[0] == "sgGen"}
        return frozenset(gens)

    VA_SUFFIXES = ("eailte", "ailte", "aithe", "ithe", "tha", "the", "ta", "te")      # longest first

    def _ensure_va_of(self):
        if getattr(self, "_va_of", None) is None:
            self._va_of = collections.defaultdict(set)
            for e in self.db.entries:
                if e["pos"] == "verb":
                    for sl, fm, _ in e["forms"]:
                        if sl == "verbalAdjective":
                            self._va_of[e["lemma"]].add(fm.casefold())

    def invented_va(self, form):
        """scríobhta, glanaithe, ceannta, oscailta: a word BuNaMo does not list, made of a known verb stem + a participle ending, whose real verbal adjective (scríofa, glanta, ceannaithe, oscailte) is another word. (lemma, real form) or None."""
        w = form.lower()
        if not (w.isalpha() and len(w) > 5) or self.db.lookup(w) or w in self.prior_vocab:
            return None                                         # a word the treebank attests (struchtúrtha, baistithe) is not invented
        self._ensure_va_of()
        for suf in self.VA_SUFFIXES:
            if not w.endswith(suf) or len(w) - len(suf) < 3:
                continue
            stem = w[: -len(suf)]
            for cand in (stem, stem + "aigh", stem + "igh", stem + "ail", stem + "il"):
                if cand in self._va_of and self._va_of[cand] and w not in self._va_of[cand]:
                    return cand, sorted(self._va_of[cand])[0]
        return None

    def _synthetic_verb(self, form):
        """a verb form that carries its own person (feicim, chonaicim, ólaim): no noun has one"""
        return any(sl.split("|")[-1] in ("Sg1", "Sg2", "Pl1", "Pl2", "Pl3") for sl in self.verb_slots(form) if sl not in ("verbalNoun", "verbalAdjective"))

    def retag(self, sent):
        """Change the UPOS of tokens in place; return a list of (form, old, new)."""
        self.annotate(sent)
        changes = []
        tk = sent.tokens
        if len(tk) > 2 and tk[0].form.lower() == "ar" and tk[0].upos in ("ADP", "PART"):      # (Ar) a sentence-initial Ar is the question particle before d', an eclipsed word, or a past form + a subject in a question
            b, c = tk[1], tk[2]
            sl = lambda x: getattr(x, "vslots", None) or getattr(x, "vslots_any", None) or ()
            hit = False
            if b.form.lower() in ("d'", "d’"):
                hit = True
            elif b.mutstate and b.mutstate[0] == "eclipsis" and b.form.isalpha() and b.form.islower() and b.form.lower() != "ndóigh" and (sl(b) or self.finite_verb_mood(b.form)):
                hit = True                                      # Ar gcuir Seán litir? (Ar ndóigh is a fixed phrase)
            elif tk[-1].form == "?" and b.form.isalpha() and b.form.islower() and any(x.startswith("Past|") for x in sl(b)) and c.upos in ("PROPN", "PRON") and c.form.lower() not in ("é", "í", "iad"):
                hit = True                                      # Ar mol Máire Gaeilge?
            if hit:
                changes.append((tk[0].form, tk[0].upos, "PART")); tk[0].upos = "PART"
                v = c if b.form.lower() in ("d'", "d’") else b
                if v.upos in ("NOUN", "ADJ", "X", "PROPN") and v.form.isalpha():
                    changes.append((v.form, v.upos, "VERB")); v.upos = "VERB"; v.feats.setdefault("Mood", "Ind")
        for k, (p, t) in enumerate(zip(tk, tk[1:])):          # níor / nár / gur + a noun-tagged past form + a subject: a verb (Níor mol Úna Gaeilge)
            if p.form.lower() in ("níor", "nár", "gur") and p.upos in ("PART", "SCONJ", "AUX") and t.upos in ("NOUN", "ADJ") and t.form.isalpha() and t.form.islower() and k + 2 < len(tk):
                sj = tk[k + 2]
                if (sj.upos in ("PROPN", "PRON") or (sj.upos == "DET" and sj.form.lower() in ("an", "na"))) and sj.form.lower() not in ("é", "í", "iad", "ea") and any(x.startswith(("Past|", "Cond|")) for x in (getattr(t, "vslots_any", None) or ())):
                    changes.append((t.form, t.upos, "VERB")); t.upos = "VERB"; t.feats.setdefault("Mood", "Ind")
        for p, t in zip(tk, tk[1:]):                          # d'ól, d'fhág: d' is only ever followed by a verb here; a noun-tagged past / conditional form is a verb
            if p.form.lower() in ("d'", "d’") and t.upos in ("NOUN", "ADJ", "X") and t.form.isalpha() and not getattr(t, "isvn", False) and any(x.startswith(("Past|", "Cond|")) for x in (getattr(t, "vslots_any", None) or ())):
                changes.append((t.form, t.upos, "VERB")); t.upos = "VERB"; t.feats.setdefault("Mood", "Ind")
        for k, (p, t) in enumerate(zip(tk, tk[1:])):          # ag dúnann / Tá Pól dúnann: a finite form the parser took for a noun
            if t.upos in ("NOUN", "ADJ", "X") and self._finite_only(t.form) and (p.form.lower() == "ag" or (k >= 1 and tk[k - 1].upos == "VERB" and tk[k - 1].form.lower() in ("tá", "bhí", "beidh", "bheadh", "bíonn", "níl", "raibh") and p.upos in ("PROPN", "PRON"))):
                changes.append((t.form, t.upos, "VERB")); t.upos = "VERB"; t.feats.setdefault("Mood", "Ind")
        for t in sent.tokens:                                  # i ngan fhios: the eclipsed preposition gan, which the parser takes for a verb
            if t.form.lower() == "ngan" and t.upos == "VERB":
                changes.append((t.form, t.upos, "ADP")); t.upos = "ADP"; t.feats.pop("Mood", None)
        for p, t in zip(sent.tokens, sent.tokens[1:]):         # a verb tagged NOUN/ADJ right after a verbal particle (Go ithe, Ní toghtaí)
            if (p.form.lower() in VERB_PARTICLES and p.upos in ("PART", "SCONJ", "AUX", "ADP") and t.upos in ("NOUN", "ADJ")
                    and not (t.form[:1].isupper() and t.id > 1)):
                mood = self.verb_in_verb_context(t.form)
                if mood:
                    changes.append((t.form, t.upos, "VERB"))
                    t.upos = "VERB"
                    t.feats.setdefault("Mood", mood)
        for p, t in zip(sent.tokens, sent.tokens[1:]):         # a + a form BuNaMo knows ONLY as a finite verb (a bhínn): the relative particle, then a verb
            if p.form.lower() == "a" and (p.upos == "PART" or (p.upos == "DET" and self._synthetic_verb(t.form))) and t.upos in ("NOUN", "ADJ") and not (t.form[:1].isupper() and t.id > 1):
                mood = self.finite_verb_mood(t.form)
                if mood:
                    changes.append((t.form, t.upos, "VERB"))
                    t.upos = "VERB"
                    t.feats.setdefault("Mood", mood)
        CLAUSE_JOIN = ("nó", "agus", ",", "ach")

        def clause_start(p):                                   # the first word of a sentence, or right after nó / agus / , / ach
            return p.id == 1 or sent.tokens[p.id - 2].form.lower() in CLAUSE_JOIN

        for p, t in zip(sent.tokens, sent.tokens[1:]):
            if t.upos == "VERB" or (t.form[:1].isupper() and t.id > 1 and t.upos == "PROPN"):
                continue
            # (a) clause-initial Ar + a word BuNaMo knows only as a verb (Ar roinnteá, Ar cheaptá): the question particle  [IDT: 0 of 0 gold nouns/adjectives]
            if p.form.lower() == "ar" and p.upos in ("ADP", "PART") and clause_start(p) and t.upos in ("NOUN", "ADJ", "PROPN", "X") and self.verb_in_verb_context(t.form):
                changes.append((t.form, t.upos, "VERB")); p.upos = "PART"; t.upos = "VERB"; t.feats.setdefault("Mood", "Ind")
            # (b) clause-initial An + an ECLIPSED word with a finite verb reading (An mbris tú, An bhfreagróinn): a question particle, not the article  [IDT: 27 of 27 are VERB]
            elif p.form.lower() == "an" and p.upos in ("DET", "PART") and clause_start(p) and t.upos in ("NOUN", "ADJ", "PROPN", "X"):
                ms = getattr(t, "mutstate", None)
                ecl_verb = bool(ms and ms[0] == "eclipsis" and any(f[0] not in ("verbalNoun", "verbalAdjective") for m in self.db.lookup(t.form) if m["entry"]["pos"] == "verb" for f in m["forms"]))
                if ecl_verb or self.verb_in_verb_context(t.form):      # IDT: 27 eclipsed + 19 verb-only after a clause-initial An, all gold VERB
                    changes.append((t.form, t.upos, "VERB")); p.upos = "PART"; t.upos = "VERB"; t.feats.setdefault("Mood", "Ind")
        w0 = sent.tokens[0] if sent.tokens else None           # (c) a sentence-initial 'proper noun' that is only ever a finite verb (Suínn, Bhain)
        if w0 is not None and w0.upos == "PROPN" and self.finite_verb_mood(w0.form.lower()):
            changes.append((w0.form, w0.upos, "VERB")); w0.upos = "VERB"; w0.feats.setdefault("Mood", self.finite_verb_mood(w0.form.lower()))
        PARTS_D = {"ní", "níor", "nár", "nach", "an", "ar", "go", "gur", "ná", "má", "mura", "muna", "dá"}
        for p, t in zip([None] + sent.tokens, sent.tokens):    # (d) an unknown word explained as an invalid verb form at a clause start / after a verbal particle (Fillígí, An ruaigínn)
            if t.upos in ("NOUN", "ADJ", "PROPN", "X") and t.form.isalpha() and not self.db.lookup(t.form) and not t.form.isupper():
                if t.id == 1 or (p is not None and p.form.lower() in PARTS_D):
                    info = self.verb_form_info(t.form)
                    if info and info.get("kind") in ("invalid", "harmony") and len(t.form) - len(info["ending"]) >= 4:      # stem of 4+ letters: not foláir <- fol
                        changes.append((t.form, t.upos, "VERB")); t.upos = "VERB"; t.feats.setdefault("Mood", "Ind")
        tk = sent.tokens                                       # a wish: sentence-initial Go + a word with a finite verb reading + a possible subject (Go n-ithe sibh, Go maith Dia)
        if len(tk) >= 3 and tk[0].form.lower() == "go" and tk[0].upos in ("PART", "SCONJ") and tk[1].upos in ("NOUN", "ADJ") and tk[2].upos in ("NOUN", "PROPN", "PRON"):
            fin = [f[0] for m in self.db.lookup(tk[1].form) if m["entry"]["pos"] == "verb" for f in m["forms"] if f[0] not in ("verbalNoun", "verbalAdjective")]
            if fin:
                changes.append((tk[1].form, tk[1].upos, "VERB"))
                tk[1].upos = "VERB"
                tk[1].feats.setdefault("Mood", "Sub")
        for t in sent.tokens:                                  # a verb the parser tagged ADP/X (feicim ... tagged as a preposition)
            if t.upos in ("ADP", "X") and t.form.lower() not in self.function_forms and not (t.form[:1].isupper() and t.id > 1):
                mood = self.finite_verb_mood(t.form)
                if mood:
                    changes.append((t.form, t.upos, "VERB"))
                    t.upos = "VERB"
                    t.feats.setdefault("Mood", mood)
        for i, t in enumerate(sent.tokens):
            if t.upos not in RETAGGABLE or (t.form[:1].isupper() and t.id > 1) or (t.upos in CLOSED_CLASSES and t.form.lower() in self.function_forms):
                continue
            new = self.lexicon_class(t.form)
            if new and new != t.upos:
                changes.append((t.form, t.upos, new))
                t.upos = new
        if changes:
            self.annotate(sent)                                # t.vauto / t.vpast / t.vvn depend on the tag
        return changes


# ==== END code moved from lexicon_retag.py ====


def read_registry(pack):
    rows = [l for l in open(os.path.join(pack.path, 'registry.tsv'), encoding='utf-8') if not l.startswith('#')]
    return {r['id']: r for r in csv.DictReader(rows, delimiter='\t')}


def read_order(pack):
    return [l.strip() for l in open(os.path.join(pack.path, 'rule_order.txt'), encoding='utf-8') if l.strip() and not l.startswith('#')]


def _rule_files(pack):
    out = []
    for d in _RULE_DIRS:
        for f in sorted(glob.glob(os.path.join(pack.path, d, '**', '*.*'), recursive=True)):
            if f.endswith(('.yaml', '.yml', '.py')) and '__pycache__' not in f: out.append(f)
    return out


def _location(pack, f):
    """-> (phenomenon, file stem) that a rule file stands for: phenomena/<NN>/<file>.x -> (NN, file); core/<file>.x -> ('core', file)"""
    rel = os.path.relpath(f, pack.path).replace(os.sep, '/').split('/')
    stem = os.path.splitext(rel[-1])[0]
    return (rel[1], stem) if rel[0] == 'phenomena' else (rel[0], stem)


def load_helpers(pack=None):
    """the helpers/ package, importable by every rule module as `ga_helpers` (ga_helpers.<source module> for moved code)"""
    return sys.modules['ga_helpers']


DOC_FIELDS = ('statement', 'good', 'bad')       # required on every rule (README table); good / bad = {text, split}


def load_rule_files(pack, registry):
    """-> {rule_id: spec}, spec = dict(meta..., kind 'yaml'|'py', status, run). Raises on any mismatch with the registry."""
    specs, errors = {}, []
    H = load_helpers(pack)
    for f in _rule_files(pack):
        ph, stem = _location(pack, f)
        if f.endswith('.py'):
            m = _load_module(f'rbga_{ph}_{stem}'.replace('-', '_'), f)
            rules = [dict(r, _kind='py') for r in getattr(m, 'RULES', [])]
        else:
            data = yaml.safe_load(open(f, encoding='utf-8')) or []
            if not all(isinstance(r, dict) for r in data): continue      # a data file (mined/mined.yaml), read by the .py of the same name
            rules = [dict(r, _kind='yaml') for r in data]
        for r in rules:
            rid = r.get('id'); where = f'{os.path.relpath(f, pack.path)}: {rid}'
            reg = registry.get(rid)
            if reg is None: errors.append(f'{where}: id not in registry.tsv'); continue
            if rid in specs: errors.append(f'{where}: declared twice'); continue
            for k, want in (('phenomenon', reg['phenomenon']), ('feature', reg['feature']), ('level', reg['level']),
                            ('placement_confidence', reg['placement_confidence']), ('origin', reg['origin'])):
                if r.get(k) != want: errors.append(f'{where}: {k} is {r.get(k)!r}, registry says {want!r}')
            if (ph, stem) != (reg['phenomenon'], reg['file']): errors.append(f"{where}: lives in {ph}/{stem}, registry says {reg['phenomenon']}/{reg['file']}")
            if r.get('status') not in ('migrated', 'new'): errors.append(f"{where}: status must be migrated or new, not {r.get('status')!r}")
            if r['_kind'] == 'py' and not callable(r.get('check')): errors.append(f'{where}: no check function')
            if r['_kind'] == 'yaml' and H.needs_v2_exempt(rid):
                errors.append(f'{where}: v2_exempt has a branch for this rule, so it must be a Python rule (ga_helpers.rule), not YAML')
            for k in (DOC_FIELDS if r.get('phenomenon') != 'mined' else ('statement',)):     # mined rules: data-built, no example pairs
                if not r.get(k): errors.append(f'{where}: a rule needs {k!r}')
            r['_file'] = os.path.relpath(f, pack.path); specs[rid] = r
    if errors: raise ValueError('rule files disagree with registry.tsv:\n  ' + '\n  '.join(errors))
    return specs


def _init(pack):
    if _S: return _S
    from udgames import fetch
    cfg = pack.cfg['data']; d = fetch.data_dir(pack)
    fetch.require(pack)                                          # every data file present and matching its sha256 (udgames fetch-data ga)
    Sm = _load_module('ga_sentence', os.path.join(pack.path, 'sentence.py'))
    pc = cfg.get('parse_cache')
    if pc:                                                       # sources in the data dir are only read; the merged copy lives in this pack
        import json
        merged = {}
        for f in (pc if isinstance(pc, list) else [pc]):
            p = os.path.join(d, f)
            if os.path.exists(p): merged.update(json.load(open(p, encoding='utf8')))
        cdir = os.path.join(pack.path, 'cache'); os.makedirs(cdir, exist_ok=True)
        target = os.path.join(cdir, '_rb_parse_cache.json'); json.dump(merged, open(target, 'w', encoding='utf8'), ensure_ascii=False)
        Sm.use_parse_cache(target)
    prior = os.path.join(d, cfg['prior']) if cfg.get('prior') else None
    registry = read_registry(pack); order = read_order(pack)
    if len(order) != len(set(order)) or set(order) != set(registry):
        raise ValueError(f'rule_order.txt and registry.tsv list different rules: {sorted(set(order) ^ set(registry))[:10]}')
    specs = load_rule_files(pack, registry)
    missing = [rid for rid in order if rid not in specs]
    if missing: raise ValueError(f'{len(missing)} rules in registry.tsv have no rule file: {missing[:10]}')
    # GA_ORIGINAL_ONLY=1: run only the rules moved from the original bank (status: migrated), not those added since (status:
    # new), so that udgames equiv against the original's flags still tests that the original rules are unchanged (tools/gates.sh)
    only_original = os.environ.get('GA_ORIGINAL_ONLY') == '1'
    plan = [(rid, specs[rid]) for rid in order if not (only_original and specs[rid]['status'] != 'migrated')]
    import contextlib
    here = os.getcwd()
    try:                                     # the Retagger finds bunamo_data/ from the working folder (as in the original): the data dir,
        os.chdir(d)                          # only while it loads; its '(using ...)' notes go to stderr, so stdout stays clean for JSON
        with contextlib.redirect_stdout(sys.stderr): retagger = Retagger(prior_conllu=prior, infer_unknown=True, verbs_file=None)
    finally: os.chdir(here)
    _S.update(sentence=Sm, retagger=retagger, registry=registry, specs=specs, migrated=specs, plan=plan, data_dir=d)
    return _S


def rule_info(pack):
    """the public API (check()): for every rule, its phenomenon and feature (for the tiers file) and its statement, the
    one-sentence explanation a game can show. Reads the rule files only (no lexicon, no data)."""
    specs = _S['specs'] if _S else load_rule_files(pack, read_registry(pack))
    return {rid: {'phenomenon': s['phenomenon'], 'feature': s['feature'], 'explanation': s.get('statement')} for rid, s in specs.items()}


def prepare_data(pack):
    """udgames fetch-data ga, after the downloads: build bunamo_data/bunamo_index.json from the pinned BuNaMo zip (the moved
    bunamo_explore.load does it, as the original did on first use)"""
    from udgames import fetch
    import contextlib
    B = importlib.import_module('ga_helpers.bunamo_explore')
    with contextlib.redirect_stdout(sys.stderr): B.load(os.path.join(fetch.data_dir(pack), 'bunamo_data'))


def tokens(sent):
    """token view of a Sent for the YAML engine (udgames.core.Tok: 0-based i, head index; the root points to itself)"""
    from udgames.core import Tok
    idx = {t.id: k for k, t in enumerate(sent.tokens)}
    return [Tok(k, t.form, t.lemma, t.upos, '', t.deprel, idx.get(t.head, k), dict(t.feats)) for k, t in enumerate(sent.tokens)]


def _run_rule(spec, s, pack):
    if spec['_kind'] == 'py':
        return [msg for rid, msg in spec['check'](s, pack)]
    from udgames.core import run_rule
    return [msg for rid, msg in run_rule(spec, tokens(s), pack)]


def native_check(text, pack):
    S = _init(pack); reg = S['registry']
    fams = getattr(pack, 'enabled_families', None); phs = getattr(pack, 'enabled_phenomena', None)
    if isinstance(text, str):
        sents = S['sentence'].stanza_sents(text)
        for s in sents: S['retagger'].retag(s)
    else:
        sents = [text]; S['retagger'].annotate(text)
    out = []
    for s in sents:
        for rid, spec in S['plan']:
            if fams is not None and rid.split('.')[0] not in fams: continue
            if phs is not None and reg[rid]['phenomenon'] not in phs: continue
            for msg in _run_rule(spec, s, pack): out.append((rid, spec['level'], msg, rid))
    return out


def load_gold(pack, files):
    S = _init(pack); return S['sentence'].read_conllu(*files)


# ---------------------------------------------------------------- udgames lint: what still reaches code outside the pack
# the Python modules of the original bank; no file of this pack may import one
ORIGINAL_MODULES = {'rulebank', 'grammar_rules', 'lexicon_retag', 'case_rules', 'clause_rules', 'verb_rules', 'copula_rules', 'noun_rules',
                    'label_rules', 'mutation_rules', 'orth_rules', 'morph', 'bunamo_explore', 'verb_lexicon'}


def _pack_py_files(pack):
    out = [os.path.join(pack.path, 'adapter.py'), os.path.join(pack.path, 'sentence.py')]
    for d in ('helpers',) + _RULE_DIRS: out += sorted(glob.glob(os.path.join(pack.path, d, '**', '*.py'), recursive=True))
    return out


def original_imports(pack):
    """[(file, line, statement)]: every import of an original-bank module in the pack's code (import X / from X import /
    __import__("X")); ga_helpers.X (the pack's own copy) is fine"""
    import ast
    out = []
    for f in _pack_py_files(pack):
        src = open(f, encoding='utf-8').read(); lines = src.splitlines()
        for x in ast.walk(ast.parse(src)):
            mods = []
            if isinstance(x, ast.Import): mods = [a.name for a in x.names]
            elif isinstance(x, ast.ImportFrom) and not x.level: mods = [x.module]
            elif isinstance(x, ast.Call) and getattr(x.func, 'id', '') == '__import__' and x.args and isinstance(x.args[0], ast.Constant): mods = [x.args[0].value]
            if any(m and m.split('.')[0] in ORIGINAL_MODULES for m in mods):
                out.append((os.path.relpath(f, pack.path), x.lineno, lines[x.lineno - 1].strip()))
    return out


def _foreign(spec, pack_mods):
    """(modules outside the pack whose Python functions a rule reaches, token attributes set by the retagger that it reads)"""
    import types
    found, attrs, seen = set(), set(), set()
    retag = _retag_attrs()
    def strings(code):
        out = set(code.co_names) | {c for c in code.co_consts if isinstance(c, str)}
        for c in code.co_consts:
            if isinstance(c, types.CodeType): out |= strings(c)
        return out
    def walk(v):
        if id(v) in seen: return
        seen.add(id(v))
        if isinstance(v, types.ModuleType):
            if v.__name__.split('.')[0] in ORIGINAL_MODULES: found.add(f'module {v.__name__}')
            return
        if isinstance(v, types.FunctionType):
            mod = v.__globals__.get('__name__', '')
            if mod not in pack_mods and mod.split('.')[0] in ORIGINAL_MODULES: found.add(f'{mod}.{v.__name__}'); return
            if mod not in pack_mods: return                      # the standard library / udgames
            attrs.update(_token_attrs(v, retag))
            for c in v.__closure__ or (): walk(c.cell_contents)
            for n in strings(v.__code__):
                if n in v.__globals__: walk(v.__globals__[n])
            for x in v.__globals__.values():
                if isinstance(x, types.ModuleType) and x.__name__.startswith('ga_helpers.'):
                    for n in strings(v.__code__):
                        if hasattr(x, n): walk(getattr(x, n))
            return
        if isinstance(v, dict):
            for x in v.values(): walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v: walk(x)
    if spec['_kind'] == 'py':
        cl = {n: c.cell_contents for n, c in zip(spec['check'].__code__.co_freevars, spec['check'].__closure__)}
        for part in ('find', 'message', 'holds', 'skip'):
            if callable(cl.get(part)): walk(cl[part])
    return sorted(found), sorted(attrs)


CORE_TOKEN_FIELDS = {'id', 'form', 'lemma', 'upos', 'feats', 'head', 'deprel', 'tokens', 'sent_id', 'text', 'prev'}


def _token_attrs(fn, retag_attrs):
    """optional token attributes a function reads: getattr(x, "name", ...) calls, and direct reads of names the retagger sets
    (core fields such as upos / lemma / feats are left out, although the retagger also rewrites them)"""
    import ast, inspect, textwrap
    try: tree = ast.parse(textwrap.dedent(inspect.getsource(fn)))
    except (OSError, TypeError, SyntaxError): return set()
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, 'id', '') in ('getattr', 'hasattr') and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant): out.add(node.args[1].value)
        elif isinstance(node, ast.Attribute) and node.attr in retag_attrs: out.add(node.attr)
    return out - CORE_TOKEN_FIELDS


def _retag_attrs():
    """attribute names the Retagger (the moved section of this file) sets on tokens (x.attr = ..., setattr(x, 'attr', ...))"""
    import ast
    src = open(os.path.abspath(__file__), encoding='utf-8').read()
    begin = "# ==== BEGIN code moved from the original bank's lexicon_retag.py"; end = '# ==== END code moved from lexicon_retag.py'
    section = src.split(begin, 1)[1].split('\n', 1)[1].split(end, 1)[0]
    out = set()
    for node in ast.walk(ast.parse(section)):
        if isinstance(node, (ast.Assign, ast.AugAssign)):
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id not in ('self', 'cls'): out.add(t.attr)
        elif isinstance(node, ast.Call) and getattr(node.func, 'id', '') == 'setattr' and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
            out.add(node.args[1].value)
    return out


def lint(pack):
    """udgames lint langs\\ga: check every rule file against the registry, print the rules per phenomenon, and list anything in the
    pack that still reaches the original bank's code"""
    import collections
    S = _init(pack); reg = S['registry']; specs = S['specs']
    by = collections.defaultdict(lambda: collections.Counter())
    for rid, r in reg.items(): by[r['phenomenon']][specs[rid]['_kind']] += 1
    print(f"ga: {len(reg)} rules filed in registry.tsv; rule files OK ({len(specs)} rules declared). Rules per phenomenon:")
    print(f"  {'phenomenon':32} {'rules':>5} {'python':>6} {'yaml':>5}")
    for ph in sorted(by, key=lambda p: (not p[0].isdigit(), int(p.split('_')[0]) if p[0].isdigit() else 0, p)):
        c = by[ph]; print(f"  {ph:32} {sum(c.values()):5} {c['py']:6} {c['yaml']:5}")
    t = collections.Counter(k for c in by.values() for k in c.elements())
    print(f"  {'total':32} {sum(t.values()):5} {t['py']:6} {t['yaml']:5}")
    # ---- independence from the original bank
    loaded = sorted(n for n in sys.modules if n.split('.')[0] in ORIGINAL_MODULES)     # ga_helpers.morph is the pack's own copy
    print()
    print(f"Original-bank modules loaded: {len(loaded)}" + (f": {', '.join(loaded)}" if loaded else ''))
    imps = original_imports(pack)
    print(f"Imports of an original-bank module in the pack's code: {len(imps)}")
    for f, ln, st in imps: print(f"  {f}:{ln}: {st}")
    pack_mods = {n for n, m in sys.modules.items() if (getattr(m, '__file__', None) or '') and os.path.abspath(m.__file__).startswith(os.path.abspath(pack.path) + os.sep)}
    rows = [(rid, *_foreign(sp, pack_mods)) for rid, sp in sorted(specs.items())]
    print(f"Rules that reach original-bank code at run time: {sum(bool(f) for _, f, _ in rows)} of {len(rows)}")
    for rid, f, a in rows:
        if f: print(f"  {rid:44} {', '.join(f)}")
    att = collections.Counter(x for _, _, a in rows for x in a)
    print(f"Optional token attributes (set by the Retagger in adapter.py) that rules read: {len(att)} attributes, {sum(bool(a) for _, _, a in rows)} rules")
    for rid, f, a in rows:
        if a: print(f"  {rid:44} {', '.join(a)}")
