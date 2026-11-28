"""Figures of protocol v1.4: one PNG (17 cm wide, 3,346 px) and one clean CSV per figure.

Reads the v1.4 result tables and writes figures/v1_4/<name>.png and <name>.csv.
Usage: python scripts/figures_v14.py [--results results] [--out figures/v1_4]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common_v14 as cm  # noqa: E402

WIDTH_IN = 17 / 2.54
DPI = 500
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e3e3e3"
COLORS = {"B": "#257de0", "C": "#f47230", "D": "#00b894", "A": "#8c8c8c", "HRRS": "#257de0"}
MARKERS = {"B": "o", "C": "s", "D": "^", "A": "D"}
plt.rcParams.update({"font.size": 8, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False,
                     "savefig.facecolor": "white", "figure.facecolor": "white"})


def read(res: Path, name: str) -> pd.DataFrame:
    d = pd.read_csv(res / name)
    for c in ("mean", "p2_5", "p97_5", "estimate", "level_pct", "sigma_m", "budget_km"):
        if c in d:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def save(fig, out: Path, name: str, table: pd.DataFrame) -> None:
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.png", dpi=DPI)
    plt.close(fig)
    table.to_csv(out / f"{name}.csv", index=False, lineterminator="\n", float_format="%.6g")


def fig_registry(res: Path, out: Path) -> None:
    d = cm.registry()
    pks = np.arange(27, 43)
    n = np.bincount(d.pk - 27, minlength=16)
    f = np.bincount(d.pk[d.fatalities > 0] - 27, minlength=16)
    o = np.bincount(d.pk - 27, weights=d.oss, minlength=16)
    sc = pd.read_csv(res / "scan_tier1_v1_4.csv")
    clus = {}
    for L in (3, 5):
        lab = sc[(sc.item == f"frequency scan, L_max = {L} km") & (sc.statistic == "most likely cluster")].detail.iloc[0]
        a, b = (float(x) for x in lab.strip("[)").split(","))
        clus[L] = (a, b)
    sub = [cm.h.SUB_OF_KM[i] for i in range(16)]
    tab = pd.DataFrame({"pk": pks, "crashes": n, "fatal_crashes": f, "oss": o, "subsection": sub,
                        "in_cluster_L3": [(clus[3][0] < p < clus[3][1]) for p in pks],
                        "in_cluster_L5": [(clus[5][0] < p < clus[5][1]) for p in pks]})
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(WIDTH_IN, 3.6), sharex=True, gridspec_kw={"hspace": 0.15})
    for ax in (ax1, ax2):
        for s, (a, b) in cm.h.SUBSECTIONS.items():
            if s == "sub-S2":
                ax.axvspan(a - 0.5, b + 0.5, color="#f2f2f2", zorder=0, lw=0)
    ax1.bar(pks, n, width=0.8, color=COLORS["B"], label="all crashes", zorder=2)
    ax1.bar(pks, f, width=0.8, color="#1757ac", label="fatal crashes", zorder=3)
    ax1.set_ylabel("Crashes (2007-2015)")
    top = n.max() + 1.5
    for L, yy in ((5, top + 1.6), (3, top)):
        a, b = clus[L]
        ax1.plot([a, b], [yy, yy], color=INK, lw=1.2, solid_capstyle="butt", clip_on=False)
        ax1.text(b + 0.1, yy, f"most likely cluster, L$_{{max}}$ = {L} km", va="center", fontsize=7, color=INK)
    ax1.set_ylim(0, top + 2.6)
    ax1.legend(loc="upper left", ncol=2, fontsize=7)
    ax2.bar(pks, o, width=0.8, color=COLORS["C"], zorder=2)
    ax2.set_ylabel("OSS (10F + I)")
    ax2.set_xlabel("Kilometre post (PK)")
    ax2.set_xticks(pks)
    for s, (a, b) in cm.h.SUBSECTIONS.items():
        ax2.text((a + b) / 2, -0.42, s, transform=ax2.get_xaxis_transform(), ha="center", fontsize=7, color=MUTED)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.97, bottom=0.2)
    save(fig, out, "fig_v14_registry_profile", tab)


def _band(ax, x, sub, key, dx=0.0, dashed=False):
    ax.vlines(x + dx, sub.p2_5, sub.p97_5, color=COLORS[key], lw=0.9, alpha=0.75)
    ax.plot(x + dx, sub["mean"], color=COLORS[key], lw=1.6, ls="--" if dashed else "-", marker=MARKERS[key], ms=4)


def fig_dose(res: Path, out: Path) -> None:
    d = read(res, "dose_response_v1_4.csv")
    d = d[d.axis.isin(["a: PK shift", "b: missing PK"])]
    labels = {"sub_S2_detected_pct": "sub-S2 detected (%)", "scan_jaccard_L3": "Scan Jaccard, L$_{max}$ = 3 km",
              "scan_jaccard_L5": "Scan Jaccard, L$_{max}$ = 5 km", "wrong_pk_pct": "Crashes in a wrong PK (%)",
              "spearman_oss_profile": "Spearman rho, OSS profile"}
    pols = {"B fail-safe hybrid": "B", "C ungated best candidate": "C", "D nominal PK only": "D",
            "A accepted only (diagnostic)": "A"}
    for m, ylab in labels.items():
        fig, axes = plt.subplots(1, 2, figsize=(WIDTH_IN, 2.6), sharey=True, gridspec_kw={"width_ratios": [5, 3]})
        tab = d[(d.metric == m) & d.policy.isin(pols)].copy()
        for ax, axis, xl in zip(axes, ("a: PK shift", "b: missing PK"), ("PK shift of +/-1 km (%)", "Missing PK (%)")):
            for pol, key in pols.items():
                sub = tab[(tab.axis == axis) & (tab.policy == pol)].sort_values("level_pct")
                if sub.empty:
                    continue
                dx = {"B": -0.35, "C": 0.0, "D": 0.35, "A": 0.0}[key]
                _band(ax, sub.level_pct.values.astype(float), sub, key, dx, dashed=(key == "A"))
            ax.set_xlabel(xl)
            ax.set_title("Axis " + axis, fontsize=8, color=INK, loc="left")
        axes[0].set_ylabel(ylab)
        handles = [plt.Line2D([], [], color=COLORS[k], marker=MARKERS[k], ls="--" if k == "A" else "-", ms=4)
                   for k in ("B", "C", "D", "A")]
        fig.legend(handles, ["B fail-safe hybrid", "C ungated", "D nominal PK", "A accepted only (diagnostic)"],
                   loc="lower center", ncol=4, fontsize=7)
        fig.subplots_adjust(left=0.1, right=0.98, top=0.9, bottom=0.32, wspace=0.08)
        save(fig, out, f"fig_v14_dose_{m}", tab[["axis", "level_pct", "policy", "metric", "mean", "p2_5", "p97_5",
                                                "replicates_defined"]])


def fig_paired(res: Path, out: Path) -> None:
    d = read(res, "end_to_end_hrrs_v1_4.csv")
    d = d[(d.policy.isin(["B - D", "C - D"])) & (d.sigma_m == 150)]
    labels = {"incl_mean_error_m": "Inclusive mean error (m)", "half_km_accuracy_pct": "Half-km accuracy (pp)",
              "wrong_pk_pct": "Wrong PK (pp)", "wrong_subsection_pct": "Wrong sub-section (pp)",
              "scan_jaccard_L3": "Scan Jaccard, L$_{max}$ 3 km", "scan_jaccard_L5": "Scan Jaccard, L$_{max}$ 5 km",
              "recall_at_4km": "Recall@4", "spearman_oss_profile": "Spearman rho"}
    fig, axes = plt.subplots(2, 4, figsize=(WIDTH_IN, 3.8), sharey=True)
    ys = {("S0", "B - D"): 5, ("S0", "C - D"): 4.4, ("S1", "B - D"): 3, ("S1", "C - D"): 2.4,
          ("S2", "B - D"): 1, ("S2", "C - D"): 0.4}
    tab = d[d.metric.isin(labels)].copy()
    for ax, (m, lab) in zip(axes.flat, labels.items()):
        ax.axvline(0, color=MUTED, lw=0.8)
        for (scn, pol), y in ys.items():
            r = tab[(tab.scenario == scn) & (tab.policy == pol) & (tab.metric == m)]
            if r.empty:
                continue
            r = r.iloc[0]
            key = "B" if pol == "B - D" else "C"
            ax.plot([r.p2_5, r.p97_5], [y, y], color=COLORS[key], lw=1.4)
            ax.plot(r["mean"], y, marker=MARKERS[key], color=COLORS[key], ms=4)
        ax.set_title(lab, fontsize=7.5, color=INK, loc="left")
        ax.grid(axis="y", visible=False)
    axes[0, 0].set_yticks([4.7, 2.7, 0.7], ["S0", "S1", "S2"])
    handles = [plt.Line2D([], [], color=COLORS[k], marker=MARKERS[k], ms=4) for k in ("B", "C")]
    fig.legend(handles, ["B - D (fail-safe hybrid minus nominal PK)", "C - D (ungated minus nominal PK)"],
               loc="lower center", ncol=2, fontsize=7)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.93, bottom=0.14, hspace=0.45, wspace=0.12)
    save(fig, out, "fig_v14_paired_differences", tab[["scenario", "sigma_m", "policy", "metric", "mean", "p2_5", "p97_5",
                                                      "replicates_defined"]])


def fig_holdout(res: Path, out: Path) -> None:
    d = read(res, "holdout_v1_4.csv")
    d = d[~d.method.str.startswith("HRRS -")]
    meths = ["HRRS (scan 3 km + OSS posts)", "Raw frequency N1", "Rate Ta1", "Sliding window (frequency)", "OSS1 ranking"]
    short = ["HRRS", "Frequency", "Rate", "Window", "OSS"]
    cols = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
    mk = ["o", "s", "^", "v", "D"]
    origins = ["<= 2010", "<= 2011", "<= 2012"]
    fig, axes = plt.subplots(2, 3, figsize=(WIDTH_IN, 4.0), sharey="row", sharex=True)
    for row, stat in enumerate(("future OSS captured (%)", "future crashes captured (%)")):
        for col, o in enumerate(origins):
            ax = axes[row, col]
            for j, m in enumerate(meths):
                sub = d[(d.origin == o) & (d.method == m) & (d.statistic == stat)].sort_values("budget_km")
                x = sub.budget_km.values + (j - 2) * 0.12
                ax.vlines(x, sub.p2_5, sub.p97_5, color=cols[j], lw=1.0)
                ax.plot(x, sub.estimate, marker=mk[j], color=cols[j], ls="none", ms=4)
            if row == 0:
                n = d[d.origin == o].iloc[0]
                y0 = int(o[-4:])
                ax.set_title(f"Calibration 2007-{y0} (n = {n.n_calibration})\nTest {y0 + 1}-2015 (n = {n.n_evaluation})",
                             fontsize=7, color=INK, loc="left")
            ax.set_xticks([3, 4, 5])
            if row == 1:
                ax.set_xlabel("Budget (km)")
        axes[row, 0].set_ylabel(stat.replace("future ", "Future ").replace(" (%)", "\n(%)"))
    handles = [plt.Line2D([], [], color=c, marker=m, ls="none", ms=4) for c, m in zip(cols, mk)]
    fig.legend(handles, short, loc="lower center", ncol=5, fontsize=7)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.9, bottom=0.17, hspace=0.25, wspace=0.08)
    save(fig, out, "fig_v14_holdout", d[["origin", "budget_km", "method", "statistic", "estimate", "p2_5", "p97_5",
                                         "selected_km"]])


def fig_hecto(res: Path, out: Path) -> None:
    d = read(res, "hectometric_v1_4.csv")
    pols = {"B fail-safe hybrid": "B", "C ungated best candidate": "C", "D hectometric nominal PK": "D"}
    mets = {"half_km_accuracy_pct": "Half-km accuracy (%)", "jaccard_500m_L3": "Scan Jaccard, 500 m, L$_{max}$ 3 km",
            "recall_at_4km_500m": "Recall@4 (500 m cells)"}
    fig, axes = plt.subplots(len(mets), 2, figsize=(WIDTH_IN, 4.6), sharex=True, sharey="row")
    tab = d[d.policy.isin(pols) & d.metric.isin(mets)].copy()
    for col, sg in enumerate((50, 150)):
        for row, (m, lab) in enumerate(mets.items()):
            ax = axes[row, col]
            for j, (pol, key) in enumerate(pols.items()):
                sub = tab[(tab.sigma_m == sg) & (tab.policy == pol) & (tab.metric == m)]
                sub = sub.set_index("scenario").reindex(["S0", "S1", "S2"])
                x = np.arange(3) + (j - 1) * 0.18
                ax.vlines(x, sub.p2_5, sub.p97_5, color=COLORS[key], lw=1.0)
                ax.plot(x, sub["mean"], marker=MARKERS[key], color=COLORS[key], ls="none", ms=4)
            if row == 0:
                ax.set_title(f"sigma = {sg} m, R$_{{max}}$ = {3 * sg if sg == 50 else 500} m", fontsize=8, color=INK,
                             loc="left")
            if col == 0:
                ax.set_ylabel(lab, fontsize=7)
            ax.set_xticks([0, 1, 2], ["S0", "S1", "S2"])
    handles = [plt.Line2D([], [], color=COLORS[k], marker=MARKERS[k], ls="none", ms=4) for k in ("B", "C", "D")]
    fig.legend(handles, ["B fail-safe hybrid", "C ungated", "D hectometric nominal PK"], loc="lower center", ncol=3,
               fontsize=7)
    fig.subplots_adjust(left=0.1, right=0.98, top=0.94, bottom=0.11, hspace=0.3, wspace=0.08)
    save(fig, out, "fig_v14_hectometric", tab[["scenario", "sigma_m", "r_max_m", "policy", "metric", "mean", "p2_5",
                                               "p97_5", "replicates_defined"]])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=cm.ROOT / "results")
    ap.add_argument("--out", type=Path, default=cm.ROOT / "figures" / "v1_4")
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    figs = {"registry": fig_registry, "dose": fig_dose, "paired": fig_paired, "holdout": fig_holdout, "hecto": fig_hecto}
    for k, fn in figs.items():
        if a.only is None or k in a.only:
            fn(a.results, a.out)
            print("figure", k)


if __name__ == "__main__":
    main()
