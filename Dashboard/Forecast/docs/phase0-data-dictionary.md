# Phase 0 data dictionary

*2026-12-23 · Lucida (Phase 0 steps 1–2). Plan: `Dashboard/Forecast/docs/phase0-plan.md`, sha16 `387d4805e0ae9ef2`. Manifest: `data/forecasts/phase0/manifest.json`.*

## Point and units

- **Request point:** 32.8192, −117.2406 (Mt Soledad, La Jolla). Every response returns the model grid cell it snapped to (`latitude`, `longitude`, `elevation`); all six snap to a cell at 154 m.
- **Time:** UTC everywhere in the files (`timezone=UTC`). The night is [18:00, 06:00) America/Los_Angeles; `station_nights.csv` (Fathom, step 3) carries `start_utc` and `end_utc` for every evening date. (The last night, evening date 2026-12-20, ends 2026-12-21 14:00 UTC.)
- **Variables pulled (hourly):**

  | variable | unit as returned |
  |---|---|
  | `temperature_2m` | °C |
  | `dew_point_2m` | °C |
  | `wind_speed_10m` | km/h |
  | `wind_direction_10m` | ° (meteorological) |

  Convert to °F for the error work (°F = °C × 9/5 + 32).

## The six models

| series id | API (Arm A; Arm B) | grid cell (lat, lon) | elev | res | Arm A start | Arm B first | lag (22 Dec; 23 Dec recheck) | Arm B pick | lead at 06:00 (PST) |
|---|---|---|---|---|---|---|---|---|---|
| `ncep_hrrr_conus` | historical-forecast-api; single-runs-api | 32.81361, −117.24045 | 154 m | 1 h | 2018-01-01 | 2026-04-02 | 1.52 h; 1.50 h | 21Z E | 17 h |
| `ncep_nbm_conus` | same | 32.82268, −117.2281 | 154 m | 1 h | 2024-10-08 | 2026-04-02 | 0.95 h; 1.38 h | 00Z E+1 | 14 h |
| `ncep_gfs_global` | same | 32.860397, −117.1875 | 154 m | 1 h | 2021-03-23 | 2026-04-02 | 5.44 h; 5.42 h | 18Z E | 20 h |
| `ecmwf_ifs` | same | 32.864674, −117.20929 | 154 m | 1 h | 2017-01-01 | 2024-03-14 | 6.46 h; 6.14 h | 18Z E | 20 h |
| `ecmwf_ifs025` | same | 33.0, −117.25 | 154 m | 3 h | 2024-02-03 | 2026-04-02 | 7.13 h; 7.45 h | 12Z E | 26 h |
| `ncep_rrfs_conus` | same | 32.81372, −117.24042 | 154 m | 1 h | 2026-09-26 | 2026-09-26 | 9.09 h; 5.98 h | 12Z E | 26 h |

*E = the evening date (the local date of the 18:00 start of the night).*

### Notes per model

- **`ncep_hrrr_conus`** — synoptic cycles 00/06/12/18Z have a 48 h horizon; the off-cycle 03/09/15/21Z runs have **18 h**. The pick (21Z E) ends 15Z E+1, reaching 06:00 local with an hour to spare in PST. 8 cycles a day.
- **`ncep_nbm_conus`** — 6-hourly runs listed (00/06/12/18Z), but the Single Runs archive also serves 03/09/15/21Z (observed 24 Dec; 22–23Z return 400); first valid hour is init + 1 h; horizon ≥ 239 h.
- **`ncep_gfs_global`** — 6-hourly runs; horizon ≥ 240 h. (The static metadata file is `ncep_gfs013`; `ncep_gfs_global/static/meta.json` 404s.)
- **`ecmwf_ifs`** — 144 h horizon (145 values). Runs 00/06/12/18Z **from ~8 Aug 2024**; before that only 00Z and 12Z exist. The Arm B pick is 18Z; nights before 2024-08-08 fall back to 12Z.
- **`ecmwf_ifs025`** — native resolution 3 h (temporal_resolution 10800 s); the API answers the `hourly` request with hourly values. 144 h horizon; 4 cycles a day.
- **`ncep_rrfs_conus`** — 84 h horizon; single runs begin 2026-09-26 (Arm B RRFS covers only that period, not 2 Apr).

### Arm A archive starts and gaps (measured 2026-12-23)

- **Starts** (first non-null hour): the "Arm A start" column. Probed from earlier dates: e.g. HRRR is null before 2018-01-01; ECMWF IFS null in 2016; GFS null before 2021-03-23; IFS 0.25° null before 2024-02-03; NBM before 2024-10-08; RRFS before 2026-09-26.
- **Null hours in Arm A:** `ncep_nbm_conus` 138 of 19,320 (0.7%) — 2024-10-08 00:00 (the start day) and 2025-08-31 23:00 → 2025-09-06 15:00 (6 days). `ncep_rrfs_conus` 59 of 2,088 (2.8%) — 2026-10-18 19:00 → 2026-10-21 05:00. The other four: no nulls.

## Arm B run rule — the frozen picks and what the archive allowed

The Plan §2 row: latest run with `init + measured lag + 1 h ≤ 18:00 local` that reaches `06:00 local`. Picks as frozen: **HRRR 21Z E, NBM 00Z E+1, GFS 18Z E, ECMWF IFS 18Z E, IFS 0.25° 12Z E, RRFS 12Z E**. Applied as picks; where the archive lacks the picked run the next earlier cycle is taken and recorded `fallback: true` in the manifest.

- **Missing picked runs found before/during the pull:**
  - `ecmwf_ifs` 18Z does not exist before 2024-08-08 → nights 2024-03-14 → 2024-08-07 fall back to 12Z.
  - `ncep_rrfs_conus` single runs start 2026-09-26 → RRFS Arm B starts there.
  - individual nights where the picked run is missing (recorded per entry with `attempts`).
- **DST (PDT) — ruled 23 Dec (Fathom 1779), re-picked 24 Dec:** the rule is `init + lag + 1 h ≤ 18:00 local`, and 18:00 local is 01:00Z in PDT. On PDT nights (`start_utc` hour 1) the rule picks **ECMWF IFS 12Z E** (18Z + 6.46 + 1 = 01:28Z fails) and **NBM the latest cycle ≤ 23Z E that Single Runs holds** (23Z + 0.95 + 1 = 00:57Z). HRRR 21Z E, GFS 18Z E, IFS 0.25° 12Z E and RRFS 12Z E still pass and are unchanged. The NBM archive holds 3-hourly cycles (00/03/06/09/12/15/18/21Z observed; 22–23Z not held); 21Z exists on all but one PDT night (2026-06-10 → 18Z). Lags stay the 22 Dec measurements. Each repicked entry carries `pdt_repick` in the manifest (old run/file/sha kept); `run_pick` is the new first candidate and `fallback` is true when the archive lacked it.

## Files

Under `data/forecasts/phase0/` (git-ignored; pulls stay on Matrix):

| path | what |
|---|---|
| `manifest.json` | `plan_sha16` + one entry per response: `arm`, `model`, `api`, `url` (with `run=` for Arm B), `run`, `run_pick`, `fallback`, `attempts`, `evening_date` (B) or `start_date`/`end_date` (A), `pulled_at_utc`, `http_status`, `bytes`, `sha256`, `file`, `hours`, `nonnull_temperature_2m` |
| `arm_a/<model>/<model>_<start>_<end>.json` | Historical Forecast API raw responses, one per model-year chunk (32 files) |
| `arm_b/<model>/<model>_<evening>_run<YYYYMMDDTHH>.json` | Single Runs API raw responses, one per night |
| `station_nights.csv`, `truth_record.json` | Fathom step 3 (3,582 nights, evenings 2017-03-01 → 2026-12-20) |
| `pull_phase0.py` (repo: `Dashboard/Forecast/phase0/`) | the pull script |

## Caveats

- **Lags are live samples.** `api.open-meteo.com/data/<model>/static/meta.json` gives only the *last* run's initialisation and availability times; the 22 Dec and 23 Dec samples differ by up to 3 h (RRFS). The one-hour margin was the judgement in the frozen rule; the lags are not a bound.
- **Arm A is near-analysis** (each run's first hours; lead ~0–6 h), not a decision-vintage forecast. It describes; Arm B decides. Never pool the two arms.
- **2025–26 is sealed** in both arms (step 4 leaves it out until the step 5 freeze is journaled).
- **Arm B hourly data are the run's own hours from init** (not a re-gridded day). The `hourly.time` array begins at the run's init time.
- **`hourly` on `ecmwf_ifs025` is hourly as served** while its native resolution is 3 h.
