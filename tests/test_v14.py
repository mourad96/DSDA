"""Tests of the protocol v1.4 tools (dsda/hrrs_v14.py and the v1.4 scripts)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("scipy")
pd = pytest.importorskip("pandas")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from dsda import hrrs, hrrs_v14 as h  # noqa: E402

DATA = ROOT / "data" / "rr27_82_anonymized.csv"


@pytest.fixture(scope="module")
def counts():
    d = pd.read_csv(DATA)
    return h.counts_of(h.cell_index(d.pk.values.astype(float), h.GRIDS["1km"]), h.GRIDS["1km"])


def test_window_counts():
    g = h.GRIDS
    assert len(h.windows(g["1km"].n, 5)[0]) == 70
    assert len(h.windows(g["500m"].n, g["500m"].lmax_cells(3))[0]) == 177
    assert len(h.windows(g["500m"].n, g["500m"].lmax_cells(5))[0]) == 275
    assert len(h.windows(g["100m"].n, g["100m"].lmax_cells(1.0))[0]) == 1555


def test_grid_exposure_sums():
    for g in h.GRIDS.values():
        assert g.exposure.sum() == pytest.approx(hrrs.exposure().sum())


def test_cell_rules():
    g5, g01 = h.GRIDS["500m"], h.GRIDS["100m"]
    assert list(h.cell_index(np.array([26.5, 34.0, 34.4999, 42.5, 26.4, np.nan, 42.6]), g5)) == [0, 15, 15, 31, -1, -1, -1]
    assert list(h.cell_index(np.array([26.8, 33.1, 42.5]), g01)) == [3, 66, 159]


def test_null_matches_v13_and_registry_scan(counts):
    g = h.GRIDS["1km"]
    assert np.allclose(np.sort(hrrs.frequency_null_max(82, 10000, 2026)), h.null_max(82, g, 5))
    s5, s3 = h.scan(counts, g, 5), h.scan(counts, g, 3)
    assert s5.interval == (32.5, 37.5) and s5.llr[s5.best] == pytest.approx(20.2, abs=0.01)
    assert s3.interval == (32.5, 35.5) and s3.p_adj < 0.05


def test_subsection_controls(counts):
    t = h.subsection_tests(counts)
    s2 = t["sub-S2"]
    assert s2["N"] == 44 and s2["mu"] == pytest.approx(25.14, abs=0.01)
    assert s2["Tc"] == pytest.approx(12.24, abs=0.01) and s2["LCB"] == pytest.approx(11.55, abs=0.01)
    assert s2["p_bonf"] == pytest.approx(5.60e-5, rel=0.01) and s2["detected"]
    assert t["sub-S1"]["N"] == 8 and t["sub-S1"]["mu"] == pytest.approx(27.41, abs=0.01)
    assert t["sub-S1"]["p_bonf"] == pytest.approx(2.67e-6, rel=0.01) and t["sub-S1"]["deficit"]
    assert t["sub-S3"]["N"] == 30 and t["sub-S3"]["p_bonf"] == pytest.approx(1.0)


def test_jaccard_and_ranking():
    assert h.jaccard_km((32.5, 35.5), (32.5, 37.5)) == pytest.approx(0.6)
    assert h.jaccard_km((30.0, 31.0), (32.0, 33.0)) == 0.0
    counts = np.array([2, 3, 3, 0, 1.0])
    oss = np.array([5, 10, 30, 0, 2.0])
    assert list(h.top_cells(counts, oss, 3)) == [2, 1, 0]
    assert h.recall([2, 1, 4], [2, 1, 0]) == pytest.approx(2 / 3)


def test_rate_ratio_controls():
    import registry_v14 as reg
    assert reg.rr_exact(56, 5, 26, 4) == pytest.approx((0.580, 0.350, 0.940), abs=0.001)
    assert reg.rr_exact(25, 5, 8, 4) == pytest.approx((0.400, 0.156, 0.915), abs=0.001)


def test_gate_bounds():
    pytest.importorskip("shapely")
    pytest.importorskip("pyproj")
    import sim_v14 as sim
    assert sim.gate_bound(50.0) == pytest.approx(50.5, abs=0.05)
    assert sim.gate_bound(150.0) == pytest.approx(151.6, abs=0.05)
