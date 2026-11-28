"""Policy D and paired differences B - D, C - D (protocol v1.4, sections 1 and 6).

Reads the v1.3 simulation cache (results/_cache/testbed_v13.npz, written by
scripts/testbed_v13.py) and the municipal-centroid errors of the true positions,
and writes results/end_to_end_hrrs_v1_4.csv (+ .md).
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
from end_to_end_hrrs import half_credit  # noqa: E402  (v1.3 half-kilometre rule)

POLICIES = ("A accepted only (diagnostic)", "B fail-safe hybrid", "C ungated best candidate", "D nominal PK only")
PAIRED = ("incl_mean_error_m", "half_km_accuracy_pct", "wrong_pk_pct", "wrong_subsection_pct",
          "scan_jaccard_L3", "scan_jaccard_L5", "recall_at_4km", "spearman_oss_profile")
SIGMAS = (150.0, 350.0)


def muni_cache(z) -> np.ndarray:
    path = cm.CACHE / "v14_municipal_errors.npz"
    tp = z["true_pk"][:, :82]
    if path.exists():
        c = np.load(path)
        if np.array_equal(c["true_pk"], tp):
            return c["muni_eg"]
    st = cm.load_setup()
    eg = cm.municipal_errors(st, tp)
    np.savez_compressed(path, true_pk=tp, muni_eg=eg)
    return eg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replicates", type=int, default=None)
    ap.add_argument("--out", type=Path, default=cm.ROOT / "results" / "end_to_end_hrrs_v1_4.csv")
    a = ap.parse_args()
    z = np.load(cm.V13_CACHE)
    d = cm.registry()
    ref = cm.Reference(d)
    oss = d.oss.values.astype(float)
    muni = muni_cache(z)
    scen = [str(s) for s in z["scenarios"]]
    sig = [float(s) for s in z["sigmas"]]
    R = z["cs"].shape[2] if a.replicates is None else a.replicates
    store: Dict[tuple, List[dict]] = {}
    for si, sc in enumerate(scen):
        rep_all = z["reported_pk"][si][:, :82]
        peg_all = z["post_egeo"][si][:, :82]
        for s in SIGMAS:
            gi = sig.index(s)
            for r in range(R):
                cs = np.nan_to_num(z["cs"][si, gi, r, :82], nan=-1.0)
                acc = cs >= cm.GATE
                sel, eg = z["sel_pk"][si, gi, r, :82], z["egeo"][si, gi, r, :82]
                rep, peg, tpk = rep_all[r], peg_all[r], z["true_pk"][r, :82]
                haspk = np.isfinite(rep)
                d_err = np.where(haspk, peg, muni[r])
                pos = {POLICIES[0]: np.where(acc, sel, np.nan), POLICIES[1]: np.where(acc, sel, rep),
                       POLICIES[2]: sel.copy(), POLICIES[3]: rep.copy()}
                at_post = {POLICIES[0]: np.zeros(82, bool), POLICIES[1]: ~acc & haspk,
                           POLICIES[2]: np.zeros(82, bool), POLICIES[3]: haspk}
                err = {POLICIES[0]: eg[acc], POLICIES[1]: np.where(acc, eg, d_err),
                       POLICIES[2]: eg, POLICIES[3]: d_err}
                per = {}
                for pol in POLICIES:
                    m = cm.screening_metrics(pos[pol], oss, ref)
                    e = err[pol][np.isfinite(err[pol])]
                    m["incl_mean_error_m"] = float(e.mean()) if len(e) else None
                    m["incl_p90_error_m"] = float(np.percentile(e, 90)) if len(e) else None
                    credit = half_credit(pos[pol], at_post[pol], tpk)
                    m["half_km_accuracy_pct"] = (100.0 * credit[acc].mean() if acc.any() else None) \
                        if pol.startswith("A") else 100.0 * credit.mean()
                    if pol[0] in "AB":
                        m["accepted"] = float(acc.sum())
                    per[pol] = m
                    store.setdefault((sc, s, pol), []).append(m)
                # B and D differ at km level only through records without PK accepted by fallback
                bB = cm.h.cell_index(pos[POLICIES[1]], cm.G1)
                bD = cm.h.cell_index(pos[POLICIES[3]], cm.G1)
                store.setdefault((sc, s, "B vs D diagnostics"), []).append({
                    "records_with_pk_moved_by_B": float(((bB != bD) & haspk).sum()),
                    "no_pk_records_accepted_by_fallback": float((acc & ~haspk).sum()),
                    "km_screening_differs_pct": 100.0 * bool((bB != bD).any())})
                for lab, x in (("B - D", POLICIES[1]), ("C - D", POLICIES[2])):
                    store.setdefault((sc, s, lab), []).append(
                        {k: (None if per[x][k] is None or per[POLICIES[3]][k] is None else per[x][k] - per[POLICIES[3]][k])
                         for k in PAIRED})
            print(sc, s, "done", flush=True)
    rows = []
    for (sc, s, pol), reps in store.items():
        for k in reps[0]:
            mean, lo, hi, n = cm.summary([m.get(k) for m in reps])
            rows.append({"label": cm.label_for(s, pol), "scenario": sc, "sigma_m": int(s), "gate": cm.GATE,
                         "policy": pol, "metric": k, "mean": mean, "p2_5": lo, "p97_5": hi, "replicates_defined": n})
    for L in (3, 5):
        rows.append({"label": "reference", "scenario": "registry", "policy": "Reference (registry = truth at km level)",
                     "metric": f"scan_cluster_L{L}", "mean": ref.scan[L].label})
    rows.append({"label": "reference", "scenario": "registry", "policy": "Reference (registry = truth at km level)",
                 "metric": "top_4_km", "mean": " ".join(f"PK{27 + i}" for i in sorted(ref.top4))})
    cm.write_long(a.out, rows)
    _markdown(a.out, rows, R)
    print(a.out)


def _markdown(out: Path, rows: List[dict], R: int) -> None:
    def cell(sc, s, pol, k, dg=1):
        for r in rows:
            if (r["scenario"], r.get("sigma_m"), r["policy"], r["metric"]) == (sc, int(s), pol, k):
                if not (isinstance(r["mean"], float) and math.isfinite(r["mean"])):
                    return "n/a"
                t = f"{r['mean']:.{dg}f} [{r['p2_5']:.{dg}f}, {r['p97_5']:.{dg}f}]"
                return t + ("" if r["replicates_defined"] == R else f" ({r['replicates_defined']}/{R})")
        return ""
    metrics = [("located", "Crashes screened (of 82)", 1), ("accepted", "Accepted by the gate", 1),
               ("incl_mean_error_m", "Inclusive mean error (m)", 1), ("half_km_accuracy_pct", "Half-km accuracy (%)", 1),
               ("wrong_pk_pct", "Wrong PK (%)", 1), ("wrong_subsection_pct", "Wrong sub-section (%)", 1),
               ("scan_jaccard_L3", "Scan Jaccard, L_max 3 km", 2), ("scan_jaccard_L5", "Scan Jaccard, L_max 5 km", 2),
               ("scan_tier1_L3_pct", "Scan Tier 1, L_max 3 km (%)", 1), ("scan_tier1_L5_pct", "Scan Tier 1, L_max 5 km (%)", 1),
               ("recall_at_4km", "Recall@4 (4 km)", 2), ("spearman_oss_profile", "Spearman, OSS profile", 2),
               ("sub_S2_rank", "Rank of sub-S2 by rate", 2), ("sub_S2_detected_pct", "sub-S2 detected (%)", 1),
               ("fp_sub_S1_or_S3_pct", "Excess detected on sub-S1 or sub-S3 (%)", 1)]
    with open(out.with_suffix(".md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Policy D and paired differences ({R} replicates; mean [2.5th, 97.5th percentile])\n\n"
                 "sigma = 150 m: confirmatory; sigma = 350 m: exploratory; Policy A: diagnostic bound.\n")
        for s in SIGMAS:
            for sc in ("S0", "S1", "S2"):
                fh.write(f"\n## {sc}, sigma = {int(s)} m, Cs = 0.85\n\n| Statistic | " + " | ".join(POLICIES)
                         + " | B - D | C - D |\n|---|---|---|---|---|---|---|\n")
                for k, lab, dg in metrics:
                    fh.write(f"| {lab} | " + " | ".join(cell(sc, s, p, k, dg) for p in POLICIES) + " | "
                             + " | ".join(cell(sc, s, p, k, dg) if k in PAIRED else "" for p in ("B - D", "C - D")) + " |\n")


if __name__ == "__main__":
    main()
