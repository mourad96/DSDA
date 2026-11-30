"""Master script of protocol v1.4: regenerates every v1.4 table, figure, control and the manifest.

Usage:
  python scripts/run_all_v14.py              # v1.4 analyses (reuses the v1.3 simulation cache if present)
  python scripts/run_all_v14.py --with-v13   # also reruns the v1.3 pipeline first (about 40 min)

Steps: [v1.3 testbed, sensitivity, end-to-end, audit] -> registry analyses (sections 5-8)
-> Policy D and paired differences (1, 6) -> dose-response (2) -> hectometric scenario (3)
-> figures -> controls -> concordance -> identifier audit -> manifest.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-W", "ignore"]
V13 = ["scripts/testbed_v13.py", "scripts/sensitivity_sigma_cs.py", "scripts/end_to_end_hrrs.py",
       "scripts/hrrs_stage2_audit.py"]
V14 = ["scripts/registry_v14.py", "scripts/end_to_end_v14.py", "scripts/dose_response_v14.py",
       "scripts/hectometric_v14.py", "scripts/figures_v14.py", "scripts/checks_v14.py", "scripts/manuscript_values_v14.py",
       "scripts/concordance_v14.py",
       "scripts/anonymity_audit_v14.py"]
OUTPUTS = ["results/macro_subsections_v1_4.csv", "results/scan_tier1_v1_4.csv", "results/holdout_v1_4.csv",
           "results/nonstationarity_v1_4.csv", "results/end_to_end_hrrs_v1_4.csv", "results/dose_response_v1_4.csv",
           "results/hectometric_v1_4.csv", "results/checks_v1_4.csv", "results/manuscript_derived_v1_4.csv",
           "results/concordance_v1_4.csv", "results/concordance_coverage_v1_4.csv",
           "results/anonymity_audit_v1_4.csv"]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-v13", action="store_true")
    a = ap.parse_args()
    start = dt.datetime.now(dt.timezone.utc)
    clean_at_start = git("status", "--porcelain", "--untracked-files=no") == ""   # before the run rewrites tracked outputs
    steps = (V13 if a.with_v13 or not (ROOT / "results" / "_cache" / "testbed_v13.npz").exists() else []) + V14
    log = []
    for s in steps:
        print(f"== {s}", flush=True)
        r = subprocess.run(PY + [s], cwd=ROOT)
        log.append({"step": s, "exit_code": r.returncode})
        if r.returncode != 0:
            print(f"step failed: {s}")
            break
    import pandas as pd
    import numpy as np
    import scipy
    import matplotlib
    figs = sorted((ROOT / "figures" / "v1_4").glob("*.*"))
    manifest = {
        "protocol_version": "1.4",
        "run_started_utc": start.isoformat(timespec="seconds"),
        "run_finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "code_commit": git("rev-parse", "HEAD"),
        "working_tree_clean": clean_at_start,
        "steps": log,
        "base_seed": 2026, "replicates": 1000, "null_draws": 10000, "oss_scan_draws_in_loops": 2000,
        "holdout_bootstrap": 2000, "oss_rate_ratio_bootstrap": 10000,
        "frozen_parameters": {"weights": [0.500, 0.375, 0.125], "sigma_m": 150, "r_max_m": 500, "gate_cs": 0.85},
        "data_sha256": {"data/rr27_82_anonymized.csv": sha256(ROOT / "data" / "rr27_82_anonymized.csv"),
                        "data/osm/rr27_corridor_2026-11-23.json.gz":
                            sha256(ROOT / "data" / "osm" / "rr27_corridor_2026-11-23.json.gz")},
        "scripts_sha256": {s: sha256(ROOT / s) for s in V13 + V14 + ["scripts/common_v14.py", "scripts/sim_v14.py",
                                                                     "dsda/hrrs_v14.py", "dsda/hrrs.py"]},
        "outputs_sha256": {o: sha256(ROOT / o) for o in OUTPUTS if (ROOT / o).exists()},
        "figures_sha256": {str(f.relative_to(ROOT)): sha256(f) for f in figs},
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                        "pandas": pd.__version__, "matplotlib": matplotlib.__version__},
    }
    (ROOT / "results" / "testbed_v14_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("manifest written; failed steps:", [x["step"] for x in log if x["exit_code"] != 0])
    sys.exit(0 if all(x["exit_code"] == 0 for x in log) else 1)


if __name__ == "__main__":
    main()
