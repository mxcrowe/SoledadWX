# Phase 0, step 5 — the single scoring pass

*Freeze sha16 `75084a985fa4f728` (v2, 24 Dec 2026) · plan sha16 `387d4805e0ae9ef2` · script sha256 `de443b38f2298c42…` · generated 2026-12-24T18:24:28Z*

The holdout is Nov 2025 – Mar 2026, scored once. The rivals, k = 15, the now-error fraction ½ and the three class rules are the freeze's, fixed before the holdout was opened. **Arm A describes; Arm B ranks; only ECMWF IFS HRES can rank.** Michael's bar is shown for reference only.

## The holdout, and the nights in it

| model | arm | common nights | excluded (complete hours / run / f18) |
|---|---|---:|---|
| ncep_hrrr_conus | A | 147 | of 147: incomplete 0, no run 0, no f18 0 |
| ncep_nbm_conus | A | 147 | of 147: incomplete 0, no run 0, no f18 0 |
| ncep_gfs_global | A | 147 | of 147: incomplete 0, no run 0, no f18 0 |
| ecmwf_ifs | A | 147 | of 147: incomplete 0, no run 0, no f18 0 |
| ecmwf_ifs025 | A | 147 | of 147: incomplete 0, no run 0, no f18 0 |
| ncep_rrfs_conus | A | — | no common holdout nights |
| ncep_hrrr_conus | B | — | no winter training nights in Arm B |
| ncep_nbm_conus | B | — | no winter training nights in Arm B |
| ncep_gfs_global | B | — | no winter training nights in Arm B |
| ecmwf_ifs | B | 147 | of 147: incomplete 0, no run 0, no f18 0 |
| ecmwf_ifs025 | B | — | no winter training nights in Arm B |
| ncep_rrfs_conus | B | — | no winter training nights in Arm B |

## Training medians (fixed on the training nights alone)

| model | arm | n | winters | pooled median | monthly 11/12/1/2/3 | offshore | marine | frontal |
|---|---|---:|---|---:|---|---:|---:|---:|
| ncep_hrrr_conus | A | 785 | 7 | -3.42 | 148/145/147/162/183 | 8 / -8.99 | 314 / -3.06 | 75 / -0.54 |
| ncep_nbm_conus | A | 141 | 1 | -3.24 | 28/23/31/28/31 | 2 / -9.27 | 56 / -1.96 | 9 / -1.06 |
| ncep_gfs_global | A | 516 | 5 | 1.62 | 95/92/100/103/126 | 6 / -1.89 | 187 / 1.62 | 45 / 1.30 |
| ecmwf_ifs | A | 785 | 7 | -2.70 | 148/145/147/162/183 | 8 / -8.54 | 314 / -2.38 | 75 / -0.72 |
| ecmwf_ifs025 | A | 200 | 2 | -3.24 | 28/23/31/56/62 | 3 / -2.34 | 77 / -2.70 | 16 / -0.56 |
| ecmwf_ifs | B | 159 | 2 | -3.02 | 28/23/31/28/49 | 3 / -3.96 | 58 / -1.80 | 13 / -1.98 |

## The holdout — every rival, every model

Numbers are °F. Bias = mean(forecast − observed). MAE = mean |error|. Δ vs raw is mean(|raw| − |rival|) on the same nights (positive = rival better), with a 95 % interval resampling whole calendar weeks; the sign line counts two-week blocks positive/negative.

### A — describes

| model | rival | n | bias | MAE | Δ vs raw [95% CI] | 2-wk +/− |
|---|---|---:|---:|---:|---|---|
| ncep_hrrr_conus | raw | 147 | -4.19 | 4.58 | — | — |
| ncep_hrrr_conus | pooled | 147 | -0.77 | 3.32 | +1.27 [+0.52, +1.97] | 8/4 |
| ncep_hrrr_conus | monthly | 147 | -0.65 | 3.46 | +1.12 [+0.33, +1.87] | 7/5 |
| ncep_hrrr_conus | offshore | 147 | -0.73 | 3.28 | +1.31 [+0.54, +2.04] | 8/4 |
| ncep_hrrr_conus | marine | 147 | -0.89 | 3.27 | +1.31 [+0.58, +2.00] | 8/4 |
| ncep_hrrr_conus | frontal | 147 | -0.89 | 3.30 | +1.28 [+0.56, +1.97] | 10/2 |
| ncep_nbm_conus | raw | 147 | -3.47 | 3.74 | — | — |
| ncep_nbm_conus | pooled | 147 | -0.23 | 2.60 | +1.14 [+0.49, +1.74] | 8/4 |
| ncep_nbm_conus | monthly | 147 | -0.10 | 2.74 | +1.00 [+0.17, +1.77] | 9/3 |
| ncep_nbm_conus | offshore | 147 | -0.22 | 2.59 | +1.15 [+0.50, +1.76] | 8/4 |
| ncep_nbm_conus | marine | 147 | -0.57 | 2.44 | +1.30 [+0.70, +1.86] | 10/2 |
| ncep_nbm_conus | frontal | 147 | -0.27 | 2.58 | +1.16 [+0.53, +1.75] | 9/3 |
| ncep_gfs_global | raw | 147 | 2.09 | 2.44 | — | — |
| ncep_gfs_global | pooled | 147 | 0.47 | 1.59 | +0.85 [+0.64, +1.06] | 11/0 |
| ncep_gfs_global | monthly | 147 | 0.49 | 1.64 | +0.80 [+0.59, +1.00] | 11/1 |
| ncep_gfs_global | offshore | 147 | 0.49 | 1.57 | +0.87 [+0.67, +1.07] | 11/0 |
| ncep_gfs_global | marine | 147 | 0.47 | 1.59 | +0.85 [+0.64, +1.06] | 11/0 |
| ncep_gfs_global | frontal | 147 | 0.48 | 1.59 | +0.85 [+0.64, +1.06] | 11/0 |
| ecmwf_ifs | raw | 147 | -4.25 | 4.40 | — | — |
| ecmwf_ifs | pooled | 147 | -1.55 | 2.80 | +1.59 [+1.10, +2.02] | 11/1 |
| ecmwf_ifs | monthly | 147 | -1.53 | 2.76 | +1.63 [+1.12, +2.09] | 10/2 |
| ecmwf_ifs | offshore | 147 | -1.50 | 2.77 | +1.63 [+1.12, +2.07] | 11/1 |
| ecmwf_ifs | marine | 147 | -1.65 | 2.83 | +1.57 [+1.08, +1.99] | 11/1 |
| ecmwf_ifs | frontal | 147 | -1.62 | 2.78 | +1.61 [+1.15, +2.03] | 11/1 |
| ecmwf_ifs025 | raw | 147 | -5.34 | 5.55 | — | — |
| ecmwf_ifs025 | pooled | 147 | -2.10 | 3.68 | +1.88 [+1.31, +2.38] | 10/2 |
| ecmwf_ifs025 | monthly | 147 | -1.43 | 3.87 | +1.69 [+0.83, +2.49] | 10/1 |
| ecmwf_ifs025 | offshore | 147 | -2.11 | 3.68 | +1.87 [+1.30, +2.38] | 10/2 |
| ecmwf_ifs025 | marine | 147 | -2.26 | 3.67 | +1.89 [+1.32, +2.38] | 10/1 |
| ecmwf_ifs025 | frontal | 147 | -2.17 | 3.66 | +1.89 [+1.35, +2.38] | 11/1 |

### B — ranks

| model | rival | n | bias | MAE | Δ vs raw [95% CI] | 2-wk +/− |
|---|---|---:|---:|---:|---|---|
| ecmwf_ifs | raw | 147 | -3.95 | 4.20 | — | — |
| ecmwf_ifs | pooled | 147 | -0.93 | 2.82 | +1.38 [+0.82, +1.90] | 11/1 |
| ecmwf_ifs | monthly | 147 | -0.82 | 2.83 | +1.37 [+0.75, +1.94] | 11/1 |
| ecmwf_ifs | offshore | 147 | -0.92 | 2.81 | +1.39 [+0.82, +1.91] | 11/1 |
| ecmwf_ifs | marine | 147 | -1.26 | 2.86 | +1.33 [+0.79, +1.83] | 11/1 |
| ecmwf_ifs | frontal | 147 | -0.95 | 2.80 | +1.40 [+0.84, +1.91] | 11/1 |
| ecmwf_ifs | nowerror | 147 | -3.32 | 3.63 | +0.57 [+0.26, +0.85] | 9/3 |

## What the pass shows

Arm A (describes, not ranks) — raw MAE → pooled MAE, and how far the other interpretable splits move from pooled:
- ncep_hrrr_conus: raw 4.58 → pooled 3.32 (Δ +1.27); monthly 3.46, marine 3.27
- ncep_nbm_conus: raw 3.74 → pooled 2.60 (Δ +1.14); monthly 2.74, marine 2.44
- ncep_gfs_global: raw 2.44 → pooled 1.59 (Δ +0.85); monthly 1.64, marine 1.59
- ecmwf_ifs: raw 4.40 → pooled 2.80 (Δ +1.59); monthly 2.76, marine 2.83
- ecmwf_ifs025: raw 5.55 → pooled 3.68 (Δ +1.88); monthly 3.87, marine 3.67

Arm B (ranks; only ECMWF IFS HRES is estimable):
- ecmwf_ifs: raw 4.20; raw 4.20, pooled 2.82, monthly 2.83, offshore 2.81, marine 2.86, frontal 2.80, nowerror 3.63
  - offshore and frontal holdout classes (3 and 7 nights) are below 10 — reported, not interpreted.

## Against raw NBM (same nights)

| model | rival | n | rival MAE | NBM MAE | Δ [95% CI] | rel. lower | bar (ref.) |
|---|---|---:|---:|---:|---|---:|---|
| ncep_hrrr_conus | pooled | 147 | 3.32 | 3.74 | +0.42 [-0.15, +0.95] | 11.3% | no |
| ncep_hrrr_conus | monthly | 147 | 3.46 | 3.74 | +0.28 [-0.34, +0.83] | 7.5% | no |
| ncep_hrrr_conus | offshore | 147 | 3.28 | 3.74 | +0.46 [-0.13, +1.01] | 12.4% | no |
| ncep_hrrr_conus | marine | 147 | 3.27 | 3.74 | +0.47 [-0.09, +0.98] | 12.5% | no |
| ncep_hrrr_conus | frontal | 147 | 3.30 | 3.74 | +0.44 [-0.11, +0.94] | 11.8% | no |
| ncep_gfs_global | pooled | 147 | 1.59 | 3.74 | +2.15 [+1.39, +2.91] | 57.4% | meets |
| ncep_gfs_global | monthly | 147 | 1.64 | 3.74 | +2.10 [+1.34, +2.86] | 56.1% | meets |
| ncep_gfs_global | offshore | 147 | 1.57 | 3.74 | +2.17 [+1.41, +2.94] | 58.0% | meets |
| ncep_gfs_global | marine | 147 | 1.59 | 3.74 | +2.15 [+1.39, +2.91] | 57.4% | meets |
| ncep_gfs_global | frontal | 147 | 1.59 | 3.74 | +2.15 [+1.39, +2.91] | 57.5% | meets |
| ecmwf_ifs | pooled | 147 | 2.80 | 3.74 | +0.94 [+0.41, +1.45] | 25.1% | meets |
| ecmwf_ifs | monthly | 147 | 2.76 | 3.74 | +0.98 [+0.43, +1.51] | 26.1% | meets |
| ecmwf_ifs | offshore | 147 | 2.77 | 3.74 | +0.97 [+0.43, +1.51] | 26.0% | meets |
| ecmwf_ifs | marine | 147 | 2.83 | 3.74 | +0.91 [+0.38, +1.43] | 24.4% | meets |
| ecmwf_ifs | frontal | 147 | 2.78 | 3.74 | +0.96 [+0.46, +1.45] | 25.6% | meets |
| ecmwf_ifs025 | pooled | 147 | 3.68 | 3.74 | +0.07 [-0.49, +0.60] | 1.7% | no |
| ecmwf_ifs025 | monthly | 147 | 3.87 | 3.74 | -0.13 [-0.76, +0.46] | -3.3% | no |
| ecmwf_ifs025 | offshore | 147 | 3.68 | 3.74 | +0.06 [-0.49, +0.59] | 1.7% | no |
| ecmwf_ifs025 | marine | 147 | 3.67 | 3.74 | +0.08 [-0.49, +0.62] | 2.0% | no |
| ecmwf_ifs025 | frontal | 147 | 3.66 | 3.74 | +0.08 [-0.46, +0.60] | 2.1% | no |

Arm B vs raw NBM: not evaluable — no NBM holdout at decision lead (single runs begin 2026-04-02).

## Weather classes (training counts and medians)

| model | arm | training offshore | marine | frontal | mixed | holdout offshore | marine | frontal | mixed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ncep_hrrr_conus | A | 8 | 314 | 75 | 48 | 3 | 50 | 7 | 8 |
| ncep_nbm_conus | A | 2 | 56 | 9 | 3 | 3 | 50 | 7 | 8 |
| ncep_gfs_global | A | 6 | 187 | 45 | 29 | 3 | 50 | 7 | 8 |
| ecmwf_ifs | A | 8 | 314 | 75 | 48 | 3 | 50 | 7 | 8 |
| ecmwf_ifs025 | A | 3 | 77 | 16 | 9 | 3 | 50 | 7 | 8 |
| ecmwf_ifs | B | 3 | 58 | 13 | 4 | 3 | 50 | 7 | 8 |

Holdout class counts: offshore 3 and frontal 7 are below 10 — reported, not interpreted (freeze §3).

## Rolling-forward consistency (Arm A; a check, chooses nothing)

| model | winter W | n | raw MAE | pooled MAE | monthly MAE | pooled gain | monthly gain |
|---|---|---:|---:|---:|---:|---:|---:|
| ncep_hrrr_conus | 2020-21 | 93 | 3.41 | 2.61 | 2.55 | +0.80 | +0.86 |
| ncep_hrrr_conus | 2021-22 | 109 | 4.34 | 3.40 | 3.53 | +0.94 | +0.81 |
| ncep_hrrr_conus | 2022-23 | 113 | 3.74 | 2.43 | 2.51 | +1.31 | +1.23 |
| ncep_hrrr_conus | 2023-24 | 148 | 4.88 | 3.05 | 3.10 | +1.83 | +1.78 |
| ncep_hrrr_conus | 2024-25 | 141 | 4.58 | 3.02 | 2.96 | +1.56 | +1.61 |
| ncep_gfs_global | 2022-23 | 113 | 1.89 | 1.15 | 1.16 | +0.74 | +0.73 |
| ncep_gfs_global | 2023-24 | 148 | 1.75 | 1.16 | 1.11 | +0.59 | +0.64 |
| ncep_gfs_global | 2024-25 | 141 | 2.17 | 1.47 | 1.47 | +0.71 | +0.70 |
| ecmwf_ifs | 2020-21 | 93 | 2.72 | 2.17 | 2.14 | +0.55 | +0.58 |
| ecmwf_ifs | 2021-22 | 109 | 4.49 | 3.42 | 3.50 | +1.07 | +0.99 |
| ecmwf_ifs | 2022-23 | 113 | 3.33 | 2.71 | 2.69 | +0.61 | +0.63 |
| ecmwf_ifs | 2023-24 | 148 | 4.91 | 3.32 | 3.30 | +1.59 | +1.60 |
| ecmwf_ifs | 2024-25 | 141 | 3.79 | 2.78 | 2.80 | +1.01 | +0.99 |

## Notes

- Arm A describes; it never ranks candidates for the 18:00 decision.
- Arm B ranks; only ECMWF IFS HRES has winter training and a holdout at decision lead.
- Winter NBM at decision lead is unresolved: Arm B has no NBM holdout (single runs begin 2026-04-02).
- RRFS has no training winter and no holdout night in either arm: not estimable.
- MF bar: reference only (its real use is 5 Apr 2028).
- Spot dates: none of the nine falls in Nov 2025 - Mar 2026; no holdout night was removed.
- A class with fewer than 10 holdout nights is reported, not interpreted (offshore 3, frontal 7).
- Arm B vs raw NBM: not evaluable (no NBM holdout at decision lead; single runs begin 2026-04-02).
- Arm A vs raw NBM is shown on the same Arm A nights; Arm A describes only.
