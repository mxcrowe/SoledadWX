# SoledadWX — Vision & Architecture

**Status:** Living document. Last updated 2026-12-20.
**Location:** Mount Soledad, La Jolla, CA (32.819° N, 117.241° W, 522 ft / 159 m)
**Repo:** [github.com/mxcrowe/SoledadWX](https://github.com/mxcrowe/SoledadWX)

---

## 0. Vernacular — agreed 2026-09-22

Binding names. Use these exactly; they were chosen to match what the code
already says, not invented over it.

| Term | Means |
|---|---|
| **Monitor** | The always-on background process — tray icon, Recorder, Backfill, Watchdogs, Rollup refresher. Starts at login, survives the Dashboard closing, stops only via the tray's Quit. |
| **Dashboard** | The window. The React app and all its pages. Built on demand, genuinely destroyed on close. |
| **Archive** | The SQLite database. 30.3M observations, 2009→present. The thing everything else exists to protect. |
| **Recorder** | Inside the Monitor: writes live WebSocket readings (`db::Recorder`). |
| **Backfill** | Inside the Monitor: REST catch-up for time the Monitor missed (`db::backfill`). |
| **Watchdog** | Inside the Monitor: the two stall detectors on the WebSocket (`DATA_STALL_SECS`). |
| **Rollup refresher** | Inside the Monitor: dirty-day recompute (`db::refresh_dirty_rollups`). |
| **Scripts** | The Python side — importers, one-time corrections, `build_rollups.py`, `validate.py`. |

Reads as: *"the Monitor kept recording while the Dashboard was closed"*;
*"Backfill did not heal the Archive."*

### "Console" means three different things — keep them apart

1. **Console** (capitalised, a page) — the Dashboard's main page, in `NAV`.
2. **the console** (lowercase, hardware) — the Ambient WS-1002 indoor display
   unit. It carries its own temperature and humidity sensors, which is not a
   footnote: on 2026-08-26 the console's hygrometer was an independent witness
   that the outdoor humidity collapse was real weather and not a dead sensor.
3. **NOT the background process.** That is the **Monitor**. "Console" is the
   word someone will reach for; do not let them.

"The console read 70%" and "the Console shows 70%" are claims about different
instruments. Disambiguate every time.

## 1. Vision

A desktop weather application for a single hyper-local weather station, designed to be both **mesmerizing** and **deep**:

- **Mode 1 — The "Bermuda Fish Tank":** A photorealistic, skeuomorphic instrument panel inspired by classic analog barographs (brass, glass, drum-paper). Something you leave running on a monitor and just *enjoy*. *Today: the Console's watch dials and the Barograph page.*
- **Mode 2 — The "Analyst":** A modern, data-dense interface for deep-diving 17 years of historical data. Scrubbable charts, NOAA-style reports, classic calculations like Wind Run. *Today: Charts, Records, Synopsis, Analyze & Compare, Soledad Extremes.*
- **Mode 3 — The "Oracle" (capstone):** Hyper-local AI forecasting trained on the full historical archive. Not generic grid weather — predictions tuned to *this exact spot* on Mount Soledad. *Not started; the Micro-forecast page is its placeholder.*

The motivation: existing weather-station software is uniformly poor. Cumulus by Sandysoft was the gold standard, but it is unsupported and incompatible with the current station hardware. SoledadWX is its successor. The mission moved from "replicate Cumulus" to "beat Cumulus" on 8 Jul 2026.

---

## 2. Technology Stack

| Layer | Technology | Why |
|---|---|---|
| Dashboard | **Tauri 2 + React 19 (TypeScript), Vite 7, three.js** | Web rendering (SVG/Canvas/CSS/WebGL) is the best toolkit for the photorealistic aesthetic. Tauri uses the OS webview rather than bundling Chromium. |
| Monitor / backend | **Rust** (via Tauri) | Owns the WebSocket, the Archive, Backfill and every Dashboard query. One binary, no runtime to ship. |
| Art | **Blender** | Dial faces, hands and the Barograph model are rendered or baked in Blender; the code moves the live parts. |
| Scripts | **Python** | Importers, rescues, one-time corrections, validation. `scripts/wxdb.py` is the schema authority. |
| AI / ML | **Python sidecar** (planned) | Only when the Oracle needs it; not a Dashboard dependency. |
| Storage | **SQLite** (WAL) | Embedded, file-based, fast enough for 30M rows with daily rollups. No server. |

### 2.1 What runs today

- **Monitor** (`src-tauri/src/lib.rs`): tray icon, single-instance guard, starts at login from a shortcut to `bin\soledadwx-ui.exe`. Ambient Socket.IO WebSocket with two Watchdogs and auto-reconnect. Backfill at start, every 30 minutes, and after every reconnect (the Monitor survives sleep, so it must look for the holes sleep leaves). Rollup refresh every five minutes.
- **Archive access** (`src-tauri/src/db.rs`): the Recorder, Backfill and the Rollup refresher open the Archive read-write but never create it. Every Dashboard query opens it read-only.
- **Dashboard** (`src/`): eleven pages in `NAV`; nine are built (see README). It loads only local assets, under a content security policy, with `core:default` as its only capability.

---

## 3. The Data Architecture

Source of truth is **a function of time period, not of source identity**. Different sources own different slices of the timeline, and the architecture treats that as a first-class concern.

### 3.1 Source inventory

| Kind | Station | Covers | Notes |
|---|---|---|---|
| `cumulus_log` | Zephyr (Fine Offset clone), on site | 2009-09-06 → 2018-08-28 | Cumulus monthly logs and dayfiles. Wind was logged in **knots**; converted to mph on 24 Jul 2026. |
| `wu_pws` | KCALAJOL6, the same roof | 2014-06 → 2026-09 | Weather Underground copy of the on-site station. Primary for 2018-09 → 2020-04, when no local logger survives. |
| `mdb` | WS-1002-WiFi, on site | 2020-04-20 → 2025-08-16 22:11 UTC | EasyWeatherIP `HP2000-history.mdb`; metric ×10 integers, converted on import. |
| `amb_rest` | WS-1002-WiFi | 2025-08-16 14:16 UTC → present | Ambient REST. The original rescue, then the Monitor's Backfill. |
| `amb_ws` | WS-1002-WiFi | 2026-07-06 → present | Ambient WebSocket, written live by the Recorder. |
| `wu_ksandi84`, `wu_ksandi354`, `wu_ksandi4366` | Neighbour PWS, about 1–1.5 km | Gap-fill windows | Rank below every on-site source. Labeled as proxy wherever they reach a figure. |
| `msdsd` | MSDSD (Synoptic) | 2011 → 2026 | Neighbour; gap-fill in 2018–2020. |
| `ksan_metar`, `sdcard` | — | — | Dead ends: KSAN is an off-site sea-level airport (rejected); the WS-1002 SD card was empty. |

### 3.2 Overlap zones

Where two sources cover the same period, they validate each other. The founding case is **16 Aug 2025, 14:16 → 22:11 UTC**, when EasyWeatherIP died the same day the station was connected to Ambient. MDB and Ambient agree to 0.06 °F in temperature and 0.005 inHg in pressure (`data/DATA_REPORT.md` §3).

### 3.3 Schema (as built)

```
sources(id, kind, name, station, path_or_url, sample_rate, notes)
metrics(id, name, unit, label)                      -- 27 metrics
observations(metric_id, ts_utc, source_id, value)   -- long format, native resolution
source_priority(period_start, period_end, source_kind, rank)
daily_rollups(metric_id, day_local, avg_value, min_value, max_value, n_samples,
              ts_min, ts_max, qc_min, qc_max, qc_ts_min, qc_ts_max, n_rejected)
rollup_dirty(day_local)                             -- filled by triggers on observations
quality_periods(metric, source_kind, period_start, period_end, reason, charts_fallback)
daily_summaries(...)                                -- Cumulus dayfile records, incl. wind run
data_corrections(name, applied_at, note)            -- one row per correction script run
backfill_attempts(gap_start, gap_end, last_attempt, attempts, rows_gained)
canonical_observations                              -- VIEW: one reading per (metric, ts) by priority
```

- **Long format.** One row per metric per timestamp handles divergent metric sets without schema churn. The primary key is `(metric_id, ts_utc, source_id)`, and inserts are `INSERT OR IGNORE`, so every importer and Backfill is idempotent.
- **Native resolution preserved.** No resampling on ingest.
- **Raw data is kept.** Bad readings are not deleted. They are fenced by `quality_periods` and by the QC limits in the rollups, and the raw value stays visible beside the quality-checked one on Records.
- There is no per-row `quality_flag` column (the July 2026 plan had one). Quality lives on the rollups and in `quality_periods`.
- Foreign keys are declared but not enforced (see BACKLOG).

### 3.4 Canonical resolution — the priority table

Priority is **data, not code**: `source_priority` rows, rank 1 first. As of December 2026:

| Period | Rank order |
|---|---|
| 2009-09 → 2018-09 | `cumulus_log`, `wu_pws` (from 2012-11), `wu_ksandi354`, `wu_ksandi4366`, `wu_ksandi84` |
| 2018-09 → 2020-04-19 | `wu_pws`, `wu_ksandi4366`, `msdsd` |
| 2020-04-19 → 2025-08-17 | `mdb`, `amb_rest`, `wu_pws` |
| 2025-08-17 → now | `amb_rest`, `amb_ws`, `wu_ksandi354`, `wu_ksandi4366` |

Since 17 Aug 2025, REST outranks the WebSocket. They carry the same station's readings, and REST is the steadier five-minute record. The WebSocket fills between REST points and covers the present.

Resolution happens in SQL (`ROW_NUMBER() OVER (PARTITION BY metric, ts ORDER BY rank)`), in the `canonical_observations` view, the rollup builder, Charts, and the Synopsis. The Console's live statistics do not resolve priority yet (BACKLOG).

### 3.5 Days, units and rollups

- **Days are civil local days** (America/Los_Angeles), midnight to midnight. DST days are 23 or 25 hours long, computed from real local midnights.
- **Daily rain runs from just after midnight through the next midnight.** The total stamped at 00:00 belongs to the day that just ended. Console, Charts, rollups and the Records all follow this rule.
- **Units are stored imperial**: °F, %, inHg, mph, inches, W/m². **Wind is displayed in knots, and wind run in nautical miles**, converted at the edge (`src/units.ts`).
- **`daily_rollups`** holds one row per metric per local day: raw min/max/avg, plus quality-checked `qc_min`/`qc_max` after range limits, spike checks and `quality_periods`. Records and Synopsis headline the QC columns; Analyze & Compare still reads the raw ones (BACKLOG). Triggers on `observations` mark days dirty, and the Monitor recomputes them every five minutes.
- **Wind run** is integrated over time (trapezoidal; gaps over 30 minutes are not bridged). It reproduces Cumulus's July 2010 figure to 0.02%.

### 3.6 Importers vs. resolver

- **Importer:** one per source kind. Knows the wire format, the units, the quirks. Writes `observations`.
- **Resolver:** source-agnostic. Reads `source_priority`.

This separation is what made adding the neighbour stations, MSDSD and the WebSocket cheap.

### 3.7 Corrections

One-time fixes are scripts (`scripts/fix_*.py` and similar) that record themselves in `data_corrections`, so each applies once. Examples: the Cumulus knots conversion, the Zephyr humidity calibration, and the 16 Nov 2026 rain-gauge blockage, which added a quality period and neighbour rain with `charts_fallback`.

---

## 4. Phases

| # | Name | Goal | Status |
|---|---|---|---|
| 0 | Data archaeology | Catalog and rescue every source; lock the schema and priority map. | ✅ Jul 2026 |
| 1 | The Bermuda Fish Tank | Photorealistic live instruments. | ✅ in part: watch dials on the Console (Nov 2026), Barograph (Nov 2026). Gauges page, hygrometer and rain dials still to come. |
| 2 | The Memory Bank | Persist live data. | ✅ Jul 2026: Recorder, Backfill, Watchdogs |
| 3 | The Time Machine | Historical importers, canonical resolver, gap-fill. | ✅ Jul–Oct 2026: 47 missing days in 17 years |
| 4 | The Analyst | Historical charts, Wind Run, reports. | ✅ Charts, Records, Synopsis, Analyze & Compare, Soledad Extremes |
| 5 | The Oracle | Hyper-local AI forecasting. | Not started |

---

## 5. Gap-fill: final state

Coverage went from **1,596 → 47 missing days** (holes over six hours in canonical temperature; see `data/DATA_REPORT.md` §2).

**What remains is the floor; do not re-hunt:**
1. **May 8–19, 2021: confirmed Weather Underground platform data loss.** Three independent neighbour stations flatline to exactly zero on the same days. The loss was at the aggregator, and the data is gone at source.
2. **Scattered single days.** Brief console dropouts across 17 years.

Dead ends (checked, do not retry): the WS-1002 SD card (empty); KSAN METAR (off-site sea-level airport, rejected because it would pollute the hyper-local record); the MSDSD paid history.

Going forward, the PC sleeps nightly. Backfill fills the hole from Ambient REST when it wakes, so that is not a fault.

## 6. Open questions

1. **Station #3 model:** unknown; it decides whether new sources are Ambient-cloud-compatible or need a new importer kind.
2. **Display target:** a desktop monitor today; perhaps a dedicated always-on small screen later.

---

## 7. Repository layout

```
SoledadWX/
├── README.md                 ← orientation and build steps
├── ARCHITECTURE.md           ← this file
├── BACKLOG.md                ← deferred work, newest context last
├── soledadwx-ui/             ← the product: Tauri + React + Rust
│   ├── src/                  ← Dashboard pages (Console.tsx, Charts.tsx, ...), astro.ts, units.ts
│   ├── src/barograph/        ← three.js Barograph scene and chart paper
│   ├── public/gauges/        ← Blender-rendered dial layers + spec.json
│   ├── public/barograph/     ← Barograph model and textures
│   └── src-tauri/            ← Monitor: lib.rs (tray, WebSocket, scheduling), db.rs (Archive)
│       └── .env              ← keys and SOLEDADWX_DB (gitignored, owner-only ACL)
├── bin/                      ← the deployed Monitor (soledadwx-ui.exe) and one rollback
├── scripts/                  ← Python: importers, rescues, fix_*, build_rollups, validate; deploy_monitor.ps1
├── data/                     ← soledadwx.db (the Archive), DATA_REPORT.md, corrections/
├── Legacy/                   ← original source data by source (Cumulus, EasyWeatherIP, Ambient rescue)
├── Dashboard/                ← design references and specs (PAGES_SPEC, ANALYST_SPEC, Barograph, Gauges)
└── Archive_TracerBullet/     ← deprecated Python/PyQt MVP, kept for reference
```
