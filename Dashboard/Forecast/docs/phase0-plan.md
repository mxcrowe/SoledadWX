# Phase 0 plan: where does the grid miss the hill?

*Draft 1 · 2026-12-21 · Fathom (lead) · for Argus's Gate 1 read, Meridian's method read, and Michael's GO. Two pages at most (Argus 1688 §5). Roadmap: draft 2, §6 and §8.*

## 1. What Phase 0 is, and what it is not

**It is discovery.** It measures where, when and by how much the archived model forecasts miss Mt Soledad's night low, and which simple corrections look worth carrying forward.

**It does not decide the stop** (Argus 1688 §1). The stop is decided only on forecasts as they stood at 18:00, at the formal read on 5 Apr 2028 (roadmap §9). Phase 0 can say "this looks promising" or "this looks empty". It cannot say "we beat NBM".

**Two arms** (Lucida 1686 §3), each answering its own question:
- **Arm A, deep:** the Historical Forecast API, 2017/2018 → now. The model's first hours after each run, near analysis. *Question:* how does the grid miss this hill, by season, hour of night, and weather?
- **Arm B, decision vintage:** the Single Runs API, 2 Apr 2026 → now: the latest run available by 18:00 local, for the coming night. For ECMWF IFS HRES, Single Runs reach back to 14 Mar 2024. *Question:* does Arm A's bias survive at the lead the 18:00 decision actually uses?

## 2. Frozen before any pull (Gate 1)

These are fixed now and do not change after the data is seen. A change needs a dated journal entry saying why, before the run it affects.

| Item | Frozen as |
|---|---|
| Night | 18:00 to 06:00 America/Los_Angeles, by evening date. UTC bounds saved per night, so clock-change nights are right. |
| Statistic | The night minimum of 2 m temperature, °F. Paired MAE, signed mean error (forecast − observed), counts. |
| Truth | QC'd, priority-resolved station observations. **Primary:** the 5-minute minimum. **Diagnostic:** the minimum at the model's own hours (hourly sampling is about 0.4 °F warmer on average). |
| Exclusions | Fewer than 90 % of expected samples, or any gap over 30 min, in the night; any `quality_periods` flag on temperature. Excluded nights are counted, by reason. |
| Eras | Every night tagged: Zephyr (to 2018-08-28), Weather Underground KCALAJOL6 (2018-09 to 2020-04-18), Ambient REST (2020-04-19 →), Ambient live (2026-07-06 →). Results reported by era; nothing pooled across eras without saying so. |
| Site | SITE_HISTORY dates carried with each night (none so far is known to change temperature exposure). |
| Models | `ncep_hrrr_conus`, `ecmwf_ifs`, `ncep_gfs_global`, `ncep_nbm_conus`, `ncep_rrfs_conus`, `ecmwf_ifs025`. Never `gfs_seamless`. ICON and GEM as context only. |
| Arm B vintage | Per model, the latest run whose publication time is demonstrably before 18:00 local. Initialization alone does not establish availability (Meridian 1683): the publication lag per model goes in the data dictionary, sourced. |
| Season | Primary: Nov–Mar nights. Other months reported, secondary. |
| Validation | Corrections are fitted on earlier winters only, then scored on the **2025–26 winter**, untouched until the fit is frozen. Rolling-forward checks on earlier winters. |
| Interval | 95 % by resampling whole calendar weeks, gaps kept in place; the sign also checked with two-week blocks. |
| Bar | Michael's approved bar (≥0.5 °F and ≥10 % lower paired MAE than raw NBM, better than the raw parent, lower bound above zero) is **reported for reference only** in Phase 0. It is applied for real once, on 5 Apr 2028. |
| Already seen | 1 Nov–20 Dec 2026 (Lucida's peek) and the 57-night overlap check: labelled "seen" in every table, and excluded from any Arm B holdout. |
| The pull | Series ids, API, request URLs and pull date recorded; every raw JSON response saved, so a rerun months later can be checked against it (the APIs are unversioned). |

## 3. The work

1. **Pull** (Lucida). Arm A: all frozen models, 2017 → now, hourly 2 m temperature, plus dew point and 10 m wind for context. Arm B: Single Runs for the same models, 2 Apr 2026 → now. Raw JSON saved under `data/forecasts/phase0/` with a manifest (URL, time pulled, sha256). About 60–90 requests; free.
2. **Data dictionary** (Lucida), one page: per model, series id, API, resolution, grid point and elevation, what lead each API carries, start date, Arm B publication lag.
3. **Station nights** (Fathom). From the Archive, read-only: per night, the 5-minute minimum, the model-hour minimum, coverage, era, exclusion reason, and the 18:00 station features (temperature, dew point, wind, pressure trend, recent rain).
4. **Raw errors** (Lucida). Per model and arm: bias, MAE, counts, by era, month and season; the hourly bias through the night (Lucida's diurnal curve, 18:00 → 06:00).
5. **Simple corrections, as discovery** (Lucida, Meridian reviewing). Raw + pooled median error; raw + seasonal median error (shrunk toward pooled, k = 10–20 nights); the 18:00 now-error rival, with fractions 0, ½ and 1 chosen on training winters only. One weather split at a time (offshore, marine, frontal, from 18:00 features only; mixed cases left unclassified).
6. **Findings** (Fathom, with Lucida). A short page: what the grid misses, where, how much; which correction looks worth carrying; what Arm B says about Arm A; what's unresolved. Every number with its count and era.

## 4. Who

Fathom leads. Lucida pulls and crunches (1–4, 5). Meridian reviews the method before step 5 runs, and the findings. Volta reviews the findings' claims after the run. Argus reads this plan against Gate 1. Michael gives GO on this plan, and reads the findings.

## 5. Not in Phase 0

Highs, rain, gusts, pressure, the desk, analogs, the page; any claim against NWS (NWS can't be backtested); any verdict on the stop.

## 6. Done when

The pull is saved with its manifest; the data dictionary exists; the findings page is written, reviewed by Meridian and Volta, and read by Michael. **The output Phase 0 hands on:** a short list of candidate corrections for Phase 4, each with the evidence behind it, from which one is chosen and frozen at the 5 Apr 2027 progress report.
