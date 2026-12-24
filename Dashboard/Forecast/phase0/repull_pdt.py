#!/usr/bin/env python3
"""Phase 0 — the PDT re-pick (Fathom soledadwx 1779, 2026-12-23).

The frozen rule: init + measured lag + 1 h <= 18:00 local, reaching 06:00 local.
The frozen picks were derived for 18:00 PST. In PDT (18:00 local = 01:00Z next
day) the rule picks a newer cycle:
  - ecmwf_ifs      12Z E   (18Z + 6.46 + 1 = 01:28Z fails)
  - ncep_nbm_conus 23Z E   (23Z + 0.95 + 1 = 00:57Z), or the latest earlier
                   cycle Single Runs actually holds
HRRR 21Z E, GFS 18Z E, IFS 0.25 12Z E and RRFS 12Z E still pass and are
unchanged.

Re-pulls Arm B for those two models on the PDT nights (evening start_utc hour
== 1, i.e. 18:00 local is PDT), writes the new raw JSON, and updates the
manifest entry in place: the old run/file/sha stay under `pdt_repick`.
Resumable: an entry that already carries `pdt_repick` is skipped.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pull_phase0 as P  # noqa: E402

DATA = P.DATA
MANIFEST = P.MANIFEST
MODELS = ("ecmwf_ifs", "ncep_nbm_conus")
RULE = "PDT rule: init + measured lag + 1 h <= 18:00 local (Fathom 1779)"


def candidates(model: str, evening: str) -> list[str]:
    d0 = date.fromisoformat(evening)
    if model == "ecmwf_ifs":
        # IFS runs 00Z and 12Z in the Single Runs archive (00/06/12/18 from Aug 2024)
        base = datetime(d0.year, d0.month, d0.day, 12, tzinfo=timezone.utc)
        return [(base - timedelta(hours=12 * k)).strftime("%Y-%m-%dT%H:%M") for k in range(0, 8)]
    # NBM: hourly candidates from 23Z E downwards
    base = datetime(d0.year, d0.month, d0.day, 23, tzinfo=timezone.utc)
    return [(base - timedelta(hours=k)).strftime("%Y-%m-%dT%H:%M") for k in range(0, 24)]


def main() -> None:
    man = P.load_manifest()
    rows = {r["evening_date"]: r for r in
            csv.DictReader((DATA / "station_nights.csv").open(encoding="utf-8"))}

    def pdt(ev: str) -> bool:
        return (int(rows[ev]["start_utc"]) % 86400) // 3600 == 1

    targets = [e for e in man["arm_b"]
               if e.get("model") in MODELS and e.get("http_status") == 200
               and pdt(e["evening_date"]) and not e.get("pdt_repick")]
    print(f"PDT re-pick: {len(targets)} nights to fetch", flush=True)

    def one(e):
        model, ev = e["model"], e["evening_date"]
        cands = candidates(model, ev)
        attempts = []
        for run in cands:
            url = P.srun_url(model, run)
            st, body, err = P.fetch(url)
            attempts.append({"run": run, "http_status": st})
            if st == 200:
                return e, run, url, body, attempts, None
            if st == 400:
                continue  # not in the archive: next earlier cycle
            return e, run, url, b"", attempts, f"http {st}"
        return e, cands[-1], P.srun_url(model, cands[-1]), b"", attempts, "no run available"

    t0 = time.time()
    ok = fail = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(one, e) for e in targets]
        for n, f in enumerate(as_completed(futs), 1):
            e, run, url, body, attempts, err = f.result()
            model, ev = e["model"], e["evening_date"]
            if err is None:
                fname = f"{model}_{ev}_run{run.replace(':', '').replace('-', '')[:11]}.json"
                fpath = DATA / "arm_b" / model / fname
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_bytes(body)
                j = json.loads(body)
                vals = j.get("hourly", {}).get("temperature_2m", [])
                e["pdt_repick"] = {
                    "at_utc": P.now_utc(), "rule": RULE,
                    "old_run": e.get("run"), "old_file": e.get("file"),
                    "old_sha256": e.get("sha256"),
                }
                cands = candidates(model, ev)
                e.update({
                    "api": "single-runs-api", "url": url, "run": run,
                    "run_pick": cands[0], "fallback": run != cands[0],
                    "attempts": attempts, "pulled_at_utc": P.now_utc(),
                    "http_status": 200, "bytes": len(body), "sha256": P.sha256(body),
                    "file": P.rel(fpath), "hours": len(vals),
                    "nonnull_temperature_2m": sum(1 for v in vals if v is not None),
                })
                ok += 1
            else:
                fail += 1
                print("FAIL", model, ev, err, attempts, flush=True)
            if n % 25 == 0:
                P.save_manifest(man)
                print(f"  {n}/{len(targets)}  ok={ok} fail={fail}  {time.time()-t0:.0f}s", flush=True)
    P.save_manifest(man)
    print(f"PDT re-pick done: ok={ok} fail={fail}  ({time.time()-t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
