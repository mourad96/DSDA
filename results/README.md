# Testbed outputs (RR27, controlled OpenStreetMap testbed)

## Protocol v1.4 (`testbed/PROTOCOL_v1.4.md`; master script `scripts/run_all_v14.py`)

- `end_to_end_hrrs_v1_4.csv`: policies A (diagnostic), B, C, D and paired differences B - D, C - D (section 1).
- `dose_response_v1_4.csv`: PK shift and missing PK on separate axes (section 2).
- `hectometric_v1_4.csv`: hectometric records, grids of 500 m and 100 m (section 3).
- `macro_subsections_v1_4.csv`: DGPC sub-sections, exact conditional binomial tests (section 5).
- `scan_tier1_v1_4.csv`: frequency scan as formal Tier 1 and secondary diagnostics (section 6).
- `holdout_v1_4.csv`: multi-origin holdout with bootstrap intervals (section 7).
- `nonstationarity_v1_4.csv`: quasi-Poisson trends and rate ratios (section 8).
- `checks_v1_4.csv`, `concordance_v1_4.csv`, `anonymity_audit_v1_4.csv`, `testbed_v14_manifest.json` (section 9).
- `manuscript_derived_v1_4.csv`: values the manuscript derives from the result files (ratios, registry profile,
  expected cluster counts, testbed facts) and design parameters read from the code and the run outputs,
  with their formulas; read by the concordance with `manuscript/concordance_items_v1_4_manuscript.csv`
  (every number of the manuscript and appendices).
- `concordance_coverage_v1_4.csv`: category counts of every numeric token of the manuscript and appendices
  (`manuscript/concordance_coverage_v1_4.csv`): verified against a CSV source, or a non-computed number
  (label, year, citation, file name, unit, convention).

## Protocol v1.3 (82 crashes, DSDA to HRRS; `testbed/PROTOCOL_v1.3.md`)

- `ablation_v1_3.csv` / `.md` (Task 1): DSDA configurations and baselines, S0/S1/S2,
  1,000 replicates; `testbed_v13_manifest.json` holds hashes, seeds, code commit and the
  planted-hotspot anchors.
- `sensitivity_sigma_cs.csv` / `.md` (Task 2): post hoc grid sigma x Cs gate;
  `sensitivity_best_sigma.json` records the sigma chosen by the declared rule.
- `end_to_end_hrrs.csv` / `.md` (Task 3): HRRS screening of DSDA outputs under
  policies A, B and C against the registry, sub-kilometre tests.
- `hrrs_stage2_audit.csv` / `.md` (Task 4): stage-2 audit of the 82 registry crashes.

All CSV files are in long format with the mean, the 2.5th and 97.5th percentiles over
replicates and the number of replicates where the statistic is defined.

## Protocols v1.1 and v1.2 (earlier testbed tables)

Outputs of `scripts/osm_testbed.py` on the OSM extract of 2026-11-23T20:02:34Z
(see `manifest.json` in each folder for file hashes, seeds and code commit).

- `testbed_RR27_v1.2/`: reference results (protocol v1.2; 9 intersection crashes
  read from the detailed cause field).
- `testbed_RR27_v1.1/`: sensitivity analysis (protocol v1.1; the 31 records of the
  coded category "Non respect priorite, feux, stop" treated as intersection crashes).

Each folder holds `table5_testbed`, `tableC1_testbed`, `tableC2_testbed`,
`tableD2_testbed` (CSV and Markdown, S0 and S2 companions for D.2),
`qa_report.md`, `manifest.json`, `replicates.csv.gz` (one row per scenario,
replicate and configuration) and `S1_r0/` (input files of scenario S1,
replicate 0, with the output of `scripts/run_ablation.py` on them).
Positions are simulated on the real road graph: these are not field measurements.
The institutional registry itself is not distributed; `S1_r0/events.csv` carries
only the integer PK and the intersection flag of each record.
