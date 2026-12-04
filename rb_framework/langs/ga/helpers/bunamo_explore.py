"""Shared code moved VERBATIM from the original bank's bunamo_explore.py (provenance above each block); this module mirrors that module's
namespace for the moved names. Maintained by hand since Phase 3 (langs/ga/README.md)."""
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
import json
import re
import sys
import time
import unicodedata
import urllib
import zipfile


# from bunamo_explore.py:57 (verbatim)
ZIP_URL = "https://github.com/michmech/BuNaMo/archive/refs/heads/master.zip"

# from bunamo_explore.py:58 (verbatim)
POS_FOLDERS = ["noun", "adjective", "verb", "preposition", "possessive", "nounPhrase"]

# from bunamo_explore.py:59 (verbatim)
INDEX_VERSION = 1

# from bunamo_explore.py:66 (verbatim)
def download_zip(dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading BuNaMo from {ZIP_URL} ...", file=sys.stderr)
    req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "bunamo_explore/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as fh:
        total = 0
        while chunk := r.read(1 << 20):
            fh.write(chunk)
            total += len(chunk)
            print(f"  {total / 1e6:.0f} MB", end="\r", file=sys.stderr)
    print(file=sys.stderr)

# from bunamo_explore.py:79 (verbatim)
def build_index(zip_path):
    entries, failed = [], 0
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            parts = name.split("/")
            if not name.endswith(".xml") or len(parts) < 3 or parts[1] not in POS_FOLDERS:
                continue
            pos = parts[1]
            try:
                root = ET.fromstring(zf.read(name).lstrip(b"\xef\xbb\xbf"))
            except ET.ParseError:
                failed += 1
                continue
            forms = []
            attrs = {k: v for k, v in root.attrib.items() if k not in ("default", "disambig")}
            for ch in root:
                form = ch.attrib.get("default", "")
                if not form:
                    continue
                if ch.tag == "tenseForm":
                    slot = "|".join([ch.attrib.get("tense", ""), ch.attrib.get("dependency", ""),
                                     ch.attrib.get("person", "")])
                elif ch.tag == "moodForm":
                    slot = "|".join([ch.attrib.get("mood", ""), ch.attrib.get("person", "")])
                else:
                    slot = ch.tag
                extra = {k: v for k, v in ch.attrib.items()
                         if k not in ("default", "tense", "dependency", "person", "mood")}
                if pos == "noun" and ch.tag == "sgNom" and "gender" in extra:
                    attrs["gender"] = extra["gender"]
                forms.append([slot, form, extra or None])
            entries.append({"id": f"{pos}/{parts[-1]}", "pos": pos, "lemma": root.attrib.get("default", ""),
                            "disambig": root.attrib.get("disambig", ""), "attrs": attrs, "forms": forms})
    if failed:
        print(f"  warning: {failed} files could not be parsed", file=sys.stderr)
    return {"version": INDEX_VERSION, "source": ZIP_URL, "built": time.strftime("%Y-%m-%d"), "entries": entries}

# from bunamo_explore.py:117 (verbatim)
def load(cache_dir="bunamo_data", rebuild=False):
    cache = Path(cache_dir)
    index_path, zip_path = cache / "bunamo_index.json", cache / "BuNaMo-master.zip"
    if index_path.exists() and not rebuild:
        data = json.loads(index_path.read_text(encoding="utf-8"))
        if data.get("version") == INDEX_VERSION:
            return BuNaMo(data)
    if not zip_path.exists():
        download_zip(zip_path)
    print("Building index (one-off, ~10 s) ...", file=sys.stderr)
    data = build_index(zip_path)
    index_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return BuNaMo(data)

# from bunamo_explore.py:136 (verbatim)
def strip_fadas(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))

# from bunamo_explore.py:140 (verbatim)
VOWELS = "aeiouáéíóúAEIOUÁÉÍÓÚ"

# from bunamo_explore.py:141 (verbatim)
CAP_VOWELS = "AEIOUÁÉÍÓÚ"

# from bunamo_explore.py:142 (verbatim)
ECLIPSIS = {"bhf": "f", "mb": "b", "gc": "c", "nd": "d", "ng": "g", "bp": "p", "dt": "t"}

# from bunamo_explore.py:145 (verbatim)
def demutations(word):
    """Candidate base forms if `word` carries an initial mutation: [(candidate, description)]."""
    out = []

    def add(cand, label):
        if cand and cand != word and all(cand != o[0] for o in out):
            out.append((cand, label))

    bases = [(word, "")]
    m = re.match(r"^[dD]['’](.+)$", word)
    if m:
        add(m.group(1), "d' removed")
        bases.append((m.group(1), "d' removed, then "))
    for b, pre in bases:
        if len(b) > 2 and b[0] in "bcdfgmpstBCDFGMPST" and b[1] in "hH":
            add(b[0] + b[2:], f"{pre}lenition ({b[:2]} → {b[0]})")
        for key, repl in ECLIPSIS.items():
            if b.lower().startswith(key) and len(b) > len(key):
                add(b[len(key) - len(repl):], f"{pre}eclipsis ({b[:len(key)]} → {repl})")
        if len(b) > 1 and b[0] == "h" and b[1] in VOWELS:
            add(b[1:], f"{pre}h-prefix (h{b[1]} → {b[1]})")
        if len(b) > 2 and b[0] in "nt" and b[1] == "-" and b[2] in VOWELS:
            add(b[2:], f"{pre}{b[0]}-prefix ({b[:2]} removed)")
        if len(b) > 1 and b[0] in "nt" and b[1] in CAP_VOWELS:
            add(b[1:], f"{pre}{b[0]}-prefix ({b[0]} removed)")
    return out

# from bunamo_explore.py:177 (verbatim)
class BuNaMo:
    def __init__(self, data):
        self.entries = data["entries"]
        self.meta = {k: v for k, v in data.items() if k != "entries"}
        self.by_form = defaultdict(list)          # casefolded form -> [(entry_idx, form_idx)]
        self.by_form_nofada = defaultdict(list)   # same, with fadas removed
        self.by_lemma = defaultdict(list)
        for ei, e in enumerate(self.entries):
            self.by_lemma[e["lemma"].casefold()].append(ei)
            for fi, (_, form, _) in enumerate(e["forms"]):
                key = form.casefold()
                self.by_form[key].append((ei, fi))
                self.by_form_nofada[strip_fadas(key)].append((ei, fi))

    def _collect(self, hits, via, results, seen):
        grouped = defaultdict(list)
        for ei, fi in hits:
            if (ei, fi, via) not in seen:
                seen.add((ei, fi, via))
                grouped[ei].append(self.entries[ei]["forms"][fi])
        for ei, forms in grouped.items():
            results.append({"via": via, "entry": self.entries[ei], "forms": forms})

    def lookup(self, word, ignore_fadas=False, demutate=True):
        """All (entry, slots) whose forms equal `word`, trying demutated variants too."""
        tries = [(word, "as written")]
        if demutate:
            tries += [(c, f"read as: {d} → {c}") for c, d in demutations(word)]
        results, seen = [], set()
        for cand, via in tries:
            key = cand.casefold()
            hits = self.by_form.get(key, [])
            if hits:
                self._collect(hits, via, results, seen)
            elif ignore_fadas:
                hits = self.by_form_nofada.get(strip_fadas(key), [])
                self._collect(hits, via + " (ignoring fadas)", results, seen)
        return results

    def paradigm(self, lemma, pos=None, ignore_fadas=False):
        key = lemma.casefold()
        idx = list(self.by_lemma.get(key, []))
        if not idx and ignore_fadas:
            idx = [i for k, v in self.by_lemma.items() if strip_fadas(k) == strip_fadas(key) for i in v]
        return [self.entries[i] for i in idx if pos in (None, self.entries[i]["pos"])]
