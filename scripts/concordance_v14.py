"""Concordance table: every number of the manuscript against its CSV source (protocol v1.4, section 9).

Input: manuscript/concordance_items_v1_4.csv, one row per number printed in the
manuscript, with columns
  item, location, printed (as printed: decimal comma or point, "5.60e-5" or
  "5.60 x 10^-5" accepted), source (CSV under results/), filter ("col=value;..."),
  column (default "mean" or "value"), tolerance (default 0.02).
Output: results/concordance_v1_4.csv (computed unrounded value, difference, pass).
The unrounded CSV value is rounded to the printed number of decimals and must
match within 0.02 (numbers in scientific notation: on the mantissa of the
printed exponent).
"""

from __future__ import annotations

import csv
import math
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ITEMS = ROOT / "manuscript" / "concordance_items_v1_4.csv"
OUT = ROOT / "results" / "concordance_v1_4.csv"


def parse_printed(s: str):
    s = str(s).strip().replace("−", "-").replace(",", ".").replace(" ", "").replace("×", "x")
    m = re.fullmatch(r"([-+]?\d*\.?\d+)(?:x10\^?([-+]?\d+)|e([-+]?\d+))?%?", s)
    if not m:
        raise ValueError(f"cannot read printed value {s!r}")
    mant = float(m.group(1))
    exp = m.group(2) or m.group(3)
    dec = len(m.group(1).split(".")[1]) if "." in m.group(1) else 0
    return mant, (int(exp) if exp is not None else None), dec


def main() -> None:
    if not ITEMS.exists():
        print(f"no items file ({ITEMS.relative_to(ROOT)}); concordance skipped")
        return
    items = pd.read_csv(ITEMS, dtype=str).fillna("")
    rows, cache = [], {}
    for _, it in items.iterrows():
        src = ROOT / "results" / it.source
        if src not in cache:
            cache[src] = pd.read_csv(src, dtype=str).fillna("")
        q = cache[src]
        for cond in filter(None, it["filter"].split(";")):
            k, v = cond.split("=", 1)
            q = q[q[k.strip()] == v.strip()]
        col = it.column or ("value" if "value" in q else "mean")
        tol = float(it.tolerance) if it.tolerance else 0.02
        status, computed, diff = "", math.nan, math.nan
        if len(q) != 1:
            status = f"source rows matched: {len(q)}"
        else:
            computed = float(q.iloc[0][col])
            mant, exp, dec = parse_printed(it.printed)
            val = computed / 10 ** exp if exp is not None else computed
            diff = abs(round(val, dec) - mant)
            status = "pass" if diff <= tol + 1e-9 else "FAIL"
        rows.append({"item": it["item"], "location": it.location, "printed": it.printed, "source": it.source,
                     "filter": it["filter"], "column": col, "computed": computed, "abs_diff": diff,
                     "tolerance": tol, "status": status})
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) and math.isfinite(v) else
                            ("" if isinstance(v, float) else v)) for k, v in r.items()})
    bad = [r for r in rows if r["status"] != "pass"]
    print(f"{OUT.relative_to(ROOT)}: {len(rows)} numbers, {len(bad)} not matching")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
