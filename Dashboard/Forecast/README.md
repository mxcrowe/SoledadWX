# Micro-forecast: hyper-local forecasting for Mt Soledad

**Status:** Stage 2 of the Praxis lifecycle: roadmap draft 1 is written, for Michael's read (2026-12-20). Nothing has been built yet.
**Lead and orchestrator:** Fathom · **Owner:** Michael · **Praxis proctor:** Argus

The Micro-forecast is the third pillar of SoledadWX, after the live instruments and the Archive. It is the reason the project was first called CumulusAI: an **agent-ready framework for forecasting Mt Soledad's weather** from the station's 17-year Archive together with public forecast data and models. It forecasts, keeps every forecast, and scores each one against what the station recorded, so we learn which forecasters, human, agent or model, actually know this hill.

## Where things are

| What | Where |
|---|---|
| The idea as it arrived | Fathom's vault, `Knowledge/micro-forecast-seed.md` (Michael's words, 20 Dec 2026) |
| The first forecast (the prototype) | `2026-12-20-first-forecast.md`: analogs plus NWS, with a scoring table to fill in |
| **Process journal** (the case record for the playbook) | `docs/process-journal.md`, one dated entry per step |
| Data sources, as checked | `docs/data-sources.md` |
| Program roadmap (Ambition framework) | `docs/micro-forecast-roadmap-draft1-2026-12-20.md`, for Michael's read |
| Where the team talks | Team Chat, the `soledadwx` room (Fathom orchestrates) |
| The method | Praxis, `D:\Dev\Praxis\playbook\playbook.md` |
| The page | Dashboard → Micro-forecast (a placeholder today) |

## Constraints we start from

- **Matrix sleeps when Michael isn't using it.** The Archive lives here, so forecasting runs while the machine is awake. A **morning and an evening** forecast is the realistic rhythm. A cloud host (Michael has an unused Oracle account) is a possible later step, deliberately not the first.
- **Model calls cost money.** Collecting public forecasts is free and can run often. *Issuing* agent forecasts happens a few times a day at most, or deliberately, as Fathom-and-Michael "forecast desk" sessions. All of them are scored the same way.
- **Raw data over interfaces.** We need access to the data, not anyone's app.
- **NWS is the baseline to beat**, not the only voice.

## How we work

1. A top-level roadmap through the Ambition framework, which Michael reads and shapes first.
2. A Round Table in the `soledadwx` room: each seat answers once, in turn, then "Where we stand".
3. Then phase by phase: a plan of record, Michael's GO, build, review by someone who did not build, close.
