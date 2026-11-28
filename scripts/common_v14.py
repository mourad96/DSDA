"""Shared helpers of protocol v1.4 (no v1.3 code is modified; v1.3 modules are imported)."""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from dsda import hrrs, hrrs_v14 as h  # noqa: E402

DATA = ROOT / "data" / "rr27_82_anonymized.csv"
OSM = ROOT / "data" / "osm" / "rr27_corridor_2026-11-23.json.gz"
CACHE = ROOT / "results" / "_cache"
V13_CACHE = CACHE / "testbed_v13.npz"
GATE = 0.85
BASE_SEED = 2026
G1 = h.GRIDS["1km"]


def label_for(sigma: float, policy: str = "") -> str:
    if policy.startswith("A"):
        return "diagnostic bound"
    return "confirmatory" if float(sigma) == 150.0 else "exploratory"


def summary(values: Iterable) -> tuple:
    xs = np.array([v for v in values if v is not None and np.isfinite(v)], dtype=float)
    if len(xs) == 0:
        return (math.nan, math.nan, math.nan, 0)
    return (float(xs.mean()), float(np.percentile(xs, 2.5)), float(np.percentile(xs, 97.5)), len(xs))


def write_long(path: Path, rows: List[dict]) -> None:
    keys: List[str] = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        for r in rows:
            out = {}
            for k in keys:
                v = r.get(k, "")
                if isinstance(v, (float, np.floating)):
                    v = f"{v:.6g}" if math.isfinite(v) else ""
                out[k] = v
            w.writerow(out)


def registry() -> pd.DataFrame:
    d = pd.read_csv(DATA)
    assert len(d) == 82 and d.pk.between(27, 42).all()
    return d


class Reference:
    """Registry reference of the 1 km bench (equal to the true positions at km level)."""

    def __init__(self, d: pd.DataFrame):
        self.cells = h.cell_index(d.pk.values.astype(float), G1)
        self.oss = d.oss.values.astype(float)
        self.counts = h.counts_of(self.cells, G1)
        self.oss_km = h.counts_of(self.cells, G1, self.oss)
        self.scan = {L: h.scan(self.counts, G1, L) for L in (3, 5)}
        self.top4 = h.top_cells(self.counts, self.oss_km, 4)
        self.sub = h.subsection_tests(self.counts)


def screening_metrics(pos: np.ndarray, oss: np.ndarray, ref: Reference, with_p: bool = True) -> Dict[str, Optional[float]]:
    """Kilometre-level statistics of one policy in one replicate (protocol v1.4, sections 1 and 6)."""
    from scipy.stats import spearmanr
    cells = h.cell_index(pos, G1)
    ok = cells >= 0
    m: Dict[str, Optional[float]] = {"located": float(ok.sum())}
    counts = h.counts_of(cells, G1)
    okm = h.counts_of(cells, G1, oss)
    for L in (3, 5):
        sc = h.scan(counts, G1, L, with_p=with_p)
        m[f"scan_jaccard_L{L}"] = h.jaccard_km(sc.interval, ref.scan[L].interval) if sc.defined else 0.0
        if with_p:
            m[f"scan_tier1_L{L}_pct"] = 100.0 * (sc.p_adj is not None and sc.p_adj < h.ALPHA)
    m["recall_at_4km"] = h.recall(h.top_cells(counts, okm, 4), ref.top4) if ok.any() else 0.0
    rho = spearmanr(okm, ref.oss_km).correlation if okm.sum() > 0 and okm.std() > 0 else math.nan
    m["spearman_oss_profile"] = float(rho) if np.isfinite(rho) else None
    sub = h.subsection_tests(counts)
    m["sub_S2_rank"] = float(sub["sub-S2"]["rank"]) if ok.any() else None
    m["sub_S2_detected_pct"] = 100.0 * sub["sub-S2"]["detected"]
    m["fp_sub_S1_or_S3_pct"] = 100.0 * (sub["sub-S1"]["detected"] or sub["sub-S3"]["detected"])
    m["sub_S1_deficit_pct"] = 100.0 * sub["sub-S1"]["deficit"]
    if ok.any():
        m["wrong_pk_pct"] = 100.0 * (cells[ok] != ref.cells[ok]).mean()
        m["wrong_subsection_pct"] = 100.0 * (h.SUB_OF_KM[cells[ok]] != h.SUB_OF_KM[ref.cells[ok]]).mean()
    else:
        m["wrong_pk_pct"] = m["wrong_subsection_pct"] = None
    return m


def load_setup():
    import testbed_v13 as t13
    import osm_testbed as tb
    st = t13.Setup(OSM, registry())
    tb.CachedGis._cache = {}
    return st


def municipal_errors(st, true_pk: np.ndarray) -> np.ndarray:
    """Distance (m) from each true position to the centroid of the nearest place (as in v1.3)."""
    out = np.full(true_pk.shape, np.nan)
    for idx in np.ndindex(true_pk.shape):
        xy = st.point(float(true_pk[idx]))
        mu = st.muni(xy)
        out[idx] = math.dist((mu[1], mu[2]), xy)
    return out
