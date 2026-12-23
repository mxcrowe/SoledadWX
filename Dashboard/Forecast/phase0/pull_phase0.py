#!/usr/bin/env python3
"""Phase 0 pull — SoledadWX micro-forecast (plan sha16 387d4805e0ae9ef2).

Arm A: Historical Forecast API, six models, archive start -> 2026-12-20, hourly
       temperature_2m, dew_point_2m, wind_speed_10m, wind_direction_10m.
Arm B: Single Runs API, one eligible run per night per the frozen picks
       (HRRR 21Z E; NBM 00Z E+1; GFS 18Z E; IFS 18Z E; IFS025 12Z E; RRFS 12Z E),
       from 2 Apr 2026 (ECMWF IFS from 14 Mar 2024), nights through 20 Dec 2026.
       A pick that is missing in the archive falls back to the next earlier
       cycle (recorded in the manifest as fallback=true).

Every raw response is saved under data/forecasts/phase0/; manifest.json records
the series id, API, URL (with run= for Arm B), pull time (UTC), bytes, sha256
and HTTP status.  Resumable: a response already in the manifest is kept.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

PLAN_SHA16 = "387d4805e0ae9ef2"
POINT = {"latitude": 32.8192, "longitude": -117.2406}
END_NIGHT = "2026-12-20"   # last evening date (the night runs to 2026-12-21 14:00 UTC)
END_DATA = "2026-12-21"    # Arm A end: covers the night of 20 Dec through 06:00 local
UA = "soledadwx-phase0/1.0 (Matrix; contact lucida)"

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "data" / "forecasts" / "phase0"
MANIFEST = DATA / "manifest.json"

HIST_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
SRUN_URL = "https://single-runs-api.open-meteo.com/v1/forecast"
VARS = "temperature_2m,dew_point_2m,wind_speed_10m,wind_direction_10m"

# Archive start per model, measured 2026-12-23 by probing the Historical Forecast API.
ARM_A_START = {
    "ecmwf_ifs": "2017-01-01",
    "ncep_hrrr_conus": "2018-01-01",
    "ncep_gfs_global": "2021-03-23",
    "ecmwf_ifs025": "2024-02-03",
    "ncep_nbm_conus": "2024-10-08",
    "ncep_rrfs_conus": "2026-09-26",
}

# Arm B picks (plan §2 "Arm B run"): (day offset from the evening date, cycle hour UTC).
ARM_B_PICK = {
    "ncep_hrrr_conus": (0, 21),
    "ncep_nbm_conus": (1, 0),
    "ncep_gfs_global": (0, 18),
    "ecmwf_ifs": (0, 18),
    "ecmwf_ifs025": (0, 12),
    "ncep_rrfs_conus": (0, 12),
}
ARM_B_STEP_H = {"ncep_hrrr_conus": 3}  # else 6
ARM_B_START = {m: "2026-04-02" for m in ARM_B_PICK}
ARM_B_START["ecmwf_ifs"] = "2024-03-14"
# measured 2026-12-23: RRFS single runs begin 2026-09-26 (before that the API says not available)
ARM_B_START["ncep_rrfs_conus"] = "2026-09-26"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch(url: str, timeout: int = 120, tries: int = 8):
    """GET url. Returns (status, bytes, error_text_or_None). Retries 429/5xx/timeouts."""
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read(), None
        except urllib.error.HTTPError as e:
            body = e.read()
            if e.code == 429 or e.code >= 500:
                last = f"HTTP {e.code}: {body[:120]!r}"
                time.sleep(2 ** attempt + 1)
                continue
            return e.code, body, None
        except Exception as exc:  # socket timeout, reset, etc.
            last = repr(exc)
            time.sleep(1.5 * (attempt + 1))
    return 0, b"", last


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {
        "plan_sha16": PLAN_SHA16,
        "plan_path": "Dashboard/Forecast/docs/phase0-plan.md",
        "point": POINT,
        "created_utc": now_utc(),
        "arm_a": [],
        "arm_b": [],
    }


def save_manifest(man: dict) -> None:
    man["updated_utc"] = now_utc()
    tmp = MANIFEST.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(man, indent=1), encoding="utf-8")
    tmp.replace(MANIFEST)


def rel(p: Path) -> str:
    return p.relative_to(DATA).as_posix()


# ---------------------------------------------------------------- Arm A
def arm_a_tasks() -> list[dict]:
    tasks = []
    for model, start in ARM_A_START.items():
        y0 = int(start[:4])
        for y in range(y0, 2027):
            s = max(start, f"{y}-01-01")
            e = min(END_DATA, f"{y}-12-31")
            if s > e:
                continue
            url = (f"{HIST_URL}?latitude={POINT['latitude']}&longitude={POINT['longitude']}"
                   f"&timezone=UTC&models={model}&start_date={s}&end_date={e}&hourly={VARS}")
            tasks.append({"model": model, "start_date": s, "end_date": e, "url": url,
                          "file": DATA / "arm_a" / model / f"{model}_{s}_{e}.json"})
    return tasks


def run_arm_a(man: dict, workers: int) -> None:
    done = {(e["model"], e["start_date"], e["end_date"]) for e in man["arm_a"]}
    todo = [t for t in arm_a_tasks()
            if (t["model"], t["start_date"], t["end_date"]) not in done]
    print(f"Arm A: {len(todo)} to fetch ({len(done)} done)", flush=True)

    def one(t):
        st, body, err = fetch(t["url"])
        return t, st, body, err

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, t) for t in todo]
        for n, f in enumerate(as_completed(futs), 1):
            t, st, body, err = f.result()
            if st == 200:
                t["file"].parent.mkdir(parents=True, exist_ok=True)
                t["file"].write_bytes(body)
                j = json.loads(body)
                vals = j.get("hourly", {}).get("temperature_2m", [])
                entry = {"arm": "A", "model": t["model"], "api": "historical-forecast-api",
                         "url": t["url"], "start_date": t["start_date"], "end_date": t["end_date"],
                         "pulled_at_utc": now_utc(), "http_status": 200,
                         "bytes": len(body), "sha256": sha256(body), "file": rel(t["file"]),
                         "hours": len(vals), "nonnull_temperature_2m": sum(1 for v in vals if v is not None)}
            else:
                entry = {"arm": "A", "model": t["model"], "api": "historical-forecast-api",
                         "url": t["url"], "start_date": t["start_date"], "end_date": t["end_date"],
                         "pulled_at_utc": now_utc(), "http_status": st,
                         "bytes": len(body), "sha256": sha256(body),
                         "error": (err or body[:200].decode("utf-8", "replace"))}
            man["arm_a"].append(entry)
            if st != 200:
                print("A FAIL", t["model"], t["start_date"], t["end_date"], st, entry.get("error"), flush=True)
            if n % 6 == 0:
                save_manifest(man)
    save_manifest(man)
    print("Arm A done; entries:", len(man["arm_a"]), flush=True)


# ---------------------------------------------------------------- Arm B
def nights() -> list[str]:
    """Evening dates from the station nights file (the union of all nights)."""
    import csv
    p = DATA / "station_nights.csv"
    with p.open(encoding="utf-8") as fh:
        return [r["evening_date"] for r in csv.DictReader(fh)]


def arm_b_tasks() -> list[dict]:
    tasks = []
    all_nights = nights()
    for model, (off, hh) in ARM_B_PICK.items():
        start = ARM_B_START[model]
        step = ARM_B_STEP_H.get(model, 6)
        for d in all_nights:
            if d < start or d > END_NIGHT:
                continue
            pick = (date.fromisoformat(d) + timedelta(days=off))
            pick_dt = datetime(pick.year, pick.month, pick.day, hh, tzinfo=timezone.utc)
            cands = [pick_dt - timedelta(hours=step * k) for k in range(0, 9)]
            runs = [c.strftime("%Y-%m-%dT%H:%M") for c in cands]
            tasks.append({"model": model, "evening_date": d, "runs": runs,
                          "file": DATA / "arm_b" / model / f"{model}_{d}_run{runs[0].replace(':', '').replace('-', '')[:11]}.json"})
    return tasks


def srun_url(model: str, run: str) -> str:
    return (f"{SRUN_URL}?latitude={POINT['latitude']}&longitude={POINT['longitude']}"
            f"&timezone=UTC&models={model}&run={run}&hourly={VARS}")


def run_arm_b(man: dict, workers: int) -> None:
    # only 200 responses count as done; a failed entry is retried on the next run
    man["arm_b"] = [e for e in man["arm_b"] if e.get("http_status") == 200]
    done = {(e["model"], e["evening_date"]) for e in man["arm_b"]}
    todo = [t for t in arm_b_tasks()
            if (t["model"], t["evening_date"]) not in done]
    print(f"Arm B: {len(todo)} nights to fetch ({len(done)} done)", flush=True)

    def one(t):
        attempts = []
        for run in t["runs"]:
            url = srun_url(t["model"], run)
            st, body, err = fetch(url)
            attempts.append({"run": run, "http_status": st})
            if st == 200:
                return t, run, url, st, body, attempts, None
            if st == 400 and b"not available" in body:
                continue  # definitive: this run is not in the archive; try the earlier cycle
            if st == 400:
                continue
            break  # transient (status 0) or other: stop, to be retried on the next run
        last_run = attempts[-1]["run"] if attempts else t["runs"][-1]
        return (t, last_run, srun_url(t["model"], last_run),
                (attempts[-1]["http_status"] if attempts else 0), b"", attempts, "no run available")

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, t) for t in todo]
        for n, f in enumerate(as_completed(futs), 1):
            t, run, url, st, body, attempts, err = f.result()
            if st == 200:
                fpath = t["file"]
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_bytes(body)
                j = json.loads(body)
                vals = j.get("hourly", {}).get("temperature_2m", [])
                entry = {"arm": "B", "model": t["model"], "api": "single-runs-api",
                         "url": url, "evening_date": t["evening_date"], "run": run,
                         "run_pick": t["runs"][0], "fallback": run != t["runs"][0],
                         "attempts": attempts, "pulled_at_utc": now_utc(), "http_status": 200,
                         "bytes": len(body), "sha256": sha256(body), "file": rel(fpath),
                         "hours": len(vals), "nonnull_temperature_2m": sum(1 for v in vals if v is not None)}
            else:
                entry = {"arm": "B", "model": t["model"], "api": "single-runs-api",
                         "url": url, "evening_date": t["evening_date"], "run": None,
                         "run_pick": t["runs"][0], "attempts": attempts,
                         "pulled_at_utc": now_utc(), "http_status": st,
                         "bytes": len(body), "sha256": sha256(body), "error": err}
            man["arm_b"].append(entry)
            if st != 200 or entry.get("fallback"):
                print("B", entry["http_status"], t["model"], t["evening_date"], run,
                      "fallback" if entry.get("fallback") else "", flush=True)
            if n % 25 == 0:
                save_manifest(man)
                if n % 250 == 0:
                    print(f"  {n}/{len(todo)}  {time.time()-t0:.0f}s", flush=True)
    save_manifest(man)
    print(f"Arm B done; entries: {len(man['arm_b'])}  ({time.time()-t0:.0f}s)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["a", "b", "all"], default="all")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    man = load_manifest()
    man["plan_sha16"] = PLAN_SHA16
    if args.arm in ("a", "all"):
        run_arm_a(man, args.workers)
    if args.arm in ("b", "all"):
        run_arm_b(man, args.workers)


if __name__ == "__main__":
    main()
