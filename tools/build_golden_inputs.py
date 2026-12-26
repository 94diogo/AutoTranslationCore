"""Onda 0, item 1: build the fixed English input list for the golden set.

Sources (all already on disk, nothing from the network):
  - translator/tests/mcm20_en.txt (20 MCM-style strings, shipped test input)
  - the source column of the MAT cache (Teste profile, real MCM texts), keeping only lines whose
    source is English (stopword test). The Default profile list used in the 1.3-1.5 tests is not
    on this PC, so this list is a stand-in and is documented as such.
Output: golden/input_en.txt (one string per line, unique, original order), golden/inputs_meta.txt.
"""
import os, re, sys

SCRATCH = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SCRATCH, "golden")
os.makedirs(OUT, exist_ok=True)
REPO = os.environ.get("MCMAT_REPO") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "MCMAutoTranslator-github")
CACHE = os.path.join(os.environ["USERPROFILE"], "OneDrive", "Documentos", "My Games",
                     "Skyrim Special Edition", "SKSE", "MCMAutoTranslator", "cache_pl.tsv")

EN = re.compile(r"\b(the|and|of|to|your|you|with|from|for|on|in|is|are|will|this|that|enable|disable|"
                r"settings?|options?|show|hide|level|damage|armor|weapon|magic|follower|companion|"
                r"Enabled|Disabled|General|Apply|Reset|Default)\b", re.I)
PT = re.compile(r"\b(não|você|são|para|com|uma|das|dos|pelo|pela|ao|à|é|o que)\b", re.I)


def is_english(s: str) -> bool:
    if not s or len(s) > 300:
        return False
    if PT.search(s):
        return False
    letters = sum(c.isalpha() for c in s)
    if letters < 3:
        return False
    ascii_ratio = sum(ord(c) < 128 for c in s) / max(1, len(s))
    return ascii_ratio > 0.97 and bool(EN.search(s))


seen, lines = set(), []
def add(s: str, origin: str):
    s = s.strip()
    if s and s not in seen:
        seen.add(s)
        lines.append((s, origin))

with open(os.path.join(REPO, "translator", "tests", "mcm20_en.txt"), encoding="utf-8") as f:
    for raw in f:
        add(raw.rstrip("\n"), "mcm20_en")

with open(CACHE, encoding="utf-8") as f:
    for raw in f:
        if raw.startswith("#"):
            continue
        parts = raw.rstrip("\n").split("\t")
        if len(parts) >= 2 and is_english(parts[0]):
            add(parts[0], "cache_pl_source")

# The engine reads one text per line; a line break inside a text would split it.
bad = [s for s, _ in lines if "\n" in s or "\r" in s]
lines = [(s, o) for s, o in lines if "\n" not in s and "\r" not in s]

with open(os.path.join(OUT, "input_en.txt"), "w", encoding="utf-8", newline="\n") as f:
    for s, _ in lines:
        f.write(s + "\n")
with open(os.path.join(OUT, "inputs_meta.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write(f"unique english inputs: {len(lines)}\n")
    f.write(f"dropped (contained a line break): {len(bad)}\n")
    by = {}
    for _, o in lines:
        by[o] = by.get(o, 0) + 1
    for k, v in sorted(by.items()):
        f.write(f"  from {k}: {v}\n")
print(f"inputs: {len(lines)}  by origin: {by}")
