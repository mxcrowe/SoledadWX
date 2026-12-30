# Phase 0 findings: what the grid misses at the hilltop

*24 Dec 2026 · Fathom (lead). Step 6 of the Phase 0 plan (sha16 387d4805e0ae9ef2). Built from step 4 (`phase0-raw-errors.md`, Lucida) and the single scoring pass (`phase0-step5-scoring.md`, sha16 e50bf054cf8db1a7, Lucida), under the step 5 freeze (sha16 75084a985fa4f728, Meridian PASS). For review by Meridian (method and claims), then Volta (claims), then Michael. Every number is °F, error = forecast − observed (negative = forecast too cold), and the night is 18:00–06:00 local. Truth is our own station only, never MSDSD or the neighbours. Revised 27 Dec after Lucida's number check (1847) and Meridian's review (1868); front door tightened 30 Dec after Volta's claims review (1871).*

## For Michael, first

- **What we found:** on winter nights the forecast models, at short lead, put the hilltop 3½–4¼ °F too cold. GFS is the exception: it runs about 2 °F warm.
- **What works:** subtracting the past winters' typical miss cut the short-lead error by 0.85–1.88 °F across the tested series (and ECMWF at 6 pm, the one model we can test there, reconstructed, by 1.38), on a winter we had sealed away and opened only once. We're carrying that simple correction because no fancier version showed a consistent advantage.
- **What we can't say yet:** whether we beat NBM, the official blend, at 6 pm. This winter informs the choice; the formal comparison is April 2028.
- **What's happening without you:** the collector records the forecasts hourly while Matrix is awake (since 21 Dec), and this winter's archived 6 pm runs of NBM and GFS can fill in more. An archived run recovered later can't prove it was in hand by 6 pm. The collector's captures, with their receipt times, are the record of what arrived, and a capture received after 6 pm is not a forecast we had at 6 pm.
- **Your part:** nothing until the freeze on **5 Apr 2027**, when one correction is chosen for the formal season.

Your eye came first. Our first hand-made forecast called this week's low at 46–49 °F against NWS's 40–42, and the station read 46.0. It's one night, not evidence. What it shares with the 147 sealed nights is only the direction: the hill stayed above the cold the grid and NWS expected.

## In one paragraph

On winter nights, every forecast model but GFS puts the hilltop **3½–4¼ °F too cold**. That's two to five times the summer miss, and it grows through the night. When we correct for it by subtracting the past winters' median miss, the forecasts get **0.85–1.88 °F better on the winter we had sealed away** (Nov 2025–Mar 2026, 147 nights, never looked at until the pass). That holds for every model with a training winter. The one model we can test as it would have stood at 6 pm (reconstructed), ECMWF HRES, goes from 4.2 to 2.8 °F. No weather split showed a consistent advantage over the simple correction. **We can't yet say whether we beat NBM at 6 pm**, because there's no history of NBM at that lead. This winter informs the choice; the formal comparison is April 2028.

## 1. What the grid misses, where, and how much (step 4, descriptive)

Nov–Mar, eligible nights, the 2025–26 winter left out:

| Model | Nights | Winter bias | Winter MAE | Summer bias (Apr–Oct) |
|---|---:|---:|---:|---:|
| ECMWF IFS HRES | 835 | −3.5 | 3.8 | −0.7 |
| NBM | 191 | −3.5 | 3.7 | −0.9 |
| HRRR | 835 | −3.8 | 4.1 | −1.4 |
| ECMWF IFS 0.25° | 250 | −4.3 | 4.5 | −1.3 |
| RRFS | 50 | −4.1 | 4.7 | −1.8 |
| GFS | 566 | **+1.7** | 2.0 | +1.9 |

*Arm A (the Historical Forecast API: a stitched, short-lead series). NBM is only from 2024–25 on; RRFS has 50 winter nights, all of them seen.*

- **The cold miss is a winter thing,** three to five times the summer miss for ECMWF and NBM, two to three for HRRR and RRFS. It's largest in Nov–Feb (−3.7 to −4.6 for HRRR, NBM and ECMWF, except NBM's February at −2.3 on 28 nights), smaller in March, and under a degree in summer for ECMWF and NBM.
- **It grows from evening to dawn.** On winter nights it's about 1 °F at 18:00 and 4–5 °F by 03:00–05:00 (ECMWF HRES −1.2 → −3.9, HRRR −1.3 → −4.0, NBM −1.4 → −4.7, ECMWF 0.25° −0.4 → −5.2; Lucida, 1847). That's what you'd expect if the models cool the hilltop like the valley floor, while the hill sits above the cold air that pools below it.
- **GFS runs warm, all year, by about 2 °F.** It's the odd one out, and its winter MAE is the lowest of the six.
- **At 6 pm decision lead (Arm B, reconstructed), the pattern is the same family:** ECMWF HRES −3.4 / 3.8 on 209 winter nights. The other models have only 49–50 seen nights of this winter at that lead (GFS 49).

## 2. Which corrections work on the sealed winter (step 5)

The pass fitted each correction on the training winters only (through March 2025), then scored the sealed winter once, on the same 147 nights for every rival.

**At 6 pm (Arm B), ECMWF HRES, the only model we can rank there.** The 18:00 decision is reconstructed: the runs that would have been available by 18:00, from Single Runs, with 159 training nights.

| Rival | MAE | Better than raw by [95 % interval] |
|---|---:|---|
| Raw | 4.20 | — |
| **Pooled: raw − the training winters' median miss (−3.02)** | **2.82** | **+1.38 [+0.82, +1.90]** |
| Monthly median, shrunk toward pooled | 2.83 | +1.37 [+0.75, +1.94] |
| Weather splits (offshore, marine, frontal) | 2.80–2.86 | +1.33 to +1.40 |
| Now-error: raw + ½ × (station − model at 18:00) | 3.63 | +0.57 [+0.26, +0.85] |

*The intervals resample whole calendar weeks. Pooled was better than raw in 11 of 12 two-week blocks.*

**Short lead, described (Arm A),** with the pooled correction and 147 nights for each:

| Model | Raw MAE | Pooled MAE | Better by [95 %] | Training nights (winters) |
|---|---:|---:|---|---|
| ECMWF IFS HRES | 4.40 | 2.80 | +1.59 [+1.10, +2.02] | 785 (7) |
| HRRR | 4.58 | 3.32 | +1.27 [+0.52, +1.97] | 785 (7) |
| NBM | 3.74 | 2.60 | +1.14 [+0.49, +1.74] | 141 (1) |
| ECMWF IFS 0.25° | 5.55 | 3.68 | +1.88 [+1.31, +2.38] | 200 (2) |
| GFS | 2.44 | **1.59** | +0.85 [+0.64, +1.06] | 516 (5) |

What this says:
- **The simple correction works, and it works out of sample.** Every model improves, every interval is clear of zero, and the rolling-forward check agrees. Fitting on the winters before each winter from 2020–21 on and scoring that winter, the pooled correction helped every time, for HRRR, ECMWF and GFS (by 0.55 to 1.83).
- **No split showed a consistent advantage.** The monthly and weather-split versions land within 0.2 of pooled, in both directions: NBM's marine split at short lead came in at 2.44 against pooled's 2.60, while ECMWF 0.25°'s monthly was worse (3.87 against 3.68). The intervals compare each rival with raw, so they can't show the rivals are equivalent. We carry pooled because it's simpler and nothing beat it consistently. The offshore and frontal classes had only 3 and 7 sealed-winter nights, so they're reported, not read.
- **The now-error rival helps, but less.** Nudging by half of the 6 pm station-vs-model difference fixes about 40 % as much as the pooled correction. It wasn't tested *on top of* pooled. That combination is a fresh hypothesis, not a finding, and it has a known risk: adding half the raw evening discrepancy to a pooled correction could count a persistent bias twice.
- **The correction under-corrects a bit.** After it, the sealed winter is still too cold on average for most models (ECMWF HRES −0.9 at 6 pm, −1.6 at short lead; NBM −0.2; GFS +0.5 the other way). The sealed winter's raw miss was bigger than the training median, and in the rolling-forward table 2023–24 is the worst winter for both HRRR and ECMWF (HRRR's two highest are 2023–24 and 2024–25; ECMWF's 2024–25 is below its 2021–22, so the trend isn't clean). That might be drift, in the models or in our station's surroundings, or it might be weather. It's flagged, not explained.

## 3. What Arm B says about Arm A

On these 147 nights, ECMWF HRES raw MAE was 4.20 °F for the reconstructed 6 pm run and 4.40 for the stitched series. After fitting each arm separately, MAE was 2.82 and 2.80 respectively. Pooled correction helped in both. We have no paired interval for the difference between arms, no test of applying one arm's correction to the other, and no explanation for the raw gap. Transfer to other models remains open.

*(Meridian's text, 1868. It replaces version 1's "no worse", its transfer claim and its guess about resolution. A short lead alone guarantees nothing about the minimum of a stitched sequence.)*

## 4. Against raw NBM, for reference only

The bar (≥ 0.5 °F and ≥ 10 % lower paired MAE than raw NBM, better than the raw parent, lower bound above zero) is for 5 Apr 2028. On the sealed winter, at short lead only:
- **Pooled ECMWF HRES** beats raw NBM by 0.94 [+0.41, +1.45], 25 % lower: it meets the bar.
- **Pooled GFS** beats it by 2.15 [+1.39, +2.91], 57 % lower: it meets the bar. Even raw GFS (2.44) beat raw NBM (3.74).
- **Pooled HRRR** (+0.42, interval crossing zero) and **pooled ECMWF 0.25°** (+0.07) don't.
- **At 6 pm, against NBM: not evaluable.** Single Runs holds NBM only from 2 Apr 2026, so there's no NBM winter at that lead. This winter informs the choice; the formal NBM comparison is April 2028.

## 5. What's unresolved

1. **Winter NBM at 6 pm.** It's the baseline we have to beat, and we have no history of it. The live collector (since 21 Dec, recording while Matrix is awake) and Single Runs for this winter are the first. Runs recovered from the archive later can't prove they were received by 18:00.
2. **GFS at 6 pm.** At short lead, pooled GFS leads the pooled rows: 1.59 MAE, more than a degree ahead of the next model. (GFS's own offshore split came in at 1.57, on only three offshore nights.) Arm B has only this winter's 49 seen nights. If it holds at 6 pm, it's the strongest candidate, but right now it's a short-lead description.
3. **Drift.** The under-correction and HRRR's worse recent winters point the same way, though ECMWF's don't line up cleanly. Is the miss growing? Training on recent winters only would be a different method, and it needs fresh nights to test.
4. **RRFS:** 84 nights, no training winter. Not estimable.
5. **Pressure, wind, rain:** not studied. Phase 0 was the night minimum only.

## 6. What Phase 0 hands on

The candidates for the formal choice (frozen on 5 Apr 2027, scored Nov 2027–Mar 2028):
1. **Pooled-median correction on the 6 pm ECMWF HRES run.** IFS HRES is the only model ranked at evening lead (several corrections were ranked for it), and pooled held up out of sample.
2. **Pooled-median correction on the 6 pm GFS run,** if this winter's live and Single Runs nights back up the short-lead result.
3. **Pooled-median correction on the 6 pm NBM run.** The first NBM winter at 6 pm is this one, so its training median comes from this winter.
4. **The now-error nudge added on top of pooled,** a fresh hypothesis, tested on this winter's fresh nights before the freeze. It could count a persistent bias twice, which the test has to rule out.

For GFS, NBM and the combination, the nights used to estimate a correction stay separate from any nights claimed as evaluation. This winter informs the selection; the formal NBM comparison is April 2028.

Dropped for now: the monthly and weather-split versions, which added complexity and showed no consistent advantage. They can come back if a later winter gives them reason.

## 7. A disclosure

The step 5 freeze (§1) promised the model-hour diagnostic beside the primary truth on the holdout. Step 4 reports it outside the holdout, but the step 5 report, results and script don't include it for the holdout nights. That's an omission against the freeze. It doesn't change the primary scores, and it doesn't justify another scoring pass (Meridian, 1868).
