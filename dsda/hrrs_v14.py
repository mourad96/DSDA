"""Screening tools of protocol v1.4 (testbed/PROTOCOL_v1.4.md, sections 3, 5 and 6).

Generic Poisson frequency scan on a grid of 1 km, 500 m or 100 m cells over the
RR27 axis [26.5, 42.5), with windows of 1 to L_max contiguous cells, a
multinomial null drawn once per (N_tot, grid, L_max), Jaccard indices on the
continuous kilometre axis, budget rankings, and the exact conditional binomial
tests of the a priori DGPC sub-sections. The v1.3 module dsda/hrrs.py is
imported for its constants and is not modified.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats

from . import hrrs

AXIS = hrrs.AXIS                      # (26.5, 42.5)
T_MEAN = hrrs.T_MEAN_REGISTRY         # 9.08
NULL_DRAWS = 10000
NULL_SEED = 2026
RESOLUTIONS = {"1km": 1.0, "500m": 0.5, "100m": 0.1}
SUBSECTIONS: Dict[str, Tuple[int, int]] = {"sub-S1": (27, 31), "sub-S2": (32, 36), "sub-S3": (37, 42)}
ALPHA = 0.05


# ---------------------------------------------------------------- grids
@dataclass(frozen=True)
class Grid:
    name: str
    res: float

    @property
    def n(self) -> int:
        return int(round((AXIS[1] - AXIS[0]) / self.res))

    @property
    def starts(self) -> np.ndarray:
        return AXIS[0] + self.res * np.arange(self.n)

    @property
    def exposure(self) -> np.ndarray:
        """Exposure of each cell: the kilometre exposure E_k shared uniformly."""
        E = hrrs.exposure()
        km = np.floor(self.starts - AXIS[0] + 1e-9).astype(int)
        return E[km] * self.res

    def lmax_cells(self, lmax_km: float) -> int:
        return int(round(lmax_km / self.res))


GRIDS = {k: Grid(k, v) for k, v in RESOLUTIONS.items()}


def cell_index(pos, grid: Grid) -> np.ndarray:
    """Cell of each position (-1 if unplaced or outside [26.5, 42.5)).

    A position on a cell boundary (within 1e-6 cell) goes to the upper cell;
    42.5 is folded into the last cell (protocol v1.4, section 3)."""
    pos = np.atleast_1d(np.asarray(pos, dtype=float))
    out = np.full(pos.shape, -1, dtype=int)
    ok = np.isfinite(pos)
    q = np.round((pos[ok] - AXIS[0]) / grid.res, 6)
    idx = np.floor(q).astype(int)
    idx[np.isclose(pos[ok], AXIS[1], rtol=0, atol=1e-9)] = grid.n - 1
    idx[(idx < 0) | (idx >= grid.n)] = -1
    out[ok] = idx
    return out


def counts_of(cells: np.ndarray, grid: Grid, weights=None) -> np.ndarray:
    ok = cells >= 0
    w = None if weights is None else np.asarray(weights, dtype=float)[ok]
    return np.bincount(cells[ok], weights=w, minlength=grid.n).astype(float)


# ---------------------------------------------------------------- windows
@lru_cache(maxsize=None)
def windows(n: int, lmax: int) -> Tuple[np.ndarray, np.ndarray]:
    """(start, length) of every window of 1..lmax contiguous cells."""
    st, ln = [], []
    for L in range(1, lmax + 1):
        for i in range(n - L + 1):
            st.append(i)
            ln.append(L)
    return np.array(st), np.array(ln)


def _window_sums(values: np.ndarray, n: int, lmax: int) -> np.ndarray:
    """Sums of values (... x n) over every window, through cumulative sums."""
    st, ln = windows(n, lmax)
    cs = np.concatenate([np.zeros(values.shape[:-1] + (1,)), np.cumsum(values, axis=-1)], axis=-1)
    return cs[..., st + ln] - cs[..., st]


def _llr(n_w, mu_w, N):
    return hrrs._llr(n_w, mu_w, N)


_NULL: Dict[Tuple[int, str, int], np.ndarray] = {}


def null_max(N: int, grid: Grid, lmax: int, draws: int = NULL_DRAWS, seed: int = NULL_SEED) -> np.ndarray:
    """Sorted null maxima of the LLR, drawn once per (N_tot, grid, L_max)."""
    key = (int(N), grid.name, int(lmax))
    if key not in _NULL:
        p = grid.exposure / grid.exposure.sum()
        rng = np.random.default_rng(seed)
        out = np.empty(draws)
        mu_w = N * _window_sums(p, grid.n, lmax)
        for a in range(0, draws, 2000):                     # chunks keep memory small
            c = rng.multinomial(N, p, size=min(2000, draws - a)).astype(float)
            out[a:a + len(c)] = _llr(_window_sums(c, grid.n, lmax), mu_w[None, :], N).max(axis=1)
        _NULL[key] = np.sort(out)
    return _NULL[key]


@dataclass
class Scan:
    grid: Grid
    lmax: int
    llr: np.ndarray
    best: int
    p_adj: Optional[float]

    @property
    def interval(self) -> Tuple[float, float]:
        st, ln = windows(self.grid.n, self.lmax)
        a = AXIS[0] + self.grid.res * st[self.best]
        return (round(a, 6), round(a + self.grid.res * ln[self.best], 6))

    @property
    def cells(self) -> np.ndarray:
        st, ln = windows(self.grid.n, self.lmax)
        return np.arange(st[self.best], st[self.best] + ln[self.best])

    @property
    def label(self) -> str:
        a, b = self.interval
        return f"[{a:.1f}, {b:.1f})"

    @property
    def defined(self) -> bool:
        return bool(self.llr[self.best] > 0)


def scan(counts: np.ndarray, grid: Grid, lmax_km: float, with_p: bool = True,
         draws: int = NULL_DRAWS, seed: int = NULL_SEED) -> Scan:
    """Most likely cluster of the Poisson frequency scan (ties: shorter, then lower window)."""
    lmax = grid.lmax_cells(lmax_km)
    N = int(round(counts.sum()))
    p = grid.exposure / grid.exposure.sum()
    llr = _llr(_window_sums(counts, grid.n, lmax), N * _window_sums(p, grid.n, lmax), N) if N > 0 \
        else np.zeros(len(windows(grid.n, lmax)[0]))
    best = int(np.argmax(llr))
    p_adj = None
    if with_p and N > 0:
        if llr[best] <= 0:
            p_adj = 1.0
        else:
            nul = null_max(N, grid, lmax, draws, seed)
            ge = len(nul) - np.searchsorted(nul, llr[best] - 1e-12, side="left")
            p_adj = float((1 + ge) / (1 + len(nul)))
    return Scan(grid, lmax, llr, best, p_adj)


def jaccard_km(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    inter = max(0.0, min(a[1], b[1]) - max(a[0], b[0]))
    union = (a[1] - a[0]) + (b[1] - b[0]) - inter
    return inter / union if union > 0 else float("nan")


def top_cells(counts: np.ndarray, oss: np.ndarray, k: int) -> np.ndarray:
    """k cells ranked by count, then OSS (descending), then position (ascending)."""
    order = np.lexsort((np.arange(len(counts)), -oss, -counts))
    return order[:k]


def recall(policy_top: Sequence[int], ref_top: Sequence[int]) -> float:
    return len(set(policy_top) & set(ref_top)) / len(ref_top)


# ---------------------------------------------------------------- DGPC sub-sections
SUB_OF_KM = np.array([next(s for s, (a, b) in SUBSECTIONS.items() if a <= pk <= b) for pk in hrrs.PKS])


def sub_exposure() -> Dict[str, float]:
    E = hrrs.exposure()
    return {s: float(E[(hrrs.PKS >= a) & (hrrs.PKS <= b)].sum()) for s, (a, b) in SUBSECTIONS.items()}


@lru_cache(maxsize=None)
def _binom_p(n: int, N: int, sub: str) -> float:
    E = sub_exposure()
    return float(stats.binomtest(n, N, E[sub] / sum(E.values()), alternative="two-sided").pvalue)


def subsection_tests(km_counts: np.ndarray, t_mean: float = T_MEAN, n_tests: int = 3) -> Dict[str, dict]:
    """Macro-scale statistics and exact conditional binomial tests (protocol v1.4, section 5)."""
    E = sub_exposure()
    Etot = sum(E.values())
    N_tot = int(round(km_counts.sum()))
    out = {}
    for s, (a, b) in SUBSECTIONS.items():
        m = (hrrs.PKS >= a) & (hrrs.PKS <= b)
        N = int(round(km_counts[m].sum()))
        Es = E[s]
        mu = N_tot * Es / Etot
        p = _binom_p(N, N_tot, s) if N_tot > 0 else 1.0
        lcb = stats.chi2.ppf(0.025, 2 * N) / 2 / Es if N > 0 else 0.0
        ucb = stats.chi2.ppf(0.975, 2 * (N + 1)) / 2 / Es
        out[s] = {"N": N, "N_tot": N_tot, "E": Es, "mu": mu, "Ta": N / Es,
                  "Tc": t_mean + 1.645 * np.sqrt(t_mean / Es) + 1 / (2 * Es), "LCB": lcb, "UCB": ucb,
                  "p": p, "p_bonf": min(1.0, n_tests * p),
                  "detected": bool(min(1.0, n_tests * p) < ALPHA and N > mu),
                  "deficit": bool(min(1.0, n_tests * p) < ALPHA and N < mu)}
    for s in out:
        out[s]["rank"] = 1 + sum(1 for t in out if out[t]["Ta"] > out[s]["Ta"])
    return out
