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

---

**Next step (not yet taken):** Fathom writes roadmap draft 1 through the Ambition framework, for Michael's read, then opens the Round Table in the room.
