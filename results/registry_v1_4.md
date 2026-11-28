# Registry analyses, protocol v1.4 (sections 5 to 8)

## 5. DGPC sub-sections (confirmatory)

| Sub-section | N | mu | T_a | T_c | LCB_95 | p (two-sided) | p_Bonf | Result |
|---|---|---|---|---|---|---|---|---|
| sub-S1 (PK 27-31) | 8 | 27.41 | 2.65 | 12.10 | 1.14 | 8.91e-07 | 2.67e-06 | significant deficit |
| sub-S2 (PK 32-36) | 44 | 25.14 | 15.90 | 12.24 | 11.55 | 1.87e-05 | 5.6e-05 | excess detected |
| sub-S3 (PK 37-42) | 30 | 29.45 | 9.25 | 11.99 | 6.24 | 0.909 | 1.000 | not significant |

## 6. Frequency scan, formal Tier 1 (confirmatory) and secondary diagnostics

| Role | Item | Statistic | Value |
|---|---|---|---|
| formal Tier 1 | frequency scan, L_max = 3 km | most likely cluster | PK 33-35 |
| formal Tier 1 | frequency scan, L_max = 3 km | LLR | 10.569 |
| formal Tier 1 | frequency scan, L_max = 3 km | crashes in cluster | 33 |
| formal Tier 1 | frequency scan, L_max = 3 km | p_adj | 0.0001 |
| formal Tier 1 | frequency scan, L_max = 3 km | Tier 1 | True |
| fatal-crash scan | 26 fatal crashes, L_max = 3 km | most likely cluster | PK 33-34 |
| fatal-crash scan | 26 fatal crashes, L_max = 3 km | p_adj | 0.043 |
| formal Tier 1 | frequency scan, L_max = 5 km | most likely cluster | PK 33-37 |
| formal Tier 1 | frequency scan, L_max = 5 km | LLR | 20.200 |
| formal Tier 1 | frequency scan, L_max = 5 km | crashes in cluster | 53 |
| formal Tier 1 | frequency scan, L_max = 5 km | p_adj | 0.0001 |
| formal Tier 1 | frequency scan, L_max = 5 km | Tier 1 | True |
| fatal-crash scan | 26 fatal crashes, L_max = 5 km | most likely cluster | PK 33-37 |
| fatal-crash scan | 26 fatal crashes, L_max = 5 km | p_adj | 0.024 |
| intact-OSS randomisation scan | 82 crashes, OSS intact, L_max = 5 km | most likely cluster | PK 33-35 |
| intact-OSS randomisation scan | 82 crashes, OSS intact, L_max = 5 km | z | 3.903 |
| intact-OSS randomisation scan | 82 crashes, OSS intact, L_max = 5 km | p_adj | 0.040 |
| PK 41 permutation | PK 41 | OSS | 107.000 |
| PK 41 permutation | PK 41 | OSS rank | 1 |
| PK 41 permutation | PK 41 | p_raw | 0.026 |
| PK 41 permutation | PK 41 | p_adj | 0.474 |

## 7. Multi-origin holdout (exploratory; bootstrap B = 2000)

The origins are nested (each calibration set contains the previous one) and the 2012 origin has only 3 test years (18 crashes): the intervals are wide and the origins are not independent replications.

| Origin | Budget | Method | Future OSS captured (%) | Future crashes captured (%) | Selected km |
|---|---|---|---|---|---|
| <= 2010 | 3 km | Raw frequency N1 | 38.3 [8.6, 64.8] | 36.1 [13.9, 50.0] | PK34 PK35 PK37 |
| <= 2010 | 3 km | Rate Ta1 | 38.3 [10.7, 65.0] | 36.1 [16.7, 50.0] | PK34 PK35 PK37 |
| <= 2010 | 3 km | Sliding window (frequency) | 31.0 [10.5, 64.9] | 27.8 [16.7, 47.2] | PK34 PK35 PK36 |
| <= 2010 | 3 km | OSS1 ranking | 50.6 [11.6, 71.1] | 33.3 [13.9, 50.0] | PK33 PK34 PK41 |
| <= 2010 | 3 km | HRRS (scan 3 km + OSS posts) | 31.0 [10.4, 66.1] | 27.8 [16.7, 47.2] | PK34 PK35 PK36 |
| <= 2010 | 4 km | Raw frequency N1 | 43.4 [16.0, 76.0] | 44.4 [25.0, 61.1] | PK34 PK35 PK36 PK37 |
| <= 2010 | 4 km | Rate Ta1 | 43.4 [16.6, 76.7] | 44.4 [25.0, 61.1] | PK34 PK35 PK36 PK37 |
| <= 2010 | 4 km | Sliding window (frequency) | 43.4 [20.7, 72.9] | 44.4 [25.0, 61.1] | PK34 PK35 PK36 PK37 |
| <= 2010 | 4 km | OSS1 ranking | 64.6 [19.6, 79.9] | 44.4 [22.2, 61.1] | PK33 PK34 PK35 PK41 |
| <= 2010 | 4 km | HRRS (scan 3 km + OSS posts) | 49.4 [20.2, 79.3] | 38.9 [22.2, 61.1] | PK33 PK34 PK35 PK36 |
| <= 2010 | 5 km | Raw frequency N1 | 44.3 [24.1, 83.5] | 50.0 [33.3, 69.4] | PK27 PK34 PK35 PK36 PK37 |
| <= 2010 | 5 km | Rate Ta1 | 61.7 [23.7, 86.5] | 55.6 [33.3, 72.2] | PK33 PK34 PK35 PK36 PK37 |
| <= 2010 | 5 km | Sliding window (frequency) | 61.7 [29.4, 85.2] | 55.6 [36.1, 72.2] | PK33 PK34 PK35 PK36 PK37 |
| <= 2010 | 5 km | OSS1 ranking | 65.5 [28.1, 87.3] | 50.0 [30.6, 69.4] | PK27 PK33 PK34 PK35 PK41 |
| <= 2010 | 5 km | HRRS (scan 3 km + OSS posts) | 69.6 [28.5, 86.6] | 52.8 [30.6, 69.4] | PK33 PK34 PK35 PK36 PK41 |
| <= 2011 | 3 km | Raw frequency N1 | 30.3 [4.5, 64.5] | 34.6 [11.5, 53.8] | PK34 PK35 PK37 |
| <= 2011 | 3 km | Rate Ta1 | 30.3 [5.6, 65.3] | 34.6 [11.5, 53.8] | PK34 PK35 PK37 |
| <= 2011 | 3 km | Sliding window (frequency) | 22.3 [4.2, 62.5] | 26.9 [11.5, 46.2] | PK34 PK35 PK36 |
| <= 2011 | 3 km | OSS1 ranking | 45.0 [6.3, 72.1] | 30.8 [11.5, 50.0] | PK33 PK35 PK41 |
| <= 2011 | 3 km | HRRS (scan 3 km + OSS posts) | 37.1 [4.3, 65.8] | 26.9 [11.5, 50.0] | PK34 PK35 PK41 |
| <= 2011 | 4 km | Raw frequency N1 | 36.7 [11.0, 77.9] | 46.2 [23.1, 65.4] | PK34 PK35 PK36 PK37 |
| <= 2011 | 4 km | Rate Ta1 | 51.4 [12.3, 78.6] | 46.2 [23.1, 65.4] | PK34 PK35 PK37 PK41 |
| <= 2011 | 4 km | Sliding window (frequency) | 36.7 [13.8, 70.7] | 46.2 [26.9, 65.4] | PK34 PK35 PK36 PK37 |
| <= 2011 | 4 km | OSS1 ranking | 60.2 [14.0, 81.7] | 42.3 [19.2, 61.5] | PK33 PK34 PK35 PK41 |
| <= 2011 | 4 km | HRRS (scan 3 km + OSS posts) | 60.2 [14.7, 80.4] | 42.3 [19.2, 61.5] | PK33 PK34 PK35 PK41 |
| <= 2011 | 5 km | Raw frequency N1 | 57.8 [19.6, 86.3] | 57.7 [30.8, 76.9] | PK34 PK35 PK36 PK37 PK41 |
| <= 2011 | 5 km | Rate Ta1 | 57.8 [19.6, 87.3] | 57.7 [30.8, 76.9] | PK34 PK35 PK36 PK37 PK41 |
| <= 2011 | 5 km | Sliding window (frequency) | 59.8 [22.5, 87.7] | 61.5 [34.6, 76.9] | PK33 PK34 PK35 PK36 PK37 |
| <= 2011 | 5 km | OSS1 ranking | 74.5 [24.1, 90.1] | 61.5 [26.9, 73.1] | PK33 PK34 PK35 PK37 PK41 |
| <= 2011 | 5 km | HRRS (scan 3 km + OSS posts) | 74.5 [24.1, 88.7] | 61.5 [30.8, 73.2] | PK33 PK34 PK35 PK37 PK41 |
| <= 2012 | 3 km | Raw frequency N1 | 21.8 [1.7, 67.7] | 33.3 [5.6, 55.6] | PK34 PK35 PK37 |
| <= 2012 | 3 km | Rate Ta1 | 21.8 [2.2, 73.0] | 33.3 [5.6, 55.6] | PK34 PK35 PK37 |
| <= 2012 | 3 km | Sliding window (frequency) | 13.5 [1.6, 50.0] | 22.2 [5.6, 50.0] | PK33 PK34 PK35 |
| <= 2012 | 3 km | OSS1 ranking | 13.5 [1.8, 78.0] | 22.2 [5.6, 55.6] | PK33 PK34 PK35 |
| <= 2012 | 3 km | HRRS (scan 3 km + OSS posts) | 13.5 [1.6, 67.1] | 22.2 [5.6, 55.6] | PK33 PK34 PK35 |
| <= 2012 | 4 km | Raw frequency N1 | 30.1 [5.7, 81.5] | 44.4 [16.7, 66.7] | PK33 PK34 PK35 PK37 |
| <= 2012 | 4 km | Rate Ta1 | 30.1 [6.8, 85.2] | 44.4 [16.7, 66.8] | PK33 PK34 PK35 PK37 |
| <= 2012 | 4 km | Sliding window (frequency) | 33.8 [7.6, 74.3] | 50.0 [16.7, 72.2] | PK34 PK35 PK36 PK37 |
| <= 2012 | 4 km | OSS1 ranking | 53.4 [5.3, 85.5] | 38.9 [11.1, 66.7] | PK33 PK34 PK35 PK41 |
| <= 2012 | 4 km | HRRS (scan 3 km + OSS posts) | 53.4 [5.0, 83.1] | 38.9 [11.1, 66.7] | PK33 PK34 PK35 PK41 |
| <= 2012 | 5 km | Raw frequency N1 | 31.6 [11.7, 92.4] | 50.0 [27.8, 77.8] | PK27 PK33 PK34 PK35 PK37 |
| <= 2012 | 5 km | Rate Ta1 | 69.9 [11.7, 94.2] | 61.1 [27.8, 83.3] | PK33 PK34 PK35 PK37 PK41 |
| <= 2012 | 5 km | Sliding window (frequency) | 42.1 [15.6, 90.2] | 61.1 [38.9, 83.3] | PK33 PK34 PK35 PK36 PK37 |
| <= 2012 | 5 km | OSS1 ranking | 69.9 [10.0, 93.9] | 61.1 [16.7, 77.8] | PK33 PK34 PK35 PK37 PK41 |
| <= 2012 | 5 km | HRRS (scan 3 km + OSS posts) | 69.9 [10.1, 93.9] | 61.1 [16.7, 77.8] | PK33 PK34 PK35 PK37 PK41 |

Paired differences, HRRS minus comparator (future OSS captured, percentage points):

| Origin | Budget | Comparator | Difference [95 % bootstrap] |
|---|---|---|---|
| <= 2010 | 3 km | Raw frequency N1 | -7.3 [-23.6, 31.7] |
| <= 2010 | 3 km | Rate Ta1 | -7.3 [-25.0, 31.4] |
| <= 2010 | 3 km | Sliding window (frequency) | 0.0 [-22.2, 26.9] |
| <= 2010 | 3 km | OSS1 ranking | -19.6 [-44.2, 27.3] |
| <= 2010 | 4 km | Raw frequency N1 | 6.0 [-22.1, 41.4] |
| <= 2010 | 4 km | Rate Ta1 | 6.0 [-22.8, 40.4] |
| <= 2010 | 4 km | Sliding window (frequency) | 6.0 [-24.2, 42.6] |
| <= 2010 | 4 km | OSS1 ranking | -15.2 [-30.9, 25.5] |
| <= 2010 | 5 km | Raw frequency N1 | 25.3 [-23.6, 42.9] |
| <= 2010 | 5 km | Rate Ta1 | 7.9 [-23.5, 42.8] |
| <= 2010 | 5 km | Sliding window (frequency) | 7.9 [-29.7, 38.6] |
| <= 2010 | 5 km | OSS1 ranking | 4.1 [-21.4, 21.3] |
| <= 2011 | 3 km | Raw frequency N1 | 6.8 [-31.8, 37.2] |
| <= 2011 | 3 km | Rate Ta1 | 6.8 [-33.9, 36.5] |
| <= 2011 | 3 km | Sliding window (frequency) | 14.7 [-26.8, 38.9] |
| <= 2011 | 3 km | OSS1 ranking | -8.0 [-51.9, 27.5] |
| <= 2011 | 4 km | Raw frequency N1 | 23.5 [-28.4, 46.2] |
| <= 2011 | 4 km | Rate Ta1 | 8.8 [-30.4, 45.5] |
| <= 2011 | 4 km | Sliding window (frequency) | 23.5 [-29.5, 50.6] |
| <= 2011 | 4 km | OSS1 ranking | 0.0 [-38.1, 22.3] |
| <= 2011 | 5 km | Raw frequency N1 | 16.7 [-27.8, 47.6] |
| <= 2011 | 5 km | Rate Ta1 | 16.7 [-29.3, 46.6] |
| <= 2011 | 5 km | Sliding window (frequency) | 14.7 [-40.6, 45.5] |
| <= 2011 | 5 km | OSS1 ranking | 0.0 [-28.8, 16.9] |
| <= 2012 | 3 km | Raw frequency N1 | -8.3 [-44.1, 41.9] |
| <= 2012 | 3 km | Rate Ta1 | -8.3 [-55.2, 39.5] |
| <= 2012 | 3 km | Sliding window (frequency) | 0.0 [-19.5, 51.6] |
| <= 2012 | 3 km | OSS1 ranking | 0.0 [-62.5, 23.3] |
| <= 2012 | 4 km | Raw frequency N1 | 23.3 [-42.0, 60.7] |
| <= 2012 | 4 km | Rate Ta1 | 23.3 [-48.4, 57.9] |
| <= 2012 | 4 km | Sliding window (frequency) | 19.5 [-44.5, 64.4] |
| <= 2012 | 4 km | OSS1 ranking | 0.0 [-46.5, 23.7] |
| <= 2012 | 5 km | Raw frequency N1 | 38.3 [-41.6, 62.0] |
| <= 2012 | 5 km | Rate Ta1 | 0.0 [-49.4, 59.1] |
| <= 2012 | 5 km | Sliding window (frequency) | 27.8 [-49.3, 63.6] |
| <= 2012 | 5 km | OSS1 ranking | 0.0 [-34.8, 21.5] |

## 8. Non-stationarity (exploratory)

| Zone | Variable | Analysis | Statistic | Value |
|---|---|---|---|---|
| corridor PK 27-42 | crashes | quasi-Poisson trend | annual IRR | 0.882 |
| corridor PK 27-42 | crashes | quasi-Poisson trend | IRR 95% low | 0.795 |
| corridor PK 27-42 | crashes | quasi-Poisson trend | IRR 95% high | 0.979 |
| corridor PK 27-42 | crashes | quasi-Poisson trend | p (t, df = 7) | 0.025 |
| corridor PK 27-42 | crashes | quasi-Poisson trend | phi_hat | 0.611 |
| corridor PK 27-42 | crashes | quasi-Poisson trend | phi used | 1.000 |
| corridor PK 27-42 | crashes | annual series | 2007..2015 | 15 14 7 10 10 8 9 3 6 |
| corridor PK 27-42 | OSS | quasi-Poisson trend | annual IRR | 0.960 |
| corridor PK 27-42 | OSS | quasi-Poisson trend | IRR 95% low | 0.804 |
| corridor PK 27-42 | OSS | quasi-Poisson trend | IRR 95% high | 1.148 |
| corridor PK 27-42 | OSS | quasi-Poisson trend | p (t, df = 7) | 0.608 |
| corridor PK 27-42 | OSS | quasi-Poisson trend | phi_hat | 20.681 |
| corridor PK 27-42 | OSS | quasi-Poisson trend | phi used | 20.681 |
| corridor PK 27-42 | OSS | annual series | 2007..2015 | 64 105 12 53 65 118 43 64 26 |
| corridor PK 27-42 | crashes | rate ratio 2012-2015 / 2007-2011 | crashes 2007-2011 | 56 |
| corridor PK 27-42 | crashes | rate ratio 2012-2015 / 2007-2011 | crashes 2012-2015 | 26 |
| corridor PK 27-42 | crashes | rate ratio 2012-2015 / 2007-2011 | RR | 0.580 |
| corridor PK 27-42 | crashes | rate ratio 2012-2015 / 2007-2011 | RR 95% low (exact) | 0.350 |
| corridor PK 27-42 | crashes | rate ratio 2012-2015 / 2007-2011 | RR 95% high (exact) | 0.940 |
| corridor PK 27-42 | OSS | rate ratio 2012-2015 / 2007-2011 | OSS 2007-2011 | 299.000 |
| corridor PK 27-42 | OSS | rate ratio 2012-2015 / 2007-2011 | OSS 2012-2015 | 251.000 |
| corridor PK 27-42 | OSS | rate ratio 2012-2015 / 2007-2011 | RR | 1.049 |
| corridor PK 27-42 | OSS | rate ratio 2012-2015 / 2007-2011 | RR 95% low (crash bootstrap) | 0.562 |
| corridor PK 27-42 | OSS | rate ratio 2012-2015 / 2007-2011 | RR 95% high (crash bootstrap) | 1.814 |
| PK 33-35 | crashes | quasi-Poisson trend | annual IRR | 0.800 |
| PK 33-35 | crashes | quasi-Poisson trend | IRR 95% low | 0.671 |
| PK 33-35 | crashes | quasi-Poisson trend | IRR 95% high | 0.954 |
| PK 33-35 | crashes | quasi-Poisson trend | p (t, df = 7) | 0.020 |
| PK 33-35 | crashes | quasi-Poisson trend | phi_hat | 0.442 |
| PK 33-35 | crashes | quasi-Poisson trend | phi used | 1.000 |
| PK 33-35 | crashes | annual series | 2007..2015 | 8 6 4 4 3 4 2 0 2 |
| PK 33-35 | OSS | quasi-Poisson trend | annual IRR | 0.894 |
| PK 33-35 | OSS | quasi-Poisson trend | IRR 95% low | 0.656 |
| PK 33-35 | OSS | quasi-Poisson trend | IRR 95% high | 1.219 |
| PK 33-35 | OSS | quasi-Poisson trend | p (t, df = 7) | 0.420 |
| PK 33-35 | OSS | quasi-Poisson trend | phi_hat | 27.521 |
| PK 33-35 | OSS | quasi-Poisson trend | phi used | 27.521 |
| PK 33-35 | OSS | annual series | 2007..2015 | 42 40 7 24 42 80 6 0 12 |
| PK 33-35 | crashes | rate ratio 2012-2015 / 2007-2011 | crashes 2007-2011 | 25 |
| PK 33-35 | crashes | rate ratio 2012-2015 / 2007-2011 | crashes 2012-2015 | 8 |
| PK 33-35 | crashes | rate ratio 2012-2015 / 2007-2011 | RR | 0.400 |
| PK 33-35 | crashes | rate ratio 2012-2015 / 2007-2011 | RR 95% low (exact) | 0.156 |
| PK 33-35 | crashes | rate ratio 2012-2015 / 2007-2011 | RR 95% high (exact) | 0.915 |
| PK 33-35 | OSS | rate ratio 2012-2015 / 2007-2011 | OSS 2007-2011 | 155.000 |
| PK 33-35 | OSS | rate ratio 2012-2015 / 2007-2011 | OSS 2012-2015 | 98.000 |
| PK 33-35 | OSS | rate ratio 2012-2015 / 2007-2011 | RR | 0.790 |
| PK 33-35 | OSS | rate ratio 2012-2015 / 2007-2011 | RR 95% low (crash bootstrap) | 0.253 |
| PK 33-35 | OSS | rate ratio 2012-2015 / 2007-2011 | RR 95% high (crash bootstrap) | 1.775 |
