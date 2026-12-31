"""Micro-forecast breadboard collector: save public forecasts as they stand.

Non-final (Phase "breadboard", Round Table 1, soledadwx seq 1695). Standard
library only. Writes forecasts.db, and (through parse.py, after each run)
values.db beside it; never opens the Archive or any key file.

    python collect.py init --contact <email or URL>   create the store, once
    python collect.py collect                         one run (the scheduled task)
    python collect.py status                          recent runs, captures, gaps
    python collect.py parse                           parse into values.db (also run after every collect)

The rules this follows (Volta 1687/1693, Meridian 1683, Argus 1688):
- `collect` refuses a missing store; only `init` creates one, in its own folder
  whose permissions are set at creation (no inherited modify rights).
- Every product has one row per hourly slot. A slot the machine slept through
  is stored as a gap, with its reason. It is never filled with what is current
  on waking: a wake-time NWS forecast is not last night's forecast.
- A slot already captured is not fetched again, so a duplicate run earns no
  second vote. Identical bodies are stored once (by sha256).
- Raw responses are kept whole (gzip). Parsing into values comes later and can
  always be redone from the raw record.
- A failed fetch writes a gap with the HTTP status or error, never a guess.
- NWS gets an identifying User-Agent with the operator's contact (stored in the
  local store only, never in the repo); its cache headers are honoured for the
  location lookup. Only NWS gets the contact: Open-Meteo gets the collector's
  name and version alone (breadboard-2; Volta's review, 27 Dec, found the
  contact going to both). Open-Meteo: one call per slot for all models, far below
  the free limits. `gfs_seamless` is never requested (it is HRRR, then GFS).
- breadboard-4 (31 Dec; Volta 1870, 2068): the AFD's issue time is read from the
  body's top level; Open-Meteo states no run time, so its `issued` stays empty
  and `issued_kind` says "receipt only"; a failed /points lookup with no cached
  grid writes an NWS gap with the reason, and with a cached grid goes on the
  run's note; missed slots are stored for up to 60 days, and the note names the
  first and last slot beyond that. Schema changes are additive (`migrate`).
- breadboard-5 (31 Dec): after each run, the Phase 2b parser reads what was just
  collected into values.db. Collection is committed first, so a parser failure
  can't touch it; the failure is logged to parse-errors.log beside the store.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

LAT, LON = 32.8192, -117.2406
# SOLEDADWX_FORECAST_DIR is for tests only; the scheduled task uses the default.
STORE_DIR = Path(os.environ.get("SOLEDADWX_FORECAST_DIR")
                 or Path(__file__).resolve().parents[3] / "data" / "forecasts")
STORE = STORE_DIR / "forecasts.db"
COLLECTOR_VERSION = "breadboard-6"
SLOT = 3600                 # one capture per product per hour
MAX_GAP_SLOTS = 24 * 60     # record at most 60 days of missed slots per run; older ones are named in the run note
POINTS_MAX_AGE = 86400      # NWS: Cache-Control max-age on /points

OM_MODELS = ["ncep_nbm_conus", "ncep_hrrr_conus", "ncep_rrfs_conus",
             "ecmwf_ifs", "ecmwf_ifs025", "ncep_gfs_global"]
OM_HOURLY = ["temperature_2m", "dew_point_2m", "relative_humidity_2m",
             "precipitation", "precipitation_probability", "cloud_cover",
             "pressure_msl", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m"]
OM_URL = ("https://api.open-meteo.com/v1/forecast"
          f"?latitude={LAT}&longitude={LON}&models={','.join(OM_MODELS)}"
          f"&hourly={','.join(OM_HOURLY)}&forecast_days=11&timezone=UTC")   # 11 UTC days covers 10 local days (breadboard-3, 31 Dec)

SCHEMA = """
create table meta (key text primary key, value text not null);
create table bodies (
  sha256 text primary key,
  gz     blob not null,
  bytes  integer not null
);
create table runs (
  id           integer primary key,
  started_utc  integer not null,
  finished_utc integer,
  version      text not null,
  gap_slots    integer not null default 0,
  note         text
);
-- One row per (slot, source, product): a capture, or a gap.
create table captures (
  id            integer primary key,
  run_id        integer not null references runs(id),
  slot_utc      integer not null,
  source        text not null,      -- 'nws' | 'open-meteo'
  product       text not null,      -- e.g. 'forecast', 'forecast_hourly', 'models'
  api           text not null,      -- the endpoint family, named for scoring later
  url           text,
  requested_utc integer,
  received_utc  integer,
  http_status   integer,
  ok            integer not null,   -- 1 = body stored; 0 = gap
  gap_reason    text,               -- 'not_run' (asleep/off), 'http 503', 'error: ...'
  issued        text,               -- the source's own issue/update time, if it gives one
  issued_kind   text,               -- 'source' | 'receipt only' (Open-Meteo states no run time) | 'not stated'
  body_sha256   text references bodies(sha256),
  unique (slot_utc, source, product)
);
"""


def sqlite_uri(path: Path, mode: str) -> str:
    """An SQLite URI for `path`, percent-encoded, so a '#' or '?' in a folder name can't
    cut the path short (Meridian 2076 hit this with a '#' in a scratch path)."""
    return f"file:{urllib.parse.quote(Path(path).as_posix(), safe='/:')}?mode={mode}"


def now() -> int:
    return int(time.time())


def slot_of(ts: int) -> int:
    return ts - ts % SLOT


def iso(ts: int) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))


# ---------------------------------------------------------------- store

def open_store() -> sqlite3.Connection:
    """Open the existing store read-write. Never creates one."""
    if not STORE.is_file():
        sys.exit(f"forecasts store missing: {STORE}\n"
                 "Refusing to create it here. Run `collect.py init` once to create it.")
    conn = sqlite3.connect(sqlite_uri(STORE, "rw"), uri=True, timeout=30)
    conn.execute("pragma foreign_keys = on")
    migrate(conn)
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    """Additive schema changes only. The record's existing rows are never rewritten."""
    cols = {r[1] for r in conn.execute("pragma table_info(captures)")}
    if "issued_kind" not in cols:                       # breadboard-4
        conn.execute("alter table captures add column issued_kind text")
        conn.commit()


def lock_down(folder: Path) -> None:
    """Owner, SYSTEM and Administrators only; children inherit (the -wal and -shm files too)."""
    user = os.environ.get("USERNAME")
    if not user:
        sys.exit("USERNAME not set; cannot set the store's permissions")
    grants = [f"{user}:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F"]
    subprocess.run(["icacls", str(folder), "/inheritance:r", "/grant:r", *grants],
                   check=True, capture_output=True)


def cmd_init(contact: str) -> None:
    contact = contact.strip()
    if not contact or any(c in contact for c in "()\r\n"):
        sys.exit("contact must be a plain email address or URL")
    if STORE.exists():
        sys.exit(f"store already exists: {STORE}")
    STORE_DIR.mkdir(parents=True, exist_ok=False)
    lock_down(STORE_DIR)
    conn = sqlite3.connect(sqlite_uri(STORE, "rwc"), uri=True)
    conn.executescript(SCHEMA)
    conn.execute("pragma journal_mode = wal")
    conn.executemany("insert into meta values (?, ?)", [
        ("contact", contact),
        ("created_utc", str(now())),
        ("location", f"{LAT},{LON}"),
    ])
    conn.commit()
    conn.close()
    print(f"created {STORE} (permissions: owner, SYSTEM, Administrators)")


def meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("select value from meta where key = ?", (key,)).fetchone()
    return row[0] if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("insert into meta values (?, ?) on conflict(key) do update set value = excluded.value",
                 (key, value))


# ---------------------------------------------------------------- fetching

class Fetched:
    def __init__(self, status: int | None, body: bytes | None, error: str | None):
        self.status, self.body, self.error = status, body, error


def fetch(url: str, user_agent: str, accept: str) -> Fetched:
    """GET once; one retry after 5 s on 429/5xx or a network error."""
    for attempt in (1, 2):
        req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": accept})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return Fetched(r.status, r.read(), None)
        except urllib.error.HTTPError as e:
            if attempt == 1 and (e.code == 429 or e.code >= 500):
                time.sleep(5)
                continue
            return Fetched(e.code, None, f"http {e.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if attempt == 1:
                time.sleep(5)
                continue
            return Fetched(None, None, f"error: {type(e).__name__}")
    raise AssertionError("unreachable")


def store_body(conn: sqlite3.Connection, body: bytes) -> str:
    sha = hashlib.sha256(body).hexdigest()
    conn.execute("insert or ignore into bodies values (?, ?, ?)",
                 (sha, gzip.compress(body, 9), len(body)))
    return sha


def issued_time(source: str, product: str, body: bytes) -> str | None:
    """The source's own issue time, when its response states one."""
    try:
        d = json.loads(body)
    except ValueError:
        return None
    if source == "nws":
        p = d.get("properties", {}) if isinstance(d, dict) else {}
        # The AFD product carries issuanceTime at the top level, not under properties (Volta 1870).
        return (p.get("updateTime") or p.get("generatedAt") or p.get("issuanceTime")
                or d.get("issuanceTime") or d.get("updated"))
    return None


def issued_kind(source: str, issued: str | None) -> str:
    if issued:
        return "source"
    return "receipt only" if source == "open-meteo" else "not stated"


# ---------------------------------------------------------------- products

def nws_products(conn: sqlite3.Connection, ua: str) -> tuple[list[tuple[str, str, str]], str | None, str | None]:
    """(products, gap_reason, note) for this run. Refreshes the /points lookup once a day.

    With no cached grid and a failed lookup, there are no products and every NWS
    product gets a gap with the real reason. With a cached grid, a failed refresh
    still fetches, and the failure goes on the run's note (Volta 1870, 2068).
    """
    age = now() - int(meta(conn, "points_fetched_utc") or 0)
    grid = meta(conn, "points_urls")
    note = None
    if grid is None or age > POINTS_MAX_AGE:
        f = fetch(f"https://api.weather.gov/points/{LAT},{LON}", ua, "application/geo+json")
        try:
            p = json.loads(f.body)["properties"] if f.body else None
            fresh = json.dumps({k: p[k] for k in ("forecast", "forecastHourly", "forecastGridData")}
                               | {"office": p["gridId"]}) if p else None
        except (ValueError, KeyError, TypeError):
            fresh, f.error = None, "error: points body not understood"
        if fresh:
            grid = fresh
            set_meta(conn, "points_urls", grid)
            set_meta(conn, "points_fetched_utc", str(now()))
        elif grid is None:
            return [], f"points lookup failed: {f.error}", None
        else:
            note = f"points refresh failed ({f.error}); used the cached grid"
    g = json.loads(grid)
    return [
        ("forecast", "nws/gridpoints/forecast", g["forecast"]),
        ("forecast_hourly", "nws/gridpoints/forecast/hourly", g["forecastHourly"]),
        ("gridpoint", "nws/gridpoints", g["forecastGridData"]),
        ("afd", "nws/products/AFD", f"https://api.weather.gov/products/types/AFD/locations/{g['office']}/latest"),
        ("alerts", "nws/alerts/active", f"https://api.weather.gov/alerts/active?point={LAT},{LON}"),
    ], None, note


ALL_PRODUCTS = [("nws", p) for p in ("forecast", "forecast_hourly", "gridpoint", "afd", "alerts")] \
             + [("open-meteo", "models")]


# ---------------------------------------------------------------- written forecasts (Phase 2b §3.4)
# Writers drop one JSON file per forecast in their own folder beside the store, writing it
# as name.json.tmp and renaming it to name.json when done (atomic on one volume), so a half
# file is never read; the 10-second settle rule is a second net (Lucida 2079). Each new
# file is recorded here as source <writer>, product 'written', with its receipt time:
# the permanent record, and first availability to the page. The file is data, never
# instructions: it is shape-checked, stored, and shown as plain text.

WRITERS = ("fathom", "arthur")
WRITTEN_MAX_BYTES = 256 * 1024
WRITTEN_SETTLE_S = 10        # a file younger than this may still be being written
CALL_KEYS = ("variable", "period_start_utc", "period_end_utc", "point", "unit")
# The variables and units the page knows how to show (Lucida 2079). A new one is added here and on the page together.
CALL_UNITS = {"rain": {"in", "mm"}, "temp_max": {"°F", "°C"}, "temp_min": {"°F", "°C"}, "gust_max": {"mph", "kt"}}


def check_written(writer: str, body: bytes) -> str | None:
    """None if the file has the agreed shape, else why not."""
    try:
        d = json.loads(body)
    except ValueError as e:
        return f"not JSON: {e}"
    if not isinstance(d, dict):
        return "not a JSON object"
    for k in ("run_id", "written_at", "writer", "summary", "text", "calls"):
        if k not in d:
            return f"missing {k}"
    if d["writer"] != writer:
        return f"writer {d['writer']!r} in the {writer} folder"
    for k in ("summary", "text"):
        if not isinstance(d[k], str):
            return f"{k} is not text"
    try:
        datetime.fromisoformat(str(d["written_at"]).replace("Z", "+00:00")).utcoffset().total_seconds()
    except (ValueError, AttributeError):
        return "written_at needs a time with an offset"
    if not isinstance(d["calls"], list):
        return "calls is not a list"
    for i, c in enumerate(d["calls"]):
        if not isinstance(c, dict) or any(k not in c for k in CALL_KEYS):
            return f"call {i} lacks one of {', '.join(CALL_KEYS)}"
        for k in ("point", "low", "high"):
            if c.get(k) is not None and not isinstance(c[k], (int, float)):
                return f"call {i}: {k} is not a number"
        if c["variable"] not in CALL_UNITS:
            return f"call {i}: variable {c['variable']!r} is not one of {', '.join(CALL_UNITS)}"
        if c["unit"] not in CALL_UNITS[c["variable"]]:
            return f"call {i}: unit {c['unit']!r} for {c['variable']} is not one of {', '.join(sorted(CALL_UNITS[c['variable']]))}"
        bounds = []
        for k in ("period_start_utc", "period_end_utc"):
            try:
                t = datetime.fromisoformat(str(c[k]).replace("Z", "+00:00"))
            except ValueError:
                return f"call {i}: {k} is not a time"
            if t.utcoffset() is None:
                return f"call {i}: {k} has no offset"
            bounds.append(t)
        if bounds[1] <= bounds[0]:
            return f"call {i}: the period ends before it starts"
    return None


def capture_written(conn: sqlite3.Connection, run_id: int) -> list[str]:
    """Record every new written forecast. A file seen before (same bytes) is skipped."""
    lines = []
    for writer in WRITERS:
        folder = STORE_DIR / writer
        if not folder.is_dir():
            continue
        for f in sorted(folder.glob("*.json")):
            try:
                st = f.stat()
                if time.time() - st.st_mtime < WRITTEN_SETTLE_S:
                    continue                                    # next run will see it whole
                if st.st_size > WRITTEN_MAX_BYTES:
                    lines.append(f"{writer}/{f.name}: skipped, {st.st_size:,} bytes is over the limit")
                    continue
                body = f.read_bytes()
            except OSError as e:
                lines.append(f"{writer}/{f.name}: unreadable ({type(e).__name__})")
                continue
            sha = hashlib.sha256(body).hexdigest()
            if conn.execute("select 1 from captures where source = ? and product = 'written' and body_sha256 = ?",
                            (writer, sha)).fetchone():
                continue
            why = check_written(writer, body)
            store_body(conn, body)                              # kept either way: the record is whole
            received = now()
            slot = received                                     # written captures are not hourly: slot = receipt second
            while conn.execute("select 1 from captures where slot_utc = ? and source = ? and product = 'written'",
                               (slot, writer)).fetchone():
                slot += 1
            issued = None if why else str(json.loads(body)["written_at"])
            conn.execute(
                "insert into captures (run_id, slot_utc, source, product, api, url, requested_utc, received_utc,"
                " ok, gap_reason, issued, issued_kind, body_sha256) values (?,?,?,'written','file',?,?,?,?,?,?,?,?)",
                (run_id, slot, writer, f.name, received, received, 0 if why else 1,
                 f"rejected: {why}" if why else None, issued, "source" if issued else "not stated", sha))
            conn.commit()
            lines.append(f"{writer}/written: " + (f"REJECTED {f.name}: {why}" if why else f"ok {f.name}"))
    return lines


def cmd_capture_written() -> None:
    """Record new written forecasts now, without waiting for the hourly run, then parse."""
    conn = open_store()
    t = now()
    run_id = conn.execute("insert into runs (started_utc, version, note) values (?, ?, 'written only')",
                          (t, COLLECTOR_VERSION)).lastrowid
    conn.commit()
    lines = capture_written(conn, run_id) or ["no new written forecasts"]
    conn.execute("update runs set finished_utc = ? where id = ?", (now(), run_id))
    conn.commit()
    conn.close()
    print("\n".join(lines))
    print(parse_after())


# ---------------------------------------------------------------- collect

def record_gaps(conn: sqlite3.Connection, run_id: int, slot: int) -> tuple[int, str | None]:
    """Store every hourly slot missed since each product's last row, as a gap.

    At most MAX_GAP_SLOTS per product. Older missed slots are not stored, and the
    note names the first and last of them, since those hours will have no rows.
    """
    total, dropped = 0, set()
    for source, product in ALL_PRODUCTS:
        last = conn.execute("select max(slot_utc) from captures where source = ? and product = ?",
                            (source, product)).fetchone()[0]
        if last is None:
            continue                              # first run for this product: nothing missed yet
        missed = list(range(last + SLOT, slot, SLOT))
        if len(missed) > MAX_GAP_SLOTS:
            dropped.add((missed[0], missed[-MAX_GAP_SLOTS - 1]))
            missed = missed[-MAX_GAP_SLOTS:]
        conn.executemany(
            "insert or ignore into captures (run_id, slot_utc, source, product, api, ok, gap_reason) "
            "values (?, ?, ?, ?, '-', 0, 'not_run')",
            [(run_id, s, source, product) for s in missed])
        total += len(missed)
    note = None
    if dropped:
        first, last = min(a for a, _ in dropped), max(b for _, b in dropped)
        note = (f"missed slots beyond the {MAX_GAP_SLOTS // 24}-day cap not stored: "
                f"first {iso(first)}, last {iso(last)} (local)")
    return total, note


def record_gap(conn, run_id, slot, source, product, reason) -> str:
    """A gap with a stated reason, for a product that could not be requested this run."""
    conn.execute(
        "insert into captures (run_id, slot_utc, source, product, api, ok, gap_reason) values (?,?,?,?,'-',0,?)"
        " on conflict(slot_utc, source, product) do update set run_id=excluded.run_id,"
        " gap_reason=excluded.gap_reason where ok = 0",
        (run_id, slot, source, product, reason))
    conn.commit()
    return f"{source}/{product}: GAP {reason}"


def capture(conn, run_id, slot, source, product, api, url, ua, accept) -> str:
    done = conn.execute("select ok from captures where slot_utc = ? and source = ? and product = ?",
                        (slot, source, product)).fetchone()
    if done and done[0] == 1:
        return f"{source}/{product}: already captured this hour"
    t0 = now()
    f = fetch(url, ua, accept)
    sha = store_body(conn, f.body) if f.body else None
    issued = issued_time(source, product, f.body) if f.body else None
    conn.execute(
        "insert into captures (run_id, slot_utc, source, product, api, url, requested_utc, received_utc,"
        " http_status, ok, gap_reason, issued, issued_kind, body_sha256) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
        " on conflict(slot_utc, source, product) do update set run_id=excluded.run_id, api=excluded.api,"
        " url=excluded.url, requested_utc=excluded.requested_utc, received_utc=excluded.received_utc,"
        " http_status=excluded.http_status, ok=excluded.ok, gap_reason=excluded.gap_reason,"
        " issued=excluded.issued, issued_kind=excluded.issued_kind, body_sha256=excluded.body_sha256",
        (run_id, slot, source, product, api, url, t0, now(), f.status, 1 if sha else 0,
         None if sha else f.error, issued, issued_kind(source, issued) if sha else None, sha))
    conn.commit()
    return f"{source}/{product}: " + (f"ok {len(f.body):,} bytes" if sha else f"GAP {f.error}")


def cmd_collect() -> None:
    conn = open_store()
    contact = meta(conn, "contact")
    if not contact:
        sys.exit("store has no contact; NWS requires one in the User-Agent")
    ua = f"(SoledadWX forecast collector {COLLECTOR_VERSION}, {contact})"   # NWS only
    om_ua = f"SoledadWX forecast collector {COLLECTOR_VERSION}"           # no contact
    t = now()
    slot = slot_of(t)
    run_id = conn.execute("insert into runs (started_utc, version) values (?, ?)",
                          (t, COLLECTOR_VERSION)).lastrowid
    gaps, gap_note = record_gaps(conn, run_id, slot)
    conn.commit()
    lines = [f"run {run_id} at {iso(t)}, slot {iso(slot)}; {gaps} missed slot-products recorded as gaps"]
    products, nws_gap, points_note = nws_products(conn, ua)
    if nws_gap:
        for _, product in (p for p in ALL_PRODUCTS if p[0] == "nws"):
            lines.append(record_gap(conn, run_id, slot, "nws", product, nws_gap))
    for product, api, url in products:
        lines.append(capture(conn, run_id, slot, "nws", product, api, url, ua, "application/geo+json"))
    lines.append(capture(conn, run_id, slot, "open-meteo", "models", "open-meteo/v1/forecast",
                         OM_URL, om_ua, "application/json"))
    lines += capture_written(conn, run_id)
    note = "; ".join(n for n in (gap_note, points_note) if n) or None
    lines += [f"note: {note}"] if note else []
    conn.execute("update runs set finished_utc = ?, gap_slots = ?, note = ? where id = ?",
                 (now(), gaps, note, run_id))
    conn.commit()
    conn.close()
    print("\n".join(lines))
    parse_after()


def parse_after() -> str:
    """Run the Phase 2b parser on this store. Never raises: collection is already done.

    The scheduled task runs `python -I`, which keeps the script's folder off the import
    path, so the folder is added here explicitly before `parse` is imported.
    """
    try:
        here = str(Path(__file__).resolve().parent)
        if here not in sys.path:
            sys.path.insert(0, here)
        import parse
        r = parse.update(source_path=STORE, values_path=STORE_DIR / "values.db", quiet=True)
        msg = f"parser {parse.PARSER_VERSION}: read {r['captures_read']}, errors {r['errors']}, failing {r['failing']}"
        if r["errors"] or r["failing"]:
            log_parse(msg)
        return msg
    except (Exception, SystemExit) as e:          # anything at all
        msg = f"parser failed: {type(e).__name__}: {e}"
        log_parse(msg)
        return msg


def log_parse(msg: str) -> None:
    try:
        with open(STORE_DIR / "parse-errors.log", "a", encoding="utf-8") as f:
            f.write(f"{iso(now())} {msg}\n")
    except OSError:
        pass


def cmd_status() -> None:
    conn = open_store()
    print("runs:", conn.execute("select count(*), min(started_utc), max(started_utc) from runs").fetchone())
    for row in conn.execute("""select source, product, sum(ok), sum(1 - ok), max(case when ok then slot_utc end)
                               from captures group by source, product order by source, product"""):
        last = iso(row[4]) if row[4] else "-"
        print(f"  {row[0]:<10} {row[1]:<16} captured {row[2]:>5}  gaps {row[3]:>5}  last {last}")
    size = conn.execute("select count(*), coalesce(sum(bytes), 0), coalesce(sum(length(gz)), 0) from bodies").fetchone()
    print(f"bodies: {size[0]} unique, {size[1]:,} bytes raw, {size[2]:,} stored")
    conn.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").add_argument("--contact", required=True)
    sub.add_parser("collect")
    sub.add_parser("status")
    sub.add_parser("parse")
    sub.add_parser("capture-written")
    a = ap.parse_args()
    {"init": lambda: cmd_init(a.contact), "collect": cmd_collect, "status": cmd_status,
     "parse": lambda: print(parse_after()), "capture-written": cmd_capture_written}[a.cmd]()


if __name__ == "__main__":
    main()
