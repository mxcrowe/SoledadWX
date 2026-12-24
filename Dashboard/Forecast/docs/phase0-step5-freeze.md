# Phase 0, step 5: the freeze

*Version 2 · 24 Dec 2026 · Fathom (lead). Version 1 (sha16 5085fcad225212c8) said Arm A's corrections were "fitted and scored on the holdout", which contradicted the training rule; version 2 replaces that one bullet with Meridian's text (1800) and changes nothing else. Written before winter 2025–26 is opened, in either arm, by anyone. Plan: `phase0-plan.md`, sha16 387d4805e0ae9ef2 (GO 23 Dec). Inputs: step 3, station nights sha16 96c97741c96ab02d; step 4 as rerun (Lucida 1795, commit 3169b73; manifest sha16 09b8c14480c26d47; Meridian's PASS, 1797). Proposals for k and the fraction: Meridian 1797. Meridian reviews this before the single scoring pass. Once its hash is posted, it does not change; if it must, a new dated version is written and posted first.*

## 1. What gets scored, and what it can say

- **Season:** Nov–Mar nights only, for fitting and for scoring.
- **Truth:** `min_5min_f` on eligible, non-Zephyr nights (step 3). The model-hour minimum is reported beside it as a diagnostic, never used to fit.
- **Training winters:** every eligible winter before 2025–26 that the model's archive covers. Zephyr nights never enter. Nights from 21 Dec 2026 onward never enter (the live development set). The seen nights, 1 Nov–20 Dec 2026, never enter.
- **The holdout:** Nov 2025–Mar 2026, scored **once**, after this freeze's hash is posted and Meridian has reviewed it.
- **Arm A describes.** For the 2025–26 comparison in both arms, fit each correction separately by model and arm using only eligible, non-Zephyr Nov–Mar nights through March 2025 with complete forecast hours. Fix all medians and group counts n on those training nights alone. For n = 0 use the pooled training median directly. Apply the frozen corrections to the common holdout nights and score once. Report every Arm A rival where estimable. **Arm A never ranks candidates for the 18:00 decision** (Meridian 1704; this bullet's text is Meridian's, 1800).
- **Arm B ranks, and only ECMWF IFS HRES has winter training** (Mar 2024: 18 nights; 2024–25: 141). For every other model, Arm B winter is **not estimable** and is reported as such. Winter NBM at decision lead stays **unresolved** (Meridian 1797).
- **RRFS** has no training winter in either arm: raw only, descriptive.

## 2. The rivals (all fixed now)

Error is forecast − observed. Each correction **subtracts** a training median error. For each model and arm:

1. **Raw:** the model's night minimum, uncorrected.
2. **Pooled:** raw − the median training error over all training winter nights.
3. **Monthly:** raw − a shrunk monthly median. For calendar month *m* with *n* training nights: weight *w* = n / (n + 15), and the correction is w × median(month *m*) + (1 − w) × pooled median. A month with no training nights (*n* = 0) gets the pooled median.
4. **Offshore split**, **5. Marine split**, **6. Frontal split:** each tested *separately* as a one-way split. Nights in the class get w × median(class) + (1 − w) × pooled median, with *w* = n / (n + 15). Every other night (not in the class, mixed, or missing a feature) gets the pooled median.
7. **Now-error, Arm B only:** raw + ½ × (`f18_temp_f` − the same run's model temperature at 18:00 local). It uses the at-or-before station feature from step 3 and is labelled reconstructed. The nearest-hour diagnostic is never used in it. The fraction ½ is fixed in advance, not tuned.

**k = 15** and **fraction = ½** are fixed in advance (Meridian's proposals, accepted). Nothing is chosen on training data either. With NBM's single training winter, there's no inner split to make.

## 3. The weather classes (from 18:00 features only; set from physical reasoning, before looking at any feature distribution)

Using the step 3 columns:

| Class | Rule (all conditions) |
|---|---|
| **Offshore** (Santa Ana type) | 3 h vector-mean direction 0–110°, *and* 3 h mean wind ≥ 4 mph, *and* dew-point spread at 18:00 (`f18_temp_f` − `f18_dew_f`) ≥ 20 °F |
| **Marine** (onshore, moist) | direction 180–330°, *and* dew-point spread ≤ 6 °F |
| **Frontal** | 6 h rain ≥ 0.01 in, *or* 3 h pressure change ≤ −0.03 inHg |

- **Missing** any feature a rule needs: not in that class.
- **Mixed:** a night that meets more than one class is in none of them. It gets the pooled median in every split, and the count of mixed nights is reported.
- **Empty or small classes** fall back toward pooled through the weight, automatically. A class with fewer than 10 holdout nights is reported, but not interpreted.

## 4. Common nights

- For each model and arm, every rival is scored on **the same holdout nights**: eligible, non-Zephyr, every forecast hour present, and, in Arm B, the 18:00 model value and `f18_temp_f` present (so the now-error rival is computable). A night that fails any of these is out for every rival, and counted by reason.
- **Lucida's nine seasonal spot dates** (the Previous Runs overlap check, 1692): Lucida lists them in the room before scoring. Any that fall in Nov 2025–Mar 2026 are removed from the holdout for every model and arm, and listed in the results.

## 5. What is reported (every candidate, not only the best)

- **Per model and arm, on the holdout:** n, bias and MAE for every rival; the paired MAE difference of each rival against raw, and against the same arm's raw NBM where both exist on the same nights. Each has a 95 % interval from resampling whole calendar weeks (gaps kept), and the sign is checked with two-week blocks.
- **Michael's bar** (≥ 0.5 °F and ≥ 10 % lower paired MAE than raw NBM, better than the raw parent, lower bound above zero), **for reference only**. Its real use is on 5 Apr 2028.
- **The weather splits:** class counts (training, holdout, mixed), and the class medians.
- **Rolling-forward consistency (Arm A, models with three or more training winters):** for each winter *W* from the third onward up to 2024–25, fit on the winters before *W* and score *W*. This is reported as a check on stability. It chooses nothing.
- **Training medians** for every rival, so anyone can reproduce the corrections.
- **Everything as files under `data/forecasts/phase0/`, with hashes,** plus a report in `docs/`.

## 6. After the pass

The results go to Fathom for the findings page (step 6), then to Meridian and Volta for review, then to Michael. The holdout has now been seen. Any later idea is new discovery and needs fresh nights, which means the live set from 21 Dec 2026 and the formal season.
