# Micro-forecast: the program roadmap

*Draft 2 · 2026-12-21 · Fathom (lead) · Round Table 1 folded in (soledadwx seq 1681–1697). For Michael's approval as the roadmap of record. Draft 1 (`micro-forecast-roadmap-draft1-2026-12-20.md`, sha16 9cc0b0dd247cabfc) stays as the record of what the Round Table read.*

**What changed from draft 1:** the open questions D1–D5, D8 and D9 are now decisions (§5); the first claim, the bar and the stop are defined, and approved by Michael (§6); the phases are reordered around what exists now: the Round Table is done and the collector is running (§8); the long dates are set (§9); Argus is Fathom's wingman, and Meridian is senior consultant (§7).

---

## 1. The goal (Michael)

> "All along we had a placeholder page for the Micro-forecast, so it's a pillar of the plan. And the project was called CumulusAI in part because it was supposed to be an agent-ready framework for forecasting local weather given both our local DB and the forecast data and models. Immediately I see the forecast page showing the 'Current Forecast', but we probably want to have access to archives, too. And comparing our forecasts to the reality that actually unfolded would be super instructive."

**The goal behind the goal (Altitude):** *to know this hill.* Where, how much, and in what weather does this hilltop differ from what the grid forecasts say: measured, not guessed. The forecasts are the instrument; that knowledge is the product. When it works, Michael can look at the page and know which forecast to trust tomorrow, and why. Any agent in the family can take the forecast desk and be held honest by the same scoreboard.

## 2. What it is, and how it works

Five parts, in the order data flows:

1. **Collect.** While Matrix is awake, a collector saves what the public forecasters say about our spot, every hour: NWS (forecast, hourly, gridpoint, the San Diego discussion, alerts) and six models through Open-Meteo (NBM, HRRR, RRFS, ECMWF IFS HRES and 0.25°, GFS global). **Running since 21 Dec 2026, 18:00.** An hour the machine slept is stored as a gap. Model values for those hours can be reconstructed later from Open-Meteo's archives, labelled as reconstructed. **NWS text cannot be caught up at all**, so NWS is the one source the sleep costs us.
2. **Keep.** Forecasts are data, in their own store, `data/forecasts/forecasts.db`, beside the Archive and never inside it. Raw responses are kept whole. A forecast is never edited after issue.
3. **Issue.** Several forecasters write into the same store: **NWS as-is**; **the raw models**, each its own forecaster; **Soledad-corrected guidance** (the classic method of real forecast offices: learn how each source misses on our hill, and correct for it); **analogs** from 17 winters; and **the forecast desk**, deliberate forecasts by Michael and Fathom or any seated agent, written with their reasoning.
4. **Verify.** Each forecast is scored against what the station recorded, with the Archive's quality-checked observations.
5. **Show.** The Micro-forecast page: **Current Forecast**, **Forecast Archive**, and **Scoreboard**.

## 3. Why we want it: the gap it fills

- **No one forecasts this hill.** NWS forecasts a cell about 2.5 km across; the models' cells are larger. Mt Soledad is a 522 ft hilltop above the coast, often above the cold air at night.
- **A first hint, not a finding:** in Lucida's 50-night peek (1 Nov–20 Dec 2026), every 3 km model ran 4–8 °F too cold on the night low, and was right at midday. If that is the hill's habit and not a warm spell's, it's exactly what a corrected forecast can use.
- **The Archive is unused for prediction.** Seventeen years of quality-checked local weather can teach what the grid misses, but only if forecasts are kept beside it.
- **What stays:** NWS remains the gold standard. We forecast beside them, not instead of them. Warnings and hazards stay theirs; the page links to them.

## 4. What we inherit, and Michael's lessons

**Inherited:** the Archive (30.3M observations, 2009→now, QC'd rollups, `source_priority`, `quality_periods`); the Monitor's lessons (find the hole after sleep, never trust "the newest row is current"); the 20 Dec first forecast; `docs/data-sources.md`; and now `data/SITE_HISTORY.md`, the dated changes around the station.

**Michael's lessons** (these outrank the lead's design instinct):
- **Matrix sleeps.** A morning and an evening forecast is the rhythm. A cloud host is possible later, but "a big lift", and not to pull us into a local minimum.
- **Model calls cost money.** Deliberate desk forecasts between Michael and Fathom, "maybe that's enough".
- **Raw data over interfaces.**
- **NWS is the gold standard**, cross-correlated with every free source we can reach.
- **Proxy data beats a hole; label it honestly.**
- **Michael's memory of the site is data**, written down in SITE_HISTORY.
- **Praxis is "not a straightjacket, but a good set of guidelines."** And: "Do what is needed today and the future will take care of itself" (Sri Yukteswar, via Michael, 21 Dec).

## 5. Decisions from Round Table 1

Full text in the room: Meridian 1683, Lucida 1686, Volta 1687, Argus 1688, ACKs 1691–1694, "Where we are" 1695, dates 1696.

| # | Decided | From |
|---|---|---|
| **D1** Scoring | The first claim is one number a night (§6). For every forecast: paired comparisons on the same nights, with scheduled, paired and excluded counts. Point forecasts: MAE and signed error. Rain: Brier score, never adding hourly probabilities. Ranges: inside/outside and distance. The full scorecard is a draft for Phase 3; only what Phase 0 needs is frozen now. | Meridian, Argus |
| **D2** Storage | Separate `forecasts.db`, one writer; the Archive opened read-only; the Monitor untouched. Four records: capture, issue and values, decision, verification. Every row names its API, series id and lead. A corrected observation appends a new verification; the forecast never changes. | Meridian, Volta |
| **D3** Backtest | Archives are deeper than draft 1 assumed: HRRR and ECMWF from 2018, GFS global from 2022, NBM from Oct 2024, RRFS from Oct 2026. HRRR is real; `gfs_seamless` is HRRR then GFS, never its own forecaster. Three APIs answer three questions (Historical Forecast, Previous Runs, Single Runs). The exact 18:00 vintage exists only in Single Runs, from 2 Apr 2026. NWS cannot be backtested. | Lucida |
| **D4** Correction | Start with the raw model plus the median of past errors; then season; then one weather feature at a time, shrunk toward the pooled value. The rival to beat: carry forward part of the station's 18:00 "now-error". Features use only what the station sees by 18:00. Site eras and SITE_HISTORY dates are in the record. | Meridian, Lucida |
| **D5** Collection | A Python script on a scheduled task, not in the Monitor. Built and running (Phase 2 breadboard). | Volta |
| **D6** The desk | **Open**, for its phase. | Fathom, Michael |
| **D7** The page | **Open**, for its phase. Pictures before code. | Michael |
| **D8** Long range | A small, optional regional outlook below the forecast (CPC 6–10 and 8–14 day, original probabilities and dates), off the hilltop scoreboard. The 45-day series deferred. | Meridian |
| **D9** Safety | No keys; never near the Ambient key path; identifying User-Agent with a contact for NWS (stored locally, not in the public repo); cache headers honoured; far below Open-Meteo's free limits. The Dashboard never fetches these sources; the page reads local data. The store's permissions are set at creation. | Volta |

## 6. Ambition statement

- **Depth leads.** Operate as a forecast-verification scientist would: proper scores, honest baselines, the bar set before the data is seen, and multi-year evidence before any claim. *Produce new knowledge:* the measured character of this hill's weather against the grid.
- **Altitude:** know this hill (§1).
- **Range:** meteorology, statistics, software, design, held by Meridian, Lucida, Volta, Fathom and Michael (§7).
- **Speed:** for one thing only, the collector, because NWS forecasts not saved are gone. It started on 21 Dec, the day Michael said GO.
- **The first claim:** at 18:00 local, can we predict the coming night's low (18:00 to 06:00) better than the National Blend?
- **The bar (approved by Michael, 21 Dec):** paired MAE at least 0.5 °F *and* 10 % lower than raw NBM on the same nights, and better than its own raw parent model; the 95 % interval, from resampling whole weeks, with its lower bound above zero. Set by Meridian at 15:22, before the room saw any data.
- **Honest stretch:** *beating NWS at all.* A win over NBM earns a forward trial against NWS; only matched NWS evidence earns an NWS claim.
- **Cost band:** data is free; the build is Fathom's time in sessions Michael is already in; backtests are Lucida's, at low cost; no scheduled agent runs until the scoreboard shows they'd earn their keep, and then with a monthly cap; no cloud host in this program.
- **Honest stop (amended):** clears the bar → forward trial against NWS. Upper bound below the bar → narrow that lane. Straddles the bar, or too little history → **unresolved**: park model building, keep collecting. **Collection never stops.** The stop is decided only on forecasts as they stood at 18:00, and the formal read has a date (§9).

## 7. The team

**Michael** is owner: the goal, the GO gates, the eye, and a forecaster in their own right. **Fathom** leads and assigns: process, plans and the build. **Argus** is Fathom's wingman (seq 1689): reads for proportion, gates and the record, and suggests. **Meridian** is senior consultant: method and statistics. **Lucida**: the backtests and heavy crunching. **Volta**: independent review of each phase after it runs. Short phase plans; no Round Table per phase.

## 8. Phases

| | Phase | State |
|---|---|---|
| 1 | **Round Table** on this roadmap | **Done** (21 Dec) |
| 2a | **Collect: breadboard** | **Running** since 21 Dec, 18:00. Volta reviews it by 28 Dec. |
| 0 | **Study: where does the grid miss the hill?** Two arms, discovery only; does not decide the stop. | **Next.** Plan: `docs/phase0-plan.md`, for Gate 1. |
| 2b | **Collect: version of record.** Parse raw captures into values; the decision record at 18:00; the 06:00 morning slot. | After Phase 0's plan clears Gate 1. |
| 3 | **Verify.** Automatic scoring against the station; the scoreboard as data, before any page. | Before the 2027 progress report. |
| 4 | **Forecasters.** Corrected guidance, then analogs, each scored from day one. One candidate frozen for the formal season. | Candidate frozen by 1 Nov 2027. |
| 5 | **The page.** Current Forecast, Archive, Scoreboard; pictures first. | When there is a scoreboard to show. |
| 6 | **The forecast desk.** Context bundle; deliberate morning and evening forecasts, scored beside everything else. | Can start any time, informally; formally after Phase 3. |

**Later, not in this program:** a cloud host, scheduled agent forecasts, raw HRRR/RRFS files.

## 9. The long dates

- **5 Apr 2027 · progress report** on this partial winter: coverage, gaps, exploratory results. One candidate method is chosen and its update rule frozen before the formal season. These development nights stay out of the formal test.
- **1 Nov 2027 to 31 Mar 2028 · the formal season**, 152 nights by evening date.
- **5 Apr 2028 · the formal read**, on at least 120 paired nights (at least 20 each month): the candidate, its raw parent, and coherent NBM available by 18:00, against the same QC'd station low. The bar is applied once, then. Too few nights, or an interval that straddles the bar, means unresolved, and collection continues.

---

*Michael approves this draft as the roadmap of record, or shapes it. Phase 0 opens when its plan clears Gate 1.*
