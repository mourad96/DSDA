"""Registry analyses of protocol v1.4 (sections 5, 6, 7 and 8).

Reads data/rr27_82_anonymized.csv only and writes:
  results/macro_subsections_v1_4.csv   a priori DGPC sub-sections, exact binomial tests
  results/scan_tier1_v1_4.csv          formal Tier 1 (frequency scan, L_max 3 and 5 km)
                                       and secondary diagnostics
  results/holdout_v1_4.csv             multi-origin holdout with bootstrap intervals
  results/nonstationarity_v1_4.csv     quasi-Poisson trends and rate ratios

Usage: python scripts/registry_v14.py [--draws 10000] [--boot 2000] [--seed 2026]
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dsda import hrrs, hrrs_v14 as h  # noqa: E402

G1 = h.GRIDS["1km"]
ORIGINS = (2010, 2011, 2012)
BUDGETS = (3, 4, 5)
METHODS = ("Raw frequency N1", "Rate Ta1", "Sliding window (frequency)", "OSS1 ranking", "HRRS (scan 3 km + OSS posts)")


def write_csv(path: Path, rows: List[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, (float, np.floating)) and math.isfinite(v) else
                            ("" if isinstance(v, (float, np.floating)) else v)) for k, v in r.items()})


# ---------------------------------------------------------------- section 5
def macro_subsections(d: pd.DataFrame) -> List[dict]:
    c = h.counts_of(h.cell_index(d.pk.values.astype(float), G1), G1)
    rows = []
    for s, v in h.subsection_tests(c).items():
        a, b = h.SUBSECTIONS[s]
        for k in ("N", "E", "mu", "Ta", "Tc", "LCB", "UCB", "p", "p_bonf", "detected", "deficit", "rank"):
            rows.append({"label": "confirmatory", "subsection": s, "pk_range": f"PK {a}-{b}", "km": b - a + 1,
                         "statistic": k, "value": v[k] if not isinstance(v[k], (bool, np.bool_)) else str(bool(v[k]))})
        rows.append({"label": "confirmatory", "subsection": s, "pk_range": f"PK {a}-{b}", "km": b - a + 1,
                     "statistic": "LCB > Tc", "value": str(bool(v["LCB"] > v["Tc"]))})
    return rows


# ---------------------------------------------------------------- section 6
def tier1(d: pd.DataFrame, draws: int, seed: int) -> List[dict]:
    cells = h.cell_index(d.pk.values.astype(float), G1)
    c = h.counts_of(cells, G1)
    fatal = d.fatalities.values > 0
    rows = []

    def add(role, item, stat, value, detail=""):
        rows.append({"label": "confirmatory" if role == "formal Tier 1" else "secondary diagnostic",
                     "role": role, "item": item, "statistic": stat, "value": value, "detail": detail})

    for L in (3, 5):
        sc = h.scan(c, G1, L, draws=draws, seed=seed)
        lo, hi = sc.interval
        add("formal Tier 1", f"frequency scan, L_max = {L} km", "most likely cluster",
            f"PK {int(lo + 0.5)}-{int(hi - 0.5)}", sc.label)
        add("formal Tier 1", f"frequency scan, L_max = {L} km", "LLR", float(sc.llr[sc.best]))
        add("formal Tier 1", f"frequency scan, L_max = {L} km", "crashes in cluster", int(c[sc.cells].sum()))
        add("formal Tier 1", f"frequency scan, L_max = {L} km", "p_adj", sc.p_adj, f"M = {draws}, seed {seed}")
        add("formal Tier 1", f"frequency scan, L_max = {L} km", "Tier 1", str(sc.p_adj < h.ALPHA))
        cf = h.counts_of(cells[fatal], G1)
        sf = h.scan(cf, G1, L, draws=draws, seed=seed)
        flo, fhi = sf.interval
        add("fatal-crash scan", f"26 fatal crashes, L_max = {L} km", "most likely cluster",
            f"PK {int(flo + 0.5)}-{int(fhi - 0.5)}", sf.label)
        add("fatal-crash scan", f"26 fatal crashes, L_max = {L} km", "p_adj", sf.p_adj)
    # v1.3 secondary scans (windows up to 5 km, frozen module)
    bins = hrrs.bin_index(d.pk.values.astype(float))
    oss = d.oss.values.astype(float)
    rnd = hrrs.oss_randomisation_scan(bins, oss, draws, seed)
    add("intact-OSS randomisation scan", "82 crashes, OSS intact, L_max = 5 km", "most likely cluster",
        hrrs.window_label(rnd.best))
    add("intact-OSS randomisation scan", "82 crashes, OSS intact, L_max = 5 km", "z", float(rnd.stat[rnd.best]))
    add("intact-OSS randomisation scan", "82 crashes, OSS intact, L_max = 5 km", "p_adj", float(rnd.p_adj[rnd.best]))
    perm = hrrs.oss_permutation_scan(bins, oss, draws, seed)
    okm = np.bincount(bins, weights=oss, minlength=16)
    order = np.lexsort((hrrs.PKS, -np.bincount(bins, minlength=16), -okm))
    add("PK 41 permutation", "PK 41", "OSS", float(okm[41 - 27]))
    add("PK 41 permutation", "PK 41", "OSS rank", int(np.where(order == 41 - 27)[0][0]) + 1)
    add("PK 41 permutation", "PK 41", "p_raw", float(perm.p_raw[hrrs.PK41_WINDOW]))
    add("PK 41 permutation", "PK 41", "p_adj", float(perm.p_adj[hrrs.PK41_WINDOW]))
    return rows


# ---------------------------------------------------------------- section 7
def _rank(values: np.ndarray, count: np.ndarray) -> np.ndarray:
    return np.lexsort((hrrs.PKS, -count, -values))


def select(cal_pk: np.ndarray, cal_oss: np.ndarray, years: int) -> Dict[str, Dict[int, np.ndarray]]:
    """Kilometre indices selected by each method for each budget (calibration data only)."""
    cnt = np.bincount(cal_pk - 27, minlength=16).astype(float)
    okm = np.bincount(cal_pk - 27, weights=cal_oss, minlength=16)
    rate = cnt / hrrs.exposure(years)
    sc = h.scan(cnt, G1, 3, with_p=False)
    clus = list(sc.cells) if sc.defined else []
    posts = [i for i in _rank(okm, cnt) if i not in clus]
    out: Dict[str, Dict[int, np.ndarray]] = {m: {} for m in METHODS}
    for k in BUDGETS:
        out[METHODS[0]][k] = _rank(cnt, cnt)[:k]
        out[METHODS[1]][k] = _rank(rate, cnt)[:k]
        sums = np.array([cnt[i:i + k].sum() for i in range(16 - k + 1)])
        i0 = int(np.argmax(sums))
        out[METHODS[2]][k] = np.arange(i0, i0 + k)
        out[METHODS[3]][k] = _rank(okm, cnt)[:k]
        out[METHODS[4]][k] = np.array((clus + posts)[:k])
    return out


def captured(sel: np.ndarray, ev_pk: np.ndarray, ev_oss: np.ndarray):
    m = np.isin(ev_pk - 27, sel)
    return (100.0 * ev_oss[m].sum() / ev_oss.sum() if ev_oss.sum() > 0 else math.nan,
            100.0 * m.sum() / len(ev_pk) if len(ev_pk) else math.nan)


def holdout(d: pd.DataFrame, boot: int, seed: int) -> List[dict]:
    rows = []
    for oi, o in enumerate(ORIGINS):
        cal, ev = d[d.year <= o], d[d.year > o]
        cy, ey = o - 2007 + 1, 2015 - o
        cp, co = cal.pk.values.astype(int), cal.oss.values.astype(float)
        ep, eo = ev.pk.values.astype(int), ev.oss.values.astype(float)
        sel0 = select(cp, co, cy)
        point = {(m, k): captured(sel0[m][k], ep, eo) for m in METHODS for k in BUDGETS}
        rng = np.random.default_rng(seed + 7_000_000 + oi)
        bs = {key: [] for key in point}
        for _ in range(boot):
            ic = rng.integers(0, len(cp), len(cp))
            ie = rng.integers(0, len(ep), len(ep))
            sb = select(cp[ic], co[ic], cy)
            for m in METHODS:
                for k in BUDGETS:
                    bs[(m, k)].append(captured(sb[m][k], ep[ie], eo[ie]))
        base = {"label": "exploratory", "origin": f"<= {o}", "calibration_years": f"2007-{o}",
                "evaluation_years": f"{o + 1}-2015", "n_calibration": len(cp), "n_evaluation": len(ep)}
        for k in BUDGETS:
            for m in METHODS:
                arr = np.array(bs[(m, k)])
                for j, stat in enumerate(("future OSS captured (%)", "future crashes captured (%)")):
                    rows.append({**base, "budget_km": k, "method": m, "statistic": stat,
                                 "estimate": point[(m, k)][j], "p2_5": float(np.nanpercentile(arr[:, j], 2.5)),
                                 "p97_5": float(np.nanpercentile(arr[:, j], 97.5)),
                                 "selected_km": " ".join(f"PK{27 + i}" for i in sorted(sel0[m][k]))})
            ref = np.array(bs[(METHODS[4], k)])
            for m in METHODS[:4]:
                arr = ref - np.array(bs[(m, k)])
                for j, stat in enumerate(("future OSS captured (%)", "future crashes captured (%)")):
                    rows.append({**base, "budget_km": k, "method": f"HRRS - {m}", "statistic": f"paired difference, {stat}",
                                 "estimate": point[(METHODS[4], k)][j] - point[(m, k)][j],
                                 "p2_5": float(np.nanpercentile(arr[:, j], 2.5)),
                                 "p97_5": float(np.nanpercentile(arr[:, j], 97.5)), "selected_km": ""})
    return rows


# ---------------------------------------------------------------- section 8
def quasi_poisson(y: np.ndarray, x: np.ndarray):
    import statsmodels.api as sm
    X = sm.add_constant(x - x.mean())
    fit = sm.GLM(y, X, family=sm.families.Poisson()).fit()
    phi = float(np.sum(fit.resid_pearson ** 2) / fit.df_resid)
    phib = max(1.0, phi)
    b, se = float(fit.params[1]), float(fit.bse[1]) * math.sqrt(phib)
    tq = stats.t.ppf(0.975, fit.df_resid)
    pval = 2 * stats.t.sf(abs(b / se), fit.df_resid)
    return {"annual IRR": math.exp(b), "IRR 95% low": math.exp(b - tq * se), "IRR 95% high": math.exp(b + tq * se),
            "p (t, df = 7)": pval, "phi_hat": phi, "phi used": phib}


def rr_exact(x1: int, t1: float, x2: int, t2: float):
    lo = stats.beta.ppf(0.025, x2, x1 + 1) if x2 > 0 else 0.0
    hi = stats.beta.ppf(0.975, x2 + 1, x1) if x1 > 0 else math.inf
    f = lambda p: p / (1 - p) * t1 / t2  # noqa: E731
    return (x2 / t2) / (x1 / t1), f(lo), f(hi)


def nonstationarity(d: pd.DataFrame, seed: int, boot: int = 10000) -> List[dict]:
    rows = []
    years = np.arange(2007, 2016)
    for zone, sel in (("corridor PK 27-42", d.pk.between(27, 42)), ("PK 33-35", d.pk.between(33, 35))):
        dz = d[sel]
        n_y = dz.groupby("year").size().reindex(years, fill_value=0).values.astype(float)
        o_y = dz.groupby("year").oss.sum().reindex(years, fill_value=0).values.astype(float)
        for var, y in (("crashes", n_y), ("OSS", o_y)):
            for k, v in quasi_poisson(y, years.astype(float)).items():
                rows.append({"label": "exploratory", "zone": zone, "variable": var, "analysis": "quasi-Poisson trend",
                             "statistic": k, "value": v})
            rows.append({"label": "exploratory", "zone": zone, "variable": var, "analysis": "annual series",
                         "statistic": "2007..2015", "value": " ".join(str(int(v)) for v in y)})
        x1 = int(dz.year.between(2007, 2011).sum())
        x2 = int(dz.year.between(2012, 2015).sum())
        rr, lo, hi = rr_exact(x1, 5, x2, 4)
        for k, v in (("crashes 2007-2011", x1), ("crashes 2012-2015", x2), ("RR", rr), ("RR 95% low (exact)", lo),
                     ("RR 95% high (exact)", hi)):
            rows.append({"label": "exploratory", "zone": zone, "variable": "crashes",
                         "analysis": "rate ratio 2012-2015 / 2007-2011", "statistic": k, "value": v})
        o1 = dz[dz.year.between(2007, 2011)].oss.values.astype(float)
        o2 = dz[dz.year.between(2012, 2015)].oss.values.astype(float)
        rng = np.random.default_rng(seed + 8_000_000 + (0 if zone.startswith("corridor") else 1))
        b1 = o1[rng.integers(0, len(o1), (boot, len(o1)))].sum(axis=1) / 5
        b2 = o2[rng.integers(0, len(o2), (boot, len(o2)))].sum(axis=1) / 4
        ratio = b2 / b1
        for k, v in (("OSS 2007-2011", o1.sum()), ("OSS 2012-2015", o2.sum()), ("RR", (o2.sum() / 4) / (o1.sum() / 5)),
                     ("RR 95% low (crash bootstrap)", np.percentile(ratio, 2.5)),
                     ("RR 95% high (crash bootstrap)", np.percentile(ratio, 97.5))):
            rows.append({"label": "exploratory", "zone": zone, "variable": "OSS",
                         "analysis": "rate ratio 2012-2015 / 2007-2011", "statistic": k, "value": float(v)})
    return rows


def _f(v, d=3):
    if isinstance(v, (float, np.floating)):
        return f"{v:.{d}g}" if (abs(v) < 1e-3 and v != 0) else f"{v:.{d}f}"
    return str(v)


def markdown(path: Path, ms, t1, ho, ns, a) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# Registry analyses, protocol v1.4 (sections 5 to 8)\n\n## 5. DGPC sub-sections (confirmatory)\n\n"
                 "| Sub-section | N | mu | T_a | T_c | LCB_95 | p (two-sided) | p_Bonf | Result |\n|---|---|---|---|---|---|---|---|---|\n")
        for s_ in h.SUBSECTIONS:
            v = {r["statistic"]: r["value"] for r in ms if r["subsection"] == s_}
            res = "excess detected" if v["detected"] == "True" else ("significant deficit" if v["deficit"] == "True" else "not significant")
            fh.write(f"| {s_} ({v and ms[[r['subsection'] for r in ms].index(s_)]['pk_range']}) | {v['N']} | {_f(v['mu'], 2)} | "
                     f"{_f(v['Ta'], 2)} | {_f(v['Tc'], 2)} | {_f(v['LCB'], 2)} | {_f(v['p'])} | {_f(v['p_bonf'])} | {res} |\n")
        fh.write("\n## 6. Frequency scan, formal Tier 1 (confirmatory) and secondary diagnostics\n\n| Role | Item | Statistic | Value |\n|---|---|---|---|\n")
        for r in t1:
            fh.write(f"| {r['role']} | {r['item']} | {r['statistic']} | {_f(r['value'])} |\n")
        fh.write(f"\n## 7. Multi-origin holdout (exploratory; bootstrap B = {a.boot})\n\nThe origins are nested (each calibration set "
                 "contains the previous one) and the 2012 origin has only 3 test years (18 crashes): the intervals are wide and the "
                 "origins are not independent replications.\n\n| Origin | Budget | Method | Future OSS captured (%) | Future crashes captured (%) | Selected km |\n|---|---|---|---|---|---|\n")
        for r in ho:
            if r["statistic"] == "future OSS captured (%)":
                c = next(x for x in ho if x["origin"] == r["origin"] and x["budget_km"] == r["budget_km"] and x["method"] == r["method"]
                         and x["statistic"] == "future crashes captured (%)")
                fh.write(f"| {r['origin']} | {r['budget_km']} km | {r['method']} | {r['estimate']:.1f} [{r['p2_5']:.1f}, {r['p97_5']:.1f}] | "
                         f"{c['estimate']:.1f} [{c['p2_5']:.1f}, {c['p97_5']:.1f}] | {r['selected_km']} |\n")
        fh.write("\nPaired differences, HRRS minus comparator (future OSS captured, percentage points):\n\n| Origin | Budget | Comparator | Difference [95 % bootstrap] |\n|---|---|---|---|\n")
        for r in ho:
            if r["statistic"] == "paired difference, future OSS captured (%)":
                fh.write(f"| {r['origin']} | {r['budget_km']} km | {r['method'][7:]} | {r['estimate']:.1f} [{r['p2_5']:.1f}, {r['p97_5']:.1f}] |\n")
        fh.write("\n## 8. Non-stationarity (exploratory)\n\n| Zone | Variable | Analysis | Statistic | Value |\n|---|---|---|---|---|\n")
        for r in ns:
            fh.write(f"| {r['zone']} | {r['variable']} | {r['analysis']} | {r['statistic']} | {_f(r['value'])} |\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=10000)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "rr27_82_anonymized.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    a = ap.parse_args()
    d = pd.read_csv(a.data)
    assert len(d) == 82 and d.pk.between(27, 42).all()
    a.out.mkdir(parents=True, exist_ok=True)
    ms, t1, ho, ns = macro_subsections(d), tier1(d, a.draws, a.seed), holdout(d, a.boot, a.seed), nonstationarity(d, a.seed)
    write_csv(a.out / "macro_subsections_v1_4.csv", ms)
    write_csv(a.out / "scan_tier1_v1_4.csv", t1)
    write_csv(a.out / "holdout_v1_4.csv", ho)
    write_csv(a.out / "nonstationarity_v1_4.csv", ns)
    markdown(a.out / "registry_v1_4.md", ms, t1, ho, ns, a)
    print("registry v1.4 outputs written to", a.out)


if __name__ == "__main__":
    main()
