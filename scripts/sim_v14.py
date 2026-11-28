"""DSDA simulations of protocol v1.4 (dose-response and hectometric scenario).

Every replicate reuses the v1.3 generator unchanged (testbed_v13.simulate_replicate:
true positions, witnesses, junction flags, uniform degradation draws, gazetteer
gaps), so all variants share the same truths and draws (common random numbers).
Only the reporting of the PK and the DSDA settings change.
"""

from __future__ import annotations

import math
import random
from types import SimpleNamespace
from typing import Dict, List, Optional, Tuple

import numpy as np

import common_v14 as cm
import osm_testbed as tb
import testbed_v13 as t13
from dsda import CrashEvent, DSDAEngine, DSDAParameters, Point2D
from dsda.models import PKPost

FULL = (0.500, 0.375, 0.125)


def engine(sigma: float, r_max: float) -> DSDAEngine:
    return DSDAEngine(DSDAParameters(w1=FULL[0], w2=FULL[1], w3=FULL[2], sigma=sigma, r_max=r_max,
                                     fallback_policy="transfer"))


def gate_bound(sigma: float) -> float:
    """Largest anchor distance that can pass Cs >= 0.85 in LRS mode (T = G = 1)."""
    p_min = (cm.GATE - FULL[0] - FULL[2]) / FULL[1]
    return sigma * math.sqrt(-2.0 * math.log(p_min))


def hecto_posts(st) -> List[PKPost]:
    posts = []
    for k in range(260, 431):
        h = k / 10
        s = st.c.s_of_pk(h)
        if 0.0 <= s <= st.c.line.length:
            x, y = st.c.point_at(s)
            sector = min(st.c.places, key=lambda p: math.dist((p[1], p[2]), (x, y)))[0] if st.c.places else None
            posts.append(PKPost(tb.ROUTE, f"PK{h:.1f}", Point2D(x, y), sector))
    return posts


def make_events_hecto(st, recs, draws, p: Dict[str, float], shift_km: float = 0.1):
    """Same degradations as testbed_v13.make_events, with a hectometric PK h = round(x_true, 1)."""
    events, reported = [], []
    for i, (rec, (u, sub_pick, sign, tseed)) in enumerate(zip(recs, draws)):
        lm = rec["witness"]
        if lm is not None and u["p_omit"] < p["p_omit"]:
            lm = None
        if lm is not None and u["p_sub"] < p["p_sub"]:
            idx = st.ftree.query_ball_point(rec["xy"], tb.SUBSTITUTE_RADIUS_M)
            pool = sorted({st.feats[k].name for k in idx
                           if tb.normalize_toponym(st.feats[k].name) != tb.normalize_toponym(lm)})
            if pool:
                lm = pool[int(sub_pick * len(pool)) % len(pool)]
        if lm is not None and u["p_typo"] < p["p_typo"]:
            lm = tb.spelling_variant(lm, random.Random(tseed))
        h = round(rec["true_pk"], 1)
        if u["p_pk_missing"] < p["p_pk_missing"]:
            pk = None
        elif u["p_pk_shift"] < p["p_pk_shift"]:
            pk = round(h + sign * shift_km, 1)
        else:
            pk = h
        flag = (rec["jt"] and u["p_j_omit"] >= p["p_j_omit"]) or ((not rec["jt"]) and u["p_j_fp"] < p["p_j_fp"])
        events.append(CrashEvent(event_id=f"E{i:03d}", route=tb.ROUTE, pk_marker=None if pk is None else f"PK{pk:.1f}",
                                 narrative_landmarks=[lm] if lm else [],
                                 municipality_centroid=Point2D(rec["muni"][1], rec["muni"][2]),
                                 intersection_descriptors=bool(flag)))
        reported.append(pk)
    return events, reported


def gis_for(st, gap, p_gap: float, posts: Optional[List[PKPost]] = None):
    """testbed's make_gis, optionally with another set of posts (hectometric)."""
    holder = st.c if posts is None else SimpleNamespace(posts=posts)
    gis, _ = tb.make_gis(holder, st.nodes, gap, p_gap)
    return gis


def decide(eng: DSDAEngine, events, gis, st, truth) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Best score, PK and error of the selected node, and its node coordinates."""
    n = len(events)
    cs, pk, eg = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    xy = np.full((n, 2), np.nan)
    for k, x in enumerate(eng.process_corridor(events, gis)):
        if x.selected_node is not None:
            nid = x.selected_node.node_name
            cs[k] = x.best_score
            pk[k] = st.node_pk[nid]
            xy[k] = st.node_xy[nid]
            eg[k] = math.dist(st.node_xy[nid], truth[k])
    return cs, pk, eg, xy
