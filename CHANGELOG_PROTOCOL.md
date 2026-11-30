# Protocol change log

Dates are UTC. Each version is frozen before the results it governs are computed.

## v1.4.1 (2026-11-30): concordance release, protocol unchanged

- No analysis code, parameter or result of v1.4 is modified; the v1.4 tables,
  figures and controls are regenerated identically by `scripts/run_all_v14.py`.
- New: `scripts/manuscript_values_v14.py` writes `results/manuscript_derived_v1_4.csv`
  (values the manuscript derives from the result files, and design parameters read
  from the code and the run outputs); facts of the institutional registry, which is
  not distributed, go to `results/_cache/` (not versioned).
- New: `manuscript/concordance_items_v1_4_manuscript.csv`, every number of the final
  manuscript and appendices against its CSV source; `scripts/concordance_v14.py`
  reads both items files (rounding half up to the printed decimals, tolerance 0.02)
  and writes `results/concordance_v1_4.csv`: 0 discrepancy. The 25 registry facts
  are checked where the registry is available and reported as not checked in a
  public copy, without failing the run.
- New: `manuscript/concordance_coverage_v1_4.csv` classifies every numeric token of
  the manuscript and appendices (verified, or label, year, citation, unit, convention);
  counts in `results/concordance_coverage_v1_4.csv`; no token left unclassified.
- Manifest: `working_tree_clean` is now read before the run, since the run rewrites
  tracked output files.

## v1.4 (2026-11-28)

- New: Policy D (nominal PK only) and paired differences B - D, C - D
  (`results/end_to_end_hrrs_v1_4.csv`).
- New: dose-response on PK shift and missing PK, separately
  (`results/dose_response_v1_4.csv`).
- New: hectometric scenario +/-50 m, grids of 500 m and 100 m
  (`results/hectometric_v1_4.csv`).
- New: a priori DGPC sub-sections with exact conditional binomial tests
  (`results/macro_subsections_v1_4.csv`).
- Changed: the formal Tier 1 is the frequency scan (L_max = 3 and 5 km); the
  HRRS-1 to HRRS-4 partition is no longer an input; other scans become
  secondary diagnostics (`results/scan_tier1_v1_4.csv`).
- New: multi-origin holdout with bootstrap intervals (`results/holdout_v1_4.csv`)
  and non-stationarity appendix (`results/nonstationarity_v1_4.csv`).
- Removed from the main bench: planted hotspot; Policy A kept as a diagnostic
  bound only.
- New: master script `scripts/run_all_v14.py`, controls `results/checks_v1_4.csv`,
  manifest `results/testbed_v14_manifest.json`, figure CSV files.
- Anonymity: author name removed from the v1.3 protocol header.
- No v1.3 code is modified.

## v1.3 (2026-11-27)

82 RR27 crashes (PK 27-42, 2007-2015), frozen HRRS module, Tasks 1 to 4
(ablation, post hoc sigma x Cs sensitivity, end-to-end DSDA to HRRS, stage-2
audit). Planted-hotspot rule completed before any run; 500 m boundary rule for
integer posts added after a 4-replicate smoke test, before the full run.

## v1.2 (2026-11-26)

Intersection indicator read from the detailed cause field.

## v1.1 (2026-11-23)

Unit-scale PK calibration from Beni Khiar.

## v1.0 (2026-11-23)

Controlled OpenStreetMap testbed, frozen before the extract was loaded.
