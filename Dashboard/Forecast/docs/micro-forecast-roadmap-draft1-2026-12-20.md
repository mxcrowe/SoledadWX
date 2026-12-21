# Micro-forecast: the program roadmap

*Draft 1 · 2026-12-20 · Fathom (lead) · for Michael's read before the Round Table. Nothing here is decided until Michael says so.*

---

## 1. The goal (Michael)

> "All along we had a placeholder page for the Micro-forecast, so it's a pillar of the plan. And the project was called CumulusAI in part because it was supposed to be an agent-ready framework for forecasting local weather given both our local DB and the forecast data and models. Immediately I see the forecast page showing the 'Current Forecast', but we probably want to have access to archives, too. And comparing our forecasts to the reality that actually unfolded would be super instructive."

**The goal behind the goal (Altitude):** *to know this hill.* The question is not only "what will the weather be on Mt Soledad", but "where, how much, and in what weather does this hilltop differ from what the grid forecasts say", measured and not guessed. The forecasts are the instrument; that knowledge is the product. When it works, Michael can look at the page and know which forecast to trust tomorrow, and why. Any agent in the family can take the forecast desk and be held honest by the same scoreboard.

## 2. What it is, and how it works

Five parts, in the order data flows:

1. **Collect.** While Matrix is awake, a collector saves what the public forecasters say about our spot: the NWS point and hourly forecasts and the San Diego forecast discussion, and the models through Open-Meteo (ECMWF, GFS, the National Blend, GEM, ICON, ensembles). Every snapshot is kept with the time it was issued. **When Matrix wakes, it catches up:** Open-Meteo's *previous runs* and *historical forecast* services can supply the model runs issued while it slept. NWS text cannot be caught up that way, so NWS is the one source the sleep costs us.
2. **Keep.** Forecasts become data, like observations: who issued it, when, for which hours, which variable, the value or range or probability. They are never edited after issue.
3. **Issue.** Several forecasters write into the same table:
   - **NWS as-is**: the baseline to beat.
   - **The raw models**: each one as its own forecaster.
   - **Soledad-corrected guidance**: learns from the scoreboard how each source misses on our hill, by season, lead time and weather type (marine layer, Santa Ana, frontal), and corrects for it. This is the classic method of real forecast offices (model output statistics), and the likeliest place we win.
   - **Analogs**: today's look against 17 winters, as on 20 Dec.
   - **The forecast desk**: deliberate forecasts by Michael and Fathom, or any seated agent, issued from a *forecast context bundle* (recent station readings, analogs, model guidance, the NWS discussion) and written with their reasoning. Michael's own sense of the weather is a forecaster too.
4. **Verify.** Each forecast is scored against what the station recorded, using the Archive's quality-checked rollups and observations, by variable and by lead time. Scores accumulate per forecaster.
5. **Show.** The Micro-forecast page: **Current Forecast** (a consensus, with each forecaster's call beside it and the spread as honest uncertainty), **Forecast Archive** (any past forecast, beside what happened), and **Scoreboard** (who beats whom on this hill, at which range, for which variable).

## 3. Why we want it: the gap it fills

- **No one forecasts this hill.** NWS forecasts a grid cell of about 2.5 km; the models' cells are larger. Mt Soledad is a 522 ft hilltop above the coast, often above the marine layer at night and inside it at dawn. On 20 Dec every model and NWS put our coming lows near 42 °F. Fathom's hilltop call is 46–49 °F. Nobody knows today who is right, and nobody is keeping score.
- **The Archive is unused for prediction.** Seventeen years of quality-checked local weather can teach what the grid misses, but only if forecasts are kept beside it.
- **"CumulusAI" was a promise.** The framework was meant to be agent-ready. This is where that is kept.
- **What stays:** NWS remains the gold standard and the baseline. We forecast beside them, not instead of them. Warnings and hazards stay theirs; the page links to them, not around them.

## 4. What we inherit, and the lessons Michael brings

**Inherited, already built:**
- The Archive: 30.3M observations, 2009→now, quality-checked daily rollups, `source_priority`, and `quality_periods`. Verification stands on months of work making these honest.
- The Monitor's patterns: Backfill (find the hole, fill it, record the attempt), dirty-day refresh, read-only queries.
- The 20 Dec prototype: `2026-12-20-first-forecast.md` and the analog script; the first lesson that **local signals tell *when*, the big picture tells *whether*.**
- `docs/data-sources.md`: free sources checked by request, and the suspect HRRR series.

**Michael's lessons, in Michael's words where possible** (these outrank the lead's design instinct):
- **Matrix sleeps** when Michael isn't using it. A morning and an evening forecast is the rhythm. A cloud host (Michael's unused Oracle account) is possible but "a big lift", and is not to pull us into a local minimum.
- **Model calls cost money**, and a bare API call has no broad context. Periodic automatic agent calls are "less important"; deliberate forecasts between Michael and Fathom "maybe that's enough".
- **Raw data over interfaces.** "You don't need a fancy interface, just access to the raw data."
- **NWS is the gold standard**, cross-correlated with every free source we can reach.
- **Proxy data beats a hole; label it honestly** (Michael's standing rule for the Archive, and it applies to forecasts: a rougher source is better than none, if it is named).
- **Praxis is "not a straightjacket, but a good set of guidelines."**

## 5. Open design questions for the Round Table

| # | Question | Who knows most |
|---|---|---|
| **D1** | **Scoring.** Which scores, for which variables? A starting proposal: mean absolute error for daily max/min temperature; Brier score for rain/no-rain probability; amount error on wet days; peak-gust error. Skill is reported against NWS, against persistence ("tomorrow like today"), and against climatology. Verify against QC'd rollups, raw observations, or both? | **Meridian** |
| **D2** | **Storage.** Forecasts inside the Archive (one database, simple joins), or a separate `forecasts.db` attached for queries (the Archive "is the thing everything else exists to protect")? The schema for issues, valid times, values, ranges and probabilities. | **Meridian, Volta** |
| **D3** | **The backtest.** How far back do archived forecasts go per model (GFS from 2018 is confirmed), and do they cover NBM and ECMWF? Is the HRRR series real? What does a multi-year backtest of raw guidance against the Archive show: where, when, and by how much does each source miss on this hill? | **Lucida** |
| **D4** | **The correction method.** Simple bias by season × lead time × weather type, regression, or something learned? How do we keep it from overfitting 17 years of one station, and how do we detect weather type (marine layer, Santa Ana) from the station itself? | **Meridian, Lucida** |
| **D5** | **Where collection runs.** In the Monitor (Rust, already wakes every 30 minutes, already handles sleep) or a Python script (where the Archive's scripts live)? What catch-up on wake can and cannot recover? | **Fathom, Volta** |
| **D6** | **The forecast desk.** What goes in the context bundle; how a desk forecast is issued and stored; cadence (morning and evening, plus "the station sees a change"); a cost cap if scheduled agent runs are ever used. | **Fathom, Michael** |
| **D7** | **The page.** What the Current Forecast shows first; how consensus is formed (weighted by each source's score?); how uncertainty is drawn. Pictures before code. | **Michael** |
| **D8** | **Long range.** Do CPC 6–10 and 8–14 day outlooks and the 45-day seasonal belong on the page, given their low skill? Scored, or shown as context only? | **Michael, Meridian** |
| **D9** | **Safety.** New outbound requests from the Monitor (no keys needed for these sources); request politeness and rate limits; nothing new reaching the Dashboard's CSP. | **Volta** |

## 6. Ambition statement

- **Depth leads.** Operate as a forecast-verification scientist would: raw forecasts against raw and quality-checked observations, proper scores, skill against honest baselines (persistence, climatology, NWS), and multi-year backtests before any claim. *Produce new knowledge:* the measured character of this hill's weather against the grid. That has not been written down anywhere.
- **Altitude:** know this hill (§1). The page and the scoreboard are how that knowledge shows.
- **Range:** meteorology (regimes, the marine layer, fronts), statistics (verification, bias correction, overfitting), software (collection, storage, the Monitor), and design (a forecast page you can read in a glance). Seated as fields, not personas: Meridian (statistics and design review), Lucida (crunching), Volta (independent review), Fathom (build and orchestration), Michael (the eye, and a forecaster in their own right).
- **Speed:** chosen for one thing only, the **collector**, because NWS forecasts not saved are gone. A breadboard collector, labelled non-final, may start right after the Round Table, before the full plan. Everything else goes at the pace of evidence.
- **Honest stretch:** *beating NWS at all.* Their forecasters are good, and the National Blend is already bias-corrected. I assess a measurable edge as likely for overnight lows and marine-layer mornings, plausible for rain timing, and a stretch for rain amounts and anything past three days. I will attempt it anyway, and the backtest (D3) is where it gets studied before we build on it.
- **Cost band:** data is free. The build is Fathom's time in sessions Michael is already in. Backtests go to Lucida, at low cost. Agent forecasts are deliberate desk sessions; scheduled agent runs are not in scope until the scoreboard shows they would earn their keep, and they would get a stated monthly cap first. No cloud host in this program.
- **Honest stop:** if the backtest shows that no corrected forecaster beats the National Blend by a meaningful margin on any variable at any range (Meridian to define "meaningful" in D1), we **stop building forecasters** and narrow to what still has value: the collector, the archive of forecasts, the scoreboard, and an honest page showing NWS and the models side by side. That is still more than anyone has for this hill.

## 7. The team: small per phase, expertise pulled in as needed

**Standing:** **Michael** is owner: the goal, the opening post, the GO gates, and the eye. **Fathom** leads and orchestrates: process, plans, measurement, and the build. **Argus** is the Praxis proctor: keeps the method honest and proportionate.

| Who | Strength | Likely called for |
|---|---|---|
| **Meridian** | Architecture and code review; the roster's reserve deep-analysis seat | D1, D2, D4, D8; senior consultant on this roadmap and the phase plans, if Meridian agrees |
| **Lucida** | Low-cost instrument with GPT-6.3 Astra on call; independent reader | D3 and D4: the backtests, the bias tables, the heavy crunching |
| **Volta** | Independent review; proved on 20 Dec | D2, D5, D9; review of each phase after the run |

**Proposed seating for the first two phases:** the full crew for the Round Table; then Lucida and Meridian for the study (phase 0), with Volta reviewing its claims. (Michael seats each phase.)

## 8. Phases (top level only; each phase gets its own plan when it opens)

0. **Study: is there an edge?** Answers D3 and the honest stretch. A multi-year backtest of archived model forecasts against the Archive: bias and error by variable, lead time, season and weather type. Ends with a short findings page, reviewed by Volta, and a go/narrow call by Michael against the honest stop.
1. **Round Table on this roadmap.** Settle D1–D9, or carry them as named items to Michael. *(Phase 0's study design can be settled here too; the order of 0 and 1 is Michael's call.)*
2. **Collect and keep.** The collector, the forecast store, catch-up on wake. Breadboard first, labelled; then the version of record.
3. **Verify.** Automatic scoring against the station; the scoreboard as data, before any page.
4. **Forecasters.** Soledad-corrected guidance, then analogs, each scored from day one.
5. **The page.** Current Forecast, Archive, Scoreboard, designed with pictures first.
6. **The forecast desk.** The context bundle and the deliberate morning and evening forecasts, scored beside everything else.

**Later, not in this program:** a cloud host, scheduled agent forecasts, real HRRR/RRFS ingestion from raw files, and long range (unless D8 brings it in).

---

*Responses and changes come after Michael's read. The Round Table opens in the `soledadwx` room only when Michael says so.*
