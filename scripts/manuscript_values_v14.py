"""Derived values quoted in the manuscript (protocol v1.4, section 9: concordance).

Computes, from the repository data and result files only, every number the
manuscript derives rather than reads directly from a result table: registry
descriptive statistics by post and by DGPC sub-section, expected counts of the
reported clusters, OSS weight sensitivity, ratios and percentages of result
values, gate bounds, OpenStreetMap testbed facts (QA report, manifests), counts
of output rows, and the design parameters the manuscript quotes, read from the
code (constants, defaults) and from the run outputs (manifest, result labels).
Writes results/manuscript_derived_v1_4.csv
(key, value, formula). With --registry, facts read from the institutional
registry (not distributed) are written to results/_cache/registry_facts_v1_4.csv.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common_v14 as cm  # noqa: E402

RES = cm.ROOT / "results"
ROWS = []
OSS_WEIGHTS = (5, 10, 15, 20)       # fatal-to-injury weights of the OSS sensitivity (reference 10)
DEDUP_MINUTES, DEDUP_KM = 60, 1.0   # spatiotemporal duplicate rule of the registry audit


def put(key, value, formula):
    ROWS.append({"key": key, "value": value, "formula": formula})


def num(df: pd.DataFrame, col="mean", **sel) -> float:
    q = df
    for k, v in sel.items():
        q = q[pd.to_numeric(q[k], errors="coerce") == v] if isinstance(v, (int, float)) else q[q[k].astype(str) == v]
    assert len(q) == 1, (sel, len(q))
    return float(q.iloc[0][col])


def registry_tables(d: pd.DataFrame) -> None:
    E = cm.hrrs.exposure()
    pks = np.arange(27, 43)
    put("corridor_crashes", len(d), "rows of data/rr27_82_anonymized.csv")
    put("corridor_fatal_crashes", int((d.fatalities > 0).sum()), "crashes with at least one fatality")
    put("corridor_fatalities", int(d.fatalities.sum()), "sum of fatalities")
    put("corridor_injured", int(d.injured.sum()), "sum of injured")
    put("corridor_total_casualties", int(d.fatalities.sum() + d.injured.sum()), "fatalities + injured")
    put("corridor_oss", int(d.oss.sum()), "sum of OSS = 10 F + I")
    put("corridor_E", float(E.sum()), "sum of E_k (1e8 veh-km)")
    put("corridor_aadt_length_weighted", float(np.mean([cm.hrrs.AADT[p] for p in pks])), "length-weighted AADT over the 16 posts")
    put("corridor_IG", float(d.oss.sum() / len(d)), "OSS / N")
    put("corridor_Ta", float(len(d) / E.sum()), "N / E")
    put("active_posts", int(d.pk.nunique()), "posts with at least one crash")
    for i, pk in enumerate(pks):
        s = d[d.pk == pk]
        n, f, inj, o = len(s), int(s.fatalities.sum()), int(s.injured.sum()), int(s.oss.sum())
        put(f"pk{pk}_aadt", float(cm.hrrs.AADT[pk]), "AADT of the post")
        put(f"pk{pk}_E", float(E[i]), "E_k")
        put(f"pk{pk}_N", n, "crashes")
        put(f"pk{pk}_Nf", int((s.fatalities > 0).sum()), "fatal crashes")
        put(f"pk{pk}_F", f, "fatalities")
        put(f"pk{pk}_I", inj, "injured")
        put(f"pk{pk}_OSS", o, "OSS")
        put(f"pk{pk}_IG", o / n if n else math.nan, "OSS / N")
        put(f"pk{pk}_Ta", n / E[i], "N / E_k")
    for sub, (a, b) in cm.h.SUBSECTIONS.items():
        s = d[d.pk.between(a, b)]
        put(f"{sub}_fatal_crashes", int((s.fatalities > 0).sum()), "fatal crashes in the sub-section")
        put(f"{sub}_fatalities", int(s.fatalities.sum()), "fatalities")
        put(f"{sub}_injured", int(s.injured.sum()), "injured")
        put(f"{sub}_oss", int(s.oss.sum()), "OSS")
        put(f"{sub}_oss_share_pct", 100.0 * s.oss.sum() / d.oss.sum(), "OSS share of the corridor (%)")
        put(f"{sub}_aadt", float(cm.hrrs.AADT[a]), "AADT of the sub-section")
    # OSS weight sensitivity on the active posts, against the reference w_f/w_i = 10
    g = d.groupby("pk").agg(F=("fatalities", "sum"), I=("injured", "sum"))
    sc = {w: w * g.F + g.I for w in OSS_WEIGHTS}
    rho = [spearmanr(sc[10], sc[w]).correlation for w in OSS_WEIGHTS if w != 10]
    tau = [kendalltau(sc[10], sc[w]).correlation for w in OSS_WEIGHTS if w != 10]
    put("oss_weight_spearman_min", min(rho), "Spearman rho of OSS_w against OSS_10, w in {5, 15, 20}, 13 active posts")
    put("oss_weight_spearman_max", max(rho), "idem, maximum")
    put("oss_weight_kendall_min", min(tau), "Kendall tau against OSS_10, minimum")
    put("oss_weight_kendall_max", max(tau), "idem, maximum")
    tops = {w: set(s.sort_values(ascending=False).index[:5]) for w, s in sc.items()}
    put("oss_weight_top5_identical", int(all(t == tops[10] for t in tops.values())), "1 if the top-five set is the same for every weight")
    # observed and expected counts of the reported clusters
    Etot = E.sum()
    fatal = d[d.fatalities > 0]
    for lab, (a, b) in {"33_35": (33, 35), "33_37": (33, 37), "33_34": (33, 34)}.items():
        share = E[(pks >= a) & (pks <= b)].sum() / Etot
        put(f"cluster_pk{lab}_length_km", float(b - a + 1), "window length (posts x 1 km)")
        put(f"cluster_pk{lab}_N", int(d.pk.between(a, b).sum()), "crashes in the window")
        put(f"cluster_pk{lab}_expected", 82 * share, "82 E_W / E_tot")
        put(f"cluster_pk{lab}_fatal", int(fatal.pk.between(a, b).sum()), "fatal crashes in the window")
        put(f"cluster_pk{lab}_fatal_expected", len(fatal) * share, "26 E_W / E_tot")
        put(f"cluster_pk{lab}_oss", int(d[d.pk.between(a, b)].oss.sum()), "OSS in the window")
        put(f"cluster_pk{lab}_oss_expected", d.oss.sum() * share, "OSS_tot E_W / E_tot (randomisation mean)")
    n41 = int((d.pk == 41).sum())
    put("pk41_oss_expected_perm", n41 * d.oss.mean(), "n_41 x mean OSS (permutation mean)")
    put("pk41_fatal_crashes", int(((d.pk == 41) & (d.fatalities > 0)).sum()), "fatal crashes at PK 41")
    put("pk41_fatalities", int(d[d.pk == 41].fatalities.sum()), "fatalities at PK 41")
    # annual series
    for y in range(2007, 2016):
        put(f"year{y}_N", int((d.year == y).sum()), "crashes in the year")
        put(f"year{y}_OSS", int(d[d.year == y].oss.sum()), "OSS in the year")
        put(f"year{y}_N_pk33_35", int(((d.year == y) & d.pk.between(33, 35)).sum()), "crashes in PK 33-35")
        put(f"year{y}_OSS_pk33_35", int(d[(d.year == y) & d.pk.between(33, 35)].oss.sum()), "OSS in PK 33-35")
    for o in (2010, 2011, 2012):
        ev = d[d.year > o]
        put(f"holdout_{o}_test_N", len(ev), "crashes after the origin")
        put(f"holdout_{o}_test_OSS", int(ev.oss.sum()), "OSS after the origin")


def result_ratios() -> None:
    ab = pd.read_csv(RES / "ablation_v1_3.csv")
    e2 = pd.read_csv(RES / "end_to_end_hrrs_v1_4.csv")
    e2["mean"] = pd.to_numeric(e2["mean"], errors="coerce")
    he = pd.read_csv(RES / "hectometric_v1_4.csv")
    he["mean"] = pd.to_numeric(he["mean"], errors="coerce")
    for sc in ("S0", "S1", "S2"):
        acc = num(ab, scenario=sc, configuration="Full DSDA, junction pass ON", metric="accepted")
        put(f"{sc}_full_dsda_accepted_pct", 100 * acc / 82, "accepted / 82 (%)")
    rel = []
    for sc in ("S0", "S1", "S2"):
        for s in (150, 350):
            bd = num(e2, scenario=sc, sigma_m=s, policy="B - D", metric="incl_mean_error_m")
            dd = num(e2, scenario=sc, sigma_m=s, policy="D nominal PK only", metric="incl_mean_error_m")
            put(f"{sc}_sigma{s}_BminusD_error_pct_of_D", 100 * bd / dd, "(B - D) / D inclusive error (%)")
            if s == 150:
                rel.append(abs(100 * bd / dd))
    put("max_abs_BminusD_error_pct_sigma150", max(rel), "max over S0-S2 of |B - D| / D (%)")
    q = e2[(e2.sigma_m == 150) & (e2.policy == "B - D") & (e2.metric == "half_km_accuracy_pct")]["mean"]
    put("e2e_BminusD_halfkm_min", float(q.min()), "min over S0-S2 of B - D half-km accuracy (pp), sigma 150")
    put("e2e_BminusD_halfkm_max", float(q.max()), "max over S0-S2 of B - D half-km accuracy (pp), sigma 150")
    q = e2[(e2.sigma_m == 150) & (e2.policy == "A accepted only (diagnostic)") & (e2.metric == "sub_S2_detected_pct")]["mean"]
    put("e2e_A_sub_S2_min", float(q.min()), "min over S0-S2 of Policy A sub-S2 detection (%), sigma 150")
    put("e2e_A_sub_S2_max", float(q.max()), "max over S0-S2 of Policy A sub-S2 detection (%), sigma 150")
    bd = e2[(e2.sigma_m == 150) & e2.policy.isin(["B fail-safe hybrid", "D nominal PK only"]) & (e2.metric == "half_km_accuracy_pct")]
    for lab, scs in (("S0S1", ["S0", "S1"]), ("S2", ["S2"])):
        v = bd[bd.scenario.isin(scs)]["mean"]
        put(f"e2e_BD_halfkm_{lab}_min", float(v.min()), f"min of B and D half-km accuracy (%) over {'-'.join(scs)}, sigma 150")
        put(f"e2e_BD_halfkm_{lab}_max", float(v.max()), f"max of B and D half-km accuracy (%) over {'-'.join(scs)}, sigma 150")
    do = pd.read_csv(RES / "dose_response_v1_4.csv")
    do["mean"] = pd.to_numeric(do["mean"], errors="coerce")
    bdp = ["B fail-safe hybrid", "D nominal PK only"]
    for ax, key in (("a: PK shift", "a"), ("b: missing PK", "b")):
        v = do[(do.axis == ax) & do.policy.isin(bdp) & (do.metric == "sub_S2_detected_pct")]["mean"]
        put(f"dose_{key}_BD_sub_S2_min", float(v.min()), f"min over axis {ax} of B and D sub-S2 detection (%)")
    v = do[(do.axis == "a: PK shift") & do.policy.isin(bdp) & (do.metric == "scan_jaccard_L5")]["mean"]
    put("dose_a_BD_L5_min", float(v.min()), "min over axis a of B and D 5-km scan Jaccard")
    d0 = num(e2, scenario="S0", sigma_m=150, policy="D nominal PK only", metric="incl_mean_error_m")
    d1 = num(e2, scenario="S1", sigma_m=150, policy="D nominal PK only", metric="incl_mean_error_m")
    h0 = num(he, scenario="S0", sigma_m=50, policy="D hectometric nominal PK", metric="mean_error_m")
    h1 = num(he, scenario="S1", sigma_m=50, policy="D hectometric nominal PK", metric="mean_error_m")
    put("hecto_error_reduction_S0", d0 / h0, "integer-PK D error / hectometric D error, S0")
    put("hecto_error_reduction_S1", d1 / h1, "idem, S1")
    for k, m in (("jaccard_500m_L3", "L3"), ("jaccard_500m_L5", "L5"), ("recall_at_4km_500m", "R4"), ("jaccard_100m_L1", "J100")):
        v = he[(he.policy == "D hectometric nominal PK") & (he.metric == k)]["mean"]
        put(f"hecto_D_{m}_min", float(v.min()), f"min over S0-S2 of D {k}")
        put(f"hecto_D_{m}_max", float(v.max()), f"max over S0-S2 of D {k}")
    a = he[(he.policy.str.startswith("A")) & he.metric.str.startswith("jaccard")]["mean"]
    put("hecto_A_jaccard_min", float(a.min()), "min of Policy A Jaccard (all grids, regimes)")
    put("hecto_A_jaccard_max", float(a.max()), "max of Policy A Jaccard (all grids, regimes)")
    # sensitivity, gate bounds
    for s in (50, 150, 350):
        put(f"gate_bound_sigma{s}", s * math.sqrt(-2 * math.log(0.6)), "sigma sqrt(2 ln(1/0.6))")
    put("gate_bound_factor", math.sqrt(-2 * math.log(0.6)), "sqrt(2 ln(1/0.6))")
    put("nominal_only_gate_radius", 150 * math.sqrt(-2 * math.log(0.85)), "sigma sqrt(2 ln(1/0.85)), weights (0, 1, 0)")
    put("proximity_min_for_gate", (0.85 - 0.5 - 0.125) / 0.375, "(0.85 - w1 - w3) / w2")
    put("dose_level0_identical_axes", 1, "axis a level 0 = axis b level 0 (same configuration)")
    for g, L in (("1km", 3), ("1km", 5)):
        gr = cm.h.GRIDS[g]
        put(f"windows_{g}_L{L}", len(cm.h.windows(gr.n, gr.lmax_cells(L))[0]), f"windows of 1 to L_max cells, {g} grid")
    put("cells_500m", cm.h.GRIDS["500m"].n, "cells of the 500 m grid")
    put("cells_100m", cm.h.GRIDS["100m"].n, "cells of the 100 m grid")
    ns = pd.read_csv(RES / "nonstationarity_v1_4.csv")
    for zone, key in (("corridor PK 27-42", "corridor"), ("PK 33-35", "pk33_35")):
        irr = num(ns, "value", zone=zone, variable="crashes", statistic="annual IRR")
        put(f"{key}_crash_trend_pct", 100 * (irr - 1), "100 (IRR - 1), annual crash trend (%)")
    # counts of rows and controls
    put("holdout_rows", len(pd.read_csv(RES / "holdout_v1_4.csv")), "rows of holdout_v1_4.csv")
    sens = pd.read_csv(RES / "sensitivity_sigma_cs.csv")
    put("sensitivity_configurations", len(sens[["scenario", "sigma_m", "gate"]].drop_duplicates()), "distinct (scenario, sigma, gate)")
    put("ablation_rows", len(ab[["scenario", "configuration"]].drop_duplicates()), "distinct (scenario, configuration)")
    ck = pd.read_csv(RES / "checks_v1_4.csv")
    put("checks_total", len(ck), "rows of checks_v1_4.csv")
    put("checks_passed", int(ck["pass"].astype(str).eq("True").sum()), "passing controls")
    ho = pd.read_csv(RES / "holdout_v1_4.csv")
    pdiff = ho[ho.method.str.startswith("HRRS -")]
    put("holdout_paired_differences", len(pdiff), "paired differences HRRS - comparator")
    put("holdout_paired_including_zero", int(((pdiff.p2_5 <= 0) & (pdiff.p97_5 >= 0)).sum()), "intervals containing 0")


def testbed_facts() -> None:
    m13 = json.loads((RES / "testbed_v13_manifest.json").read_text())
    put("junction_share_pct", 100 * m13["junction_true_share_82"], "share of simulated positions <= 30 m of a junction")
    put("no_landmark_share_pct", 100 * m13["no_landmark_share_82"], "share without a named feature <= 300 m")
    qa = (RES / "testbed_RR27_v1.2" / "qa_report.md").read_text(encoding="utf-8")
    grab = lambda rx: float(re.search(rx, qa).group(1).replace(",", ""))  # noqa: E731
    put("osm_route_ways", grab(r"Route ways matched[^:]*: (\d+)"), "QA report v1.2")
    put("osm_centerline_km", grab(r"centerline length ([\d.]+) km"), "QA report v1.2")
    put("osm_junctions", grab(r"Junctions on the centerline: (\d+)"), "QA report v1.2")
    put("osm_named_indexable", grab(r"indexable \(road vertex within 150 m\): (\d+)"), "QA report v1.2")
    put("osm_places", grab(r"Municipal places \(city/town/village\): (\d+)"), "QA report v1.2")
    put("osm_candidate_nodes", grab(r"GIS layer: (\d+) candidate nodes"), "QA report v1.2")
    put("osm_nodes_on_rr27", grab(r"candidate nodes \((\d+) on RR27\)"), "QA report v1.2")
    put("calibration_s_origin_m", grab(r"PK = 27\.000 \+ \(s - ([\d.]+) m\)"), "QA report v1.2")
    put("origin_offset_m", grab(r"\| origin \| node/\d+ \| [^|]+ \| ([\d.]+) \|"), "QA report v1.2, calibration anchors")
    put("maamoura_offset_km", grab(r"\| check \| node/\d+ \| [^|]+ \| ([\d.]+) \|") / 1000, "QA report v1.2 (m / 1000)")


def osm_geometry() -> None:
    import osm_testbed as tb
    from scipy.spatial import cKDTree
    st = cm.load_setup()
    d = cm.registry()
    cnt = d.pk.value_counts()
    nt = cKDTree(np.array([(n["x"], n["y"]) for n in st.nodes]))
    r = 150 * math.sqrt(-2 * math.log(0.85))
    near = [pk for pk in range(27, 43) if nt.query(st.post_xy[f"PK{pk}"])[0] <= r]
    put("posts_with_node_within_gate_radius", len(near), "posts with a GIS node within 85.5 m")
    put("crashes_at_posts_within_gate_radius", int(sum(cnt.get(p, 0) for p in near)), "registry crashes at those posts")
    for pk in range(27, 43):
        xs = np.arange(pk - 0.5, pk + 0.5, 0.01)
        dd, _ = st.ftree.query(np.array([st.point(x) for x in xs]))
        put(f"pk{pk}_named_feature_cover_pct", 100 * float((dd <= tb.LANDMARK_RADIUS_M).mean()),
            "share of the km with a named feature within 300 m (10 m steps)")
    z = np.load(cm.V13_CACHE)
    rp = z["registry_pk"][:82]
    worst = 0.0
    for si in range(3):
        for gi in range(3):
            acc = np.nan_to_num(z["cs"][si, gi][:, :82], nan=-1) >= cm.GATE
            worst = max(worst, float(acc[:, (rp >= 33) & (rp <= 35)].sum(1).mean()))
    put("accepted_in_pk33_35_max_over_scenarios", worst, "max over S0-S2 and sigma of mean accepted crashes at PK 33-35")


def parameters(d: pd.DataFrame) -> None:
    """Design parameters quoted in the manuscript, read from the code and from the run outputs."""
    import inspect
    import osm_testbed as tb
    import registry_v14 as rg
    import sensitivity_sigma_cs as sens
    import sim_v14
    import testbed_v13 as t13
    import hectometric_v14 as hx
    from dsda.models import DSDAParameters
    p = DSDAParameters()
    src = "dsda/models.py, DSDAParameters"
    for k in ("w1", "w2", "w3"):
        put(f"param_{k}", getattr(p, k), src)
    put("param_sigma_m", p.sigma, src)
    put("param_rmax_m", p.r_max, src)
    put("param_gate_cs", p.validation_threshold, src)
    fb = p.fallback_weights()
    for k in ("w1", "w2", "w3"):
        put(f"param_{k}_fallback", fb[k], "DSDAParameters.fallback_weights (w1 + w2, 0, w3)")
    put("param_w1_eff_junction_lrs", p.w1 + p.w3, "intersection pass, LRS mode: w1 + w3")
    put("param_w1_eff_junction_fallback", fb["w1"] + fb["w3"], "intersection pass, fallback mode: w1 + w2 + w3")
    for s in t13.SIGMAS:
        put(f"param_sigma_grid_{int(s)}", s, "testbed_v13.SIGMAS")
    put("param_replicates", t13.REPLICATES, "testbed_v13.REPLICATES")
    put("param_base_seed", t13.BASE_SEED, "testbed_v13.BASE_SEED")
    put("param_sqrt_replicates", math.sqrt(t13.REPLICATES), "sqrt(replicates)")
    put("param_junction_radius_m", t13.JUNCTION_RADIUS_M, "testbed_v13.JUNCTION_RADIUS_M")
    put("param_landmark_radius_m", tb.LANDMARK_RADIUS_M, "osm_testbed.LANDMARK_RADIUS_M")
    put("param_feature_buffer_m", tb.FEATURE_BUFFER_M, "osm_testbed.FEATURE_BUFFER_M")
    for sc, rates in t13.SCENARIOS.items():
        for k, v in rates.items():
            put(f"param_{sc}_{k}_pct", 100 * v, "testbed_v13.SCENARIOS (%)")
    for name, w, _, _ in t13.CONFIGS:
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        for k, v in zip(("w1", "w2", "w3"), w):
            put(f"param_abl_{slug}_{k}", v, "testbed_v13.CONFIGS")
    for j, k in enumerate(("w1", "w2", "w3")):
        put(f"param_abl_{k}_min", min(c[1][j] for c in t13.CONFIGS), "range over testbed_v13.CONFIGS")
        put(f"param_abl_{k}_max", max(c[1][j] for c in t13.CONFIGS), "range over testbed_v13.CONFIGS")
    for s, r in hx.SETTINGS:
        put(f"param_hecto_sigma_{int(s)}", s, "hectometric_v14.SETTINGS (sigma, R_max)")
        put(f"param_hecto_sigma_{int(s)}_rmax_m", r, "hectometric_v14.SETTINGS (sigma, R_max)")
    put("param_hecto_shift_m", 1000 * inspect.signature(sim_v14.make_events_hecto).parameters["shift_km"].default,
        "sim_v14.make_events_hecto, shift_km")
    put("param_null_draws", cm.h.NULL_DRAWS, "dsda/hrrs_v14.py NULL_DRAWS")
    put("param_null_seed", cm.h.NULL_SEED, "dsda/hrrs_v14.py NULL_SEED")
    put("param_grid_500m_m", 1000 * cm.h.RESOLUTIONS["500m"], "dsda/hrrs_v14.py RESOLUTIONS")
    put("param_grid_100m_m", 1000 * cm.h.RESOLUTIONS["100m"], "dsda/hrrs_v14.py RESOLUTIONS")
    put("param_lrs_half_resolution_m", 1000 * cm.h.RESOLUTIONS["1km"] / 2, "half of the 1 km post spacing")
    put("param_hecto_half_resolution_m", 1000 * cm.h.RESOLUTIONS["100m"] / 2, "half of the 100 m post spacing")
    put("param_cell_1km_km", cm.h.RESOLUTIONS["1km"], "dsda/hrrs_v14.py RESOLUTIONS")
    put("param_alpha", cm.h.ALPHA, "dsda/hrrs_v14.py ALPHA")
    put("param_z_crit", cm.hrrs.Z_CRIT, "dsda/hrrs.py Z_CRIT")
    put("param_years", cm.hrrs.YEARS, "dsda/hrrs.py YEARS")
    put("param_t_mean", cm.hrrs.T_MEAN_REGISTRY, "dsda/hrrs.py T_MEAN_REGISTRY")
    put("param_gate_grid_min", min(sens.GATES_S1), "sensitivity_sigma_cs.GATES_S1")
    put("param_gate_grid_max", max(sens.GATES_S1), "sensitivity_sigma_cs.GATES_S1")
    for b in rg.BUDGETS:
        put(f"param_holdout_budget_{b}_km", b, "registry_v14.BUDGETS")
    m14 = json.loads((RES / "testbed_v14_manifest.json").read_text())
    put("param_holdout_bootstrap", m14["holdout_bootstrap"], "testbed_v14_manifest.json")
    put("param_oss_rr_bootstrap", m14["oss_rate_ratio_bootstrap"], "testbed_v14_manifest.json")
    for L in sorted({int(x) for x in re.findall(r"L_max = (\d+) km", (RES / "scan_tier1_v1_4.csv").read_text())}):
        put(f"param_lmax_{L}_km", L, "L_max of the formal scans (scan_tier1_v1_4.csv)")
    he = pd.read_csv(RES / "hectometric_v1_4.csv")
    for L in sorted({int(x) for x in he.metric.str.extract(r"jaccard_100m_L(\d+)")[0].dropna()}):
        put(f"param_lmax_100m_{L}_km", L, "L_max of the 100 m scan (hectometric_v1_4.csv)")
    e2 = pd.read_csv(RES / "end_to_end_hrrs_v1_4.csv")
    for b in sorted({int(x) for x in e2.metric.str.extract(r"recall_at_(\d+)km")[0].dropna()}):
        put(f"param_recall_budget_{b}_km", b, "Recall@budget (end_to_end_hrrs_v1_4.csv)")
    for s in sorted(pd.to_numeric(e2.sigma_m, errors="coerce").dropna().unique()):
        put(f"param_e2e_sigma_{int(s)}", s, "sigma of the end-to-end audit (end_to_end_hrrs_v1_4.csv)")
    do = pd.read_csv(RES / "dose_response_v1_4.csv")
    for ax, key in (("a: PK shift", "shift"), ("b: missing PK", "missing")):
        for lv in sorted(pd.to_numeric(do[do.axis == ax].level_pct, errors="coerce").dropna().unique()):
            put(f"param_dose_{key}_{int(lv)}_pct", lv, f"dose levels of axis {ax} (dose_response_v1_4.csv)")
    lo, hi = cm.h.AXIS
    put("corridor_start_km", lo, "dsda/hrrs.py AXIS")
    put("corridor_end_km", hi, "dsda/hrrs.py AXIS")
    put("corridor_length_km", hi - lo, "AXIS length")
    put("n_posts", len(cm.hrrs.PKS), "integer posts PK 27-42")
    put("pk_origin", float(cm.hrrs.PKS[0]), "PK of the chainage origin (first post)")
    put("corridor_oss_share_pct", 100.0 * d.oss.sum() / d.oss.sum(), "corridor OSS / corridor OSS (%)")
    ho = pd.read_csv(RES / "holdout_v1_4.csv")
    for o in sorted(ho.origin.unique()):
        a, b = map(int, ho[ho.origin == o].evaluation_years.iloc[0].split("-"))
        put(f"holdout_{o.split()[-1]}_test_years", b - a + 1, f"evaluation years of origin {o}")
    put("n_subsections", len(cm.h.SUBSECTIONS), "DGPC sub-sections")
    for s, (a, b) in cm.h.SUBSECTIONS.items():
        put(f"{s}_start_km", a - 0.5, "sub-section span")
        put(f"{s}_end_km", b + 0.5, "sub-section span")
        put(f"{s}_length_km", b - a + 1.0, "posts x 1 km")
    w = ((d.oss - d.injured) / d.fatalities)[d.fatalities > 0].unique()
    assert len(w) == 1
    put("param_oss_fatal_weight", float(w[0]), "(OSS - I) / F on fatal crashes of data/rr27_82_anonymized.csv")
    for k, v in enumerate(OSS_WEIGHTS):
        put(f"param_oss_weight_grid_{k + 1}", v, "OSS_WEIGHTS")
    put("param_dedup_minutes", DEDUP_MINUTES, "duplicate rule of the registry audit")
    put("param_dedup_km", DEDUP_KM, "duplicate rule of the registry audit")
    ns = pd.read_csv(RES / "nonstationarity_v1_4.csv")
    put("trend_df", int(re.search(r"df = (\d+)", " ".join(ns.statistic.astype(str))).group(1)), "df of the quasi-Poisson t test")
    for per, key in (("2007-2011", "early"), ("2012-2015", "late")):
        a, b = map(int, per.split("-"))
        assert ns.statistic.astype(str).str.contains(per).any()
        put(f"period_{key}_years", b - a + 1, f"years in {per}")
    oss = d.groupby("pk").oss.sum().sort_values(ascending=False)
    put("pk41_oss_rank", int(list(oss.index).index(41) + 1), "rank of PK 41 by cumulative OSS")


def registry_facts(path: Path) -> None:
    x = pd.read_excel(path, sheet_name="MC27")
    rows = []
    add = lambda k, v, f: rows.append({"key": k, "value": v, "formula": f})  # noqa: E731
    add("raw_records", len(x), "rows of the registry sheet")
    add("raw_missing_pk", int(x.PK.isna().sum()), "records without PK")
    out = x[~x.PK.between(27, 42)]
    add("out_of_scope_records", len(out), "records outside PK 27-42")
    add("out_of_scope_fatalities", int(out.Morts.sum()), "fatalities of the excluded record")
    add("out_of_scope_injured", int(out["Blessés"].sum()), "injured of the excluded record")
    add("blank_total_casualties", int(x.Tot_vict.isna().sum()), "blank total-casualty entries")
    mm = x[x.Tot_vict.notna() & (x.Tot_vict != x.Morts + x["Blessés"])]
    add("total_casualty_mismatches", len(mm), "total-casualty entries differing from F + I")
    s = x[x.PK.between(27, 42)]
    cause = s["Causes codifiées"].value_counts()
    add("cause_rule_violation_pct", 100 * cause.get("Non respect priorité, feux, stop", 0) / len(s), "traffic-rule violations (%)")
    add("cause_speed_pct", 100 * cause.get("Vitesse", 0) / len(s), "speeding (%)")
    add("cause_other_pct", 100 * (len(s) - cause.get("Non respect priorité, feux, stop", 0) - cause.get("Vitesse", 0)) / len(s), "other causes (%)")
    ts = pd.to_datetime(x.Date_accid) + pd.to_timedelta(x.heure.fillna(0).astype(float), unit="h")
    dup = sum(1 for i, j in itertools.combinations(range(len(x)), 2)
              if abs((ts[i] - ts[j]).total_seconds()) <= 60 * DEDUP_MINUTES and abs(x.PK[i] - x.PK[j]) <= DEDUP_KM)
    add("duplicate_pairs", dup, f"pairs within {DEDUP_MINUTES} min and {DEDUP_KM} km")
    add("pdo_records", int(((x.Morts.fillna(0) + x["Blessés"].fillna(0)) == 0).sum()), "records without casualty")
    for k, r in enumerate(mm.itertuples()):
        add(f"mismatch{k + 1}_pk", int(r.PK), "post of the total-casualty mismatch")
        add(f"mismatch{k + 1}_fatalities", int(r.Morts), "fatalities of that record")
        add(f"mismatch{k + 1}_injured", int(r.Blessés), "injured of that record")
        add(f"mismatch{k + 1}_recorded_total", int(r.Tot_vict), "total-casualty entry of that record")
    add("out_of_scope_pk", int(out.PK.iloc[0]), "post of the excluded record")
    p = RES / "_cache" / "registry_facts_v1_4.csv"
    p.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(p, index=False, lineterminator="\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", type=Path, default=None, help="institutional registry (not distributed)")
    a = ap.parse_args()
    d = cm.registry()
    registry_tables(d)
    result_ratios()
    testbed_facts()
    osm_geometry()
    parameters(d)
    out = RES / "manuscript_derived_v1_4.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["key", "value", "formula"], lineterminator="\n")
        w.writeheader()
        for r in ROWS:
            v = r["value"]
            w.writerow({**r, "value": f"{v:.10g}" if isinstance(v, (float, np.floating)) else v})
    if a.registry:
        registry_facts(a.registry)
    print(out.relative_to(cm.ROOT), len(ROWS), "values")


if __name__ == "__main__":
    main()
