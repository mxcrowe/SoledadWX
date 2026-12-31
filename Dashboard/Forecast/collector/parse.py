"""Phase 2b parser v1: raw forecast captures -> values the forecast page can read.

Standard library only. Reads forecasts.db read-only, and never its `meta` table
(where the NWS contact lives): an SQLite authorizer refuses any read of it.
Writes values.db beside it. values.db is disposable: `rebuild` recreates it from
the raw record at any time, and gives the same rows as hourly `update` runs.

    python parse.py update                      parse captures not yet parsed by this version
    python parse.py rebuild                     empty values.db and parse everything again
    python parse.py status                      what values.db holds
    python parse.py pin --capture N --why TEXT  keep one capture's hourly rows past the 7-day window
    python parse.py trend --model nws-grid --date 2027-01-01 --stat rain
                                                one day's forecast, capture by capture

Plan: Dashboard/Forecast/docs/phase2b-plan.md (draft 2, GO 31 Dec), §2-§4.

What it keeps:
- `vals`: every value as a long row with an explicit interval [valid_start_utc,
  valid_end_utc). A point (an instantaneous value) has start = end. Kept for the
  captures of the last 7 days only (`HOURLY_KEEP`); older ones can be re-parsed
  from the record whenever scoring wants them.
- `aggregates`: per capture, per series, by local day and by night: rain total,
  high, low, peak gust, mean cloud, max precipitation chance, each with
  hours_covered and hours_full. Kept for every capture.
- `periods` (NWS 12-hour periods kept always; hourly periods for 7 days) and
  `alerts` (always).

Time conventions (Open-Meteo docs, read 31 Dec; Lucida 2065):
- Open-Meteo precipitation and precipitation_probability are for the hour ending
  at the timestamp, and wind_gusts_10m is the maximum of the hour ending at it:
  each is stored as [t - 1 h, t). Every other Open-Meteo variable is
  instantaneous at t.
- NWS gridpoint values carry their own ISO 8601 interval and are stored as
  given. Accumulations are split across days pro rata by elapsed UTC seconds;
  steps (temperature, sky cover, wind, gust) count, at their own value, toward
  every day they overlap; probabilities are never split or summed.
- Days are [local midnight, next local midnight) and nights [18:00, next 06:00)
  in America/Los_Angeles, named for the evening. A day can be 23, 24 or 25 hours,
  a night 11, 12 or 13; hours_full says which.
- Units are stored as each source gave them, and nothing is rounded here.
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sqlite3
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collect  # noqa: E402  (the store location and model list, so the two never drift)

PARSER_VERSION = "p3"
TZ = ZoneInfo("America/Los_Angeles")
UTC = timezone.utc
HOURLY_KEEP = 7 * 86400          # vals and hourly periods: captures of the last 7 days
SOURCE_DB = collect.STORE
VALUES_DB = collect.STORE_DIR / "values.db"
HOURLY_PRODUCTS = ("models", "gridpoint", "forecast", "forecast_hourly", "alerts")   # AFD sections: parser v1.1
PRODUCTS = HOURLY_PRODUCTS + ("written",)          # written forecasts, from collect.WRITERS

# Open-Meteo: the variables that describe the hour ending at their timestamp, and how.
OM_PRECEDING = {"precipitation": "sum", "precipitation_probability": "prob", "wind_gusts_10m": "max"}

# NWS gridpoint fields parsed, and what kind of value each is.
NWS_FIELDS = {
    "temperature": "step", "dewpoint": "step", "relativeHumidity": "step", "skyCover": "step",
    "windSpeed": "step", "windDirection": "step", "windGust": "step",
    "probabilityOfPrecipitation": "prob",
    "quantitativePrecipitation": "sum", "snowfallAmount": "sum", "iceAccumulation": "sum",
    "maxTemperature": "official", "minTemperature": "official",
}

# Aggregates: (statistic, how, the variables it reads from either source).
DAY_STATS = [
    ("rain", "sum", {"precipitation", "quantitativePrecipitation"}),
    ("temp_max", "max", {"temperature_2m", "temperature"}),
    ("temp_min", "min", {"temperature_2m", "temperature"}),
    ("gust_max", "max", {"wind_gusts_10m", "windGust"}),
    ("cloud_mean", "mean", {"cloud_cover", "skyCover"}),
    ("pop_max", "max", {"precipitation_probability", "probabilityOfPrecipitation"}),
]
NIGHT_STATS = [("temp_min", "min", {"temperature_2m", "temperature"})]

# NWS San Diego's own windows for its official max and min, in local hours, as seen in
# every gridpoint capture to 31 Dec (about 1,900 periods): max 07:00-19:00, min 19:00 to
# 10:00 next morning. NWS's "low" is therefore not our night [18:00, 06:00). A grid's
# first and last periods are truncated pieces of these windows, and show as partial.
OFFICIAL_MAX = (7, 19)
OFFICIAL_MIN = (19, 10)

SCHEMA = """
create table meta (key text primary key, value text not null);
create table parse_runs (
  id integer primary key, version text not null, started_utc integer not null,
  finished_utc integer, captures_read integer, errors integer, note text
);
create table parsed (                      -- one row per capture this version has read
  capture_id integer primary key, run_id integer not null, slot_utc integer not null,
  received_utc integer, source text not null, product text not null,
  ok integer not null, rows integer not null, error text
);
create table vals (                        -- 'values' is an SQL keyword
  capture_id integer not null, run_id integer not null, source text not null,
  model text not null, variable text not null, kind text not null,   -- point|sum|max|prob|step|official
  valid_start_utc integer not null, valid_end_utc integer not null,
  value real not null, unit text not null,
  primary key (capture_id, source, model, variable, valid_start_utc)
) without rowid;
create table aggregates (
  capture_id integer not null, run_id integer not null, source text not null,
  model text not null, cut text not null,             -- 'day' | 'night'
  target_date text not null,                          -- local date; a night is named for its evening
  statistic text not null, value real not null, unit text not null,
  hours_covered real not null, hours_full real not null,
  primary key (capture_id, model, cut, target_date, statistic)
) without rowid;
create table periods (
  capture_id integer not null, run_id integer not null, product text not null,
  number integer, name text, start_utc integer not null, end_utc integer not null,
  is_daytime integer, temperature real, temperature_unit text, pop real,
  wind_speed text, wind_direction text, short_forecast text, detailed_forecast text,
  primary key (capture_id, start_utc)
) without rowid;
create table alerts (
  capture_id integer not null, run_id integer not null, alert_id text not null,
  event text, headline text, severity text, onset text, ends text, expires text, area text,
  primary key (capture_id, alert_id)
) without rowid;
create table pinned (                      -- captures whose hourly rows outlive the 7-day window
  capture_id integer primary key, pinned_utc integer not null, why text
);
create table written (                   -- one row per written forecast (Phase 2b §3.4)
  capture_id integer primary key, writer text not null, model text,
  based_on_run text,                       -- the writer's run_id, verbatim
  written_at_utc integer not null, received_utc integer not null,
  summary text not null, text text not null, notes text
);
create table written_calls (
  capture_id integer not null, n integer not null, variable text not null,
  start_utc integer not null, end_utc integer not null,
  point real, low real, high real, unit text not null,
  primary key (capture_id, n)
) without rowid;
create index aggregates_target on aggregates (model, cut, target_date, statistic);
"""
TABLES = ("meta", "parse_runs", "parsed", "vals", "aggregates", "periods", "alerts", "pinned",
          "written", "written_calls")


# ---------------------------------------------------------------- time

def ts_of(iso: str) -> int:
    """An ISO 8601 time with an offset (or Z) -> UTC seconds."""
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError(f"time without an offset: {iso}")
    return int(d.timestamp())


_DUR = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?$")


def duration_s(text: str) -> int:
    m = _DUR.match(text)
    if not m or text in ("P", "PT"):
        raise ValueError(f"duration not understood: {text}")
    d, h, mi = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60


def local_date(ts: int) -> date:
    return datetime.fromtimestamp(ts, TZ).date()


def day_window(d: date) -> tuple[int, int]:
    n = d + timedelta(days=1)
    return (int(datetime(d.year, d.month, d.day, tzinfo=TZ).timestamp()),
            int(datetime(n.year, n.month, n.day, tzinfo=TZ).timestamp()))


def official_window(var: str, start: int) -> tuple[date, int, int]:
    """(target date, window start, window end) of the NWS official window containing `start`.

    A min window runs 19:00 on the evening date to 10:00 next morning, so 14 hours
    before any instant inside it is 05:00-20:00 on the evening date, which leaves an
    hour's margin either side for a clock change.
    """
    def at(day: date, hour: int) -> int:
        return int(datetime(day.year, day.month, day.day, hour, tzinfo=TZ).timestamp())

    if var == "maxTemperature":
        d = local_date(start)
        return d, at(d, OFFICIAL_MAX[0]), at(d, OFFICIAL_MAX[1])
    d = local_date(start - 14 * 3600)
    return d, at(d, OFFICIAL_MIN[0]), at(d + timedelta(days=1), OFFICIAL_MIN[1])


def night_window(d: date) -> tuple[int, int]:
    """[18:00 on the evening date, 06:00 next morning), like Phase 0's window()."""
    n = d + timedelta(days=1)
    return (int(datetime(d.year, d.month, d.day, 18, tzinfo=TZ).timestamp()),
            int(datetime(n.year, n.month, n.day, 6, tzinfo=TZ).timestamp()))


# ---------------------------------------------------------------- parsing bodies
# Each returns rows of (model, variable, kind, start, end, value, unit).

def om_rows(body: dict) -> list[tuple]:
    if body.get("utc_offset_seconds", 0) != 0:
        raise ValueError("Open-Meteo times are not UTC")
    h, units = body["hourly"], body.get("hourly_units", {})
    times = [int(datetime.fromisoformat(t).replace(tzinfo=UTC).timestamp()) for t in h["time"]]
    models = sorted(collect.OM_MODELS, key=len, reverse=True)   # 'ecmwf_ifs025' before 'ecmwf_ifs'
    rows = []
    for key, series in h.items():
        if key == "time":
            continue
        model = next((m for m in models if key.endswith("_" + m)), None)
        if model is None:
            raise ValueError(f"no model in series name: {key}")
        var = key[: -len(model) - 1]
        kind = OM_PRECEDING.get(var, "point")
        unit = units.get(key, "")
        for t, v in zip(times, series):
            if v is None:
                continue
            start = t - 3600 if kind != "point" else t
            rows.append((model, var, kind, start, t, float(v), unit))
    return rows


def nws_grid_rows(body: dict) -> list[tuple]:
    p = body["properties"]
    rows = []
    for field, kind in NWS_FIELDS.items():
        f = p.get(field)
        if not isinstance(f, dict):
            continue
        unit = f.get("uom", "")
        for e in f.get("values", []):
            if e.get("value") is None:
                continue
            s, dur = e["validTime"].split("/")
            start = ts_of(s)
            rows.append(("nws-grid", field, kind, start, start + duration_s(dur), float(e["value"]), unit))
    return rows


def nws_period_rows(body: dict) -> list[tuple]:
    out = []
    for p in body["properties"]["periods"]:
        pop = (p.get("probabilityOfPrecipitation") or {}).get("value")
        out.append((p.get("number"), p.get("name"), ts_of(p["startTime"]), ts_of(p["endTime"]),
                    1 if p.get("isDaytime") else 0, p.get("temperature"), p.get("temperatureUnit"),
                    pop, p.get("windSpeed"), p.get("windDirection"),
                    p.get("shortForecast"), p.get("detailedForecast")))
    return out


def nws_alert_rows(body: dict) -> list[tuple]:
    out = []
    for f in body.get("features", []):
        q = f.get("properties", {})
        out.append((q.get("id") or f.get("id"), q.get("event"), q.get("headline"), q.get("severity"),
                    q.get("onset"), q.get("ends"), q.get("expires"), q.get("areaDesc")))
    return out


# ---------------------------------------------------------------- aggregates

def summarize(series: list[tuple], a: int, b: int, how: str) -> tuple[float, float] | None:
    """(value, hours_covered) of one series over [a, b), or None if nothing falls in it.

    series rows: (kind, start, end, value). A point counts as one hour (both
    sources' points are hourly). An interval counts for its overlap with [a, b);
    a 'sum' contributes its value pro rata to that overlap, by elapsed seconds.
    Assumes a series' intervals don't overlap: overlapping ones would overstate
    coverage and double-count a sum (Meridian 2076). aggregate_rows() refuses a
    series that overlaps, so its capture is recorded as failing, visibly.
    """
    covered, total, wsum, picks = 0, 0.0, 0.0, []
    for kind, s, e, v in series:
        if kind == "point":
            if not (a <= s < b):
                continue
            ov = 3600
        else:
            ov = min(e, b) - max(s, a)
            if ov <= 0:
                continue
            if kind == "sum":
                total += v * ov / (e - s)
        covered += ov
        wsum += v * ov
        picks.append(v)
    if not covered:
        return None
    value = {"sum": total, "max": max(picks), "min": min(picks), "mean": wsum / covered}[how]
    return value, covered / 3600


def aggregate_rows(rows: list[tuple]) -> list[tuple]:
    """(model, cut, target_date, statistic, value, unit, hours_covered, hours_full) for one capture."""
    by: dict[tuple[str, str], list[tuple]] = {}
    units: dict[tuple[str, str], str] = {}
    for model, var, kind, s, e, v, unit in rows:
        by.setdefault((model, var), []).append((kind, s, e, v))
        units[(model, var)] = unit
    out = []
    for (model, var), series in by.items():
        unit = units[(model, var)]
        spans = sorted((s, e) for kind, s, e, _ in series if kind != "point")
        for (s0, e0), (s1, e1) in zip(spans, spans[1:]):
            if s1 < e0:          # coverage and sums assume disjoint intervals (Meridian 2076)
                raise ValueError(f"overlapping intervals in {model}/{var}: "
                                 f"[{collect.iso(s0)}, {collect.iso(e0)}) and [{collect.iso(s1)}, {collect.iso(e1)})")
        if series[0][0] == "official":                       # NWS's own max/min, over NWS's own window
            stat, cut = ("temp_max_official", "day") if var == "maxTemperature" else ("temp_min_official", "night")
            for _, s, e, v in series:
                d, a, b = official_window(var, s)
                cov = (min(e, b) - max(s, a)) / 3600
                out.append((model, cut, d.isoformat(), stat, v, unit, cov, (b - a) / 3600))
            continue
        first = local_date(min(s for _, s, _, _ in series))
        last = local_date(max(max(s, e - 1) for _, s, e, _ in series))
        d = first - timedelta(days=1)                         # the night before can reach into `first`
        while d <= last:
            for cut, stats, win in (("day", DAY_STATS, day_window), ("night", NIGHT_STATS, night_window)):
                a, b = win(d)
                for stat, how, variables in stats:
                    if var not in variables:
                        continue
                    r = summarize(series, a, b, how)
                    if r:
                        out.append((model, cut, d.isoformat(), stat, r[0], unit, r[1], (b - a) / 3600))
            d += timedelta(days=1)
    return out


# ---------------------------------------------------------------- the stores

def open_source(path: Path = SOURCE_DB) -> sqlite3.Connection:
    """forecasts.db, read-only, with every read of `meta` (the contact) refused."""
    conn = sqlite3.connect(collect.sqlite_uri(path, "ro"), uri=True, timeout=30)

    def guard(action, arg1, arg2, dbname, trigger):
        if action == sqlite3.SQLITE_READ and arg1 == "meta":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    conn.set_authorizer(guard)
    return conn


def open_values(path: Path = VALUES_DB) -> sqlite3.Connection:
    """values.db, created if missing; emptied if it was written by another parser version."""
    fresh = not path.exists()
    conn = sqlite3.connect(path, timeout=30)
    if fresh:
        conn.executescript(SCHEMA)
        conn.execute("pragma journal_mode = wal")
        conn.execute("insert into meta values ('parser_version', ?)", (PARSER_VERSION,))
        conn.commit()
    elif conn.execute("select value from meta where key = 'parser_version'").fetchone()[0] != PARSER_VERSION:
        reset(conn)
    return conn


def reset(conn: sqlite3.Connection) -> None:
    """Drop every table and recreate the current schema (Lucida 2073), keeping only the pins."""
    try:
        pins = conn.execute("select capture_id, pinned_utc, why from pinned").fetchall()
    except sqlite3.OperationalError:                    # a store from before pins existed
        pins = []
    for t in TABLES:
        conn.execute(f"drop table if exists {t}")
    conn.execute("drop index if exists aggregates_target")
    conn.executescript(SCHEMA)
    conn.execute("insert into meta values ('parser_version', ?)", (PARSER_VERSION,))
    conn.executemany("insert into pinned values (?,?,?)", pins)
    conn.commit()


def parse_one(vconn, cap: tuple, body: dict, keep_hourly: bool) -> int:
    """Write one capture's rows. Returns the number of rows written (aggregates included)."""
    cid, run_id, slot, received, source, product = cap
    n = 0
    if product in ("models", "gridpoint"):
        rows = om_rows(body) if product == "models" else nws_grid_rows(body)
        if keep_hourly:
            vconn.executemany("insert into vals values (?,?,?,?,?,?,?,?,?,?)",
                              [(cid, run_id, source, *r[:2], r[2], r[3], r[4], r[5], r[6]) for r in rows])
            n += len(rows)
        agg = aggregate_rows(rows)
        vconn.executemany("insert into aggregates values (?,?,?,?,?,?,?,?,?,?,?)",
                          [(cid, run_id, source, *a) for a in agg])
        n += len(agg)
    elif product in ("forecast", "forecast_hourly"):
        if product == "forecast" or keep_hourly:
            rows = nws_period_rows(body)
            vconn.executemany("insert into periods values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                              [(cid, run_id, product, *r) for r in rows])
            n += len(rows)
    elif product == "written":
        notes = body.get("notes")
        vconn.execute("insert into written values (?,?,?,?,?,?,?,?,?)",
                      (cid, source, body.get("model"), str(body["run_id"]), ts_of(str(body["written_at"])),
                       received, body["summary"], body["text"],
                       notes if isinstance(notes, str) or notes is None else json.dumps(notes)))
        calls = [(cid, i, str(c["variable"]), ts_of(str(c["period_start_utc"])), ts_of(str(c["period_end_utc"])),
                  c.get("point"), c.get("low"), c.get("high"), str(c["unit"])) for i, c in enumerate(body["calls"])]
        for c in calls:
            if c[4] <= c[3]:
                raise ValueError(f"call {c[1]}: period ends before it starts")
        vconn.executemany("insert into written_calls values (?,?,?,?,?,?,?,?,?)", calls)
        n += 1 + len(calls)
    elif product == "alerts":
        rows = nws_alert_rows(body)
        vconn.executemany("insert into alerts values (?,?,?,?,?,?,?,?,?,?)", [(cid, run_id, *r) for r in rows])
        n += len(rows)
    return n


def update(source_path: Path = SOURCE_DB, values_path: Path = VALUES_DB,
           max_capture_id: int | None = None, quiet: bool = False) -> dict:
    """Parse every capture not yet parsed by this version, then prune hourly rows past the window.

    `max_capture_id` is for tests: it parses the record as it stood up to that capture.
    """
    src, v = open_source(source_path), open_values(values_path)
    t0 = int(time.time())
    run = v.execute("insert into parse_runs (version, started_utc) values (?, ?)", (PARSER_VERSION, t0)).lastrowid
    v.commit()
    limit = max_capture_id if max_capture_id is not None else 1 << 62
    marks = ",".join("?" * len(PRODUCTS))
    hourly = ",".join("?" * len(HOURLY_PRODUCTS))
    newest = src.execute(f"select max(slot_utc) from captures where ok = 1 and product in ({hourly}) and id <= ?",
                         (*HOURLY_PRODUCTS, limit)).fetchone()[0] or 0
    keep_from = newest - HOURLY_KEEP                       # hourly rows for slots after this
    done = {r[0] for r in v.execute("select capture_id from parsed where ok = 1")}   # failures are retried (Volta 2072)
    pins = {r[0] for r in v.execute("select capture_id from pinned")}
    caps = src.execute(f"""select c.id, c.run_id, c.slot_utc, c.received_utc, c.source, c.product, b.gz
                           from captures c join bodies b on b.sha256 = c.body_sha256
                           where c.ok = 1 and c.product in ({marks}) and c.id <= ? order by c.id""",
                       (*PRODUCTS, limit))
    read = errors = 0
    for *cap, gz in caps:
        if cap[0] in done:
            continue
        read += 1
        try:
            # A capture's rows are replaced whole: an earlier failure, or rows a pin put in first.
            for table in ("parsed", "vals", "aggregates", "periods", "alerts", "written", "written_calls"):
                v.execute(f"delete from {table} where capture_id = ?", (cap[0],))
            n = parse_one(v, tuple(cap), json.loads(gzip.decompress(gz)),
                          keep_hourly=cap[2] > keep_from or cap[0] in pins)
            v.execute("insert into parsed values (?,?,?,?,?,?,1,?,null)", (*cap, n))
        except sqlite3.OperationalError:
            raise                                   # the database itself (locked, full): stop the run
        except Exception as e:                      # anything about this one capture: record it, go on
            v.rollback()
            errors += 1
            v.execute("insert or replace into parsed values (?,?,?,?,?,?,0,0,?)", (*cap, f"{type(e).__name__}: {e}"))
        v.commit()
    old = "(select capture_id from parsed where slot_utc <= ? and capture_id not in (select capture_id from pinned))"
    pruned = v.execute(f"delete from vals where capture_id in {old}", (keep_from,)).rowcount
    pruned += v.execute(f"delete from periods where product = 'forecast_hourly' and capture_id in {old}",
                        (keep_from,)).rowcount
    failing = v.execute("select count(*) from parsed where ok = 0").fetchone()[0]
    note = "; ".join(x for x in (f"pruned {pruned} hourly rows" if pruned else "",
                                 f"{failing} captures failing to parse" if failing else "") if x) or None
    v.execute("update parse_runs set finished_utc = ?, captures_read = ?, errors = ?, note = ? where id = ?",
              (int(time.time()), read, errors, note, run))
    v.commit()
    src.close()
    v.close()
    result = {"captures_read": read, "errors": errors, "pruned": pruned, "failing": failing}
    if not quiet:
        print(f"parser {PARSER_VERSION}: read {read} captures, {errors} errors, pruned {pruned} hourly rows"
              + (f"; {failing} captures still failing" if failing else ""))
    return result


def rebuild(source_path: Path = SOURCE_DB, values_path: Path = VALUES_DB, quiet: bool = False) -> dict:
    v = open_values(values_path)
    reset(v)
    v.close()
    return update(source_path, values_path, quiet=quiet)


# ---------------------------------------------------------------- reading (for the page, and step 3)

NEED = {"open-meteo": {"models"}, "nws": {"gridpoint", "forecast", "forecast_hourly"}}   # value-bearing products


def complete_runs(vconn: sqlite3.Connection, source: str, need: set[str] | None = None) -> list[int]:
    """Runs, newest first, in which every value-bearing product of this source was read cleanly.

    Alerts are left out by default, so a failed alerts call can't hide a complete
    forecast run (Lucida 2073).
    """
    need = NEED[source] if need is None else need
    rows = vconn.execute("select run_id, group_concat(product) from parsed where source = ? and ok = 1 "
                         "group by run_id order by run_id desc", (source,))
    return [r for r, prods in rows if need <= set(prods.split(","))]


def latest(vconn, source: str, model: str, statistic: str, target_date: str, cut: str = "day"):
    """The newest complete run's value for one target: (run_id, value, unit, covered, full), or None.

    The one-run rule (plan §2.8) within ONE source. It does not hold a page to one
    run across sources: two calls can return NWS from one run and Open-Meteo from
    another (Meridian 2076). A page comparing sources uses common_run() once, and
    value_at() for every value.
    """
    for run_id in complete_runs(vconn, source):
        row = vconn.execute("""select value, unit, hours_covered, hours_full from aggregates
                               where run_id = ? and source = ? and model = ? and statistic = ?
                               and target_date = ? and cut = ?""",
                            (run_id, source, model, statistic, target_date, cut)).fetchone()
        if row:
            return (run_id, *row)
    return None


def common_run(vconn, sources=("nws", "open-meteo")) -> int | None:
    """The newest run complete for every source the page compares, chosen once per page
    (Meridian 2076). Every comparison is then read with value_at() against it."""
    common = None
    for s in sources:
        runs = set(complete_runs(vconn, s))
        common = runs if common is None else common & runs
    return max(common) if common else None


def value_at(vconn, run_id: int, source: str, model: str, statistic: str, target_date: str, cut: str = "day"):
    """One value from one run: (value, unit, covered, full), or None. A missing value stays missing."""
    return vconn.execute("""select value, unit, hours_covered, hours_full from aggregates
                            where run_id = ? and source = ? and model = ? and statistic = ?
                            and target_date = ? and cut = ?""",
                         (run_id, source, model, statistic, target_date, cut)).fetchone()


def pin(capture_id: int, why: str, source_path: Path = SOURCE_DB, values_path: Path = VALUES_DB) -> int:
    """Keep one capture's hourly rows past the 7-day window, e.g. for a past day's timeline or
    for scoring (Volta 2072, Lucida 2073). Returns the hourly rows now held for it."""
    src, v = open_source(source_path), open_values(values_path)
    row = src.execute("""select c.id, c.run_id, c.slot_utc, c.received_utc, c.source, c.product, b.gz
                         from captures c join bodies b on b.sha256 = c.body_sha256
                         where c.id = ? and c.ok = 1""", (capture_id,)).fetchone()
    if row is None or row[5] not in ("models", "gridpoint", "forecast_hourly"):
        raise SystemExit(f"capture {capture_id}: not a stored models, gridpoint or hourly capture")
    *cap, gz = row
    body = json.loads(gzip.decompress(gz))
    v.execute("insert or replace into pinned values (?, ?, ?)", (capture_id, int(time.time()), why))
    cid, run_id, _, _, source, product = cap
    if product == "forecast_hourly":
        v.executemany("insert or ignore into periods values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      [(cid, run_id, product, *r) for r in nws_period_rows(body)])
        n = v.execute("select count(*) from periods where capture_id = ?", (cid,)).fetchone()[0]
    else:
        rows = om_rows(body) if product == "models" else nws_grid_rows(body)
        v.executemany("insert or ignore into vals values (?,?,?,?,?,?,?,?,?,?)",
                      [(cid, run_id, source, *r[:2], r[2], r[3], r[4], r[5], r[6]) for r in rows])
        n = v.execute("select count(*) from vals where capture_id = ?", (cid,)).fetchone()[0]
    v.commit()
    src.close()
    v.close()
    return n


def trend(vconn, model: str, target_date: str, statistic: str, cut: str = "day") -> list[tuple]:
    """Every capture's value for one target, oldest first: (received_utc, value, unit, covered, full)."""
    return vconn.execute("""select p.received_utc, a.value, a.unit, a.hours_covered, a.hours_full
                            from aggregates a join parsed p on p.capture_id = a.capture_id
                            where a.model = ? and a.target_date = ? and a.statistic = ? and a.cut = ?
                            order by p.received_utc""", (model, target_date, statistic, cut)).fetchall()


def status(values_path: Path = VALUES_DB) -> None:
    v = sqlite3.connect(collect.sqlite_uri(values_path, "ro"), uri=True)
    print("parser version:", v.execute("select value from meta where key = 'parser_version'").fetchone()[0])
    for t in ("parsed", "vals", "aggregates", "periods", "alerts", "pinned", "written", "written_calls"):
        print(f"  {t:<11} {v.execute(f'select count(*) from {t}').fetchone()[0]:>10,}")
    print("  errors:", v.execute("select count(*) from parsed where ok = 0").fetchone()[0])
    print("  last run:", v.execute("select * from parse_runs order by id desc limit 1").fetchone())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("update")
    sub.add_parser("rebuild")
    sub.add_parser("status")
    pn = sub.add_parser("pin")
    pn.add_argument("--capture", type=int, required=True)
    pn.add_argument("--why", required=True)
    t = sub.add_parser("trend")
    t.add_argument("--model", required=True)
    t.add_argument("--date", required=True)
    t.add_argument("--stat", required=True)
    t.add_argument("--cut", default="day")
    a = ap.parse_args()
    if a.cmd == "update":
        update()
    elif a.cmd == "rebuild":
        rebuild()
    elif a.cmd == "status":
        status()
    elif a.cmd == "pin":
        print(f"capture {a.capture}: {pin(a.capture, a.why)} hourly rows held")
    else:
        v = sqlite3.connect(collect.sqlite_uri(VALUES_DB, "ro"), uri=True)
        for rec, val, unit, cov, full in trend(v, a.model, a.date, a.stat, a.cut):
            flag = "" if cov >= full else f"  partial {cov:g} of {full:g} h"
            print(f"{collect.iso(rec)}  {val:9.3f} {unit}{flag}")


if __name__ == "__main__":
    main()
