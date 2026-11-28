"""Identifier audit of the repository files before double-blind review (protocol v1.4, section 9).

Scans every tracked or new file (text, gzip-compressed text and PNG metadata)
for generic identifiers (e-mail addresses, absolute paths of a user machine,
account URLs, ORCID iDs) and for project-specific terms read from the untracked
file .anonymity_terms (one term per line) or the DSDA_ANON_TERMS variable
(comma-separated). The terms are never written to the report: a hit shows the
term's number and a masked excerpt. Writes results/anonymity_audit_v1_4.csv.
"""

from __future__ import annotations

import csv
import gzip
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "anonymity_audit_v1_4.csv"
GENERIC = {
    "e-mail address": r"[\w.+-]+@[\w-]+\.[a-z]{2,}",
    "absolute user path": r"(/home/\w|/Users/\w|/root/|/tmp/claude|[A-Za-z]:\\\\Users\\\\)",
    "account URL": r"github\.com/[\w-]+|gitlab\.com/[\w-]+|researchgate\.net/profile|scholar\.google",
    "ORCID iD": r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b",
}
SKIP_SUFFIX = {".npz", ".xlsx", ".pdf"}


def files():
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.split("\n")
    return [ROOT / f for f in out if f and (ROOT / f).is_file() and (ROOT / f).suffix not in SKIP_SUFFIX]


def text_of(p: Path) -> str:
    raw = p.read_bytes()
    if p.suffix == ".gz":
        raw = gzip.decompress(raw)
    if p.suffix == ".png":
        return " ".join(m.decode("latin-1") for m in re.findall(rb"tEXt([\x20-\x7e]{1,400})", raw))
    return raw.decode("utf-8", errors="replace")


def terms():
    t = []
    f = ROOT / ".anonymity_terms"
    if f.exists():
        t += [x.strip() for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
    t += [x.strip() for x in os.environ.get("DSDA_ANON_TERMS", "").split(",") if x.strip()]
    return t


def main() -> None:
    pats = [(k, re.compile(v, re.I)) for k, v in GENERIC.items()]
    tl = terms()
    pats += [(f"project term #{i + 1}", re.compile(re.escape(t), re.I)) for i, t in enumerate(tl)]
    rows = []
    for p in files():
        rel = str(p.relative_to(ROOT))
        if rel == "scripts/anonymity_audit_v14.py":
            continue
        for ln, line in enumerate(text_of(p).splitlines(), 1):
            for name, rx in pats:
                for m in rx.finditer(line):
                    a, b = max(0, m.start() - 30), min(len(line), m.end() + 30)
                    excerpt = line[a:m.start()] + "[MATCH]" + line[m.end():b]
                    for t in tl:
                        excerpt = re.sub(re.escape(t), "[TERM]", excerpt, flags=re.I)
                    rows.append({"file": rel, "line": ln, "class": name, "excerpt": excerpt})
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["file", "line", "class", "excerpt"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{OUT.relative_to(ROOT)}: {len(files())} files scanned, {len(tl)} project terms, {len(rows)} hits")


if __name__ == "__main__":
    main()
