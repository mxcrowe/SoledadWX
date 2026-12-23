# Phase 0 plan: where does the grid miss the hill?

*Draft 2 · 2026-12-22 · Fathom (lead). Folds in the Gate 1 reads: Argus 1703, Meridian 1704, Volta 1705, Lucida 1706. Draft 1 was sha16 60c7b94589c2a4cb (seq 1699). For Michael's GO. Roadmap: draft 2, §6 and §8.*

## 1. What Phase 0 is, and what it is not

**It is discovery.** It measures where, when and by how much the archived model forecasts miss Mt Soledad's night low, and which simple corrections look worth carrying forward.

**It does not decide the stop.** The stop is decided only on forecasts as they stood at 18:00, at the formal read on 5 Apr 2028 (roadmap §9). Phase 0 can say "this looks promising" or "this looks empty". It cannot say "we beat NBM".

**Two arms:**
- **Arm A, describes:** the Historical Forecast API, 2017/2018 to 20 Dec 2026. Each run's first hours, near analysis. *Question:* how does the grid miss this hill, by season, hour of night and weather? Its later hours come from runs started after 18:00, so **Arm A never ranks candidates for the evening decision** (Meridian 1704).
- **Arm B, decides among candidates:** the Single Runs API, one eligible run per night (§2). For most models it starts 2 Apr 2026, so outside the seen nights it covers **warm months only**. **ECMWF IFS HRES reaches back to 14 Mar 2024, so it gives two decision-vintage winters.** No inference about winter NBM is drawn from ECMWF alone (Argus 1703 §4, Meridian).

## 2. Frozen before any pull (Gate 1)

These are fixed now and do not change after the data is seen. A change needs a dated journal entry saying why, before the run it affects.

| Item | Frozen as |
|---|---|
| Night | [18:00, 06:00) America/Los_Angeles, by evening date. UTC bounds saved per night, and both repeated hours on the autumn clock change. |
| Statistic | Night minimum of 2 m temperature, °F. **Error = forecast − observed.** Paired MAE, signed mean error, counts. |
| Truth | **On-site station only:** filter to the station's own sources *before* resolving priority. (From 31 Aug 2018 to 18 Apr 2020 the priority table includes MSDSD, about half a mile away and downhill. It ran colder than us on 174 of 303 nights, by up to 6 °F (Argus), as cold air draining downslope would predict (Michael).) **Primary:** the 5-minute minimum. **Diagnostic:** the minimum at the model's own hours. |
| Coverage | At least 90 % of the era's expected cadence bins occupied (bins, not packets), no gap over 30 min, boundary gaps included, and every corresponding model hour present. Any `quality_periods` flag on temperature excludes the night. Excluded nights are counted, by reason, per winter. |
| Eras | Zephyr (to 2018-08-28) has a 15-minute cadence and no 5-minute minimum: **reported apart, as a historical comparison, never in the fit or the primary scores.** Weather Underground KCALAJOL6 (2018-09 to 2020-04-18), Ambient REST (2020-04-19 →), Ambient live (2026-07-06 →): tagged, reported by era. |
| Site | SITE_HISTORY dates carried with each night. None so far is known to change temperature exposure. |
| Models | `ncep_hrrr_conus`, `ecmwf_ifs`, `ncep_gfs_global`, `ncep_nbm_conus`, `ncep_rrfs_conus`, `ecmwf_ifs025`. Never `gfs_seamless`. |
| Arm B run | Per model, the latest run with **init + measured lag + 1 h ≤ 18:00 local**, which **reaches 06:00 local**. The lags are Lucida's measurements from 22 Dec (1706 §2). They are one sample each, so the 1-hour margin is the judgement. The picks: HRRR 21Z, NBM 00Z (next day), GFS 18Z, ECMWF IFS 18Z, IFS 0.25° 12Z, RRFS 12Z. The lead at 06:00 (14–26 h) is reported per model. |
| Period | Forecast nights through the **night of 20 Dec 2026**. Nights from 21 Dec belong to the live development set (Meridian 1696). |
| Season | Primary: Nov–Mar nights; other months secondary. |
| Holdout | **The 2025–26 winter is sealed in both arms**, and out of step 4, until the step 5 freeze is journaled. Lucida's nine seasonal spot dates are checked against it; any overlap is flagged and kept out of the untouched comparison. No later winter is used to fit or tune. |
| Interval | 95 % by resampling whole calendar weeks, gaps kept in place; the sign also checked with two-week blocks. |
| Bar | Michael's bar is **reported for reference only** in Phase 0. It is applied for real once, on 5 Apr 2028. |
| Already seen | 1 Nov–20 Dec 2026 (Lucida's peek) and the 57-night overlap check: labelled "seen", and outside any holdout. |
| The pull | Series ids, API, URL (for Arm B with `run=`), pull time, bytes, sha256 and HTTP status in a manifest; every raw response saved. |
| The truth record | The station extract is saved beside the forecast manifest: the Archive's state on the day (date, row counts, `quality_periods` contents) and the exclusions. Truth can be corrected later too. |

## 3. The work

1. **Pull** (Lucida). Arm A: all six models, start of each archive to 20 Dec 2026, hourly 2 m temperature, plus dew point and 10 m wind for context. Arm B: Single Runs per the run rule, 2 Apr 2026 to 20 Dec 2026, and ECMWF IFS HRES from 14 Mar 2024. Saved under `data/forecasts/phase0/`, with the manifest.
2. **Data dictionary** (Lucida), one page: per model, series id, API, grid point and elevation, horizons by cycle, start date, measured lag. Mostly done in 1706 §4.
3. **Station nights** (Fathom). From the Archive, read-only, on-site sources only: per night, the 5-minute and model-hour minima, coverage by cadence bin, era, exclusion reason, and the 18:00 station features (temperature, dew point, wind, pressure trend, recent rain). Saved as the truth record.
4. **Raw errors** (Lucida), **2025–26 left out**. Per model and arm: signed error, MAE and counts, by era, month and season, with the lead at 06:00 per model; Arm A's hourly bias through the night. Counts of passing nights shown per winter.
5. **Simple corrections, as discovery** (Lucida, Meridian reviewing).
   - Corrected low = raw low **minus** the training median error (a model calling 42 °F on nights that reach 47 °F has error −5 °F; the correction gives 47).
   - Pooled median; then by calendar month within the winter fit, shrunk toward the pooled value for the same model and arm (k fixed in advance).
   - The now-error rival, **in Arm B only**: from the same eligible run, the raw low plus a frozen fraction of (station minus model at the same hour), using only station data received by cutoff. Reconstructions are labelled as such.
   - One weather split at a time (offshore, marine, frontal, from 18:00 features only; mixed cases left unclassified).
   - All rivals, raw included, are compared on identical nights.
   - **Before 2025–26 is opened**, one dated journal entry freezes the list of corrections, k, the now-error fraction and the weather cut-offs. NBM has a single training winter (2024–25), so its k and fraction are fixed in advance or chosen on a time-ordered inner split. Then 2025–26 is scored **once**, and every candidate is reported, not only the best.
6. **Findings** (Fathom, with Lucida). A short page: what the grid misses, where and how much; which correction looks worth carrying; what Arm B says about Arm A; what's unresolved. Every number with its count and era.

## 4. Who

Fathom leads. Lucida pulls and crunches (steps 1, 2, 4, 5). Meridian reviews the step 5 freeze before 2025–26 is opened, and the findings. Volta reviews the findings' claims. Michael gives GO on this plan and reads the findings.

## 5. Not in Phase 0

Highs, rain, gusts, pressure, the desk, analogs, the page; any claim against NWS; any verdict on the stop; ICON and GEM.

## 6. Done when

The pull and the truth record are saved with their manifests; the data dictionary exists; the step 5 freeze is journaled before 2025–26 was opened; the findings page is written, reviewed by Meridian and Volta, and read by Michael. **The output:** a short list of candidate corrections for Phase 4, each with its evidence. One is chosen and frozen at the 5 Apr 2027 progress report.

---

**For Phase 2b, not Phase 0 (Meridian 1704):** the hourly collector captures just after each hour (the first 18:00 slot arrived at 18:21). A capture received after 18:00 is no live 18:00 decision. The decision record must use the latest complete capture received **by** the cutoff, or mark a gap; a run recovered later belongs in reconstruction. Phase 2b should add a capture a little before 18:00.
