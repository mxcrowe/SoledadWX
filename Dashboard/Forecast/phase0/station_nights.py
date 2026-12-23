"""Phase 0, step 3: station nights and the truth record.

Plan: Dashboard/Forecast/docs/phase0-plan.md, sha16 387d4805e0ae9ef2 (GO 23 Dec 2026).
Reads the Archive read-only. Writes only data/forecasts/phase0/:
  station_nights.csv   one row per night (evening date), 2017-03-01 .. 2026-12-20
  truth_record.json    the Archive's state, the rules applied, the counts, file hashes

Rules, as frozen in the plan's §2:
- Night = [18:00, 06:00) America/Los_Angeles by evening date (13 h or 11 h on clock-change nights).
- Truth is on-site only: source_priority filtered to the station's own sources BEFORE resolving
  priority per timestamp. Off-site sources (MSDSD, the KCASANDI neighbours, KSAN) never enter.
- Primary: the minimum of all resolved samples in the night. Diagnostic: the minimum of the
  station value nearest each UTC hour in the night (within one cadence), "model-hour minimum".
- Coverage: >= 90 % of the era's cadence bins occupied, no gap over 30 min (window edges
  included), no quality_periods flag on temperature. Excluded nights are kept, with the reason.
- Eras tagged; Zephyr nights are marked report_apart (15-minute cadence, never in the fit).
- 18:00 features use only samples at or before 18:00: temperature and dew point at 18:00,
  3-hour mean wind speed and vector-mean direction, 3-hour pressure change, 6-hour rain.
  They are reconstructed from the Archive, not as received live.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sqlite3
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PLAN_SHA16 = "387d4805e0ae9ef2"
ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = ROOT / "data" / "soledadwx.db"
OUT = ROOT / "data" / "forecasts" / "phase0"
TZ = ZoneInfo("America/Los_Angeles")
FIRST, LAST = date(2017, 3, 1), date(2026, 12, 20)

ON_SITE = ("cumulus_log", "wu_pws", "mdb", "amb_rest", "amb_ws", "sdcard")

# (era, start utc inclusive, cadence s, report_apart)
ERAS = [
    ("zephyr", 0, 900, True),
    ("wu_kcalajol6", int(datetime(2018, 8, 29, tzinfo=TZ).timestamp()), 300, False),
    ("ambient_rest", int(datetime(2020, 4, 19, tzinfo=TZ).timestamp()), 300, False),
    ("ambient_live", int(datetime(2026, 7, 6, tzinfo=TZ).timestamp()), 300, False),
]
MAX_GAP = 1800
MIN_COVER = 0.90


def era_of(ts: int):
    cur = ERAS[0]
    for e in ERAS:
        if ts >= e[1]:
            cur = e
    return cur


def connect() -> sqlite3.Connection:
    if not ARCHIVE.is_file():
        sys.exit(f"Archive missing: {ARCHIVE}")
    return sqlite3.connect(f"file:{ARCHIVE.as_posix()}?mode=ro", uri=True)


def resolved(conn, metric: str, a: int, b: int) -> list[tuple[int, float]]:
    """On-site samples for [a, b), one per timestamp, best on-site rank first."""
    q = f"""
      select ts_utc, value from (
        select o.ts_utc, o.value,
               row_number() over (partition by o.ts_utc order by p.rank) rn
        from observations o
        join sources s on s.id = o.source_id
        join source_priority p on p.source_kind = s.kind
             and o.ts_utc >= p.period_start and (p.period_end is null or o.ts_utc < p.period_end)
        where o.metric_id = (select id from metrics where name = ?)
          and s.kind in ({",".join("?" * len(ON_SITE))})
          and o.ts_utc >= ? and o.ts_utc < ?
      ) where rn = 1 order by ts_utc"""
    return conn.execute(q, (metric, *ON_SITE, a, b)).fetchall()


def flagged(conn, a: int, b: int) -> list[str]:
    q = f"""select distinct reason from quality_periods
            where metric = 'tempf' and source_kind in ({",".join("?" * len(ON_SITE))})
              and period_start < ? and (period_end is null or period_end > ?)"""
    return [r[0] for r in conn.execute(q, (*ON_SITE, b, a))]


def window(day: date) -> tuple[int, int]:
    a = datetime(day.year, day.month, day.day, 18, tzinfo=TZ)
    nxt = day + timedelta(days=1)
    b = datetime(nxt.year, nxt.month, nxt.day, 6, tzinfo=TZ)
    return int(a.timestamp()), int(b.timestamp())


class Series:
    """A sorted (ts, value) list with range slicing by bisection."""

    def __init__(self, rows):
        self.ts = [r[0] for r in rows]
        self.v = [r[1] for r in rows]

    def between(self, a: int, b: int):
        import bisect
        i, j = bisect.bisect_left(self.ts, a), bisect.bisect_left(self.ts, b)
        return self.ts[i:j], self.v[i:j]

    def at_or_before(self, t: int, max_age: int):
        import bisect
        i = bisect.bisect_right(self.ts, t) - 1
        if i >= 0 and t - self.ts[i] <= max_age:
            return self.v[i]
        return None


def night_row(day, temp, dew, wspd, wdir, pres, rain, conn):
    a, b = window(day)
    era, _, cadence, apart = era_of(a)
    ts, vs = temp.between(a, b)
    row = {"evening_date": day.isoformat(), "start_utc": a, "end_utc": b,
           "hours": (b - a) // 3600, "era": era, "report_apart": int(apart), "cadence_s": cadence}
    bins = (b - a) // cadence
    occupied = len({(t - a) // cadence for t in ts})
    edges = [a, *ts, b]
    max_gap = max(y - x for x, y in zip(edges, edges[1:]))
    flags = flagged(conn, a, b)
    row.update({"samples": len(ts), "bins": bins, "bins_occupied": occupied,
                "coverage": round(occupied / bins, 3), "max_gap_min": round(max_gap / 60, 1)})
    if ts:
        i = min(range(len(vs)), key=vs.__getitem__)
        row["min_5min_f"], row["min_ts_utc"] = round(vs[i], 2), ts[i]
    else:
        row["min_5min_f"], row["min_ts_utc"] = None, None
    # model-hour minimum: nearest sample to each UTC hour in the window, within one cadence
    # (half a cadence missed 1,374 eligible nights to timestamp jitter; journal, 23 Dec 2026)
    import bisect
    hourly, missing = [], 0
    for h in range(a, b, 3600):
        k = bisect.bisect_left(ts, h)
        near = [j for j in (k - 1, k) if 0 <= j < len(ts) and abs(ts[j] - h) <= cadence]
        if near:
            hourly.append(vs[min(near, key=lambda j: abs(ts[j] - h))])
        else:
            missing += 1
    row["model_hours"] = (b - a) // 3600
    row["model_hours_missing"] = missing
    row["min_modelhour_f"] = round(min(hourly), 2) if hourly and not missing else None
    reasons = []
    if not ts:
        reasons.append("no samples")
    else:
        if occupied / bins < MIN_COVER:
            reasons.append(f"coverage {occupied}/{bins}")
        if max_gap > MAX_GAP:
            reasons.append(f"gap {round(max_gap / 60)} min")
    reasons += [f"quality: {r}" for r in flags]
    row["eligible"] = int(not reasons)
    row["exclusion"] = "; ".join(reasons)
    # 18:00 features (at or before the cutoff only)
    row["f18_temp_f"] = temp.at_or_before(a, 1800)
    row["f18_dew_f"] = dew.at_or_before(a, 1800)
    wt, ws = wspd.between(a - 3 * 3600, a + 1)
    row["f18_wind3h_mph"] = round(sum(ws) / len(ws), 2) if ws else None
    dt_, dv = wdir.between(a - 3 * 3600, a + 1)
    if dv and ws and len(dv) == len(ws):
        x = sum(s * math.sin(math.radians(d)) for s, d in zip(ws, dv))
        y = sum(s * math.cos(math.radians(d)) for s, d in zip(ws, dv))
        row["f18_dir3h_deg"] = round(math.degrees(math.atan2(x, y)) % 360) if (x or y) else None
    elif dv:
        x = sum(math.sin(math.radians(d)) for d in dv); y = sum(math.cos(math.radians(d)) for d in dv)
        row["f18_dir3h_deg"] = round(math.degrees(math.atan2(x, y)) % 360) if (x or y) else None
    else:
        row["f18_dir3h_deg"] = None
    p0, p1 = pres.at_or_before(a - 3 * 3600, 1800), pres.at_or_before(a, 1800)
    row["f18_pres3h_inhg"] = round(p1 - p0, 3) if p0 is not None and p1 is not None else None
    r0, r1 = rain.at_or_before(a - 6 * 3600, 1800), rain.at_or_before(a, 1800)
    row["f18_rain6h_in"] = round(max(r1 - r0, 0), 2) if r0 is not None and r1 is not None else None
    return row


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    t0 = time.time()
    conn = connect()
    a0, _ = window(FIRST)
    _, b1 = window(LAST)
    pad = 7 * 3600
    series = {m: Series(resolved(conn, m, a0 - pad, b1))
              for m in ("tempf", "dewpointf", "windspeedmph", "winddir", "baromrelin", "dailyrainin")}
    rows = []
    d = FIRST
    while d <= LAST:
        rows.append(night_row(d, series["tempf"], series["dewpointf"], series["windspeedmph"],
                              series["winddir"], series["baromrelin"], series["dailyrainin"], conn))
        d += timedelta(days=1)
    OUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUT / "station_nights.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    def winter(r):
        dd = date.fromisoformat(r["evening_date"])
        return f"{dd.year}-{str(dd.year + 1)[2:]}" if dd.month >= 11 else (f"{dd.year - 1}-{str(dd.year)[2:]}" if dd.month <= 3 else None)
    counts = {}
    for r in rows:
        k = winter(r)
        if k:
            c = counts.setdefault(k, {"nights": 0, "eligible": 0, "era": set()})
            c["nights"] += 1; c["eligible"] += r["eligible"]; c["era"].add(r["era"])
    counts = {k: {"nights": v["nights"], "eligible": v["eligible"], "eras": sorted(v["era"])}
              for k, v in sorted(counts.items())}
    record = {
        "plan_sha16": PLAN_SHA16,
        "script": "Dashboard/Forecast/phase0/station_nights.py",
        "script_sha256": sha256(Path(__file__)),
        "built_local": datetime.now(TZ).isoformat(timespec="seconds"),
        "archive": {
            "path": str(ARCHIVE),
            "observations": conn.execute("select count(*) from observations").fetchone()[0],
            "latest_observation_utc": conn.execute("select max(ts_utc) from observations").fetchone()[0],
            "quality_periods": [list(r) for r in conn.execute("select * from quality_periods order by metric, period_start")],
            "source_priority_on_site": [list(r) for r in conn.execute(
                f"select * from source_priority where source_kind in ({','.join('?' * len(ON_SITE))}) order by period_start, rank", ON_SITE)],
        },
        "rules": {"night": "[18:00, 06:00) America/Los_Angeles by evening date", "on_site_sources": ON_SITE,
                  "eras": [{"era": e[0], "from_utc": e[1], "cadence_s": e[2], "report_apart": e[3]} for e in ERAS],
                  "min_coverage": MIN_COVER, "max_gap_s": MAX_GAP,
                  "features": "18:00 temp/dew (<=30 min old); 3 h mean wind, vector-mean dir; 3 h pressure change; 6 h rain; reconstructed, not as received"},
        "period": [FIRST.isoformat(), LAST.isoformat()],
        "nights": len(rows), "eligible": sum(r["eligible"] for r in rows),
        "winters_nov_mar": counts,
        "outputs": {"station_nights.csv": sha256(csv_path)},
        "seconds": round(time.time() - t0, 1),
    }
    (OUT / "truth_record.json").write_text(json.dumps(record, indent=1, default=list))
    print(json.dumps({k: record[k] for k in ("nights", "eligible", "winters_nov_mar", "outputs", "seconds")}, indent=1))


if __name__ == "__main__":
    main()
