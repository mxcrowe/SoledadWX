#!/usr/bin/env python3
"""Phase 0, step 4 — raw errors (plan sha16 387d4805e0ae9ef2).

Reads `station_nights.csv` (Fathom, step 3) and the Arm A / Arm B pulls.
Writes `data/forecasts/phase0/raw_errors.json`.

Rules, as frozen in the plan's §2:
- Night minimum of 2 m temperature, deg F; error = forecast - observed.
- Primary observed: the 5-minute minimum (`min_5min_f`).
  Diagnostic: the minimum at the model's own hours (`min_modelhour_f`,
  only where all hourly samples exist, `model_hours_missing` == 0).
- Forecast night minimum = minimum of the model's hourly temperature at the
  night's UTC hours (start_utc .. end_utc - 1h), converted to deg F.
- Eligible nights only; Zephyr (`report_apart`) apart, never in the primary;
  the 2025-26 winter is sealed and left out; Nov-Mar is the primary season;
  1 Nov - 20 Dec 2026 is labelled 'seen'.
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import json
import statistics
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "forecasts" / "phase0"
PLAN_SHA16 = "387d4805e0ae9ef2"
SEALED_WINTER = "2025-26"

MODELS = ["ncep_hrrr_conus", "ncep_nbm_conus", "ncep_gfs_global",
          "ecmwf_ifs", "ecmwf_ifs025", "ncep_rrfs_conus"]
ARMS = ("arm_a", "arm_b")


def utc_epoch(s: str) -> int:
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc).timestamp())


def to_f(c: float) -> float:
    return c * 9.0 / 5.0 + 32.0


def winter_of(ev: str):
    d = date.fromisoformat(ev)
    if d.month >= 11:
        return f"{d.year}-{str(d.year + 1)[-2:]}"
    if d.month <= 3:
        return f"{d.year - 1}-{str(d.year)[-2:]}"
    return None


def season_of(ev: str) -> str:
    m = int(ev[5:7])
    return "nov_mar" if (m >= 11 or m <= 3) else "apr_oct"


def st(errors):
    if not errors:
        return {"n": 0}
    n = len(errors)
    return {"n": n, "bias_f": round(sum(errors) / n, 3), "mae_f": round(sum(abs(e) for e in errors) / n, 3)}


def load_arm_a():
    out = {}
    for model in MODELS:
        d = {}
        for f in sorted((DATA / "arm_a" / model).glob("*.json")):
            j = json.loads(f.read_text(encoding="utf-8"))
            hh = j["hourly"]
            for t, v in zip(hh["time"], hh["temperature_2m"]):
                if v is not None:
                    d[utc_epoch(t)] = to_f(v)
        out[model] = d
    return out


def load_arm_b_index(man):
    idx = {}
    for e in man.get("arm_b", []):
        if e.get("http_status") == 200:
            idx[(e["model"], e["evening_date"])] = e
    return idx


def arm_b_values(entry):
    j = json.loads((DATA / entry["file"]).read_text(encoding="utf-8"))
    hh = j["hourly"]
    return {utc_epoch(t): to_f(v) for t, v in zip(hh["time"], hh["temperature_2m"]) if v is not None}


def main() -> None:
    rows = list(csv.DictReader((DATA / "station_nights.csv").open(encoding="utf-8")))
    man = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    arm_a = load_arm_a()
    arm_b_idx = load_arm_b_index(man)

    # hourly observed (model-hour) values, from the Archive read-only via station_nights.py
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import station_nights as sn
    conn = sn.connect()
    a0, _ = sn.window(sn.FIRST)
    _, b1 = sn.window(sn.LAST)
    temp = sn.Series(sn.resolved(conn, "tempf", a0 - 3600, b1 + 3600))

    def hour_obs(day: date):
        a, b = sn.window(day)
        era, _, cadence, _ = sn.era_of(a)
        out = {}
        for h in range(a, b, 3600):
            k = bisect.bisect_left(temp.ts, h)
            # one cadence, not half (Fathom 1779: the 5-minute timestamps jitter across the hour mark)
            near = [j for j in (k - 1, k) if 0 <= j < len(temp.ts) and abs(temp.ts[j] - h) <= cadence]
            if near:
                j = min(near, key=lambda j: abs(temp.ts[j] - h))
                out[h] = temp.v[j]
        return out

    # accumulators: primary / apart, per arm per model
    acc = {arm: {m: {"all": [], "era": defaultdict(list), "month": defaultdict(list),
                     "season": defaultdict(list), "winter": defaultdict(list),
                     "hourly": defaultdict(list), "diag": [],
                     "paired_winter": defaultdict(int), "paired": 0}
                 for m in MODELS} for arm in ARMS}
    apart = {arm: {m: {"all": [], "paired_winter": defaultdict(int)} for m in MODELS} for arm in ARMS}
    eligible_winter = defaultdict(int)
    skipped = {arm: {m: 0 for m in MODELS} for arm in ARMS}
    hourly_n = defaultdict(set)  # model -> set of hour offsets used
    lead_secs = defaultdict(list)

    # Arm B lead at 06:00 (end_utc - run init)
    for (model, ev), e in arm_b_idx.items():
        r = next((x for x in rows if x["evening_date"] == ev), None)
        if r is None:
            continue
        run = e.get("run")
        if not run:
            continue
        lead_secs[model].append(int(r["end_utc"]) - utc_epoch(run))

    for r in rows:
        ev = r["evening_date"]
        w = winter_of(ev)
        if w == SEALED_WINTER:
            continue
        if r["eligible"] != "1":
            continue
        a, b = int(r["start_utc"]), int(r["end_utc"])
        hours = list(range(a, b, 3600))
        obs = float(r["min_5min_f"]) if r["min_5min_f"] else None
        if obs is None:
            continue
        is_apart = r["report_apart"] == "1"
        if not is_apart:
            if w:
                eligible_winter[w] += 1
            hobs = hour_obs(date.fromisoformat(ev))
        for arm in ARMS:
            for model in MODELS:
                if arm == "arm_a":
                    d = arm_a[model]
                else:
                    e = arm_b_idx.get((model, ev))
                    if e is None:
                        skipped[arm][model] += 1
                        continue
                    d = arm_b_values(e)
                vals = [d.get(h) for h in hours]
                if any(v is None for v in vals):
                    skipped[arm][model] += 1
                    continue
                fmin = min(vals)
                err = fmin - obs
                if is_apart:
                    apart[arm][model]["all"].append(err)
                    if w:
                        apart[arm][model]["paired_winter"][w] += 1
                    continue
                A = acc[arm][model]
                A["all"].append(err)
                A["era"][r["era"]].append(err)
                A["month"][ev[5:7]].append(err)
                A["season"][season_of(ev)].append(err)
                if w:
                    A["winter"][w].append(err)
                    A["paired_winter"][w] += 1
                A["paired"] += 1
                # diagnostic: the min at the model's own hours (all hours present)
                mm = r.get("min_modelhour_f") or ""
                if mm:
                    A["diag"].append(fmin - float(mm))
                # Arm A hourly bias through the night
                if arm == "arm_a" and hobs:
                    for h in hours:
                        if h in hobs and d.get(h) is not None:
                            A["hourly"][(h - a) // 3600].append(d[h] - hobs[h])
                            hourly_n[model].add((h - a) // 3600)

    out = {
        "plan_sha16": PLAN_SHA16,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "rules": {
            "statistic": "night minimum of 2 m temperature, deg F; error = forecast - observed",
            "primary_observed": "min_5min_f",
            "diagnostic_observed": "min_modelhour_f (only where model_hours_missing == 0)",
            "season_primary": "nov_mar", "season_secondary": "apr_oct",
            "sealed_winter_excluded": SEALED_WINTER,
            "zephyr": "report_apart=1, reported apart, never in primary",
            "seen": "1 Nov - 20 Dec 2026 (included, labelled)",
        },
        "primary": {}, "by_era": {}, "by_month": {}, "by_season": {},
        "by_winter": {}, "diagnostic": {}, "zephyr_apart": {},
        "hourly_bias_arm_a": {}, "skipped_nights": skipped,
        "eligible_nights_by_winter": dict(eligible_winter),
        "arm_b_lead_at_0600_h": {m: {"median": round(statistics.median(v) / 3600, 1),
                                      "min": round(min(v) / 3600, 1), "max": round(max(v) / 3600, 1),
                                      "n": len(v)} for m, v in lead_secs.items() if v},
    }
    for arm in ARMS:
        out["primary"][arm] = {m: st(acc[arm][m]["all"]) for m in MODELS}
        out["by_era"][arm] = {m: {k: st(v) for k, v in sorted(acc[arm][m]["era"].items())} for m in MODELS}
        out["by_month"][arm] = {m: {k: st(v) for k, v in sorted(acc[arm][m]["month"].items())} for m in MODELS}
        out["by_season"][arm] = {m: {k: st(v) for k, v in sorted(acc[arm][m]["season"].items())} for m in MODELS}
        out["by_winter"][arm] = {m: {k: acc[arm][m]["paired_winter"].get(k, 0) for k in sorted(eligible_winter)}
                                 for m in MODELS}
        out["diagnostic"][arm] = {m: st(acc[arm][m]["diag"]) for m in MODELS}
        out["zephyr_apart"][arm] = {m: st(apart[arm][m]["all"]) for m in MODELS}
    for m in MODELS:
        hb = acc["arm_a"][m]["hourly"]
        out["hourly_bias_arm_a"][m] = [round(sum(hb[i]) / len(hb[i]), 3) if hb.get(i) else None for i in range(12)]
    out["hourly_bias_counts"] = {"n_by_hour": {k: len(v) for k, v in sorted(acc["arm_a"][MODELS[0]]["hourly"].items())}}

    (DATA / "raw_errors.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

    # stdout summary
    print("== primary (eligible, not Zephyr, 2025-26 out) ==")
    for arm in ARMS:
        print(arm)
        for m in MODELS:
            s = out["primary"][arm][m]
            print(f"  {m:20s} n={s.get('n',0):5d} bias={s.get('bias_f','')!s:>7} mae={s.get('mae_f','')!s:>6}")
    print("zephyr apart:", {m: out["zephyr_apart"]["arm_a"][m] for m in MODELS[:2]})


if __name__ == "__main__":
    main()
