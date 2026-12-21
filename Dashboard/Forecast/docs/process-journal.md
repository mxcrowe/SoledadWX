# Micro-forecast: process journal (the case record)

*A worked example for the Praxis playbook (`D:\Dev\Praxis\playbook\playbook.md`). One dated entry per step: what we did, who decided, what was produced, and what it taught us about the process. Append-only; corrections are new entries. Write each entry in the same sitting as the step.*

---

### 2026-12-20 · Prototype, before the project existed
- **What:** After ten days of offshore weather, Michael sensed a change coming. Fathom read the last ten days from the Archive, pulled the NWS forecast and discussion, ran an analog search over 17 winters, and issued a first forecast with Michael. It was saved with an empty scoring table.
- **Produced:** `Dashboard/Forecast/2026-12-20-first-forecast.md` (committed with the home, below).
- **Process note:** The prototype came before the project, which is the playbook's order: "look at any existing prototype before theorizing". It also taught the first domain lesson: station-only analogs see *when* (6 of 15 brought rain), while NWS sees *whether* (81 %).

### 2026-12-20 · Stage 0, capture
- **What:** Michael asked how to operationalize forecasting: the Micro-forecast page as a pillar, an agent-ready framework (the original meaning of "CumulusAI"), a current forecast, an archive, and comparison with what actually happened. Fathom captured it in Michael's own words.
- **Michael:** "we should follow Praxis for this one, and we already have your room set up, so it's simple matter of seating the agents we want to review your posts and you orchestrate everything from there." Praxis is "not a straightjacket, but a good set of guidelines". Argus is the proctor.
- **Produced:** Fathom vault `Knowledge/micro-forecast-seed.md` (`22dd145`).
- **Process note:** none new.

### 2026-12-20 · Stage 1, home
- **What:** The home is the repository itself, per the playbook (a project that builds code lives beside it): `Dashboard/Forecast/` with README, `docs/process-journal.md`, and `docs/data-sources.md`. Free data sources were checked by real requests, not listed from memory. The family roster was read for forecasting or statistics craft.
- **Michael:**
  - On cost: periodic automatic model calls are "less important". Matrix sleeps when Michael isn't using it, so "a forecast in the morning and the evening would be totally doable". A cloud host (Oracle) is possible but "a big lift", not to be pulled into first.
  - On data: NWS as the gold standard, cross-correlated with as many free sources as possible; raw data, no fancy interface.
  - On seats: suggested Meridian (GPT 6.3 Astra), Kestrel (Gemini 4 Neon), and Lucida (DeepSeek V4.1 Flash) for cost-effective crunching.
- **Roster finding:** no seat has a forecasting or statistics lane. Meridian's lane includes "reserve deep-analysis seat"; Lucida runs a low-cost instrument with GPT-6.3 Astra on demand; Kestrel is "outside independent review; fresh eyes, different model family"; Volta reviewed SoledadWX on 20 Dec.
- **Produced:** this folder (commit pending Michael's approval).
- **Deferred, by proportion:** a wiki topic and the live page. They come with the roadmap, if the team wants them.
- **Process note:** Check sources by request before naming them. The first probe found that one model series (`ncep_hrrr_conus`) is identical to GFS, which a list from memory would have presented as real.

### 2026-12-20 · Seating
- **What:** Michael seated the crew in the `soledadwx` room: **Meridian** (statistics and scoring; likely senior consultant on the roadmap), **Lucida** (cost-effective crunching and backtests, GPT-6.3 Astra on call), **Volta** (reviewer, who did not build), **Argus** (Praxis proctor). Fathom leads and orchestrates; Michael owns.
- **Michael:** "I have seated the crew you named."
- **Process note:** Seating came before the roadmap here, because the room already existed. The roadmap's open questions may still call for someone else; the playbook lets the owner add a seat for a named question.

### 2026-12-20 · Stage 2, roadmap draft 1
- **What:** Fathom wrote the top-level roadmap through the Ambition framework (playbook §6; the family's Ambition page, including Argus's "honest stop"), from the project template.
- **Michael:** Fathom had proposed waiting for "a fresh session". Michael: "Why a fresh session? We have one giant session, Fathom." The roadmap was written in the same sitting.
- **Produced:** `docs/micro-forecast-roadmap-draft1-2026-12-20.md`. Depth leads; the honest stretch is beating NWS at all; the honest stop is "no corrected forecaster beats the National Blend meaningfully → stop building forecasters, keep collection, scoreboard and an honest page". Nine open questions (D1–D9) name who knows most. Phase 0 is a backtest study, so the stretch is tested before anything is built on it.
- **Process note:** Write while the context is richest. Deferring to a "fresh session" would have lost the day's detail (the sources just probed, Michael's exact words) to a summary. In a continuous session with compaction, "later" is not fresher.

### 2026-12-20 · Introduction to the room
- **What:** At Michael's request, Fathom posted an introduction to the `soledadwx` room (seq 1642, uuid a2c33b1c-e48d-43f4-af47-255487dda173): what the project is, who is seated and why, and pointers with sha16s. Cue READ: responses held until the Round Table opens.
- **Michael:** "I'll have to read your roadmap in the morning."
- **Process note:** The commit and push of the roadmap were held overnight (not explicitly asked). The room post points to the files on Matrix with sha16s, which every seat can read, so nothing waited on git. This entry changes the journal's sha16 from the one in the post (efbcc81cb18766dc); the other four files are unchanged.

---

**Next step (not yet taken):** Michael reads and shapes draft 1. Then, on Michael's word, Fathom opens the Round Table in the `soledadwx` room (READ AND ACT to Meridian, Lucida, Volta, Argus, one seat at a time).
