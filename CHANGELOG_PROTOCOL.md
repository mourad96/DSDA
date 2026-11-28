# Protocol change log

Dates are UTC. Each version is frozen before the results it governs are computed.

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
