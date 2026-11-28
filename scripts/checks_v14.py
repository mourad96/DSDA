"""Automatic controls of protocol v1.4 (sections 3, 5, 8 and 9).

Each control value is written as printed in the specification. The unrounded
computed value is rounded to the printed number of decimals and passes when it
differs from the printed value by at most 0.02 (for values printed as m x 10^e,
on the mantissa m); the unrounded difference is reported as well. Writes
results/checks_v1_4.csv and exits with status 1 if a control fails.
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common_v14 as cm  # noqa: E402

TOL = 0.02
RES = cm.ROOT / "results"


def num(df, **sel):
    q = df
    for k, v in sel.items():
        q = q[q[k].astype(str) == str(v)]
    assert len(q) == 1, (sel, len(q))
    return float(q.iloc[0]["value" if "value" in q else "mean"])


def main() -> None:
    rows = []

    def check(point, item, expected, computed, tol=TOL, sci=False, note=""):
        txt = str(expected)
        if sci or "e" in txt.lower():
            m_txt, e_txt = txt.lower().split("e")
            e = int(e_txt)
            dec = len(m_txt.split(".")[1]) if "." in m_txt else 0
            val, exp_m = computed / 10 ** e, float(m_txt)
        else:
            dec = len(txt.split(".")[1]) if "." in txt else 0
            val, exp_m = computed, float(txt)
        diff_r = abs(round(val, dec) - exp_m)
        rows.append({"point": point, "item": item, "expected": txt, "computed": computed,
                     "abs_diff_unrounded": abs(val - exp_m), "abs_diff_rounded": diff_r, "tolerance": tol,
                     "pass": diff_r <= tol + 1e-9, "note": note})

    # section 5: DGPC sub-sections
    ms = pd.read_csv(RES / "macro_subsections_v1_4.csv")
    g = lambda s, k: num(ms, subsection=s, statistic=k)  # noqa: E731
    check(5, "sub-S2 N", 44, g("sub-S2", "N"))
    check(5, "sub-S2 mu", "25.14", g("sub-S2", "mu"))
    check(5, "sub-S2 Tc", "12.24", g("sub-S2", "Tc"))
    check(5, "sub-S2 LCB95", "11.55", g("sub-S2", "LCB"))
    check(5, "sub-S2 p_Bonf", "5.60e-5", g("sub-S2", "p_bonf"), sci=True)
    check(5, "sub-S1 N", 8, g("sub-S1", "N"))
    check(5, "sub-S1 mu", "27.41", g("sub-S1", "mu"))
    check(5, "sub-S1 p_Bonf", "2.67e-6", g("sub-S1", "p_bonf"), sci=True)
    check(5, "sub-S3 N", 30, g("sub-S3", "N"))
    check(5, "sub-S3 mu", "29.45", g("sub-S3", "mu"))
    check(5, "sub-S3 p_Bonf", "1.00", g("sub-S3", "p_bonf"))
    # section 8: rate ratios
    ns = pd.read_csv(RES / "nonstationarity_v1_4.csv")
    for zone, exp in (("corridor PK 27-42", ("0.580", "0.350", "0.940")), ("PK 33-35", ("0.400", "0.156", "0.915"))):
        sub = ns[(ns.zone == zone) & (ns.variable == "crashes") & ns.analysis.str.startswith("rate ratio")]
        for k, e in zip(("RR", "RR 95% low (exact)", "RR 95% high (exact)"), exp):
            check(8, f"{zone}: {k}", e, num(sub, statistic=k))
    # section 6: windows and registry scan, consistent with the v1.3 audit
    for (g_, L, n) in (("1km", 5, 70), ("500m", 3, 177), ("500m", 5, 275), ("100m", 1.0, 1555)):
        gr = cm.h.GRIDS[g_]
        check(6, f"windows, {g_}, L_max {L} km", n, len(cm.h.windows(gr.n, gr.lmax_cells(L))[0]))
    st = pd.read_csv(RES / "scan_tier1_v1_4.csv")
    llr5 = num(st, item="frequency scan, L_max = 5 km", statistic="LLR")
    au = pd.read_csv(RES / "hrrs_stage2_audit.csv")
    v13 = au[(au.section == "scan_frequency") & (au.statistic == "statistic")].iloc[0]
    check(6, "registry scan L_max 5 km: LLR equals the v1.3 audit", float(v13.value), llr5,
          note=f"v1.3 most likely cluster {v13['item']}")
    # section 3: hectometric scenario
    he = pd.read_csv(RES / "hectometric_v1_4.csv")
    he["mean"] = pd.to_numeric(he["mean"], errors="coerce")
    for sg, e in ((50, "50.5"), (150, "151.6")):
        check(3, f"analytic gate bound, sigma {sg} m", e,
              float(he[(he.policy == "gate") & (he.sigma_m == sg)]["mean"].iloc[0]), tol=0.05)
        mx = he[(he.metric == "max_anchor_distance_accepted_m") & (he.sigma_m == sg)]["p97_5"].astype(float).max()
        rows.append({"point": 3, "item": f"accepted anchor distance within the gate bound, sigma {sg} m",
                     "expected": f"<= {e}", "computed": mx, "pass": bool(mx <= float(e) + 0.05),
                     "note": "largest 97.5th percentile over scenarios of the per-replicate maximum"})
    hd = he[(he.scenario == "S0") & (he.policy == "D hectometric nominal PK") & (he.sigma_m == 150)]
    check(3, "S0 half-km accuracy of the hectometric nominal PK (%)", "90.1",
          float(hd[hd.metric == "half_km_accuracy_pct"]["mean"].iloc[0]), tol=0.2,
          note="approximate control (Monte Carlo over 1,000 x 82 positions), tolerance 0.2")
    check(3, "S0 mean recording error of the hectometric post (m)", "25.0",
          float(hd[hd.metric == "mean_error_m"]["mean"].iloc[0]), tol=0.5,
          note="theoretical mean 25.0 m; Euclidean distance on a curved axis is slightly shorter")
    # section 9: non-regression of S1 at sigma 150 m, from the v1.3 cache with the v1.3 code
    import testbed_v13 as t13
    from sensitivity_sigma_cs import replicate_metrics
    z = np.load(cm.V13_CACHE)
    cs, eg, peg = z["cs"][1, 0, :, :82], z["egeo"][1, 0, :, :82], z["post_egeo"][1, :, :82]
    reps = [replicate_metrics(cs[r], eg[r], peg[r], cm.GATE) for r in range(cs.shape[0])]
    acc = t13.summary([m["accepted"] for m in reps])
    check(9, "S1 accepted, mean", "10.1", acc[0])
    check(9, "S1 accepted, 2.5th percentile", "5.0", acc[1])
    check(9, "S1 accepted, 97.5th percentile", "15.0", acc[2])
    check(9, "S1 conditional median (m)", "108.7", t13.summary([m["cond_median"] for m in reps])[0])
    check(9, "S1 inclusive error (m)", "458.2", t13.summary([m["incl_mean"] for m in reps])[0])
    check(9, "S1 Policy B mean error (m)", "285.9", t13.summary([m["policyB_mean_error"] for m in reps])[0])
    nom = [float(np.nanmean(peg[r])) for r in range(peg.shape[0])]
    check(9, "S1 nominal PK inclusive error (m)", "286.7", float(np.mean(nom)))
    dr = pd.read_csv(RES / "dose_response_v1_4.csv")
    flag = dr[dr.axis == "non-regression"]["mean"].iloc[0]
    rows.append({"point": 9, "item": "v1.4 simulation path reproduces the v1.3 DSDA decisions on S1 (1,000 x 82)",
                 "expected": "True", "computed": flag, "pass": str(flag) == "True",
                 "note": "scores, selected PK and reported PK compared record by record"})
    # section 1: B and D differ at kilometre level only through records without PK accepted by fallback
    e2 = pd.read_csv(RES / "end_to_end_hrrs_v1_4.csv")
    moved = pd.to_numeric(e2[e2.metric == "records_with_pk_moved_by_B"]["mean"]).max()
    rows.append({"point": 1, "item": "records with a PK moved to another kilometre by policy B (max over scenarios)",
                 "expected": "0", "computed": moved, "pass": moved == 0, "note": ""})
    out = RES / "checks_v1_4.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["point", "item", "expected", "computed", "abs_diff_unrounded",
                                           "abs_diff_rounded", "tolerance", "pass", "note"], lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})  # missing keys -> ""
    n_fail = sum(not r["pass"] for r in rows)
    print(f"{out}: {len(rows)} controls, {n_fail} failed")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
