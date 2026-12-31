# SoledadWX location-independence scan

**From:** King Arthur  
**To:** Michael  
**Cc:** Fathom  
**Date:** Dec 31, 2026  
**Scanned:** public repo [mxcrowe/SoledadWX](https://github.com/mxcrowe/SoledadWX), branch `main`, commit `74f8d50e965a59d2558313c87fd9cc350a2f6eae` (Dec 31, 2026, 3:11 PM PT)

This is a top-level, read-only scan of the current files in that commit. The GitHub repo may lag the local copy, so check line numbers against the local tree before editing.

## Summary

The core of SoledadWX is reusable: a single-station recorder, a SQLite archive, quality control, and forecast collection. The trouble is that the default setup is Michael's station. A fresh database is seeded with his instruments, his neighbors, his timeline, and his sensor failures. The app also has no documented way for a new user to create that first database.

A good separation: keep the project name SoledadWX, move station-specific settings into one configuration file, and keep the Mount Soledad setup as a labeled example and case study.

I found no API keys, tokens, or passwords in the current files. The repo does publish Michael's precise station coordinates along with details of his home, and the scanned commit's Git metadata includes a personal Gmail address. See section 2 for details.

## 1. How the repo is laid out today

| Path | What it holds |
|---|---|
| `soledadwx-ui/` | The product. `src-tauri/src/main.rs` and `lib.rs` start the Rust/Tauri Monitor (tray recorder, live Ambient feed, backfill). `db.rs` is the archive; `forecast.rs` serves forecast data. `src/main.tsx` and `App.tsx` start the React dashboard. `public/` holds rendered gauges and the barograph, about 33 MB. |
| `scripts/` | Python importers, data-rescue downloads, one-time corrections, `build_rollups.py`, and `validate.py`. `wxdb.py` defines the database schema. `deploy_monitor.ps1` installs a build on Windows. |
| `Dashboard/Forecast/` | Forecast collector (`collector/collect.py`, `parse.py`, tests), the Windows scheduled-task installer, Phase 0 analysis and scoring scripts, notes, and page sketches. |
| `Dashboard/` (rest) | Page and analyst specs, quality-control survey, screenshots, and Blender scripts for the barograph and gauges. |
| `data/` | Three tracked notes: `DATA_REPORT.md`, `SITE_HISTORY.md`, `raw/msdsd/README.md`. The databases and raw exports are ignored by Git. |
| `Archive_TracerBullet/` | Deprecated Python/PyQt prototype, with its own `QUICKSTART.md`. |
| `.claude/` | Agent handoffs, local launch settings, and vendored Rust skills. |

**Existing docs.** The root `README.md` introduces the app and gives Windows build steps. `ARCHITECTURE.md` is the main technical reference. `BACKLOG.md` tracks deferred work. The root also contains `Old_README.md`, `SETUP_SUMMARY.txt`, `Answers to Initial Questions.md`, and `More Context.json`. Other docs sit beside the code, notably `Dashboard/Forecast/README.md`, `Dashboard/Forecast/docs/`, `Dashboard/PAGES_SPEC.md`, `Dashboard/ANALYST_SPEC.md`, and the barograph model README. There is no root `docs/` or `AGENTS.md`. There is also no root `requirements.txt` for the current Python scripts; the only Python requirements files are in the archived prototype. The README says the license is still to be determined.

## 2. Inventory of site-specific and personal content

### Secrets and personal information

- **Secrets:** A scan of the current text files found no committed API keys, tokens, passwords, or private keys. Keys are read from the environment or from `soledadwx-ui/src-tauri/.env`, which `.gitignore` excludes. The NWS contact is entered at initialization and stored locally (`Dashboard/Forecast/collector/collect.py`). This scan did not cover Git history or other branches.
- **Location:** The station coordinates are published precisely enough to identify a single property. Combined with `data/SITE_HISTORY.md`, which describes the roof, yard, chimney, trees, and maintenance dates, and with Michael's name, this points to a home. Line 37 of that file also names other people in the household. No street address was found. Michael should decide whether the public Mount Soledad example keeps exact coordinates or uses rounded ones.
- **Email and name:** The scanned commit's author and committer metadata contain Michael Crowe's full name and a Gmail address. Future commits could use a GitHub noreply address; existing history would still show the old one. The only email addresses found inside files are placeholder `example.invalid` addresses in `Dashboard/Forecast/collector/tests/test_collect.py:57,173`. His first name appears throughout the docs and in many code comments, especially `Dashboard/Forecast/docs/process-journal.md` (37 lines) and `BACKLOG.md` (19 lines). His GitHub handle appears at `ARCHITECTURE.md:5`.
- **Chat transcript and agent notes:** `More Context.json` is a saved AI chat session, including shell commands and file paths. `.claude/handoffs/` records internal agent handoffs and personal machine setup. `Answers to Initial Questions.md` is another early conversation.
- **Machine and household routine:** `BACKLOG.md:643` and `More Context.json:93` reveal the Windows user name, and `soledadwx-ui/src-tauri/tauri.conf.json:5` uses it in the app identifier. `Dashboard/Forecast/docs/process-journal.md:178` summarizes when Michael's PC is usually awake. `Dashboard/Forecast/README.md:29` mentions an unused personal cloud account.
- **Neighbors:** Three neighboring personal weather stations are listed by ID (`scripts/wxdb.py:180-191`), and several docs give their approximate distances.
- **Images:** The image metadata inspected showed no GPS tags. The visual content of individual screenshots was not reviewed.

### Coordinates and elevation

| Where | What |
|---|---|
| `Dashboard/Forecast/collector/collect.py:57` | Latitude and longitude for all live forecast requests. |
| `Dashboard/Forecast/phase0/pull_phase0.py:30` | The same point for historical forecast pulls. |
| `soledadwx-ui/src/astro.ts:4-5,172` | Latitude, longitude, and 159 m elevation for sunrise, sunset, and solar calculations. |
| `soledadwx-ui/src/Console.tsx:378` | Displayed coordinates and 522 ft altitude. |
| `ARCHITECTURE.md:4`, `scripts/build_rollups.py:12` | Same location; the latter is a comment. |
| `Old_README.md:214-215`, `SETUP_SUMMARY.txt:335-336` | Older copies of the location and altitude. |
| `data/raw/msdsd/README.md:4`, `data/SITE_HISTORY.md:20` | Reference station MSDSD coordinates and its elevation relative to the main station. The docs give different distances: 0.5 km in `scripts/wxdb.py:177`, about half a mile in site history. |
| Forecast docs and fixtures | `Dashboard/Forecast/docs/data-sources.md:3`, `phase0-data-dictionary.md:7,24-29`, `collector/tests/fixtures/om-daily-sum-2026-12-31.json:2-3,8,761`, `sketches/sketch.html:94` (all under `Dashboard/Forecast/`). |

### Place names, branding, and artwork

- Dashboard text: `soledadwx-ui/src/App.tsx:229,285,297-298` ("Soledad Extremes", "SoledadWX", "Ambient WS-1002-WiFi", "Mount Soledad South"), `Console.tsx:376`, `Extremes.tsx:87`, `Forecast.tsx:163,283` ("NWS San Diego"), and `Records.tsx:59`.
- Rendered artwork: the barograph is engraved "MOUNT SOLEDAD" and "LA JOLLA" (`Dashboard/Barograph/model/build_barograph.py:875-876`, `make_textures.py:126`). Dial faces say "MOUNT SOLEDAD" and "LA JOLLA, CALIFORNIA" (`Dashboard/Gauges/model/gauges_spec.py:53,69,88,109`). The generated images and model are committed under `soledadwx-ui/public/`, so changing the scripts alone won't change what users see.
- Package and app identifiers: `soledadwx-ui/src-tauri/tauri.conf.json:3,5`, `Cargo.toml:2,14`. Keeping SoledadWX as the product name is fine; separate the product name from the station's display name.

### Stations, reference data, and database seeds

- **The biggest functional blocker:** `scripts/wxdb.py:272-306` seeds the database whenever `ensure_schema()` runs.
  - `SOURCES`, lines 155-191: Zephyr/Cumulus, EasyWeatherIP, Ambient WS-1002-WiFi, KSAN (San Diego airport), Weather Underground station KCALAJOL6, MSDSD (SDG&E mesonet), and neighbors KCASANDI354, KCASANDI4366, and KCASANDI84.
  - `PRIORITY`, lines 199-220: which source wins in each period, starting September 2009.
  - `QUALITY_PERIODS`, lines 233-260: Michael's humidity-sensor failures and the November 16, 2026 rain-gauge blockage.
  - The canonical view only returns observations whose source has a matching priority row (`scripts/wxdb.py:111-125`), so a new user who changes the sources without changing priorities can end up with missing data.
- `soledadwx-ui/src-tauri/src/db.rs:306-311` inserts the WS-1002 live source. Line 2118 hardcodes which sources are proxies, meaning readings from another instrument. `soledadwx-ui/src/Synopsis.tsx:58-62` has the corresponding display labels.
- **Device selection:** No MAC address (the hardware identifier of a network device) was found hardcoded. The backfill takes the first device on the Ambient account (`soledadwx-ui/src-tauri/src/db.rs:2036-2051`), as do `scripts/rescue_ambient.py:102` and `scripts/sweep_gaps.py:155`. That works for one station but not for an account with several.
- **Fresh installs:** The Monitor never creates an archive (`soledadwx-ui/src-tauri/src/db.rs:97-108`), and with an empty archive backfill returns without doing anything (`db.rs:2012-2014`). A new user needs a single initialization command and an initial download.
- **Importers and downloads:** Each is tied to a station or a local `Legacy/` folder.
  - MSDSD: `scripts/rescue_msdsd.py:36`, `scripts/import_msdsd.py:2-24,44-99`.
  - Weather Underground: `scripts/rescue_wunderground.py:63,68`, `scripts/import_wu.py:28,82`, `scripts/import_wu_neighbor.py:24-29`, `scripts/rescue_wu_neighbor.py:36-40`.
  - Local history: `scripts/import_ambient.py:23`, `import_cumulus.py:37`, `import_mdb.py:32`.
  - One-time corrections: `scripts/calibrate_zephyr_humidity.py:89-105` (hardcoded source IDs), `fix_cumulus_knots.py`, `fix_phantom_derived_zeros.py`, `fix_rain_2026_11_16.py:51-63`, `sweep_gaps.py`.
  - Validation writes back into the tracked report: `scripts/validate.py:24,103`.
- The documented status of MSDSD is inconsistent. `data/raw/msdsd/README.md:7-8` says the Synoptic API returns 403 for this network, which the December pull contradicts. Lines 19-21 say MSDSD has no priority entries, while `scripts/wxdb.py:208` and `scripts/import_msdsd.py:18-22` give it one for 2018-2020.

### Forecast sources and NWS

- The good news: `Dashboard/Forecast/collector/collect.py:260-281` looks up the NWS (National Weather Service) office and grid from latitude and longitude. The San Diego office code `SGX` appears in tests (`Dashboard/Forecast/collector/tests/test_collect.py:31,40`) and saved forecast data, not as the live default.
- NWS covers the United States and its territories. Three of the six requested models are regional US models (`ncep_nbm_conus`, `ncep_hrrr_conus`, `ncep_rrfs_conus`, `collect.py:67-69`). Outside the US, the collector needs to disable NWS and fall back to global models. The same model lists repeat in `Dashboard/Forecast/phase0/make_raw_errors_md.py:16-17`, `pull_phase0.py`, `raw_errors.py:35`, and `step5_score.py:45`.
- Written-forecast authors are fixed as `fathom` and `arthur` (`collect.py:297`). `Dashboard/Forecast/phase0/pull_phase0.py:33` sends a user-agent string naming Matrix and Lucida.

### Time zone

- `America/Los_Angeles` is set in `scripts/build_rollups.py:48`, `scripts/import_cumulus.py:38`, `scripts/import_mdb.py:33`, `Dashboard/Forecast/collector/parse.py:38,60`, `Dashboard/Forecast/phase0/station_nights.py:9,39`, and `Dashboard/Forecast/sketches/sketch.html:195`.
- The Rust backend and SQLite triggers use the computer's own time zone (`soledadwx-ui/src-tauri/src/db.rs:53,59,398-403`). `scripts/build_rollups.py:77-107` refuses to run if the computer and station differ. Its test dates are mostly chosen around US daylight-saving changes in March and November, so other regions may need broader checks.
- `Dashboard/Forecast/phase0/repull_pdt.py` is built around Pacific daylight time.

### Local paths and Windows assumptions

- **Functional hardcoding:** `Dashboard/Forecast/collector/install_task.ps1:13-14` points to `E:\Reference\Python-3.11.8\pythonw.exe` and `D:\Dev\SoledadWX\...`.
- `.claude/launch.json:7,13` uses `D:/Dev/SoledadWX`.
- Blender defaults to `E:/Graphics/Blender/blender.exe` (`Dashboard/Barograph/model/export_web.py:17`); font paths use `C:/Windows/Fonts` (`build_barograph.py:94`, `make_textures.py:16`, `Dashboard/Gauges/model/make_faces.py:19`). Other Blender scripts mention the Blender path in comments.
- The Monitor's fallback database path is fixed at build time to the checkout used for the build (`soledadwx-ui/src-tauri/src/db.rs:93-95`). That suits Michael's own builds, but not a distributed installer.
- Collection setup requires Windows: `collect.py:153-161` uses `icacls` and exits if the Windows `USERNAME` variable is missing. Deployment and startup use PowerShell and Windows shortcuts (`scripts/deploy_monitor.ps1`).
- Python's `scripts/wxdb.py:26-27` always defaults to `data/soledadwx.db` in the checkout, unlike the Monitor, which honors `SOLEDADWX_DB`.
- Older docs and notes mention retired drives and the computer name Matrix: `.claude/handoffs/handoff-2026-10-26.md:8,10,56-57`, `Old_README.md:48,170,197,203`, `SETUP_SUMMARY.txt:49,76,221-222,326`, and `scripts/deploy_monitor.ps1:14` (usage comment only). `Dashboard/Forecast/README.md:24` links to a playbook on `D:\Dev\Praxis`, outside this repo.

### History, thresholds, and climatology

- **Archive start:** The dashboard assumes data begins in September 2009: `soledadwx-ui/src/App.tsx:143,175,178`, `Synopsis.tsx:38-39,170,172`, `Extremes.tsx:89`, `Records.tsx:59`, `Forecast.tsx:607`. Derive this from the database.
- **Data warnings:** `soledadwx-ui/src/Synopsis.tsx:287-288` hardcodes the dates of Michael's bad humidity readings. Generate these from quality periods.
- **Quality limits:** `soledadwx-ui/src-tauri/src/db.rs:1245-1260` defines limits explicitly "for this hilltop." For example, temperature below 20 °F is set aside, and absolute pressure must be at least 27.5 inHg. A cold or high-mountain station would lose valid readings. The basis is `Dashboard/QC_SURVEY_2026-10-26.md`. Also check import bounds in `scripts/import_cumulus.py:89`, `import_mdb.py:66`, `import_msdsd.py:84`, and `import_wu.py:30`.
- **Forecast scoring:** `Dashboard/Forecast/phase0/step5_score.py:38-49,87-93` fixes training and test winters and defines weather types by wind direction: offshore northeasterly winds and onshore marine air. The winter periods run November to March, which would be summer in the Southern Hemisphere.
- **Scoring truth data:** `Dashboard/Forecast/phase0/station_nights.py:3-17,42-52` lists on-site sources and instrument eras. `pull_phase0.py:31-32` fixes the end date.
- **Display and interpretations:** Fog or marine layer is suggested at 97% humidity (`soledadwx-ui/src/Console.tsx:237`). Barograph ranges are chosen for San Diego's small swings (`soledadwx-ui/src/barograph/papers.ts:60-75,83-90`). Apparent temperature is the headline measure because it suits a coastal site (`soledadwx-ui/src-tauri/src/db.rs:152-157`).
- **Units:** Storage is imperial (`scripts/wxdb.py:12-13`), and wind is displayed in knots by personal preference (`soledadwx-ui/src/units.ts:9-18`). Keep the storage units, but make display units configurable.

### Committed station data

The main databases, raw CSV exports, legacy files, and forecast stores are ignored by Git, which is good.

- `Dashboard/Forecast/sketches/data.json` and `data.js` (about 180 KB each) duplicate a snapshot containing station readings (temperature, rain, wind gust, humidity, pressure), models, and NWS forecasts.
- `Dashboard/Forecast/collector/tests/fixtures/om-daily-sum-2026-12-31.json` is a real Open-Meteo response for the site.
- Summaries derived from the archive appear in `data/DATA_REPORT.md`, `Dashboard/QC_SURVEY_2026-10-26.md`, and `Dashboard/Forecast/docs/phase0-*.md`, plus screenshots under `Dashboard/`.

## 3. Recommended location-independent design

1. **One station configuration file.** Add a commented `config.example.toml` at the root. Each user copies it to `config.toml`, which Git ignores. TOML is a readable settings format supported by Python 3.11+ and by Rust libraries. Suggested sections:
   - `station`: display name, place label, latitude, longitude, elevation, time zone (an IANA name such as `America/Denver`), and locale.
   - `primary_source`: provider (Ambient first) and the chosen device. Keep the device's MAC address in the private local config or environment file.
   - `reference_stations`: an optional list, each with a generic ID, provider, provider station ID, label, distance or elevation, and role (reference only or gap-fill).
   - `sources` and `priorities`: generic source kinds, with an `on_site` flag to replace the hardcoded proxy list.
   - `forecast`: enabled providers and models.
   - `display`: units, branding, and optional chart ranges.
   - `quality`: quality periods and overrides for the default limits.
   - `paths`: optional data directory, defaulting to a relative folder or the user's application-data folder.
2. **One loader per language.** Python, Rust, and the dashboard should use the same file; the dashboard can receive it through a Rust command. Fail at startup with a clear message if the file is missing or invalid. Don't silently fall back to Mount Soledad.
3. **Keep Michael's setup as an example profile.** Put it in `examples/profiles/mount-soledad/`, labeled as an optional case study, with his sources, priorities, quality periods, and calibration history. Michael's own `config.toml` starts as a copy of this profile, preserving his existing behavior.
4. **Separate secrets template.** Add `.env.example` with empty values. The current `.gitignore` ignores `.env.*`, so add an exception for `!.env.example`. List required Ambient keys separately from optional Weather Underground and Synoptic keys. Reconcile `SYNOPTIC_APIKEY`, listed in the README, with `SYNOPTIC_TOKEN`, which `scripts/rescue_msdsd.py` reads. Keep the NWS contact as a per-user setting.
5. **A first-run command.** Add an explicit `init` command that validates the config, creates the archive only if none exists, seeds sources and priorities from the config, and lists Ambient devices so the user can choose one. Add an initial download command. Preserve the current safeguard: the Monitor itself should still refuse to create a database when a path is wrong.
6. **Derive dates and labels from data.** Read the archive's first and last dates, station labels, and quality warnings from the database or config.
7. **Separate sample data from code.** Put a small synthetic or anonymized dataset in `examples/sample-data/`, and generate test fixtures from it. Keep all live data in an ignored data directory. Write validation reports there instead of overwriting a tracked file.
8. **Move site-specific corrections aside.** Put Michael's one-time corrections in `examples/profiles/mount-soledad/corrections/`. Keep reusable importers in `scripts/` and give them configurable input paths and station IDs.
9. **Make artwork neutral by default.** Render station names as a runtime text overlay on dials and the barograph, or ship neutral faces. The Mount Soledad engraving can remain part of the example profile.
10. **Scheduling as a documented choice.** Keep one underlying command, `collect.py collect`, that works manually. Document Windows Task Scheduler first, since that's the tested setup, and add cron and systemd timers for Linux, launchd for macOS, or a scheduled job inside the Monitor later. Let `install_task.ps1` accept parameters and default to paths relative to the script and to Python found on the system. Make private file permissions work on both Windows and Unix.
11. **Guard against regression.** Add a small check that flags new hardcoded coordinates, time zones, station IDs, and Windows drive paths outside `examples/` and historical docs. Run tests against two profiles: Mount Soledad and a synthetic station in another time zone, preferably in the Southern Hemisphere.

## 4. Proposed `docs/` structure

```
README.md                      Short project intro, screenshots, features, links to docs
AGENTS.md                      Guide for an AI agent adapting a fork
config.example.toml
.env.example
docs/
  README.md                    Index of all documentation
  quickstart.md                Adapt for your station: fork, configure, initialize, run
  architecture.md
  configuration.md             Every setting, defaults, and example profiles
  data-sources.md              Providers, coverage, required vs optional, how to get API keys
  imports-and-quality.md       Archive schema, importers, priorities, quality control
  forecast-scoring.md
  scheduling.md                Manual runs, Windows Task Scheduler, other schedulers
  development.md               Build, tests, Blender artwork, deployment
  ui/                          Page and analyst specs
  troubleshooting.md
  examples/mount-soledad/      Case study of Michael's station
  history/                     Older plans and superseded notes, if kept public
```

**Quickstart for forking.** Start from a clean clone: fork, install prerequisites, copy the config and environment templates, fill in location and station details, add keys, run a check that confirms each data source responds, initialize the archive, run an initial download, launch the app, and optionally schedule collection. Include a demo mode so people can see the dashboard before connecting a station.

**Architecture overview.** Reuse the current architecture document: data flow from station and public feeds through the Monitor, archive, dashboard, and forecast collector. Keep the glossary of terms.

**Data sources and API keys.** Merge station sources and forecast sources into one table. Document Ambient Weather keys from [ambientweather.net/account](https://ambientweather.net/account), as the current README does. Add where to obtain Synoptic and Weather Underground credentials, which the current repo doesn't clearly explain, plus rate limits, coverage, and manual import options. Note that NWS and Open-Meteo need no key for the current setup, and document what works outside the US.

**Forecast scoring.** Explain the reusable method: save forecasts as issued, compare only with on-site readings, exclude periods with poor coverage, compare against NBM (National Blend of Models) and NWS baselines, fix scoring rules before testing, and score on held-out data. Put Michael's fitted corrections and results in the case study.

**AGENTS.md for an adapting agent.** Put this at the repo root. Include:
- A short map of the repo and the order in which to read docs.
- Questions to ask the new owner: location, elevation, time zone, station hardware, reference stations, available history, and preferred units.
- A step-by-step adaptation procedure that starts by editing config only, then enables optional sources.
- How to handle a non-Ambient station by adding an importer.
- Verification: list devices, test each feed, build, run tests, check sunrise and daily boundaries, and confirm the dashboard shows the new station.
- Safety rules: back up the database before changes, never commit secrets or personal data, don't overwrite raw observations, and don't copy Mount Soledad's corrections or fitted values to another station. Explain the gap-fill lesson that a lower-priority source with different timestamps can be added to the record rather than only filling gaps.
- A final search checklist for leftover location-specific values.
- An optional small `CLAUDE.md` can point to `AGENTS.md` for tools that look for that name.

**Migration of existing docs:**

| Existing | Suggested destination |
|---|---|
| `README.md` | Rewrite as a short, generic landing page. Move build steps to `docs/development.md` and `docs/quickstart.md`. |
| `ARCHITECTURE.md` | Move to `docs/architecture.md`; move site and source history to the Mount Soledad case study. Leave a short pointer if local tools depend on the old path. |
| `Dashboard/Forecast/README.md` | Split into a forecast section of the architecture and scheduling docs. Update stale statements; it still calls the Micro-forecast page a placeholder. |
| `Dashboard/Forecast/docs/data-sources.md` | Expand into `docs/data-sources.md`; move the local test results to the case study. |
| `Dashboard/Forecast/docs/phase0-plan.md`, `phase0-step5-freeze.md`, `phase0-step5-scoring.md` | Extract the method into `docs/forecast-scoring.md`; keep original results under the case study. Scripts refer to these plans and their hashes, so update paths and preserve files needed for reproducibility. |
| `Dashboard/QC_SURVEY_2026-10-26.md`, `scripts/wxdb.py`, `ARCHITECTURE.md` §3 | Build `docs/imports-and-quality.md` from the generic parts; put the site survey in the case study. |
| `data/SITE_HISTORY.md`, `data/DATA_REPORT.md`, `data/raw/msdsd/README.md` | Move to `examples/profiles/mount-soledad/` or `docs/examples/mount-soledad/` after reviewing personal details. Add a blank site-history template. |
| `Dashboard/PAGES_SPEC.md`, `Dashboard/ANALYST_SPEC.md` | Move to `docs/ui/`. |
| `Dashboard/Barograph/model/README.md`, `Dashboard/Barograph/assets/SOURCES.md` | Merge into `docs/development.md`, or move alongside it, retaining credits for third-party assets. |
| `BACKLOG.md` | Keep at root as a trimmed project backlog, or turn general issues into GitHub issues. |
| `Old_README.md`, `SETUP_SUMMARY.txt`, `Archive_TracerBullet/QUICKSTART.md`, roadmap draft 1 | Mark as superseded and move to `docs/history/`, or keep only locally. |
| `More Context.json`, `Answers to Initial Questions.md`, `.claude/handoffs/`, `Dashboard/Forecast/docs/process-journal.md` | Best stored privately rather than kept in the public repo. |
| `soledadwx-ui/README.md` | Replace the Tauri starter text with a pointer to `docs/development.md`. |
| `.claude/skills/` | Keep the Rust skills. Separately, make the local paths in `.claude/launch.json` relative. |

Moving a file out of the current repo doesn't remove it from Git history. Rewriting public history affects everyone who has cloned the repo, so that's a separate decision for Michael.

## 5. Prioritized checklist

**P0 — before promoting the repo**
- [ ] Review the personal details in section 2 and decide whether to publish exact home coordinates, the household details in `data/SITE_HISTORY.md`, the chat transcript, and the agent handoffs.
- [ ] Decide whether to switch future commits to a GitHub noreply email address.
- [ ] Choose a license. Without one, other people may be unsure whether they can reuse or redistribute the code.
- [ ] Reconcile this inventory with the current local copy, since GitHub may be behind.

**P1 — make a fork usable**
- [ ] Create `docs/` and write the first versions of `docs/quickstart.md`, `docs/data-sources.md`, and root `AGENTS.md`; rewrite the root README.
- [ ] Add `config.example.toml`, `.env.example`, and the Mount Soledad example profile.
- [ ] Load location, time zone, units, and names from config in Python and Rust, and pass them to the dashboard.
- [ ] Load database sources, priorities, and quality periods from config. Verify that Michael's existing archive behaves exactly as before.
- [ ] Add a first-run initialization and initial-download command.
- [ ] Add a current Python requirements file and test the quickstart from a clean clone.

**P2 — remove the remaining baked-in assumptions**
- [ ] Derive archive start dates, source labels, and quality warnings from data.
- [ ] Make quality limits, chart ranges, forecast models, and weather-type rules configurable.
- [ ] Parameterize rescue and import scripts; separate one-time corrections.
- [ ] Replace committed station snapshots with synthetic samples, and separate test fixtures.
- [ ] Make dial and barograph labels independent of the rendered artwork.
- [ ] Parameterize the Windows scheduled-task installer, support Unix file permissions, and document other schedulers.

**P3 — finish and protect the documentation**
- [ ] Move and merge the remaining docs, update links, and check paths used by scripts.
- [ ] Write `docs/forecast-scoring.md`, `docs/imports-and-quality.md`, and troubleshooting notes.
- [ ] Add automated checks for secrets, leftover site-specific values, and a second test station.
- [ ] Ask an uninvolved agent to adapt a fresh fork to a different station using only the docs, and fix whatever it gets stuck on.

— King Arthur
