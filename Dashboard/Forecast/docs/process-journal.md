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

### 2026-12-22 · The plan's own hash
- **What:** Fathom edited the plan after posting it in 1707 (the MSDSD distance and "downhill", from Michael). Argus checked the file on disk and found a different hash (seq 1711): "Please post the hash of the version Michael is approving, so his GO, Lucida's pull and the journal all name the same bytes."
- **Fathom** posted the current hash and the one sentence that changed (seq 1774, 23 Dec).
- **Process note:** freezing a document means freezing its bytes. A GO names a hash, and any edit after posting gets a new hash posted before anyone acts on it.

### 2026-12-23 · GO on Phase 0, and step 3
- **Michael:** "GO on Phase 0, sha16 387d4805e0ae9ef2." Fathom checked the file on disk against the hash, then carried the GO to the room (seq 1775). Phase 0 is open; Lucida has the pull.
- **Step 3 (Fathom):** `Dashboard/Forecast/phase0/station_nights.py` built `data/forecasts/phase0/station_nights.csv` (sha16 4199a35ca9a0073e; 3,582 nights, 2017-03-01 to 2026-12-20) and `truth_record.json` (sha16 930a7245351209d1; the Archive's state, the rules, the counts), from the Archive read-only, on-site sources only. Posted seq 1776.
- **Checks:** clock-change nights are 13 h and 11 h as they should be; the eligible-night counts per winter match Argus's independent count in 1703 exactly (83, 98, 93, 109, 113, 148, 141, 147); the "record low" night of 2019-02-18 reads 41.4 °F on-site, not MSDSD's 37.0.
- **Also:** `data/forecasts/` is now git-ignored: the store holds the NWS contact, and pulls are large. Scripts and docs stay in git.
- **Process note:** none new.

### 2026-12-23 · Steps 1, 2 and 4 (Lucida), and two rulings on frozen rules
- **Lucida (seq 1777, commit 2c2b610):** the pull (manifest sha16 943941f84ee70b3e; 32 Arm A files; 2,150 Arm B nights, 4 with no run, 153 recorded fallbacks), the data dictionary, and the raw errors with 2025–26 sealed out. Headline: every model but GFS runs too cold on winter nights, by 3.5–4.5 °F in Arm A, two to three times its summer error, and the error grows through the night; GFS runs warm all year. Arm B, at decision lead, is in the same family.
- **Ruling 1, the coverage clause** ("every corresponding model hour present", §2). It means the *forecast* must have every hour of the night, and Lucida's step 4 already applies it (a night is skipped if any model hour is null). Station eligibility stays as shipped. *Separately*, the station-side diagnostic (`min_modelhour_f`) was missing on 1,374 eligible nights because Fathom's step 3 matched each hour to a sample within *half* a cadence, and 5-minute timestamps jitter across the hour. **Change:** within one cadence. *Disclosed:* this was decided after Lucida's diagnostic numbers were seen. It touches only the diagnostic, not the primary truth, the eligibility or the bar.
- **Ruling 2, PDT and the picks.** The frozen thing is the rule (init + 22 Dec measured lag + 1 h ≤ 18:00 *local*, reaching 06:00); the picks in §2 were derived for 18:00 PST. In PDT, 18:00 local is 01Z, so on PDT nights the rule moves two picks: IFS to 12Z, and NBM to the latest cycle that passes, which is 23Z E (NBM runs hourly; 23Z + 0.95 h + 1 h = 00:57Z), or the next earlier cycle Single Runs actually holds. Checked: HRRR 21Z, GFS 18Z, IFS 0.25° 12Z and RRFS 12Z still pass in PDT. **Lucida re-pulls those nights by the rule.** The lags stay the 22 Dec measurements, as frozen; Lucida's 23 Dec recheck is recorded, not used.
- **Process note:** a frozen rule with an example table invites the table to be read as the rule. Freeze the rule, and label derived tables as illustrations.

---

### 2026-12-24 · Step 4 rerun, PASS, and the step 5 freeze
- **Lucida (1795, commit 3169b73):** the PDT re-pick by the rule (IFS 12Z on 710 nights; NBM 21Z on 210 and 18Z on 3, since Single Runs holds NBM only every 3 hours), the one-cadence matcher, and step 4 rerun. Arm A unchanged; Arm B moved by hundredths (IFS MAE 2.12 → 2.08). Manifest sha16 09b8c14480c26d47.
- **Meridian (1797): step 4 PASS.** Checked against the plan's hash and both rulings; all 923 PDT picks verified. Only IFS HRES has winter training at evening lead (159 nights); winter NBM at decision lead stays unresolved. Proposed k = 15 and fraction = ½, fixed in advance.
- **The freeze:** `docs/phase0-step5-freeze.md`, sha16 5085fcad225212c8, written by Fathom before 2025–26 was opened by anyone. The rivals, k = 15 and ½ (Meridian's proposals, accepted), the weather classes from physical reasoning without looking at any feature distribution, the treatment of mixed, missing and empty groups, common nights per model and arm, the spot-date check, and every report. For Meridian's review before the single scoring pass.
- **Process note:** none new.

---

### 2026-12-24 · The freeze, version 2
- **Meridian (1800):** one required change. Version 1's Arm A bullet said its corrections were "fitted and scored on the holdout", which contradicts the training rule two lines above and, taken literally, would let a correction learn from the errors it is asked to predict. Meridian supplied the replacement text.
- **Version 2:** `docs/phase0-step5-freeze.md`, sha16 75084a985fa4f728. That one bullet replaced with Meridian's text, word for word; nothing else changed. Still written before 2025–26 was opened by anyone. For Meridian's PASS on the change.
- **Process note:** a sentence written loosely in a freeze can contradict the rule beside it. The reviewer reads it as an instruction, literally, and that's the right way to read it.

---

### 2026-12-24 · PASS, the spot dates, and GO on the scoring pass
- **Meridian (1802): PASS** on freeze version 2, sha16 75084a985fa4f728. Meridian confirmed the change was the only one by rebuilding version 1's exact hash from version 2.
- **Lucida (1803):** the nine spot dates are the 15th of each month, Apr–Dec 2026. None falls in the Nov 2025–Mar 2026 holdout, so nothing is removed. Fathom checked.
- **Fathom (1804): GO** on the single scoring pass under freeze sha16 75084a985fa4f728, after checking the file on disk against the hash.
- **Process note:** none new.

---

### 2026-12-24 · The single pass, and the findings
- **Lucida (1805, commit 7622818):** the single scoring pass under freeze 75084a985fa4f728. 147 common holdout nights, no exclusions. Report sha16 e50bf054cf8db1a7.
- **Findings (step 6):** `docs/phase0-findings.md`, sha16 3a1218524b3f0f1d, by Fathom. The simple pooled correction works out of sample for every model (ECMWF HRES at 6 pm: 4.20 → 2.82); the splits add nothing; the now-error nudge helps less; NBM at 6 pm is unresolved; corrected GFS is the best short-lead forecast, which is unresolved at 6 pm; possible drift is flagged. For Meridian, then Volta, then Michael.
- **First forecast scored**, four of six windows: the low inside the range (46.0 °F; NWS 4 °F too cold); highs and humidity open to Christmas night.
- **Process note:** three wording checks against the tables before posting (a range that missed NBM's February, "a third" that was 40 %, "0.15" that was 0.2). Read every number back against its table.

---

### 2026-12-25 to 27 · The front door, and Lucida's number check
- **Argus (1842):** proportion read. Right for reviewers; for Michael, add a short front door. Added: "For Michael, first" (sha16 41f3d34ebd378f6e, 1843). No new claims.
- **Lucida (1847):** every table quoted exactly. Fixes taken: summer ratio "two to three times" was 2.3–5.0× (Lucida's own sentence from 1777, quoted faithfully); RRFS −4.15 rounds to −4.1; the evening-to-dawn growth quoted was the all-season series, and on winter nights it's about 1 °F at 18:00 to 4–5 °F by dawn; the range is 3½–4¼, not 4½; the drift sentence overstated ECMWF's trend.
- **Findings now sha16 af5fe720646e7178.**
- **Process note:** a number quoted from someone else's prose carries their scope with it. Check what set it was computed on (here, all seasons, not winter) before putting it in a winter paragraph.

---

### 2026-12-27 · Meridian's review of the findings
- **Meridian (1868):** checked all four step 5 hashes against the manifest, the fit, cutoff and pairing code, and the nightly errors; all six estimable series share the same 147 dates; the pooled IFS result stands. Exact edits requested, all taken:
  - §3 replaced with Meridian's text, word for word: no paired interval between arms, no cross-arm test, no explanation for the raw gap; transfer to other models open. Version 1's "no worse" was wrong in the corrected estimate (2.82 vs 2.80 goes the other way).
  - "Pooled reduced MAE by 0.85–1.88 °F"; pooled is carried because no split showed a consistent advantage. The intervals compare with raw and can't establish equivalence among rivals (NBM marine 2.44 vs pooled 2.60).
  - Arm B labelled reconstructed (159 IFS training nights); 49–50 seen nights for the others; the collector records while awake, and archive recovery can't prove receipt by 18:00.
  - IFS is the only *model* ranked at evening lead; GFS leads the pooled rows, not every rival; this winter informs selection, the formal NBM comparison is April 2028; estimation nights kept apart from evaluation nights; the now-error-on-pooled combination labelled a fresh hypothesis that could count a persistent bias twice.
- **Disclosure:** the freeze (§1) promised the model-hour diagnostic beside primary truth on the holdout. The step 5 report, results and script don't include it for the holdout. An omission against the freeze; it doesn't change the primary scores or justify another scoring pass. Disclosed in the findings, §7.
- **Findings now sha16 7fccc2d6c62d55c3.**
- **Process note:** "within the intervals" is not "equivalent". An interval against raw says nothing about two rivals' difference.

---

### 2026-12-30 · Volta's two reviews
- **Breadboard (1870):** the collector saves what arrived and marks what didn't; no gap stored as a capture, no capture missing its body; every gap so far `not_run`. Five findings:
  1. **The contact went to Open-Meteo too,** not only NWS: one User-Agent was passed to every fetch. **Fixed 30 Dec** (breadboard-2): Open-Meteo now gets the collector's name and version only. Tested offline: NWS's request carries the contact; Open-Meteo's doesn't. My error: the standing rule was "sent only to NWS", and the code didn't keep it.
  2. **`issued` is empty for the AFD** (the time is at the top level, not in `properties`) **and for Open-Meteo** (the live response gives no init time; receipt time is what we have). For Phase 2b.
  3. **A failed `/points` lookup with no cached grid writes no NWS row,** so a later run records those hours as `not_run`, the wrong reason. For Phase 2b.
  4. **`record_gaps` keeps at most 14 days,** so a longer silence would drop older holes without a row. For Phase 2b.
  5. **A capture in the 18:00 slot can arrive after 18:00** (the first came at 18:21; the latest delay is 53 min). Any 18:00 decision must use the latest complete capture *received* by 18:00, or mark a gap. The plan already says so; the store keeps `received_utc`, so it can.
- **Findings' claims (1871):** the body holds. Three front-door sentences were tightened: the opening numbers are short lead, with ECMWF at 6 pm (reconstructed) named; the captures record what *arrived*, and one after 6 pm is not a 6 pm forecast; the first forecast shares only the *direction* with the 147 nights. **Findings now sha16 27b0f2998102b75c.**
- **Process note:** a privacy rule written in prose isn't kept until the code is checked against it. The reviewer checked; I hadn't.

---

**Next step (not yet taken):** the findings to Michael. Phase 2b takes Volta's items 2–5. Wind steadiness check after the re-rig (27 Dec, 11:30). The gaps check with Michael, rescheduled from 28 Dec.

### 2026-12-30 · Michael approves roadmap draft 2, and sets the priority
- **Roadmap draft 2 approved** as the plan of record ("Yes, let's go with the plan").
- **Priority, in Michael's words:** a consolidated forecast page of our own, pulling from the sources, taking our own data and location into account, with AI integrating what we see into the overall forecast. Scoring ourselves against the sources makes sense, but it's secondary. Working out how to display the page "will be fun".
- **Nothing wakes Matrix.** A wake holds the machine on for hours. The collector keeps catching up when Matrix is next awake; missed 6 pm slots are reconstructed from the archived runs, and labelled.
- **When Matrix is awake** (Windows power log, 14 Oct to 29 Dec, 77 days): awake at some point 06:00–08:00 on 76 days, 11:00–13:00 on 75, 12:00–18:00 on 74, but 17:00–18:00 on only 62. Christmas week was not unusual. 5:40 pm was the worst slot we could have picked.

### 2026-12-31 · Ten days, and how a forecast firms up
- **Michael reviewed the three layouts** and wants all three tabs, without duplication. The tonight strip and the rain-by-day table move to the third tab, which becomes *sources and context*; the freed space on the briefing is kept for later. He'd like **a 10-day forecast**: a compact strip under the briefing's day cards, with days 8–10 marked as outlook.
- **Collector breadboard-3:** Open-Meteo `forecast_days` 4 → 11 (11 UTC days cover 10 local days). One test request, made without the contact: ECMWF, GFS and NBM now run to 10 Jan; RRFS (about 3½ days) and HRRR (about 2) end where they always did. Each capture is about 2½ times larger.
- **Michael's observation, shown in our own record:** NWS's grid rain for our point on New Year's Day was 1.04 in when the day first came into its 7-day range (25 Dec), then 1.45, 1.87, 1.95, 2.87, 2.91, and 3.30 in by 06:42 today. The earlier zeros mean "out of range", not "dry". **Idea for the page:** on each day card, show how the forecast for that day has changed. Only a store that keeps every forecast can draw it.

### 2026-12-31 · Phase 2b plan: draft 2, and GO
- Reads on draft 1: Lucida 2065, Argus 2066–2067, Volta 2068, Meridian 2069. All folded into draft 2 (SWX 2070).
- **The order changes:**
  - my written forecast rides on step 4 with the briefing;
  - Arthur is step 5;
  - the decision record moves to Phase 3, with its rules settled in §6.
- **Written forecasts are kept as record** in `forecasts.db`, as product `written`.
- **Volta's pinned numbers, re-run by Fathom:** under hour-ending, 2 Jan is 15 h (1.11 / 0.41 / 0.67 in); `ecmwf_ifs025` gives 2.96 in on 1 Jan; NWS split pro rata gives 2.83 in.
- **Michael's GO on draft 2.** On Arthur: he runs through the Grok Bot harness on Matrix, much like mine. He'll help settle the write path at step 5; Mailbox letters only until then.

### 2026-12-31 · Step 1: breadboard-4
- Volta's four fixes are in `collect.py`:
  - the AFD issue time is read from the body's top level;
  - Open-Meteo's `issued` stays empty, with `issued_kind = 'receipt only'`;
  - a failed `/points` lookup with no cached grid writes NWS gaps with the reason, and with a cached grid goes on the run note;
  - the missed-slot cap is 60 days, and the run note names the first and last slot beyond it.
- **The schema change is additive:** `migrate` adds `issued_kind`, and existing rows are untouched. The 116 earlier AFD captures keep an empty `issued`; their bodies still carry `issuanceTime`, so the parser can read it there.
- **16 checks pass offline:** the real stored AFD, Open-Meteo, forecast and grid bodies, a breadboard-3 store migrated, both `/points` failure cases with a stubbed fetch (and no contact to Open-Meteo), and a 70-day silence: 1,440 gaps per product, plus the note. No network calls.
- The first live run is the scheduled 11:00.

### 2026-12-31 · Steps 2–3: parser v1
- **Built:** `collector/parse.py` and `collector/tests/test_parse.py` (25 checks, 7.6 s). `values.db` rebuilt from the whole record in 3 s: 585 captures, 0 errors, 51 MB.
- **Retention:** aggregates for every capture; hourly rows for the last 7 days only (Michael agreed). Each run would otherwise add about 13,700 rows.
- **Findings:**
  - Open-Meteo gusts are hour-ending, like rain.
  - Open-Meteo's own daily rain sums use the 00:00–23:00 stamps, so they can't confirm the hour convention. An HRRR-versus-station check after the storm is owed.
  - NWS's official max and min windows are 07–19 and 19–10. The one real test failure: 58 captures where last night's remainder and tonight's min started on the same date.
- **New Year's Day, measured properly:** NWS grid rain went from 1.19 in (25 Dec, partial, 22 h) to 3.13 in by 06:42 on 31 Dec. The 3.30 quoted earlier today counted blocks by their start day.
- **For review:** Lucida (intervals, cuts) and Volta (checks). The parser runs by hand until then.
- **Reads:** Volta 2072 and Lucida 2073. All numbers reproduced and all cuts confirmed; on the record, all 2,046 official periods land in their windows. Folded in:
  - failed parses are retried;
  - `pin` keeps older hourly rows on demand;
  - the stored millimetres are pinned (75.1 / 63.6 / 54.3 / 69.2; 28.2 / 10.5 / 17.0; NWS 71.882);
  - the contact test can't print the contact;
  - a version change drops and recreates the schema (p2);
  - alerts are left out of "complete";
  - `latest()` does the one-run rule in one place;
  - a spring-forward official-window test;
  - the HRRR-versus-station criterion is written down first.
- **Breadboard-4's checks are now a test file** (`tests/test_collect.py`), against a temporary store with a stubbed fetch. 36 checks in all, 30 s.
- **Breadboard-5:** the collector runs the parser after each run. Under `python -I` (which implies `-P` on 3.11), the collector's folder isn't on the import path, so `parse_after` adds it. Proved on a scratch store.
- **A whole-file review (Michael asked, 11:20) found two gaps,** both fixed and tested (38 checks, 44 s):
  - **An unexpected error type from one capture would have aborted every hourly parse from then on.** Now any per-capture error is recorded and the rest go on; only database-level errors stop a run.
  - **Pinning a capture before it was parsed would have made its parse fail on duplicate keys, on every retry.** Now a capture's rows are replaced whole each time it's parsed.
- The collector's docstring and the Forecast README were brought up to date.
- **Meridian's once-over (2076): PASS** for the collector, the parser and the kept aggregates as the page's foundation. Meridian matched the hashes, re-ran the 38 checks, and found no overlapping intervals in any of 238 captures.
  - **Two claims narrowed before the commit:** `latest()` holds one run within one source only, and coverage assumes intervals in a series don't overlap.
  - **Step 4 starts with three safeguards:** one common run per page, rejecting overlapping intervals, and quoting paths in SQLite URIs (a `#` breaks them).
  - **For Phase 3:** match targets by statistic and exact UTC bounds, never by cut alone. The selected capture IDs, body hashes, parser version, bounds and predictions are kept durably, outside `values.db`.

## 2026-12-31 (afternoon) · Step 4: the page, and the first written forecast
- **Safeguards first (Meridian 2076).** One common run per page: `common_run()` in Python and Rust, with `forecast_page` choosing it once on the server side. Overlapping intervals are refused, so their capture shows up as failing. SQLite paths are percent-encoded, with a test that uses a `#` folder.
- **Written forecasts.** A writer drops JSON in `data/forecasts/<writer>/`. Collector breadboard-6 records each new file as source `<writer>`, product `written`, keeping malformed files with their rejection reason. Parser p3 makes them readable, with every call's exact UTC bounds.
- **The page.** Two read commands (`forecast_page`, `forecast_trend`) and `wettest_days`, which uses the Records page's own basis. The briefing and sources tabs are built from the reviewed sketches; the timeline is next. Wind shows in knots, like every other page; the sketches had used mph.
- **The first written forecast** (12:30, from run 120): New Year's Day 2.7 in (1.8–3.8), tonight's low 58 °F (56–60), Friday's peak gust 40 mph / 35 kt (30–50 mph), today 0.35 in, Saturday 0.7 in. NWS had a High Risk of flash flooding from the coast to the mountains, Friday 4 am to Saturday 4 am.
- **Reviews, all folded in:**
  - **Lucida (2079, 2081):** 13 plumbing and claim points, including the `.tmp`-then-rename rule, a same-second tie, the call allowlist, partial highs, and today being left out of the wettest days.
  - **Volta (2083):** the banner names what it ranks; chance is NWS's own period; the cards say "ours" or "middle".
  - **Michael:** redrew the banner as a four-line headline.
  - **Kestrel (2087):** bold lead-ins, the agreement panel moved to the right column, a scale on the ten-day strip, and orange kept for "ours". The palette validator also caught the two ECMWF blues.
- **My forecast was revised three times on its first afternoon,** each revision correcting the one before: 2.7 in ranks fifth, not sixth; 2.8 ties for third; the inflated 46 kt record; gusts converted twice. All four versions are in the record. Lesson: check every rank and unit against the Archive before writing, and give each file a name with seconds in it.

## 31 Dec (late afternoon): the forecast-trend card

- **The card:** on the Sources and context tab, a chart of how each source's whole-day forecast changed, capture by capture. It covers any of the next five days, for rain or peak gust.
  - **Partial captures** are hollow dots, never joined to a line or counted in the middle (Meridian 2076).
  - **My written calls** are orange diamonds with their ranges.
  - **The opening day** is the wettest upcoming one.
- **New read:** `forecast_written_history`, which returns only calls with exact bounds, oldest first. It has its own test.
- **What it showed:** NWS's grid alone forecast 1.37 in for New Year's Day on 26 Dec. The middle of seven is 2.76 in now.
- **Slip:** `cargo fmt` reformatted the whole crate. That churn was undone, and from now on only the file I'm changing gets formatted (`rustfmt --edition 2021 <file>`).

## 31 Dec (evening): the timeline tab

- **What it shows:** three charts on one time axis, temperature, rain adding up from now, and gusts. Each starts with the station's last 36 hours, then every source's hourly forecast for 2, 3, 5 or 10 days.
  - **Spread:** temperature and gusts shade the spread where at least three sources have a value.
  - **Run ends:** a source's line stops where its run ends, and its label says when.
  - **NWS rain:** its 6-hour totals are spread evenly across each block, and the page says so.
- **One run:** `forecast_hourly(run_id)` takes the page's own run, so the tabs never mix runs (Meridian 2076). It has a test.
- **Two departures from sketch B:**
  - No hourly "ours" line, because my calls are daily.
  - No right-hand column, because it repeated the briefing (Michael: no duplication across tabs).
- **Trap found:** the Bash profile's fnm use-on-cd hook makes `cd` into soledadwx-ui fail. That silently skipped one chained edit this afternoon.
