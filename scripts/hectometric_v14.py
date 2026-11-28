"""Hectometric scenario +/-50 m (protocol v1.4, section 3; exploratory).

The record is h = round(x_true, 1) (posts every 100 m); in S1/S2 the post shift
is +/-100 m with the v1.3 rates and draws. DSDA settings: sigma 50 m / R_max
150 m and sigma 150 m / R_max 500 m, Cs = 0.85. Grids: 500 m (scan L_max 3 and
5 km, Recall@4 on 8 cells) and 100 m (L_max 1 km, Jaccard of the argmax window).
Writes results/hectometric_v1_4.csv (+ .md) and results/_cache/v14_hecto.npz.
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

SETTINGS = ((50.0, 150.0), (150.0, 500.0))
SCEN = ("S0", "S1", "S2")
POL = ("A accepted only (diagnostic)", "B fail-safe hybrid", "C ungated best candidate", "D hectometric nominal PK")
PAIRED = ("mean_error_m", "p90_error_m", "half_km_accuracy_pct", "jaccard_500m_L3", "jaccard_500m_L5",
          "jaccard_100m_L1", "recall_at_4km_500m")
G5, G01 = cm.h.GRIDS["500m"], cm.h.GRIDS["100m"]


def simulate(R: int) -> Dict[str, np.ndarray]:
    crashes = cm.registry()
    st = cm.load_setup()
    posts = sim.hecto_posts(st)
    post_xy = {p.pk_marker: (p.coords.x, p.coords.y) for p in posts}
    engines = [sim.engine(s, rm) for s, rm in SETTINGS]
    sh = (len(SCEN), len(SETTINGS), R, 82)
    out = {k: np.full(sh, np.nan) for k in ("cs", "sel_pk", "egeo", "anchor_d")}
    out["reported_pk"] = np.full((len(SCEN), R, 82), np.nan)
    out["post_egeo"] = np.full((len(SCEN), R, 82), np.nan)
    out["true_pk"] = np.full((R, 82), np.nan)
    for r in range(R):
        recs, draws, gap = t13.simulate_replicate(st, crashes, r)
        recs, draws = recs[:82], draws[:82]
        truth = np.array([x["xy"] for x in recs])
        out["true_pk"][r] = [x["true_pk"] for x in recs]
        for si, sc in enumerate(SCEN):
            p = t13.SCENARIOS[sc]
            events, reported = sim.make_events_hecto(st, recs, draws, p)
            gis = sim.gis_for(st, gap, p["p_gis_gap"], posts=posts)
            out["reported_pk"][si, r] = [np.nan if v is None else v for v in reported]
            for k, v in enumerate(reported):
                if v is not None:
                    out["post_egeo"][si, r, k] = math.dist(post_xy[f"PK{v:.1f}"], truth[k])
            for gi, eng in enumerate(engines):
                c, pk, eg, xy = sim.decide(eng, events, gis, st, truth)
                out["cs"][si, gi, r], out["sel_pk"][si, gi, r], out["egeo"][si, gi, r] = c, pk, eg
                for k, v in enumerate(reported):
                    if v is not None and np.isfinite(xy[k, 0]):
                        out["anchor_d"][si, gi, r, k] = math.dist(post_xy[f"PK{v:.1f}"], xy[k])
        if (r + 1) % 100 == 0:
            print(f"replicate {r + 1}/{R}", flush=True)
    return out


def grid_metrics(pos, oss, truth_pos) -> Dict[str, float]:
    m = {}
    for g, lmax, key in ((G5, 3, "jaccard_500m_L3"), (G5, 5, "jaccard_500m_L5"), (G01, 1.0, "jaccard_100m_L1")):
        c = cm.h.counts_of(cm.h.cell_index(pos, g), g)
        t = cm.h.counts_of(cm.h.cell_index(truth_pos, g), g)
        sp, stt = cm.h.scan(c, g, lmax, with_p=False), cm.h.scan(t, g, lmax, with_p=False)
        m[key] = cm.h.jaccard_km(sp.interval, stt.interval) if sp.defined else 0.0
    cp, ct = cm.h.cell_index(pos, G5), cm.h.cell_index(truth_pos, G5)
    c, t = cm.h.counts_of(cp, G5), cm.h.counts_of(ct, G5)
    m["recall_at_4km_500m"] = cm.h.recall(cm.h.top_cells(c, cm.h.counts_of(cp, G5, oss), 8),
                                          cm.h.top_cells(t, cm.h.counts_of(ct, G5, oss), 8)) if (cp >= 0).any() else 0.0
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replicates", type=int, default=1000)
    ap.add_argument("--reuse-cache", action="store_true")
    ap.add_argument("--out", type=Path, default=cm.ROOT / "results" / "hectometric_v1_4.csv")
    a = ap.parse_args()
    cpath = cm.CACHE / "v14_hecto.npz"
    if a.reuse_cache and cpath.exists():
        z = dict(np.load(cpath))
    else:
        z = simulate(a.replicates)
        if a.replicates == 1000:
            np.savez_compressed(cpath, **z)
    R = z["cs"].shape[2]
    d = cm.registry()
    oss = d.oss.values.astype(float)
    v13 = np.load(cm.V13_CACHE)
    assert np.allclose(z["true_pk"], v13["true_pk"][:R, :82]), "hectometric truths must be the v1.3 truths"
    mpath = cm.CACHE / "v14_municipal_errors.npz"
    muni = np.load(mpath)["muni_eg"][:R] if mpath.exists() else cm.municipal_errors(cm.load_setup(), z["true_pk"])
    store: Dict[tuple, List[dict]] = {}
    for si, sc in enumerate(SCEN):
        for gi, (sg, rm) in enumerate(SETTINGS):
            for r in range(R):
                cs = np.nan_to_num(z["cs"][si, gi, r], nan=-1.0)
                acc = cs >= cm.GATE
                sel, eg = z["sel_pk"][si, gi, r], z["egeo"][si, gi, r]
                rep, peg, tp = z["reported_pk"][si, r], z["post_egeo"][si, r], z["true_pk"][r]
                d_err = np.where(np.isfinite(rep), peg, muni[r])
                pos = {POL[0]: np.where(acc, sel, np.nan), POL[1]: np.where(acc, sel, rep), POL[2]: sel, POL[3]: rep}
                err = {POL[0]: eg[acc], POL[1]: np.where(acc, eg, d_err), POL[2]: eg, POL[3]: d_err}
                tcell = cm.h.cell_index(tp, G5)
                per = {}
                for p in POL:
                    m = grid_metrics(pos[p], oss, tp)
                    e = err[p][np.isfinite(err[p])]
                    m["mean_error_m"] = float(e.mean()) if len(e) else None
                    m["p90_error_m"] = float(np.percentile(e, 90)) if len(e) else None
                    ok = cm.h.cell_index(pos[p], G5) == tcell
                    m["half_km_accuracy_pct"] = (100.0 * ok[acc].mean() if acc.any() else None) if p.startswith("A") \
                        else 100.0 * ok.mean()
                    if p[0] in "AB":
                        m["accepted"] = float(acc.sum())
                    if p.startswith("A"):
                        ad = z["anchor_d"][si, gi, r][acc & np.isfinite(rep)]
                        m["max_anchor_distance_accepted_m"] = float(ad.max()) if len(ad) else None
                    per[p] = m
                    store.setdefault((sc, sg, rm, p), []).append(m)
                for lab, x in (("B - D", POL[1]), ("C - D", POL[2])):
                    store.setdefault((sc, sg, rm, lab), []).append(
                        {k: (None if per[x][k] is None or per[POL[3]][k] is None else per[x][k] - per[POL[3]][k])
                         for k in PAIRED})
    rows = []
    for sg, rm in SETTINGS:
        rows.append({"label": "control", "scenario": "", "sigma_m": int(sg), "r_max_m": int(rm), "policy": "gate",
                     "metric": "analytic gate bound (m)", "mean": sim.gate_bound(sg)})
    for (sc, sg, rm, p), reps in store.items():
        for k in reps[0]:
            mean, lo, hi, n = cm.summary([x.get(k) for x in reps])
            rows.append({"label": "diagnostic bound" if p.startswith("A") else "exploratory", "scenario": sc,
                         "sigma_m": int(sg), "r_max_m": int(rm), "policy": p, "metric": k, "mean": mean,
                         "p2_5": lo, "p97_5": hi, "replicates_defined": n})
    cm.write_long(a.out, rows)
    _markdown(a.out, rows, R)
    print(a.out)


def _markdown(out: Path, rows: List[dict], R: int) -> None:
    def cell(sc, sg, p, k, dg=1):
        r = next((x for x in rows if x.get("scenario") == sc and x.get("sigma_m") == int(sg) and x.get("policy") == p
                  and x.get("metric") == k), None)
        if r is None or not (isinstance(r["mean"], float) and math.isfinite(r["mean"])):
            return ""
        return f"{r['mean']:.{dg}f} [{r['p2_5']:.{dg}f}, {r['p97_5']:.{dg}f}]"
    metrics = [("accepted", "Throughput (of 82)", 1), ("mean_error_m", "Mean error (m)", 1), ("p90_error_m", "P90 error (m)", 1),
               ("half_km_accuracy_pct", "Half-km accuracy (%)", 1), ("jaccard_500m_L3", "Jaccard, 500 m, L_max 3 km", 2),
               ("jaccard_500m_L5", "Jaccard, 500 m, L_max 5 km", 2), ("jaccard_100m_L1", "Jaccard, 100 m, L_max 1 km", 2),
               ("recall_at_4km_500m", "Recall@4 (8 cells of 500 m)", 2),
               ("max_anchor_distance_accepted_m", "Max anchor distance, accepted (m)", 1)]
    with open(out.with_suffix(".md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Hectometric scenario (exploratory; {R} replicates; mean [2.5th, 97.5th percentile])\n\n")
        for r in rows[:len(SETTINGS)]:
            fh.write(f"Analytic gate bound at sigma = {r['sigma_m']} m: {r['mean']:.1f} m.  \n")
        for sg, rm in SETTINGS:
            for sc in SCEN:
                fh.write(f"\n## {sc}, sigma = {int(sg)} m, R_max = {int(rm)} m\n\n| Statistic | " + " | ".join(POL)
                         + " | B - D | C - D |\n|---|---|---|---|---|---|---|\n")
                for k, lab, dg in metrics:
                    fh.write(f"| {lab} | " + " | ".join(cell(sc, sg, p, k, dg) for p in POL) + " | "
                             + " | ".join(cell(sc, sg, p, k, dg) for p in ("B - D", "C - D")) + " |\n")


if __name__ == "__main__":
    main()
