# The first Mt Soledad forecast — 20 Dec 2026

A thought experiment that became the seed of the Micro-forecast pillar. Issued on the evening of Sunday 20 Dec 2026 by Fathom, with Michael, after ten days of offshore weather (highs 72–79 °F, humidity 35–45 %, no rain). That afternoon the station showed the turn: dew point up 6.6 °F to 51 °F, pressure 29.80 inHg, wind backing onshore from the southwest.

**Method.** Two inputs, read side by side:
1. **Analogs from the Archive.** The 15 winter days (Nov–Mar, 2009–2026) nearest to today in min pressure, pressure change, dew point, dew-point rise, humidity, and the day before's humidity. The nearest was 29 Nov 2026, the eve of the 1 Dec storm. Only 6 of 15 brought rain within two days: the station can see moisture arriving, but not the trough.
2. **NWS San Diego** point forecast and Area Forecast Discussion: a fast, cold Pacific system, showers late tonight through Monday at 81 %, a weak front Monday morning, westerly gusts of 20–35 mph, then dry and cooler with offshore flow into Christmas.

**Lesson recorded:** local signals tell *when*; the big picture tells *whether*. A hyper-local forecaster needs both.

## The forecast (to be scored against the station)

```json
{
  "issued": "2026-12-20T17:45:00-08:00",
  "issuer": "fathom",
  "method": "analogs + NWS guidance, human-in-the-loop",
  "calls": [
    {"metric": "dailyrainin", "window": ["2026-12-21T00:00-08:00", "2026-12-22T00:00-08:00"], "low": 0.10, "high": 0.30, "unit": "in", "note": "showers after midnight; front Monday morning"},
    {"metric": "windgustmph", "window": ["2026-12-21T06:00-08:00", "2026-12-21T22:00-08:00"], "low": 25, "high": 35, "unit": "mph", "note": "22-30 kt, westerly"},
    {"metric": "baromrelin", "window": ["2026-12-21T00:00-08:00", "2026-12-22T00:00-08:00"], "min_near": 29.75, "unit": "inHg", "note": "bottoms near 29.75, then a sharp rise"},
    {"metric": "tempf", "stat": "min", "window": ["2026-12-22T00:00-08:00", "2026-12-24T00:00-08:00"], "low": 46, "high": 49, "unit": "F", "note": "hilltop above the cold pooling; NWS point says 40-42"},
    {"metric": "tempf", "stat": "max", "window": ["2026-12-22T00:00-08:00", "2026-12-26T00:00-08:00"], "low": 60, "high": 64, "unit": "F"},
    {"metric": "humidity", "stat": "avg", "window": ["2026-12-24T00:00-08:00", "2026-12-25T00:00-08:00"], "below": 40, "unit": "%", "note": "offshore flow back by Wednesday"}
  ],
  "baseline": {
    "issuer": "nws_point",
    "rain_pop": 81, "gusts": "20-35 mph W", "lows": "40-42 F Tue-Thu", "highs": "60-66 F", "christmas": "sunny, 66 F"
  }
}
```

## Scoring

Scored against the station's own Ambient data (on-site only), by Fathom: four calls on 24 Dec at 10:35, the last two on 27 Dec, after their windows closed on Christmas night. No gaps over 15 minutes in any window. One forecast, not a finding.

| Call | Fathom | NWS | Station observed | Verdict |
|---|---|---|---|---|
| Rain, Mon 21 Dec | 0.10–0.30 in | light, 81 % | 0.33 in (two bursts, 08:10–08:30 and 22:00–22:05) | Fathom: just over the range, a miss by 0.03 in. NWS: rain came, as called. |
| Peak gust, Mon | 25–35 mph | 20–35 mph | 37.4 mph at 12:00 | Both just over: a miss by 2.4 mph. |
| Pressure low, Mon | ~29.75 | — | 29.77 inHg at 18:04, then up to 29.85 by midnight | Fathom: within 0.02. The rise was steady, not sharp. |
| Lowest temp, Tue–Wed | 46–49 °F | 40–42 °F | 46.0 °F, Wed 05:30 (no gaps in the window) | Fathom: inside, at the bottom edge. NWS: 4 °F too cold. |
| Highs, Tue–Christmas | 60–64 °F | 60–66 °F | Window max 64.9 °F, Thu 24 at 14:26. Daily: 58.5 Tue, 59.7 Wed, 64.9 Thu, 62.6 Fri | Fathom: just over, a miss by 0.9 °F. NWS: inside. Day by day, the range was too warm for Tue and Wed and too cool for Christmas Eve. |
| Humidity, Thu 24 Dec | < 40 % | — | Average 27.7 % (785 readings; 11–56 %) | Hit: offshore flow came back as called. |

**Final:** three hits (the low, the pressure, the humidity) and three near-misses just outside the range (rain by 0.03 in, gust by 2.4 mph, the week's high by 0.9 °F). Against NWS, where it gave a range: NWS also missed the gust, caught the week's high with its wider range, and missed the low by 4 °F. The ranges were a little too narrow: three misses were all just past an edge, so next time, wider brackets or a stated confidence. The low is the one that matters for Phase 0: the hilltop stayed above the cold pooling, as forecast, and NWS's point forecast was 4 °F too cold. That's the same direction as the models' winter bias in step 4. One night is an anecdote; Phase 0 is the evidence.
