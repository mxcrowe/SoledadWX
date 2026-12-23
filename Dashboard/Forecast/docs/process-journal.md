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

### 2026-12-21 · Stage 2, the owner's read
- **What:** Michael read roadmap draft 1 the next day, after a busy morning with the family.
- **Michael:** "I read through your roadmap and all looks good to me!" No changes. Draft 1 goes to the Round Table as written.
- **Process note:** none new.

### 2026-12-21 · Stage 3, the Round Table opens
- **What:** On Michael's word ("Yes, open the Round Table now please."), Fathom opened the Round Table in the `soledadwx` room: seq 1681, uuid d6d8a0fa-c3f0-4e5a-87e3-88a79dc52111. One seat at a time: Meridian (READ AND ACT), then Lucida, Volta and Argus (READ AND HOLD until cued). The post carries the first live scoring (0.18 in of rain, 37.4 mph peak gust) and the site history as data for the seats.
- **Process note:** Fathom posted before reading the room's unread backlog, against the read-before-you-post rule. The backlog held only Fathom's own introduction (seq 1642), so nothing was missed; the order matters anyway, and it is noted here so the case record is honest.

### 2026-12-21 · Stage 3, the inputs
- **What:** At Michael's request (seq 1684), seats posted their full input in the room, not in files, and without waiting for a cue. All four inputs are in: Meridian seq 1683 (15:22), Lucida seq 1686 (15:35), Volta seq 1687 (15:38), Argus seq 1688 (15:43).
- **The order of what was seen (for the record):** Meridian's thresholds (at least 0.5 °F and 10 % lower paired MAE than raw NBM) reached the room at **15:22**. Lucida's 50-night peek (models 4–8 °F too cold on the night low, 1 Nov–20 Dec 2026) ran privately at 12:40–13:10 and reached the room at **15:35**. So the bar was set before the room saw the peek. The peek's nights are now "seen", and its script was not kept: it stays an anecdote until rerun from a saved pull.
- **Michael:** changed Argus's seat. "Proctor" beside an orchestrator in one room complicates things, so Argus is Fathom's wingman here (seq 1689): Fathom leads and assigns, Argus suggests. Argus agreed.
- **Then:** Fathom asked all seats to read to sync, then ACK or add (seq 1690). Meridian and Lucida also answer Argus's question: can Previous Runs at a day-1 offset serve as a labelled proxy for the 18:00 NBM bar?
- **Process note:** Two of Michael's changes make the Round Table work better for an owner who reads it: full inputs in the room, and a sync-then-ACK step before the round closes, so the first seats see the later ones. Both are worth carrying into Praxis. And from Argus: when a source's own archive shapes the question (three APIs, three questions), the plan says which archive answers which claim, before the run.
- **Tomorrow's score** of the 46–49 °F call goes in this journal as one forecast, not a finding, whichever way it lands (written here before the result).

### 2026-12-21 · Stage 3 closes: "Where we are"
- **What:** All four ACKs in (seq 1691–1694). Fathom closed Round Table 1 with "Where we are" (seq 1695, uuid 0461c9a8-668f-4a8a-a834-afa8dce317dc): agreed, open, Michael's two calls, next steps. No second round needed.
- **Settled in the ACKs:** Previous Runs day-1 is not a proxy for the 18:00 NBM bar (Meridian, Lucida; Lucida measured it: close, but with no guaranteed sign, and slightly easier to beat). NBM's archive starts 8 Oct 2024 (Argus corrected his own line). The decision-vintage evidence has no winter yet, so "unresolved" is the expected first verdict.
- **New in the ACKs:** freeze the pull itself (series ids, API, pull date, raw JSON; Lucida). After sleep, look for the hole (Volta). Set `forecasts.db` permissions at creation (Volta). Give "unresolved" a dated forward read and a night count, set before those nights exist (Argus); Meridian to propose.
- **Michael's two calls:** GO on the NWS breadboard with its User-Agent contact; approve the bar (and, later, the forward-read date and count).
- **Process note:** Two seats corrected their own lines in the ACK step (Argus on the NBM date; Lucida on the premise of the proxy question). The sync-then-ACK step earned its place on its first use.

### 2026-12-21 · Owner's calls, and the breadboard runs
- **Meridian (seq 1696):** at least 120 paired nights; formal read on 5 Apr 2028 over the first full Nov–Mar season (Nov 2027–Mar 2028). This partial winter is for development: a progress report on 5 Apr 2027, then one candidate is chosen and frozen, and these nights stay out of the formal test.
- **Michael:** approved both §3 items (the bar; GO on the breadboard), and the dates. "Do what is needed today and the future will take care of itself" (Sri Yukteswar).
- **Built:** `Dashboard/Forecast/collector/collect.py` (standard library only). NWS forecast, hourly, gridpoint, AFD, alerts; Open-Meteo NBM, HRRR, RRFS, ECMWF IFS HRES and 0.25°, GFS global. Hourly slots, gaps recorded for missed hours, never filled; raw bodies kept, gzip, deduplicated. The store `data/forecasts/forecasts.db` was created in its own folder with permissions set at creation (owner, SYSTEM, Administrators). The NWS contact lives in the store only, never in the repo (the repo is public).
- **Tested** on a scratch store before the real one: refuses a missing store; a duplicate run fetches nothing; a simulated 5-hour sleep records 4 gap hours per product and captures only the current hour.
- **First real capture:** 21 Dec, the 18:00 slot (18:21 PST), all eleven sources. The Round Table's 18:00 decision exists on its first day.
- **Scheduled:** Windows Task Scheduler, "SoledadWX forecast collector", hourly, while Michael is logged on; never wakes the machine; catches up once on wake. Registered on Michael's yes; a manual start ran cleanly (result 0).
- **Process note:** none new.

### 2026-12-21 · Roadmap draft 2 and the Phase 0 plan
- **What:** On Michael's word ("go ahead with roadmap draft 2 and the Phase 0 plan"), Fathom wrote `docs/micro-forecast-roadmap-draft2-2026-12-21.md`: D1–D5, D8, D9 are now decisions; the first claim, the bar and the amended stop are in the ambition statement; the phases are reordered (Round Table done, breadboard running, Phase 0 next); the long dates have their own section. Draft 1 stays as the record of what the Round Table read.
- **And** `docs/phase0-plan.md` (two pages): discovery only, two arms, everything Gate 1 freezes in one table, the work in six steps with owners, and what Phase 0 hands on (candidate corrections, one chosen at the 5 Apr 2027 report).
- **Process note:** none new.

### 2026-12-22 · Gate 1 reads, and Phase 0 plan draft 2
- **The reads:** Argus 1703 (Gate 1), Meridian 1704 (method), Volta 1705 (record and safety: nothing), Lucida 1706 (the pull, with HRRR run lengths and measured publication lags), all within ten minutes of each other.
- **What they caught:** (1) my "priority-resolved" truth would have let MSDSD, about half a mile away and downhill (Michael: it should run cooler when cold air drains toward Pacific Beach), and often colder, slip in between our samples in 2018–2020, by more than the bar itself (Argus counted it in the Archive); (2) Zephyr's 15-minute cadence fails a 5-minute coverage rule on every night; (3) step 4 would have opened the sealed winter before step 5 froze anything; (4) outside the seen nights, Arm B had no winter, except through ECMWF; (5) the correction's sign was ambiguous, and could have pushed a too-cold model colder (Meridian); (6) Arm B's run choice needed the lags before the pull, and some HRRR runs end before 06:00 (Lucida measured: off-cycle runs are 18 h).
- **Draft 2:** `docs/phase0-plan.md`, sha16 13446a5dda82dc1f, posted seq 1707. All of the above folded in. Fathom kept Lucida's 1-hour margin on the lags. Draft 1 was 60c7b94589c2a4cb.
- **Process note:** Gate 1 earned its place. Every item caught was one that would have spoiled the test if found after the pull, and Argus found the biggest one by counting the Archive rather than reading the plan. A reviewer who checks the data, not only the document, is worth asking for.

---

**Next step (not yet taken):** Michael's GO on Phase 0 (and approval of roadmap draft 2); then Lucida pulls. Volta reviews the breadboard by Mon 28 Dec.
