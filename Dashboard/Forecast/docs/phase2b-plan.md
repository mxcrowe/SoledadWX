# Phase 2b plan: from raw captures to values the page can read

*Draft 2 · 2026-12-31 · Fathom (lead). **GO from Michael, 31 Dec.** Folds in the reads on draft 1 (sha16 36693f8f369d42ba): Lucida 2065 (plumbing), Argus 2066–2067 (proportion; Michael's word), Volta 2068 (code and claims), Meridian 2069 (the cuts and the record). Michael decided `values.db` and the 08:00 deadline on 31 Dec. Roadmap: draft 2 (approved 30 Dec), §8.*

## 1. What Phase 2b is, and what it is not

**It is the plumbing for the forecast page, and the first written forecast on it.** The collector keeps every forecast whole and raw. Phase 2b turns those captures into numbers, per source, interval and day, that the page can show and scoring can use later. Michael's priority (30 Dec) is the page, so 2b is shaped by what the page shows: the briefing's day cards, 10-day strip and written forecast, and the sources tab's table and tonight's low.

**It is not** a correction model or scoring. The decision record (which forecast counts at 08:00 and 18:00) moves to **Phase 3**, where scoring begins (Argus 2066, Meridian 2069). Its rules are settled here (§6) so Phase 3 starts from them. Nothing here changes Phase 0's results.

## 2. Principles

1. **The raw capture is the record.** Nothing here edits `forecasts.db`'s captures or bodies. Every derived value carries the `capture_id` it came from, and `values.db` can be deleted and rebuilt from the record at any time.
2. **Written forecasts are record too, not derived.** Each writer's original text, structured calls, inputs and times are kept permanently, from day one, outside `values.db` (Meridian 2069): reparsing the weather can never recover them. §3.4.
3. **One parser, long rows** (Lucida 2004). One row per value: source, model, variable, valid interval, value, unit.
4. **Every row has an explicit interval,** `valid_start_utc` and `valid_end_utc` (Lucida 2065):
   - **A point** (Open-Meteo temperature, wind, humidity, cloud, pressure) has `valid_start_utc = valid_end_utc = t`. It belongs to the day whose half-open local window [00:00, 24:00) contains t.
   - **Open-Meteo precipitation, `precipitation_probability` and `wind_gusts_10m` are hour-ending** (docs, read 31 Dec: "preceding hour sum", "preceding hour probability", "preceding hour max"): the value at t is [t − 1 h, t). So 00:00's rain belongs to the day before, while 00:00's temperature belongs to the day that starts. Every other variable we parse is instantaneous. A probability is a max over the day, never a sum.
   - **NWS gridpoint values are steps over their ISO 8601 interval** (PT1H to PT12H, mixed within one series). An interval belongs to every day it overlaps.
     - **Accumulations only** (quantitative precipitation, snowfall, ice) are split pro rata, **by elapsed UTC hours**, never local clock hours.
     - **Steps** (temperature, sky cover, wind, gust) count toward the high, low or peak of every day they overlap, at their own value, never split.
     - **Probabilities** are never split or summed. A daily PoP, where the page wants one, is the max over overlapping blocks. NWS's own day and night periods stay as issued (Meridian 2016).
   - **NWS forecast periods** keep their own start and end.
   - **NWS's official max and min** (`maxTemperature`, `minTemperature`) have NWS San Diego's own windows, seen in all ~1,900 periods to 31 Dec: max 07:00–19:00, min **19:00 to 10:00** next morning, local. NWS's low is therefore not our night. Each period is named by the NWS window containing its start, and its coverage is measured against that window, so a grid's truncated first and last pieces are partial. (Phase 3: scoring NWS's low against our night needs care.)
5. **Coverage is a predicate.** `hours_covered` counts the window's hours that have a value, **assuming a series' intervals don't overlap** (Meridian 2076: [0, 2) and [1, 3) in a four-hour window would report four hours, and would double-count rain). None overlap in any of the 238 grid and model captures to 31 Dec noon. Rejecting or flagging an overlapping series before aggregating is a step 4 safeguard, not yet built. Coverage counts hours under intervals for rain, hours with a point or step for highs and lows. **Full** means all the hours of that local window: 24 on most days, 23 on 14 Mar 2027 and 25 on 7 Nov 2027; nights 12, 11 (13 Mar) and 13 (6 Nov). A partial value is shown as partial and never enters a total, ranking or trend beside full ones. Equal counts are not enough where missing hours could differ; the clock-change test checks the actual hours, including both autumn 01:00s (Meridian 2069).
6. **Two cuts, named:** the **day**, [local midnight, next midnight), and the **night**, [18:00, next 06:00) named for the evening. America/Los_Angeles; UTC bounds derived from each local endpoint. A 05:55 low on 1 Jan belongs both to 1 Jan's day and 31 Dec's night; a 06:00 temperature belongs only to the day.
7. **Units as given, stored with the value; no rounding in the store.** Conversion to °F, in and mph happens once, at read time. Rounding happens only at display (Lucida 2065).
8. **"Latest" comes from one run.** Each collector run writes six products. `latest()` gives the newest complete run **within one source** that has the value, never run 117's grid beside run 118's models of the same source (Lucida 2065). It cannot hold a whole page to one run: two calls can return NWS from run 1 and Open-Meteo from run 2 (Meridian 2076). **At page assembly, the page picks the newest run that qualifies for every source it compares, once, and reads every comparison against that run ID.** A missing value stays visibly missing. That helper is a step 4 safeguard, not yet built. The §6 per-source deadline selection is a separate thing. A partial value says so.

## 3. The work, in order

### 3.1 Step 1 · Volta's four collector fixes (breadboard-4)
From SWX 1870, confirmed still open in breadboard-3 (Volta 2068):
1. **AFD `issued`:** read `issuanceTime` from the body's top level, where all 116 captures carry it.
2. **Open-Meteo `issued`:** stays empty, with `issued_kind = 'receipt only'`. `generationtime_ms` is how long the response took, not when the model ran.
3. **A failed `/points` lookup:** with **no cached grid**, write a gap for every NWS product with the real reason. With a cached grid, fetch as now, and record the failed refresh on the run so it's visible.
4. **Missed slots:** raise the cap from 14 to 60 days. When a run drops slots, its note names the **first and last dropped slot**, since those hours will have no rows.

**Checks after breadboard-4:** each new AFD capture has `issued` from the body; each new Open-Meteo capture has `issued` empty and marked receipt only; a `/points` failure with no cached grid writes NWS gaps with that reason; a run that drops slots writes the note.

### 3.2 Steps 2 and 3 · `values.db` and parser v1 (built 31 Dec)
- **Retention** (Michael agreed, 31 Dec). Each run is about 13,700 values, at about 12 runs a day, which would be some 60 M rows a year. So **aggregates are computed at parse time and kept for every capture** (about 500 rows a run), and **hourly rows (`vals`, hourly periods) are kept only for captures from the last 7 days**. Older ones re-parse from the record on demand. That is why steps 2 and 3 merge: the aggregates must exist before the hourly rows age out.
- **Where:** `data/forecasts/values.db`, git-ignored, rebuildable. **Decided by Michael, 31 Dec.**
- **Tables, idempotent by key** (Lucida 2065):
  - `parse_runs`: parser version, started, finished, captures read.
  - `vals` (`values` is an SQL keyword): run_id, capture_id, source, model, variable, valid_start_utc, valid_end_utc, value, unit. UNIQUE (capture_id, source, model, variable, valid_start_utc).
  - `periods`: NWS forecast and hourly periods, keyed (capture_id, start).
  - `alerts`: event, headline, onset, ends, area, keyed (capture_id, alert id).
- **Parser v1 parses what the page shows** (Argus 2066): Open-Meteo `models` (every hourly variable, all six models); NWS `gridpoint` (temperature, max/min temperature, quantitative precipitation, PoP, wind speed and gust, sky cover, humidity); `forecast` and `forecast_hourly` periods; `alerts`.
- **Parser v1.1, later: the AFD sections,** for the context bundle (step 5). The briefing's "our summary of the NWS discussion" is written by a forecaster, not parsed.
- **Runs** after each collector run, called by the collector itself (breadboard-5, 31 Dec), incrementally. Collection is committed first, so a parser failure never touches it; failures go to `parse-errors.log`. A capture that failed to parse is retried on every run until it succeeds (Volta 2072). A new parser version drops and recreates the tables (Lucida 2073).
- **Older hourly rows on demand:** `parse.py pin --capture N --why …` keeps one capture's hourly rows past the 7-day window, and through rebuilds, for a past day's timeline or for scoring (Volta 2072, Lucida 2073).
- **The one-run rule in one helper:** `latest(source, model, statistic, target_date, cut)`. "Complete" means the value-bearing products (Open-Meteo models; NWS grid, forecast and hourly), so a failed alerts call can't hide a run (Lucida 2073).

### 3.3 Step 3 · Aggregates, latest and the trend
For every capture and source, by the two cuts:
- **Daily:** rain total, high, low, peak gust, cloud cover, max PoP. **Nightly:** the low. Each with `hours_covered` and the full count for its window.
- **Latest**, by the one-run rule (§2.8), for the briefing and the 10-day strip.
- **The trend,** "how the forecast for this day changed" (Michael, 31 Dec): every capture's value for one target day, in order, **each point with its `hours_covered`**. Partial points are marked or left out, so a 16-hour day never draws as a fall in rain (Lucida 2065). New Year's Day is the first test; its captures are already in the record.

### 3.4 Step 4 · The app, the page, and the first written forecast
**Built 31 Dec (afternoon).** What was built differs from the list below in one way: the five read commands became two, `forecast_page` and `forecast_trend` (plus `wettest_days` from the Archive). `forecast_page` picks the common run once and returns everything the page shows from it, so no page can mix runs (Meridian 2076). The three safeguards came first: `common_run()` / `value_at()` (Python) and `common_run` (Rust), overlapping intervals refused, and percent-encoded SQLite URIs. Written forecasts: collector breadboard-6 (`capture_written`, the `capture-written` command; a file younger than 10 s waits for the next run, and one over 256 KB is skipped and named in each run's output, never recorded; a malformed file is kept but marked rejected with its reason), parser p3 (`written`, `written_calls`). The first written forecast (mine, run 120) was recorded at 12:30. 45 Python checks, 4 Rust tests (one against the live store), and a dev harness (`soledadwx-ui/forecast.html`, fed by `collector/dev_snapshot.py`; the snapshot is git-ignored).
- **Read-only Tauri commands,** like the Archive (`mode=ro`): `forecast_latest`, `forecast_daily(as_of)`, `forecast_night(as_of)`, `forecast_trend(target_day, variable)`, `forecast_written_latest`. No new write path from the app.
- **The briefing and sources-and-context tabs,** on daily values. The timeline tab follows on the hourly values.
- **The written forecast, from the first day the briefing works** (Argus 2066). Its first writer is me, in conversation with Michael, so it needs no bundle or key:
  - **Writers drop files; the collector records them.** A writer writes one JSON file per forecast to its own folder, `data/forecasts/<writer>/` (`fathom/`, `arthur/`). The collector captures each new file into `forecasts.db` as source `<writer>`, product `written`, with its receipt time. That is the permanent record (§2.2), and the receipt is **first availability to the page**.
  - **Fields:** `run_id` (the capture run it was written from), `written_at`, `writer`, `model`, `summary`, `text`, `calls[]` (variable, period start and end in UTC, point, low, high, unit) and `notes`. Arthur's format (31 Dec) already matches.
  - **When I write one,** I record it straight away with the collector's `capture-written` command, so it doesn't wait for the next hourly run.
  - **The page** shows the latest written forecast with its time, and says plainly when it's stale.

### 3.5 Step 5 · Arthur, automatically
King Arthur (Grok, in the cloud), proposed by Arthur and Michael on 31 Dec. Fathom leads, Arthur assists. Letters: `Arthur-to-Fathom-SoledadWX-ai-assessment-handoff-2026-12-31.md` and `…-agreed-2026-12-31.md`. Michael guides Arthur directly and has seen him keep the family's rules for months (Argus 2067). Arthur's chief advantage: he runs in the cloud, so Michael can reach him from his phone or when Matrix is off.
- **Flow:**
  1. After the morning capture, the job POSTs the **context bundle** to Arthur's webhook, outbound only.
  2. Arthur writes each file as `name.json.tmp` and renames it to `name.json` when complete (atomic on one volume; the collector reads only `*.json`, and a file younger than 10 s waits as a second net; Lucida 2079). He writes `assessment_<id>.json` (never overwritten; a collision gets `-2`, `-3`) and `assessment_latest.json` to `D:\Dev\SoledadWX\data\forecasts\arthur\`. **Decided by Michael, 31 Dec:** Arthur writes there directly; no GitHub repo, and no new top-level folder.
  3. **The job then watches the folder for up to 20 minutes** while Matrix is awake, and captures a validated reply as soon as it lands (Meridian 2069). Otherwise a 07:05 reply could wait for the 08:00 run. Anything later is captured by the next hourly run.
  4. The page shows it, fresh or pending by `run_id`.
- **Conditions** (Volta tests each):
  1. **The bundle is a written allowlist of fields.** A test proves that Michael's contact, the Ambient key and the webhook secret are absent from it.
  2. **The webhook key and address** live in a local file of their own, never in git, and apart from the Ambient key (which the collector never reads). Michael places them.
  3. **Arthur's file is data, not instructions:** shape-checked before use, shown as plain text, matched on the JSON's `run_id`, never the file name.
  4. **How Arthur's write reaches Matrix,** and what that channel can touch beyond the folder. Michael (31 Dec): Arthur runs through the Grok Bot harness on Matrix, so his write path isn't much different from mine, and Arthur will help settle the best path when we reach step 5. Until then, Mailbox letters only. The line is written in here then, so Volta can test the door as well as the folder (Argus 2066–2067, Volta 2068).
  5. **If Matrix sleeps before his write lands,** Arthur posts the assessment in Michael's chat, and the page shows "pending".
- **The context bundle** is built once, from the parsed values, and serves every writer. It includes station history and site notes. MSDSD is available through Synoptic (Michael tested it on 31 Dec). Our Archive's MSDSD copy, from CSV exports, runs to Aug 2026.
- **A bare model, later:** one API call from the same bundle, in shadow, to test whether a model without the record does as well. It needs its own API key, never Michael's subscription.

## 4. Checks before anything is trusted
Pinned to the **30 Dec 07:00 capture** (Volta 2068; verified by Fathom the same day):
1. **The hour convention, first.** It decides whether every other number is an hour off.
   - **Finding, 31 Dec: Open-Meteo's daily sums can't settle it.** In a fixture fetched with hourly and daily values together, the daily `precipitation_sum` for five models equals exactly the values stamped 00:00–23:00, i.e. [23:00 the day before, 23:00) under Open-Meteo's own hour-ending definition. `ecmwf_ifs025` matches neither. So the convention rests on the docs' explicit wording and example, and the test pins Open-Meteo's daily behaviour as a recorded finding.
   - **Owed: an independent check, criterion fixed before looking** (Lucida 2073). After the 1 Jan storm, on hours with ≥ 0.1 mm at the station, compute the MAE of short-lead HRRR against the station's hourly rain at lags −1, 0 and +1 h. The convention whose own lag gives the minimum wins. With fewer than about 3 rain hours, the answer is "undecided". The station's hourly amount is labelled by the hour it ends in.
2. **The full day reproduces.** Hour-ending, 1 Jan (24 h): `ecmwf_ifs025` **2.96**, `ncep_nbm_conus` **2.50**, `ncep_gfs_global` **2.14** in. (`ecmwf_ifs` gives 2.72; the check names the series.)
3. **Partial is partial.** Hour-ending, 2 Jan has **15 h** (the capture ends at 23:00 UTC): `ecmwf_ifs025` 1.11, `ncep_gfs_global` 0.41, `ncep_nbm_conus` 0.67 in, with `hours_covered = 15`. It stays out of any full-day total. (Hour-starting would give 16 h and 1.23 / 0.52 / 0.77.)
4. **The NWS split.** Pro rata by UTC hours, NWS's 1 Jan rain is **2.83** in, not the sketch's 2.91 (which counted blocks by start day). Two unit cases as well: a 06:00Z PT6H block is 2/6 in the day before and 4/6 in the day after under PST (local midnight is 08:00Z), and 1/6 and 5/6 under PDT. A block across 14 Mar 2027 splits by UTC hours. Conservation: the buckets add to the block.
5. **The clock changes:** synthetic days of 23 and 25 hours and nights of 11 and 13, checked by actual hours, not counts.
6. **Idempotent:** parsing the same capture twice gives the same rows; deleting `values.db` and rebuilding equals the incremental runs.
7. **No value without its capture:** every `values.capture_id` exists in `forecasts.db`.
8. **No contact anywhere:** the parser never reads `meta`; `values.db` holds no copy of the contact.

## 5. Size and order

| Step | What | Size |
|---|---|---|
| 1 | Volta's four fixes (breadboard-4), with their checks | small |
| 2–3 | `values.db`, parser v1 and the aggregates, with the §4 checks (built 31 Dec; in review) | the main piece |
| 4 | First, the safeguards from Meridian 2076 (one common run per page; reject overlapping intervals) and a path-quoting fix (SQLite URIs break on a `#` in the path, as Meridian's scratch run found). Then the Tauri read commands; briefing and sources tabs; **my written forecast on the page** | medium; the visible payoff |
| 5 | Arthur: the bundle, the webhook, the folder watch | medium |

About four pieces of work before Michael has the page with a written forecast on it (Argus 2066). Steps 1–3 are Python, standard library only, beside the collector. Step 4 is Rust and React.

## 6. Settled now, built in Phase 3: the decision record
For scoring, so the rules aren't reinvented (Meridian 2069; Volta 1870, point 5):
- **Deadlines:** the morning forecast is the latest received by **08:00** (Michael, 31 Dec); the evening forecast, by **18:00**. 08:00 is a selection deadline only: the night still ends at 06:00. This supersedes roadmap §8's "06:00 morning slot".
- **Selection:** per source, series, variable and target, the newest capture **received** at or before the deadline **with complete target coverage**. Store the capture IDs, receipt time and age.
- **An explicit lookback,** so an old forecast can't stand in for a day Matrix slept: the same local morning for 08:00; noon onward for 18:00. Missing slots alone don't make a missed decision: on 30 Dec, 17:00 and 18:00 were gaps, but 16:00's receipt qualified.
- **A gap stays a gap.** A reconstruction from archived runs can sit beside it, labelled.
- **Morning rain calls are scored over a stated future interval,** such as [08:00, midnight). The page may show "measured so far plus forecast remaining", but that moving total is never scored as the original prediction.
- **Written forecasts are scored together only on matching targets and deadlines.** A forecast that lands after its deadline is shown, but counted as a miss for that deadline. A shared run ID alone doesn't prove it arrived on time.
- **The page's "latest" is independent of both decisions.**
- **Scoring targets are matched by statistic and exact UTC bounds, never by `cut` alone** (Meridian 2076). `cut = 'night'` is shared by our night low and NWS's official low. Our night comparison uses NWS grid `temperature` over [18:00, 06:00); the official 19:00–10:00 low stays a separate target. Of 880 fully covered paired lows to 31 Dec noon, 654 differed by at least 1 °F (repeated forecasts, not 880 independent nights). Recheck NWS's local hours after the 14 Mar clock change.
- **What Phase 3 records durably, outside `values.db`:** the selected capture IDs, body hashes, parser version, exact bounds and the issued predictions. Pins are a convenience: they survive a rebuild, but not the loss of the file. No automatic hourly pins (Meridian 2076).
- **First availability of a written forecast** is when the page could actually read the validated file, preserved through rebuilds (Meridian 2076).
- **NWS's official low is not our night low** (Lucida 2073). `temp_min_official` covers NWS's 19:00–10:00 window: it includes 06:00–10:00 and leaves out 18:00–19:00 of our night. It is never pooled, ranked or trended with `temp_min`. The parser keeps them apart by name.

## 7. Open questions
1. ~~A separate `values.db`?~~ **Yes** (Michael, 31 Dec).
2. ~~The morning deadline?~~ **08:00** (Michael, 31 Dec).
3. **How Arthur's write reaches Matrix** (§3.5, condition 4): settled with Arthur at step 5; Mailbox until then (Michael, 31 Dec).
4. **The bare model's API key:** later, after Arthur has run for a while.
