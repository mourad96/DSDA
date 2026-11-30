"""Concordance table: every number of the manuscript against its CSV source (protocol v1.4, section 9).

Inputs (manuscript/, read in this order when present):
  concordance_items_v1_4.csv             control values of the v1.4 specification
  concordance_items_v1_4_manuscript.csv  every result number of the manuscript and appendices
One row per printed number, with columns
  item, location, printed (as printed: decimal point or decimal comma, thousands
  separators, signs + and U+2212, "5.60 x 10^-5", "5.60e-5" or superscript
  exponents), source (CSV under results/), filter ("col=value;..."), column,
  tolerance (default 0.02).
Sources are result files of the repository; results/manuscript_derived_v1_4.csv
holds the values the manuscript derives (scripts/manuscript_values_v14.py), and
results/_cache/registry_facts_v1_4.csv holds facts of the institutional registry,
which is not distributed (status "offline source absent" when it is missing).
Rule: the unrounded source value, rounded half up to the printed number of
decimals (on the mantissa for scientific notation), must match within the
tolerance. Output: results/concordance_v1_4.csv. Exit status 1 if any number
does not match; numbers whose registry source is absent (public copy of the
repository) are reported, not counted as discrepancies.

Coverage (manuscript/concordance_coverage_v1_4.csv): every numeric token of the
manuscript and appendices (references excluded), either "verified against a CSV
source" (an entry of the items files) or classified as a non-computed number
(label, year, citation, file name, unit, convention, ...). Category counts are
written to results/concordance_coverage_v1_4.csv; exit status 1 if a token is
left unclassified.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ITEMS = [ROOT / "manuscript" / "concordance_items_v1_4.csv",
         ROOT / "manuscript" / "concordance_items_v1_4_manuscript.csv"]
OUT = ROOT / "results" / "concordance_v1_4.csv"
COVERAGE = ROOT / "manuscript" / "concordance_coverage_v1_4.csv"
COV_OUT = ROOT / "results" / "concordance_coverage_v1_4.csv"
SUP = str.maketrans("⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-0123456789")


def parse_printed(s: str):
    """(mantissa, exponent or None, decimals) of a printed number."""
    t = str(s).strip().translate(SUP)
    t = t.replace("−", "-").replace("×", "x").replace(" ", "").replace(" ", "").rstrip("%")
    if re.fullmatch(r"[-+]?[1-9]\d{0,2}(,\d{3})+(\.\d+)?(x10.*|e.*)?", t):
        t = t.replace(",", "")                                # thousands separators (1,681.9)
    else:
        t = t.replace(",", ".")                               # decimal comma (0,580)
    m = re.fullmatch(r"([-+]?\d*\.?\d+)(?:x10\^?([-+]?\d+)|e([-+]?\d+))?", t)
    if not m:
        raise ValueError(f"cannot read printed value {s!r}")
    exp = m.group(2) or m.group(3)
    dec = len(m.group(1).split(".")[1]) if "." in m.group(1) else 0
    return float(m.group(1)), (int(exp) if exp is not None else None), dec


def round_half_up(x: float, dec: int) -> float:
    return float(Decimal(repr(x)).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP))


def select(q: pd.DataFrame, flt: str) -> pd.DataFrame:
    for cond in filter(None, flt.split(";")):
        k, v = (x.strip() for x in cond.split("=", 1))
        col = q[k]
        try:
            fv = float(v)
            q = q[pd.to_numeric(col, errors="coerce") == fv]
        except ValueError:
            q = q[col == v]
    return q


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", nargs="*", type=Path, default=None)
    a = ap.parse_args()
    files = [p for p in (a.items or ITEMS) if p.exists()]
    if not files:
        print("no items file; concordance skipped")
        return
    rows, cache = [], {}
    for f in files:
        items = pd.read_csv(f, dtype=str).fillna("")
        for _, it in items.iterrows():
            src = ROOT / "results" / it.source
            base = {"set": f.stem.replace("concordance_items_v1_4", "specification").replace("specification_manuscript", "manuscript"),
                    "item": it["item"], "location": it.location, "printed": it.printed, "source": it.source,
                    "filter": it["filter"]}
            if not src.exists():
                rows.append({**base, "column": it.column, "computed": math.nan, "abs_diff": math.nan,
                             "tolerance": "", "status": "offline source absent" if "_cache" in it.source else "source missing"})
                continue
            if src not in cache:
                cache[src] = pd.read_csv(src, dtype=str).fillna("")
            q = select(cache[src], it["filter"])
            col = it.column or ("value" if "value" in q else "mean")
            tol = float(it.tolerance) if it.tolerance else 0.02
            computed, diff = math.nan, math.nan
            if len(q) != 1:
                status = f"source rows matched: {len(q)}"
            else:
                computed = float(q.iloc[0][col])
                mant, exp, dec = parse_printed(it.printed)
                val = computed / 10 ** exp if exp is not None else computed
                diff = abs(round_half_up(val, dec) - mant)
                ok = diff <= tol + 1e-9
                status = ("pass" if ok else "FAIL") + (" (offline registry)" if "_cache" in it.source else "")
            rows.append({**base, "column": col, "computed": computed, "abs_diff": diff, "tolerance": tol, "status": status})
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) and math.isfinite(v) else
                            ("" if isinstance(v, float) else v)) for k, v in r.items()})
    offline = [r for r in rows if r["status"] == "offline source absent"]
    bad = [r for r in rows if not r["status"].startswith("pass") and r not in offline]
    print(f"{OUT.relative_to(ROOT)}: {len(rows)} numbers, {len(bad)} not matching"
          + (f", {len(offline)} not checked (institutional registry not distributed)" if offline else ""))
    for r in bad:
        print(f"  {r['status']}: {r['location']} | {r['item']} | printed {r['printed']} | computed {r['computed']}")
    unclassified = 0
    if COVERAGE.exists():
        cov = pd.read_csv(COVERAGE, dtype=str)
        tab = cov.groupby(["category", "document"]).size().unstack(fill_value=0)
        tab["total"] = tab.sum(axis=1)
        tab = tab.sort_values("total", ascending=False)
        tab.loc["all numeric tokens"] = tab.sum()
        tab.to_csv(COV_OUT, lineterminator="\n")
        unclassified = int((cov.category == "UNCLASSIFIED").sum())
        print(f"{COV_OUT.relative_to(ROOT)}: {len(cov)} numeric tokens, "
              f"{int((cov.category == 'verified against a CSV source').sum())} verified, {unclassified} unclassified")
    sys.exit(1 if bad or unclassified else 0)


if __name__ == "__main__":
    main()
