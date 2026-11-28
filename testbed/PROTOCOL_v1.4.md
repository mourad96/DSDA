# Protocol v1.4: diagnostic extension of the RR27 testbed (DSDA to HRRS)

Version 1.4 extends protocol v1.3 (`testbed/PROTOCOL_v1.3.md`) without changing
any v1.3 code: `scripts/testbed_v13.py`, `scripts/sensitivity_sigma_cs.py`,
`scripts/end_to_end_hrrs.py`, `scripts/hrrs_stage2_audit.py` and `dsda/hrrs.py`
are imported as they are, and their outputs remain the v1.3 reference. Every
v1.4 element is new code (`dsda/hrrs_v14.py`, `scripts/*_v14.py`) and new
outputs (`results/*_v1_4.csv`). Changes are logged in `CHANGELOG_PROTOCOL.md`.
This document, including the completed rules of section 10, was committed
before any v1.4 result was computed; the only results seen beforehand are the
control values of sections 5 and 8, recomputed to check the specification.

## 0. General rules

- Labels. An analysis is **confirmatory** when it uses only the parameters
  frozen before protocol v1.1 (weights (0.500, 0.375, 0.125), sigma = 150 m,
  R_max = 500 m, Cs >= 0.85) and the a priori DGPC sub-sections; everything
  else (sigma = 350 m, dose-response, hectometric scenario, holdout,
  non-stationarity) is **exploratory**. Every output row carries the label.
- Seeds, replicates and scenarios are those of v1.3 (base 2026, 1,000
  replicates, S0/S1/S2). Within a replicate, all policies and variants share
  the same true positions, witnesses, junction flags and uniform degradation
  draws (`testbed_v13.simulate_replicate`); a degradation level is applied by
  comparing the same uniform draw with a different threshold (common random
  numbers).
- One master script, `scripts/run_all_v14.py`, regenerates every v1.4 table,
  figure, control and the manifest `results/testbed_v14_manifest.json`
  (commit hash, script and data hashes, seeds, output hashes).
- Automatic controls compare unrounded values with a tolerance of 0.02 on the
  reported precision (`results/checks_v1_4.csv`).
- Naming. The DGPC sub-sections are written **sub-S1, sub-S2, sub-S3** in code
  and outputs, to keep them distinct from the degradation scenarios S0/S1/S2.

## 1. Policy D (nominal PK only) and paired differences (confirmatory at sigma 150 m)

Policies, for the 82 crashes of a replicate (sigma = 150 m and 350 m, Cs = 0.85):

| Policy | Position used for screening | Inclusive geometric error |
|---|---|---|
| A (diagnostic bound only) | accepted DSDA node; others excluded | conditional on acceptance |
| B fail-safe hybrid | accepted DSDA node, else nominal post of the reported PK; no PK and rejected: excluded | accepted: DSDA node; otherwise as D |
| C ungated | best DSDA candidate | best DSDA candidate |
| D nominal PK only | nominal post of the reported PK; no PK: excluded | post of the reported PK; no PK: municipal centroid |

The municipal centroid is the centroid of the place nearest to the true
position, as in the v1.3 ablation baseline "Municipality centroid". (In the
v1.3 ablation, the "Nominal PK post" baseline excluded records without a PK
from its inclusive error; that v1.3 figure is kept unchanged as the
non-regression value of section 9, and Policy D adds the centroid rule.)

Per replicate statistics: inclusive mean error (m); half-kilometre accuracy
(%, denominator 82, unplaced = wrong; a record on an integer post earns 0.5
when its kilometre is right, rule of v1.3 section 6); share of located crashes
in a wrong PK (%) and in a wrong DGPC sub-section (%); Jaccard of the most
likely frequency cluster against the registry cluster (L_max = 3 and 5 km,
continuous km axis); Recall@4 (4 km budget, section 10 D5); Spearman rho of the
OSS profile of the 16 PKs; rank of sub-S2 by rate; detection of sub-S2 and
false positives on sub-S1/sub-S3 (section 5 test, conditional on the number of
located crashes); frequency-scan Tier 1 (p_adj < 0.05, section 6). Paired
differences B - D and C - D are computed replicate by replicate and summarised
by the mean and the 2.5th and 97.5th percentiles over 1,000 replicates.
Output: `results/end_to_end_hrrs_v1_4.csv`.

## 2. Dose-response on two separate axes (exploratory)

sigma = 150 m, Cs = 0.85, policies B, C, D (A as a diagnostic bound on axis b
only). Toponymic noise (omission 0.15, substitution 0.05, misspelling 0.25),
gazetteer gaps (0.10) and junction-flag noise (omission 0.10, false positive
0.05) stay at their S1 levels.

- Axis a: PK shift of +/-1 km at {0, 5, 10, 15, 20} %, no missing PK.
- Axis b: missing PK at {0, 5, 10} %, no PK shift.

The level 0 is the same configuration on both axes. Statistics: detection of
sub-S2 (section 5), Jaccard of the frequency cluster (L_max = 3 and 5 km),
wrong PK (%), Spearman rho, and the paired difference B - D of each.
Outputs: `results/dose_response_v1_4.csv` and one curve per statistic
(`figures/v1_4/`).

## 3. Hectometric scenario +/-50 m (exploratory)

- True positions are those of v1.3 (uniform on [n - 0.5, n + 0.5)); the
  record is h = round(x_true, 1), the nearest 100 m post (uniform recording
  error on +/-50 m, theoretical mean 25.0 m). In S1/S2 the post shift becomes
  +/-100 m with the v1.3 rates (5 %, 10 %), using the v1.3 draws; missing-PK
  rates are those of v1.3. Posts exist every 100 m along the calibrated axis.
- DSDA settings (Cs = 0.85): sigma = 50 m with R_max = 150 m, and
  sigma = 150 m with R_max = 500 m. Analytic gate bound in LRS mode:
  d <= sigma * sqrt(-2 ln 0.6), i.e. 50.5 m and 151.6 m.
- Cell rule: a position on a cell boundary goes to the upper cell, except
  42.5, folded into the last cell; positions outside [26.5, 42.5) are
  excluded.
- Main grid 500 m (32 cells): frequency scan with L_max = 3 and 5 km (177 and
  275 windows); Recall@4 on a 4 km budget (8 cells). Exploratory grid 100 m
  (160 cells): L_max = 1.0 km (1,555 windows), Jaccard of the argmax-LLR
  window only, no Monte Carlo, no Recall.
- Jaccard on the continuous km axis; the reference of each replicate is the
  scan of the true positions at the same resolution.
- Policies D (hectometric nominal post), A, B, C; statistics: mean error and
  P90, throughput (of 82), half-kilometre accuracy, Jaccard, Recall@4 (500 m),
  paired differences B - D and C - D. Output: `results/hectometric_v1_4.csv`.
- Control: in S0, the half-kilometre accuracy of Policy D is close to 90 %
  (expected 90.1 % for this registry: 50 m of each internal 500 m boundary
  misassigned, none at 42.5).

## 4. Withdrawals

- The planted hotspot is removed from the main bench (no v1.4 output uses the
  20 planted records; they are still simulated by the v1.3 code, so the 82
  registry records keep their v1.3 draws).
- Policy A is reported only as a diagnostic bound, never as a candidate policy.

## 5. Macro-scale tests on the DGPC sub-sections (a priori, confirmatory)

sub-S1 = PK 27-31 (5 km), sub-S2 = PK 32-36 (5 km), sub-S3 = PK 37-42 (6 km);
365 days per year, Y = 9 years; exposure E_s from the v1.3 AADT meshes (which
coincide with these sub-sections). For each sub-section: N, mu = 82 E_s/E_tot,
T_a = N/E_s, T_c = 9.08 + 1.645 sqrt(9.08/E_s) + 1/(2 E_s), LCB_95 (exact
Poisson). Test: exact two-sided binomial test of N given the total, with
probability E_s/E_tot, Bonferroni correction over 3 tests. A sub-section is
**detected** when p_Bonf < 0.05 and N > mu (a significant deficit is reported,
not detected). Output: `results/macro_subsections_v1_4.csv`.

## 6. Frequency scan as the formal Tier 1 (confirmatory)

The formal Tier 1 is the most likely cluster of the Poisson frequency scan
(multinomial null on the exposure, Kulldorff log-likelihood ratio, windows of
1 to L_max contiguous cells), for L_max = 3 and 5 km, with p_adj from M = 10,000
null replicates. The null distribution is drawn once per triplet
(N_tot, grid, L_max) with seed 2026 and reused across replicates, policies and
scenarios. The fatal-crash scan, the intact-OSS randomisation scan and the PK 41
permutation remain secondary diagnostics (v1.3 module, 10,000 draws in the
registry audit, 2,000 in replicate loops). The HRRS-1 to HRRS-4 partition is no
longer an input. Output: `results/scan_tier1_v1_4.csv`.

## 7. Multi-origin holdout (exploratory, Table 7)

Calibration origins <= 2010, <= 2011, <= 2012, each evaluated on the following
years up to 2015. Methods, each selecting 3, 4 and 5 km from the calibration
data: raw frequency N_1 (top km), rate T_a,1 (top km), sliding window of
frequency (section 10 D7), OSS_1 ranking (top km), and the HRRS rule: most
likely frequency cluster (L_max = 3 km) plus OSS vigilance posts outside it.
Budgets for HRRS (fixed before computation): 3 km = the cluster alone; 4 km =
cluster + first OSS post outside it; 5 km = cluster + first two OSS posts
outside it (completion D8). Statistics: share of future OSS and of future
crashes captured. Uncertainty: bootstrap B = 2,000, resampling crashes with
replacement within the calibration years and within the evaluation years in
the same iteration; paired differences between HRRS and each comparator with
95 % percentile intervals. The origins are nested and the 2012 origin has only
3 test years. Output: `results/holdout_v1_4.csv`.

## 8. Non-stationarity (appendix, exploratory)

Quasi-Poisson regression of the annual crash count and of the annual OSS on
the calendar year (log link), for the corridor and for PK 33-35, with the
dispersion factor bounded below by 1 (max(1, phi_hat), phi_hat = Pearson
chi-square / df). Rate ratio 2012-2015 against 2007-2011 with the exact
conditional (binomial) 95 % interval for counts; for OSS, a crash-level
bootstrap (10,000 resamples within each period). Controls: RR = 0.580
[0.350, 0.940] (corridor), 0.400 [0.156, 0.915] (PK 33-35).
Output: `results/nonstationarity_v1_4.csv`.

## 9. Deliverables, controls and anonymity

- Non-regression: at sigma = 150 m, Cs = 0.85, S1 must reproduce v1.3
  (10.1 [5.0, 15.0] accepted, conditional median 108.7 m, inclusive error
  458.2 m, Policy B 285.9 m, nominal PK 286.7 m); in addition the v1.4
  simulation path is rerun on the S1 parameters and must reproduce the v1.3
  DSDA decisions record by record.
- Concordance table: every number of the manuscript is compared automatically
  with its CSV source (`scripts/concordance_v14.py`, from a list of manuscript
  values to be supplied with the final manuscript).
- Anonymity: no identifying string in the files of the tag v1.4 (manifest,
  concordance, metadata, absolute paths); the specification itself is not
  deposited. The anonymous mirror is synchronised on the tag v1.4.
- Figures: one clean CSV per figure, PNG at 3,300 px for 17 cm (>= 300 dpi).

## 10. Rules completed by the implementer before computation

- D1. Sub-sections are named sub-S1 to sub-S3 (section 0).
- D2. Detection of a sub-section requires an excess (N > mu); in replicates the
  binomial test is conditional on the number of located crashes N_tot, with
  mu = N_tot E_s/E_tot.
- D3. "Rank" in the end-to-end statistics is the rank of sub-S2 by rate T_a
  among the three sub-sections (1 = highest).
- D4. The reference cluster of the 1 km bench is the scan of the registry
  integer PKs; at kilometre level it equals the scan of the true positions
  (Reference 2) in every replicate, as in v1.3.
- D5. Recall@4 ranks cells by crash count, then OSS (descending), then PK
  (ascending), and counts the share of the reference top 4 km recovered.
  (v1.3 ranked by OSS first; the frequency-first order follows section 3 and
  the frequency definition of Tier 1.)
- D6. Policy D on the 1 km bench uses the v1.3 half-kilometre rule for integer
  posts (0.5 credit); the upper-cell rule of section 3 applies to hectometric
  records, where it is specified.
- D7. The sliding-window comparator uses a window of the budget length
  (3, 4 or 5 km) maximising the calibration crash count (ties: lower PK).
- D8. If the most likely cluster (L_max = 3 km) is shorter than the budget, the
  remaining kilometres are filled with OSS posts outside it, in the order used
  for the 4 and 5 km budgets (OSS_1, then N_1 descending, then PK ascending).
- D9. Ties in top-km rankings of the holdout: value descending, then
  calibration count descending, then PK ascending.
- D10. In the hectometric bench, DSDA anchors on the post of the reported
  hectometric PK; positions shifted outside [26.5, 42.5) are excluded.
