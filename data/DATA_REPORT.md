# SoledadWX Data Archive — Validation Report

Generated 2026-12-21 01:49 UTC by `scripts/validate.py` against `data/soledadwx.db`.

**How to read this.** A raw-data health check, not the station's records. Values are as stored: imperial, wind in mph (the Dashboard shows knots and nautical miles), no quality control. The extremes in section 5 are single raw readings, some of them known artifacts; the quality-checked records are on the Dashboard's Records and Extremes pages (`daily_rollups`, `qc_*` columns, and `quality_periods`). "Canonical" means one reading per timestamp, chosen by the `source_priority` table (the `canonical_observations` view).

## 1. Source inventory

| Source | Rows | Timestamps | From (UTC) | To (UTC) |
|---|---|---|---|---|
| `cumulus_log` | 5,294,971 | 290,361 | 2009-09-06 21:57 | 2018-08-28 04:15 |
| `mdb` | 6,097,688 | 294,464 | 2020-04-20 01:45 | 2025-08-16 22:11 |
| `amb_rest` | 3,065,222 | 129,258 | 2025-08-16 14:16 | 2026-12-21 00:30 |
| `amb_ws` | 1,411,333 | 59,220 | 2026-07-06 16:31 | 2026-12-21 01:48 |
| `ksan_metar` | — | — | — | — |
| `sdcard` | — | — | — | — |
| `wu_pws` | 8,218,085 | 551,856 | 2014-06-13 06:01 | 2026-09-22 06:59 |
| `msdsd` | 5,890,534 | 764,357 | 2011-09-28 19:50 | 2026-08-07 12:00 |
| `wu_ksandi354` | 124,289 | 8,861 | 2016-05-23 07:02 | 2026-07-08 17:25 |
| `wu_ksandi4366` | 107,313 | 6,960 | 2018-07-07 07:04 | 2026-11-17 07:59 |
| `wu_ksandi84` | 85,872 | 7,846 | 2014-05-11 07:00 | 2014-06-15 06:55 |

**Total observations: 30,295,307** across all sources, plus 3,205 daily summaries (Cumulus era, incl. wind run).

## 2. Coverage gaps (canonical `tempf`, holes > 6 h)

Canonical tempf timestamps: 1,319,864 (2009-09-06 21:57 -> 2026-12-21 01:48)

| Gap start (UTC) | Gap end (UTC) | Duration |
|---|---|---|
| 2011-09-07 04:00 | 2011-09-07 14:00 | 10.0 h |
| 2011-09-10 06:15 | 2011-09-10 16:15 | 10.0 h |
| 2013-07-04 14:07 | 2013-07-04 21:21 | 7.2 h |
| 2014-05-21 14:25 | 2014-05-24 15:15 | 3.0 d |
| 2018-07-13 19:24 | 2018-07-14 17:34 | 22.2 h |
| 2019-03-09 07:59 | 2019-03-10 07:04 | 23.1 h |
| 2019-03-31 06:59 | 2019-04-01 07:59 | 1.0 d |
| 2020-05-09 19:45 | 2020-05-10 14:42 | 18.9 h |
| 2020-05-26 03:42 | 2020-05-27 07:04 | 1.1 d |
| 2020-06-08 02:24 | 2020-06-08 18:59 | 16.6 h |
| 2020-06-30 06:59 | 2020-07-01 07:04 | 1.0 d |
| 2020-09-06 07:19 | 2020-09-06 14:04 | 6.8 h |
| 2020-09-30 06:59 | 2020-10-01 07:04 | 1.0 d |
| 2020-12-30 09:14 | 2020-12-30 15:59 | 6.7 h |
| 2020-12-31 07:59 | 2021-01-01 08:04 | 1.0 d |
| 2021-03-21 06:59 | 2021-03-22 07:04 | 1.0 d |
| 2021-03-31 06:59 | 2021-04-01 07:04 | 1.0 d |
| 2021-04-28 06:59 | 2021-04-29 07:04 | 1.0 d |
| 2021-04-30 00:24 | 2021-04-30 14:49 | 14.4 h |
| 2021-05-05 06:59 | 2021-05-08 07:04 | 3.0 d |
| 2021-05-08 19:09 | 2021-05-20 04:04 | 11.4 d |
| 2021-06-30 06:59 | 2021-07-01 07:04 | 1.0 d |
| 2021-08-07 06:13 | 2021-08-08 01:34 | 19.4 h |
| 2021-09-30 06:59 | 2021-10-01 07:04 | 1.0 d |
| 2021-12-31 07:59 | 2022-01-01 08:04 | 1.0 d |
| 2022-02-05 07:59 | 2022-02-05 18:52 | 10.9 h |
| 2022-03-24 23:57 | 2022-03-25 07:04 | 7.1 h |
| 2022-03-31 06:59 | 2022-04-01 07:04 | 1.0 d |
| 2022-05-08 16:27 | 2022-05-09 07:04 | 14.6 h |
| 2022-06-01 18:09 | 2022-06-02 16:19 | 22.2 h |
| 2022-07-05 17:37 | 2022-07-06 07:04 | 13.5 h |
| 2022-08-24 23:17 | 2022-08-25 07:04 | 7.8 h |
| 2022-09-17 06:59 | 2022-09-18 07:04 | 1.0 d |
| 2022-09-21 22:19 | 2022-09-22 15:24 | 17.1 h |
| 2022-12-24 09:59 | 2022-12-24 16:34 | 6.6 h |
| 2023-02-03 07:54 | 2023-02-03 21:13 | 13.3 h |
| 2023-02-10 16:28 | 2023-02-11 03:11 | 10.7 h |
| 2023-02-11 21:46 | 2023-02-12 08:04 | 10.3 h |
| 2023-02-22 17:46 | 2023-02-23 08:04 | 14.3 h |
| 2023-12-21 04:45 | 2023-12-22 08:04 | 1.1 d |
| 2024-12-12 21:55 | 2024-12-13 08:04 | 10.2 h |
| 2024-12-19 06:09 | 2024-12-19 12:14 | 6.1 h |
| 2024-12-20 09:39 | 2024-12-20 16:34 | 6.9 h |
| 2026-02-04 08:35 | 2026-02-05 16:05 | 1.3 d |

**44 gaps, 47 days total missing.**

## 3. Overlap-zone cross-validation (2025-08-16, MDB vs Ambient)

Matched pairs within ±150 s; same physical weather, two independent recorders.

| Metric | Pairs | Mean abs diff | Max abs diff |
|---|---|---|---|
| tempf | 96 | 0.056 | 0.220 |
| humidity | 96 | 0.375 | 1.000 |
| baromrelin | 96 | 0.005 | 0.013 |
| windspeedmph | 96 | 2.406 | 10.305 |
| solarradiation | 96 | 13.846 | 266.680 |
| uv | 96 | 0.385 | 1.976 |

Note: the two sources log on offset clocks (MDB at :01/:06, Ambient at :00/:05), so canonical view interleaves rather than deduplicates inside the 8-hour overlap. Values agree, so this is harmless; revisit only if a future source overlaps for months rather than hours.

## 4. Unit sanity (whole archive, all sources)

| Metric | Min | Max | Unit | Plausible for La Jolla? |
|---|---|---|---|---|
| tempf | 37.00 | 110.70 | F | yes |
| humidity | 1.00 | 100.00 | % | REVIEW |
| baromrelin | 29.17 | 30.54 | inHg | yes |
| windspeedmph | 0.00 | 39.60 | mph | yes |
| windgustmph | 0.00 | 87.71 | mph | yes |
| dailyrainin | 0.00 | 3.43 | in | yes |
| solarradiation | 0.00 | 1296.60 | W/m2 | REVIEW |
| uv | 0.00 | 13.00 | index | yes |

## 5. All-time extremes (canonical archive)

- **Hottest reading:** 110.7 on 2010-09-27 18:36 UTC (source: `cumulus_log`)
- **Coldest reading:** 37.0 on 2019-02-19 14:20 UTC (source: `msdsd`)
- **Highest gust:** 59.9 on 2019-02-02 22:54 UTC (source: `wu_pws`)
- **Lowest pressure:** 29.2 on 2010-01-21 20:00 UTC (source: `cumulus_log`)
- **Highest pressure:** 30.5 on 2013-01-15 17:27 UTC (source: `cumulus_log`)
- **Windiest day (wind run):** 242.0 miles on 2014-02-28
- **Total recorded wind run (2009-2018):** 157,014 miles
