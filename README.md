# SoledadWX

A desktop weather station application for Mount Soledad, La Jolla.

It began as a replacement for Cumulus (Sandysoft), the station's software from 2009 to 2018. In July 2026 the goal changed from "replicate Cumulus" to "beat Cumulus", and by December 2026 it does. It has three parts: a live **Console** of watch-dial gauges, a mechanical **Barograph** that draws on paper, and an **Archive** of 17 years of hyper-local history with records, synopses and analysis built on it. AI forecasting trained on that Archive is the capstone, still to come.

The vision, data architecture and vocabulary are in **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**. Deferred work is in **[docs/BACKLOG.md](docs/BACKLOG.md)**. The page roadmap is `Dashboard/PAGES_SPEC.md`.

---

## Status — December 2026

**The Archive** (`data/soledadwx.db`, SQLite, WAL) holds **30.3 million observations from 6 Sep 2009 to the present**. They come from eleven sources: the on-site station across three eras, Weather Underground copies of the same roof, three neighbouring stations about 1 km away, and the MSDSD station. Only **47 days in 17 years** are missing. The last validation report is `data/DATA_REPORT.md`.

**The Monitor** starts at login and runs in the tray. It records every live reading, backfills any hole (overnight sleep, outages) from the Ambient REST API, and refreshes the daily rollups every five minutes.

**The Dashboard** pages:

| Page | Status |
|---|---|
| Console — four Blender-rendered watch-dial gauges (temperature, wind speed, wind direction, pressure), cards, trends, wind rose | ✅ |
| Live — the raw telemetry feed | ✅ |
| Today/Yesterday — side-by-side day comparison | ✅ |
| Charts — 1 h to 90 days, fourteen traces, daily rain bars, remembers your view | ✅ |
| Min/Max Records — quality-checked all-time records, with the raw reading beside each one | ✅ |
| Synopsis by Period — Cumulus-style month, year and custom reports | ✅ |
| Analyze & Compare — any metric over any range, 2009 to today | ✅ |
| Barograph — three.js model of a recording barograph, with live pen and three chart papers | ✅ |
| Soledad Extremes — month, year, month-record and all-time extremes | ✅ |
| Gauges — large dials | ⏳ the dials exist and are on the Console; the page is not built |
| Micro-forecast — the AI capstone | ⏳ not started |

**Reviews.** The family reviewed the code in July (`REVIEW.md`, untracked) and again on 20 Dec 2026, with independent security and consistency passes by Volta. Every finding from December is fixed or tracked in BACKLOG.

---

## Stack

- **Monitor and backend:** Rust, Tauri 2.11
- **Dashboard:** React 19 + TypeScript, Vite 7; three.js for the Barograph
- **Archive:** SQLite via rusqlite (the Monitor); Python scripts for importers and corrections
- **Art:** Blender renders for the dials and the Barograph
- **AI/ML:** Python sidecar, planned

---

## Building and running

Use PowerShell. The Node toolchain (fnm) only resolves there. Prerequisites: Node 24, npm 11, the Rust toolchain, and Tauri's Windows prerequisites ([tauri.app](https://tauri.app/start/prerequisites/)).

```powershell
cd soledadwx-ui
npm install
npx tauri build --no-bundle
..\scripts\deploy_monitor.ps1
```

`deploy_monitor.ps1` copies the build to `bin\soledadwx-ui.exe` and keeps the previous build as `bin\soledadwx-ui.prev.exe` for rollback. Then quit the Monitor from the tray and relaunch it from the shortcut. The shortcut's "Start in" must be `soledadwx-ui\src-tauri`, so the Monitor finds its `.env`.

For development, `npm run tauri dev` runs the Dashboard against the Vite dev server on port 1420, which listens on loopback only.

`soledadwx-ui/src-tauri/.env` (gitignored, readable only by the owner) holds:

```
AMBIENT_API_KEY=...
AMBIENT_APP_KEY=...
SOLEDADWX_DB=...        # absolute path to data\soledadwx.db
WU_API_KEY=...
SYNOPTIC_APIKEY=...
SYNOPTIC_TOKEN=...
```

Ambient keys come from [ambientweather.net/account](https://ambientweather.net/account). If `SOLEDADWX_DB` is unset, the Monitor falls back to this checkout's `data\soledadwx.db`. It never creates a new Archive.

---

## Repository layout

See [ARCHITECTURE.md §7](docs/ARCHITECTURE.md#7-repository-layout).

---

## License

To be determined.
