# Phase 0, step 4 — raw errors

*2026-12-24 · Lucida. Plan sha16 `387d4805e0ae9ef2`. Receipt: `data/forecasts/phase0/raw_errors.json`.*

Night minimum of 2 m temperature, °F. **Error = forecast − observed** (negative = forecast too cold).
Observed = the 5-minute minimum. Eligible nights, Zephyr apart, **2025–26 sealed and left out**; Nov–Mar is the primary season, Apr–Oct secondary; 1 Nov–20 Dec 2026 is *seen*.

## 1. Headline — paired night-minimum error (eligible, non-Zephyr, 2025–26 excluded)

| arm | model | n | bias °F | MAE °F | n Nov–Mar | bias | MAE | n Apr–Oct | bias | MAE |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | ncep_hrrr_conus | 2375 | -2.26 | 2.62 | 835 | -3.83 | 4.12 | 1540 | -1.41 | 1.81 |
| A | ncep_nbm_conus | 635 | -1.72 | 2.06 | 191 | -3.54 | 3.69 | 444 | -0.94 | 1.35 |
| A | ncep_gfs_global | 1771 | 1.84 | 2.01 | 566 | 1.69 | 2.03 | 1205 | 1.92 | 2.00 |
| A | ecmwf_ifs | 2375 | -1.69 | 2.23 | 835 | -3.51 | 3.77 | 1540 | -0.70 | 1.39 |
| A | ecmwf_ifs025 | 889 | -2.13 | 2.49 | 250 | -4.25 | 4.49 | 639 | -1.30 | 1.71 |
| A | ncep_rrfs_conus | 84 | -3.19 | 4.03 | 50 | -4.15 | 4.71 | 34 | -1.79 | 3.03 |
| B | ncep_hrrr_conus | 260 | -2.78 | 3.01 | 50 | -3.51 | 3.76 | 210 | -2.60 | 2.83 |
| B | ncep_nbm_conus | 260 | -1.68 | 2.16 | 50 | -4.46 | 4.62 | 210 | -1.02 | 1.57 |
| B | ncep_gfs_global | 258 | 2.29 | 2.38 | 49 | 2.69 | 2.84 | 209 | 2.20 | 2.28 |
| B | ecmwf_ifs | 848 | -1.40 | 2.08 | 209 | -3.42 | 3.82 | 639 | -0.74 | 1.51 |
| B | ecmwf_ifs025 | 260 | -2.69 | 2.93 | 50 | -6.29 | 6.44 | 210 | -1.83 | 2.10 |
| B | ncep_rrfs_conus | 82 | -3.12 | 3.85 | 50 | -3.65 | 4.26 | 32 | -2.27 | 3.21 |

## 2. By era (primary, both seasons)

### Arm A

| model | wu_kcalajol6 | ambient_rest | ambient_live |
|---|---|---|---|
| ncep_hrrr_conus | 366 · -2.12 / 2.54 | 1842 · -2.23 / 2.59 | 167 · -2.92 / 3.12 |
| ncep_nbm_conus | — | 468 · -1.72 / 2.00 | 167 · -1.73 / 2.22 |
| ncep_gfs_global | — | 1604 · 1.79 / 1.96 | 167 · 2.38 / 2.48 |
| ecmwf_ifs | 366 · -1.63 / 2.14 | 1842 · -1.65 / 2.21 | 167 · -2.22 / 2.59 |
| ecmwf_ifs025 | — | 722 · -1.90 / 2.28 | 167 · -3.12 / 3.40 |
| ncep_rrfs_conus | — | — | 84 · -3.19 / 4.03 |

### Arm B

| model | wu_kcalajol6 | ambient_rest | ambient_live |
|---|---|---|---|
| ncep_hrrr_conus | — | 93 · -2.49 / 2.72 | 167 · -2.94 / 3.17 |
| ncep_nbm_conus | — | 93 · -1.40 / 1.67 | 167 · -1.84 / 2.43 |
| ncep_gfs_global | — | 92 · 1.53 / 1.61 | 166 · 2.71 / 2.81 |
| ecmwf_ifs | — | 681 · -1.19 / 1.95 | 167 · -2.24 / 2.63 |
| ecmwf_ifs025 | — | 93 · -1.73 / 1.92 | 167 · -3.22 / 3.50 |
| ncep_rrfs_conus | — | — | 82 · -3.12 / 3.85 |

Cells: n · bias / MAE (an em dash = no eligible nights in that era for that model).

## 3. By month — bias °F (n)

### Arm A

| model | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ncep_hrrr_conus | -4.03 (147) | -3.90 (162) | -2.43 (183) | -2.07 (214) | -1.13 (218) | -0.59 (213) | -0.71 (234) | -1.18 (237) | -1.50 (215) | -2.82 (209) | -4.47 (178) | -4.46 (165) |
| ncep_nbm_conus | -4.61 (31) | -2.31 (28) | -1.80 (31) | -2.26 (59) | -1.43 (61) | -0.41 (60) | 0.12 (61) | -0.09 (61) | -0.62 (55) | -1.62 (87) | -3.89 (58) | -4.37 (43) |
| ncep_gfs_global | 1.36 (100) | 1.41 (103) | 1.46 (126) | 1.57 (171) | 1.24 (162) | 1.51 (173) | 1.67 (181) | 2.35 (181) | 2.16 (167) | 2.89 (170) | 2.28 (125) | 1.83 (112) |
| ecmwf_ifs | -3.71 (147) | -3.79 (162) | -2.33 (183) | -1.61 (214) | -0.64 (218) | -0.20 (213) | 0.19 (234) | -0.08 (237) | -0.74 (215) | -2.00 (209) | -3.87 (178) | -3.98 (165) |
| ecmwf_ifs025 | -5.14 (31) | -2.93 (56) | -2.17 (62) | -2.20 (89) | -0.65 (92) | -0.69 (90) | -0.85 (92) | -0.87 (93) | -1.23 (90) | -2.60 (93) | -6.08 (58) | -5.88 (43) |
| ncep_rrfs_conus | — | — | — | — | — | — | — | — | -0.89 (6) | -1.98 (28) | -3.65 (30) | -4.89 (20) |

### Arm B

| model | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ncep_hrrr_conus | — | — | — | -4.29 (28) | -2.09 (30) | -1.51 (30) | -1.76 (30) | -2.48 (31) | -2.77 (30) | -3.43 (31) | -3.10 (30) | -4.12 (20) |
| ncep_nbm_conus | — | — | — | -2.26 (28) | -1.78 (30) | -0.49 (30) | 0.40 (30) | -0.06 (31) | -0.98 (30) | -2.06 (31) | -3.43 (30) | -6.01 (20) |
| ncep_gfs_global | — | — | — | 2.28 (28) | 1.28 (30) | 1.08 (29) | 2.46 (30) | 2.84 (31) | 2.06 (30) | 3.30 (31) | 3.12 (30) | 2.02 (19) |
| ecmwf_ifs | -3.40 (31) | -1.64 (28) | -2.04 (49) | -1.85 (89) | -0.59 (92) | -0.35 (90) | -0.07 (92) | -0.07 (93) | -0.59 (90) | -1.67 (93) | -4.58 (58) | -4.61 (43) |
| ecmwf_ifs025 | — | — | — | -1.64 (28) | -1.42 (30) | -2.17 (30) | -1.36 (30) | -1.03 (31) | -2.15 (30) | -3.00 (31) | -5.79 (30) | -7.04 (20) |
| ncep_rrfs_conus | — | — | — | — | — | — | — | — | -1.44 (5) | -2.43 (27) | -2.96 (30) | -4.70 (20) |

## 4. Arm A — hourly bias through the night (mean error °F, by hour offset from 18:00 local)

| model | 18 | 19 | 20 | 21 | 22 | 23 | 00 | 01 | 02 | 03 | 04 | 05 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ncep_hrrr_conus | -1.14 | -1.34 | -1.23 | -1.33 | -1.52 | -1.78 | -2.03 | -2.16 | -2.25 | -2.29 | -2.16 | -1.98 |
| ncep_nbm_conus | -0.67 | -1.12 | -1.27 | -1.53 | -1.78 | -1.90 | -1.93 | -2.10 | -2.26 | -2.42 | -2.42 | -2.37 |
| ncep_gfs_global | 1.98 | 1.88 | 2.20 | 2.23 | 2.13 | 1.91 | 1.78 | 1.66 | 1.52 | 1.45 | 1.39 | 1.22 |
| ecmwf_ifs | -0.40 | -0.69 | -0.58 | -0.66 | -0.85 | -1.14 | -1.32 | -1.52 | -1.71 | -1.84 | -1.86 | -1.79 |
| ecmwf_ifs025 | -0.05 | -0.31 | -0.18 | -0.54 | -0.91 | -1.26 | -1.59 | -1.77 | -2.02 | -2.36 | -2.64 | -2.68 |
| ncep_rrfs_conus | -1.24 | -1.51 | -1.97 | -2.23 | -2.38 | -2.43 | -2.79 | -2.73 | -2.97 | -3.29 | -3.35 | -3.92 |

Hours are the night's own hours 18:00 → 05:00 local. Observed at each hour = the station sample nearest the UTC hour (within one era cadence), the same series that gives `min_modelhour_f`. Hour 12 (05:00, 13th hour) occurs only on the 13-hour autumn nights (n=3).

## 5. Diagnostic — the minimum at the model's own hours

| model | A n | A bias | A MAE | B n | B bias | B MAE |
|---|---:|---:|---:|---:|---:|---:|
| ncep_hrrr_conus | 2340 | -2.55 | 2.79 | 260 | -3.06 | 3.24 |
| ncep_nbm_conus | 634 | -2.01 | 2.25 | 260 | -1.96 | 2.36 |
| ncep_gfs_global | 1757 | 1.55 | 1.78 | 258 | 2.01 | 2.16 |
| ecmwf_ifs | 2340 | -1.97 | 2.39 | 847 | -1.67 | 2.22 |
| ecmwf_ifs025 | 888 | -2.40 | 2.68 | 260 | -2.97 | 3.16 |
| ncep_rrfs_conus | 84 | -3.64 | 4.36 | 82 | -3.57 | 4.22 |

Only nights where `model_hours_missing` = 0 can carry the diagnostic (n is smaller than the primary). It is a diagnostic only — the primary stays the 5-minute minimum.

## 6. Zephyr (report apart, never in the primary)

| model | A n | A bias | A MAE |
|---|---:|---:|---:|
| ncep_hrrr_conus | 231 | -1.92 | 2.25 |
| ncep_nbm_conus | 0 | — | — |
| ncep_gfs_global | 0 | — | — |
| ecmwf_ifs | 535 | -1.65 | 2.32 |
| ecmwf_ifs025 | 0 | — | — |
| ncep_rrfs_conus | 0 | — | — |

## 7. Counts of paired nights per winter (eligible non-Zephyr)

| winter | eligible | ncep_hrrr_conus | ncep_nbm_conus | ncep_gfs_global | ecmwf_ifs | ecmwf_ifs025 | ncep_rrfs_conus |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2018-19 | 83 | 83 / 0 | 0 / 0 | 0 / 0 | 83 / 0 | 0 / 0 | 0 / 0 |
| 2019-20 | 98 | 98 / 0 | 0 / 0 | 0 / 0 | 98 / 0 | 0 / 0 | 0 / 0 |
| 2020-21 | 93 | 93 / 0 | 0 / 0 | 5 / 0 | 93 / 0 | 0 / 0 | 0 / 0 |
| 2021-22 | 109 | 109 / 0 | 0 / 0 | 109 / 0 | 109 / 0 | 0 / 0 | 0 / 0 |
| 2022-23 | 113 | 113 / 0 | 0 / 0 | 113 / 0 | 113 / 0 | 0 / 0 | 0 / 0 |
| 2023-24 | 148 | 148 / 0 | 0 / 0 | 148 / 0 | 148 / 18 | 59 / 0 | 0 / 0 |
| 2024-25 | 141 | 141 / 0 | 141 / 0 | 141 / 0 | 141 / 141 | 141 / 0 | 0 / 0 |
| 2026-27 | 50 | 50 / 50 | 50 / 50 | 50 / 49 | 50 / 50 | 50 / 50 | 50 / 50 |

Cells: Arm A paired / Arm B paired. 2017–18 (Zephyr, 150 nights) is out of the primary (apart); 2025–26 (147 eligible) is sealed and not shown.

## 8. Arm B — the lead at 06:00 local

| model | lead median (h) | min | max | n |
|---|---:|---:|---:|---:|
| ncep_hrrr_conus | 16.0 | 16.0 | 19.0 | 263 |
| ncep_nbm_conus | 16.0 | 14.0 | 19.0 | 263 |
| ncep_gfs_global | 19.0 | 19.0 | 26.0 | 263 |
| ecmwf_ifs | 25.0 | 19.0 | 26.0 | 1012 |
| ecmwf_ifs025 | 25.0 | 25.0 | 31.0 | 263 |
| ncep_rrfs_conus | 26.0 | 25.0 | 55.0 | 82 |

Lead = run init → 06:00 local. After the 24 Dec PDT re-pick the PDT nights run on earlier cycles: IFS 12Z E (25 h) vs PST 18Z E (20 h); NBM 21Z E (16 h) vs PST 00Z E+1 (14 h). min/max span both, plus the fallback runs (an earlier cycle is a longer lead).

## Files

- `data/forecasts/phase0/raw_errors.json` — this report's numbers (sha256 in `manifest.json`'s companion file; hashed below).
- Script: `Dashboard/Forecast/phase0/raw_errors.py`.
