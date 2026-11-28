"""Dose-response on PK shift and missing PK, separately (protocol v1.4, section 2; exploratory).

sigma = 150 m, R_max = 500 m, Cs = 0.85; toponymic, gazetteer and junction noise
at the S1 level. Also reruns the exact S1 parameters through the same path and
checks the DSDA decisions against the v1.3 cache (non-regression, section 9).
Writes results/dose_response_v1_4.csv (+ .md) and results/_cache/v14_dose.npz.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common_v14 as cm  # noqa: E402
import sim_v14 as sim  # noqa: E402
import testbed_v13 as t13  # noqa: E402

S1 = dict(t13.SCENARIOS["S1"])
CONFIGS: Dict[str, dict] = {"level 0": {**S1, "p_pk_shift": 0.0, "p_pk_missing": 0.0}}
for v in (0.05, 0.10, 0.15, 0.20):
    CONFIGS[f"shift {int(100 * v)}%"] = {**S1, "p_pk_shift": v, "p_pk_missing": 0.0}
for v in (0.05, 0.10):
    CONFIGS[f"missing {int(100 * v)}%"] = {**S1, "p_pk_shift": 0.0, "p_pk_missing": v}
CONFIGS["S1 (non-regression)"] = S1
AXES = {"a: PK shift": [("level 0", 0), ("shift 5%", 5), ("shift 10%", 10), ("shift 15%", 15), ("shift 20%", 20)],
        "b: missing PK": [("level 0", 0), ("missing 5%", 5), ("missing 10%", 10)]}
METRICS = ("sub_S2_detected_pct", "scan_jaccard_L3", "scan_jaccard_L5", "wrong_pk_pct", "spearman_oss_profile")
POL = ("A accepted only (diagnostic)", "B fail-safe hybrid", "C ungated best candidate", "D nominal PK only")


def simulate(R: int) -> Dict[str, np.ndarray]:
    crashes = cm.registry()
    st = cm.load_setup()
    eng = sim.engine(150.0, 500.0)
    names = list(CONFIGS)
    cs = np.full((len(names), R, 82), np.nan)
    pk = np.full_like(cs, np.nan)
    rep = np.full_like(cs, np.nan)
    for r in range(R):
        recs, draws, gap = t13.simulate_replicate(st, crashes, r)
        recs, draws = recs[:82], draws[:82]
        truth = np.array([x["xy"] for x in recs])
        gis = sim.gis_for(st, gap, S1["p_gis_gap"])
        for ci, name in enumerate(names):
            events, reported = t13.make_events(st, recs, draws, CONFIGS[name])
            c, p, _, _ = sim.decide(eng, events, gis, st, truth)
            cs[ci, r], pk[ci, r] = c, p
            rep[ci, r] = [np.nan if v is None else v for v in reported]
        if (r + 1) % 100 == 0:
            print(f"replicate {r + 1}/{R}", flush=True)
    return {"cs": cs, "sel_pk": pk, "reported_pk": rep, "configs": np.array(names)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replicates", type=int, default=1000)
    ap.add_argument("--reuse-cache", action="store_true")
    ap.add_argument("--out", type=Path, default=cm.ROOT / "results" / "dose_response_v1_4.csv")
    a = ap.parse_args()
    cpath = cm.CACHE / "v14_dose.npz"
    if a.reuse_cache and cpath.exists():
        z = dict(np.load(cpath))
    else:
        z = simulate(a.replicates)
        if a.replicates == 1000:
            np.savez_compressed(cpath, **z)
    names = [str(n) for n in z["configs"]]
    R = z["cs"].shape[1]
    d = cm.registry()
    ref = cm.Reference(d)
    oss = d.oss.values.astype(float)
    # non-regression against the v1.3 cache (S1, sigma 150 m, 82 crashes)
    v13 = np.load(cm.V13_CACHE)
    ci = names.index("S1 (non-regression)")
    same_cs = np.allclose(z["cs"][ci], v13["cs"][1, 0, :R, :82], equal_nan=True)
    same_pk = np.allclose(z["sel_pk"][ci], v13["sel_pk"][1, 0, :R, :82], equal_nan=True)
    same_rep = np.allclose(z["reported_pk"][ci], v13["reported_pk"][1, :R, :82], equal_nan=True)
    print("non-regression S1:", same_cs, same_pk, same_rep)
    store: Dict[tuple, List[dict]] = {}
    for name in names:
        k = names.index(name)
        for r in range(R):
            cs = np.nan_to_num(z["cs"][k, r], nan=-1.0)
            acc = cs >= cm.GATE
            sel, rep = z["sel_pk"][k, r], z["reported_pk"][k, r]
            pos = {POL[0]: np.where(acc, sel, np.nan), POL[1]: np.where(acc, sel, rep), POL[2]: sel, POL[3]: rep}
            per = {p: cm.screening_metrics(pos[p], oss, ref, with_p=False) for p in POL}
            for p in POL:
                store.setdefault((name, p), []).append(per[p])
            for lab, x in (("B - D", POL[1]), ("C - D", POL[2])):
                store.setdefault((name, lab), []).append(
                    {m: (None if per[x][m] is None or per[POL[3]][m] is None else per[x][m] - per[POL[3]][m])
                     for m in METRICS})
    rows = [{"label": "control", "axis": "non-regression", "level_pct": "", "configuration": "S1 (non-regression)",
             "policy": "DSDA decisions", "metric": "identical to v1.3 cache (cs, PK, reported PK)",
             "mean": str(bool(same_cs and same_pk and same_rep)), "replicates_defined": R}]
    for axis, levels in AXES.items():
        for name, lev in levels:
            for p in POL + ("B - D", "C - D"):
                if p.startswith("A") and not axis.startswith("b"):
                    continue
                for m in METRICS:
                    mean, lo, hi, n = cm.summary([x.get(m) for x in store[(name, p)]])
                    rows.append({"label": "exploratory" if not p.startswith("A") else "diagnostic bound",
                                 "axis": axis, "level_pct": lev, "configuration": name, "policy": p, "metric": m,
                                 "mean": mean, "p2_5": lo, "p97_5": hi, "replicates_defined": n})
    cm.write_long(a.out, rows)
    with open(a.out.with_suffix(".md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Dose-response (exploratory; {R} replicates; sigma = 150 m, Cs = 0.85; mean [2.5th, 97.5th])\n\n"
                 f"Non-regression of the simulation path on S1: {rows[0]['mean']}.\n")
        for m in METRICS:
            fh.write(f"\n## {m}\n\n| Axis | Level (%) | " + " | ".join(POL[1:]) + " | A (diag.) | B - D | C - D |\n"
                     "|---|---|---|---|---|---|---|---|\n")
            for axis, levels in AXES.items():
                for name, lev in levels:
                    cells = []
                    for p in POL[1:] + (POL[0], "B - D", "C - D"):
                        r = next((x for x in rows if x.get("axis") == axis and x.get("configuration") == name
                                  and x.get("policy") == p and x.get("metric") == m), None)
                        cells.append("" if r is None or not math.isfinite(r["mean"]) else
                                     f"{r['mean']:.2f} [{r['p2_5']:.2f}, {r['p97_5']:.2f}]")
                    fh.write(f"| {axis} | {lev} | " + " | ".join(cells) + " |\n")
    print(a.out)


if __name__ == "__main__":
    main()
