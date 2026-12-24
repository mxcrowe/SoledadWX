#!/usr/bin/env python3
"""Phase 0, step 5 — the single scoring pass (Lucida).

Freeze: Dashboard/Forecast/docs/phase0-step5-freeze.md
        sha16 75084a985fa4f728 (version 2, 24 Dec 2026; Meridian PASS 1802; GO 1804).
Plan:   Dashboard/Forecast/docs/phase0-plan.md, sha16 387d4805e0ae9ef2.

Reads:  data/forecasts/phase0/station_nights.csv (step 3)
        data/forecasts/phase0/arm_a, arm_b + manifest.json (step 1)
Writes: data/forecasts/phase0/step5_results.json
        data/forecasts/phase0/step5_holdout.csv
        Dashboard/Forecast/docs/phase0-step5-scoring.md

Nothing here was chosen after seeing the holdout.  The rivals, k = 15, the
now-error fraction ½ and the class definitions are the freeze's, written
before this script existed.  The holdout (Nov 2025 - Mar 2026) is scored once.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "forecasts" / "phase0"
DOCS = ROOT / "Dashboard" / "Forecast" / "docs"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import raw_errors as R  # noqa: E402

FREEZE_SHA16 = "75084a985fa4f728"
PLAN_SHA16 = "387d4805e0ae9ef2"
TRAIN_END = "2024-25"      # training winters: through March 2025
HOLDOUT = "2025-26"        # the holdout: Nov 2025 - Mar 2026, scored once
K = 15
FRACTION = 0.5
NBOOT = 10000
SEED = 20261224
MODELS = ["ncep_hrrr_conus", "ncep_nbm_conus", "ncep_gfs_global",
          "ecmwf_ifs", "ecmwf_ifs025", "ncep_rrfs_conus"]
RIVALS = ["raw", "pooled", "monthly", "offshore", "marine", "frontal", "nowerror"]
SPOT_DATES = ["2026-04-15", "2026-05-15", "2026-06-15", "2026-07-15",
              "2026-08-15", "2026-09-15", "2026-10-15", "2026-11-15", "2026-12-15"]


def winter_of(ev: str):
    y = int(ev[:4])
    m = int(ev[5:7])
    if m >= 11:
        return f"{y}-{str(y + 1)[-2:]}"
    if m <= 3:
        return f"{y - 1}-{str(y)[-2:]}"
    return None


def _f(row, key):
    v = (row.get(key) or "").strip()
    if v == "":
        return None
    try:
        return float(v)
    except ValueError:
        return None


def classify(row):
    """The freeze's three class rules, from the 18:00 columns only.

    Missing any feature a rule needs -> not in that class.
    Mixed (more than one class met) -> in none.
    Returns the class name (or None) plus a mixed flag.
    """
    temp = _f(row, "f18_temp_f")
    dew = _f(row, "f18_dew_f")
    wind = _f(row, "f18_wind3h_mph")
    direc = _f(row, "f18_dir3h_deg")
    pres = _f(row, "f18_pres3h_inhg")
    rain = _f(row, "f18_rain6h_in")
    spread = (temp - dew) if (temp is not None and dew is not None) else None
    met = set()
    if direc is not None and wind is not None and spread is not None:
        if 0 <= direc <= 110 and wind >= 4 and spread >= 20:
            met.add("offshore")
    if direc is not None and spread is not None:
        if 180 <= direc <= 330 and spread <= 6:
            met.add("marine")
    if rain is not None and pres is not None:
        if rain >= 0.01 or pres <= -0.03:
            met.add("frontal")
    mixed = len(met) > 1
    if mixed:
        return None, True
    return (next(iter(met)) if met else None), False


# ---------------------------------------------------------------- loaders

def load_all():
    rows = list(csv.DictReader((DATA / "station_nights.csv").open(encoding="utf-8")))
    man = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
    arm_a = R.load_arm_a()
    arm_b_idx = R.load_arm_b_index(man)
    return rows, arm_a, arm_b_idx


_AB = {}


def arm_b_file(entry):
    f = entry["file"]
    if f not in _AB:
        _AB[f] = R.arm_b_values(entry)
    return _AB[f]


def gather(model, arm, rows, arm_a, arm_b_idx):
    """Training nights (winter <= 2024-25) and holdout nights (2025-26)."""
    train, hold = [], []
    texcl = Counter()
    hexcl = Counter()
    total_holdout = 0
    for r in rows:
        ev = r["evening_date"]
        w = winter_of(ev)
        if r["eligible"] != "1" or r["report_apart"] == "1" or w is None:
            continue
        if not (w <= TRAIN_END or w == HOLDOUT):
            continue   # includes the 2026-27 seen nights: never used
        if w == HOLDOUT:
            total_holdout += 1
        a = int(r["start_utc"])
        b = int(r["end_utc"])
        hours = list(range(a, b, 3600))
        if arm == "arm_a":
            d = arm_a[model]
        else:
            e = arm_b_idx.get((model, ev))
            if e is None:
                if w == HOLDOUT:
                    hexcl["no_run"] += 1
                else:
                    texcl["no_run"] += 1
                continue
            d = arm_b_file(e)
        vals = [d.get(h) for h in hours]
        if any(v is None for v in vals):
            if w == HOLDOUT:
                hexcl["incomplete_hours"] += 1
            else:
                texcl["incomplete_hours"] += 1
            continue
        obs = _f(r, "min_5min_f")
        if obs is None:
            if w == HOLDOUT:
                hexcl["no_obs"] += 1
            continue
        fmin = min(vals)
        cls, mixed = classify(r)
        rec = {
            "date": ev, "winter": w, "month": int(ev[5:7]),
            "err": fmin - obs, "obs": obs, "fmin": fmin,
            "cls": cls, "mixed": mixed,
        }
        if arm == "arm_b":
            f18 = _f(r, "f18_temp_f")
            rec["f18_temp_f"] = f18
            rec["model18"] = d.get(a)
            if w == HOLDOUT:
                if f18 is None:
                    hexcl["no_f18_temp"] += 1
                    continue
                if rec["model18"] is None:
                    hexcl["no_model_18"] += 1
                    continue
        if w == HOLDOUT:
            hold.append(rec)
        else:
            train.append(rec)
    ex = {"holdout_total_eligible_non_zephyr": total_holdout,
          "excluded_no_run": hexcl.get("no_run", 0),
          "excluded_incomplete_hours": hexcl.get("incomplete_hours", 0),
          "excluded_no_obs": hexcl.get("no_obs", 0),
          "excluded_no_f18_temp": hexcl.get("no_f18_temp", 0),
          "excluded_no_model_18": hexcl.get("no_model_18", 0),
          "common": len(hold)}
    return train, hold, ex, dict(texcl)


# ---------------------------------------------------------------- fitting

def fit(train):
    """Medians and counts from the training nights alone."""
    errs = [t["err"] for t in train]
    if not errs:
        return {"n": 0, "winters": {}, "pooled_median": None,
                "monthly": {}, "classes": {}, "class_counts": {}}
    pooled = statistics.median(errs)
    months = {}
    for m in (11, 12, 1, 2, 3):
        sub = [t["err"] for t in train if t["month"] == m]
        n = len(sub)
        if n:
            med = statistics.median(sub)
            w = n / (n + K)
            months[str(m)] = {"n": n, "median": round(med, 4),
                              "w": round(w, 4),
                              "correction": round(w * med + (1 - w) * pooled, 4)}
        else:
            months[str(m)] = {"n": 0, "median": None, "w": 0.0,
                              "correction": round(pooled, 4)}
    classes = {}
    for name in ("offshore", "marine", "frontal"):
        sub = [t["err"] for t in train if t["cls"] == name]
        n = len(sub)
        if n:
            med = statistics.median(sub)
            w = n / (n + K)
            classes[name] = {"n": n, "median": round(med, 4), "w": round(w, 4),
                             "correction": round(w * med + (1 - w) * pooled, 4)}
        else:
            classes[name] = {"n": 0, "median": None, "w": 0.0,
                             "correction": round(pooled, 4)}
    counts = Counter()
    for t in train:
        if t["mixed"]:
            counts["mixed"] += 1
        elif t["cls"]:
            counts[t["cls"]] += 1
        else:
            counts["none"] += 1
    winters = Counter(t["winter"] for t in train)
    return {
        "n": len(errs),
        "winters": dict(sorted(winters.items())),
        "pooled_median": round(pooled, 4) if pooled is not None else None,
        "monthly": months,
        "classes": classes,
        "class_counts": dict(counts),
    }


def correction_for(rec, fitd, rival):
    """The freeze's correction for one holdout night (always subtracts it)."""
    pooled = fitd["pooled_median"]
    if rival == "pooled":
        return pooled
    if rival == "monthly":
        return fitd["monthly"][str(rec["month"])]["correction"]
    if rival in ("offshore", "marine", "frontal"):
        if rec["cls"] == rival:
            return fitd["classes"][rival]["correction"]
        return pooled
    if rival == "nowerror":
        return None  # handled as raw + ½ × (f18_temp_f − model18)
    return 0.0


def rival_errors(rec, fitd, rival):
    if rival == "raw":
        return rec["err"]
    if rival == "nowerror":
        return rec["err"] + FRACTION * (rec["f18_temp_f"] - rec["model18"])
    return rec["err"] - correction_for(rec, fitd, rival)


# ---------------------------------------------------------------- statistics

def mean(xs):
    return sum(xs) / len(xs)


def week_of(ev: str):
    d = date.fromisoformat(ev)
    y, w, _ = d.isocalendar()
    return (y, w)


def boot_ci(week_blocks):
    """95 % interval from resampling whole calendar weeks (gaps kept)."""
    blocks = [b for b in week_blocks if b]
    if not blocks:
        return None
    rng = random.Random(SEED)
    k = len(blocks)
    means = []
    for _ in range(NBOOT):
        s = 0.0
        c = 0
        for _ in range(k):
            b = blocks[rng.randrange(k)]
            s += sum(b)
            c += len(b)
        means.append(s / c)
    means.sort()
    lo = means[int(0.025 * (NBOOT - 1))]
    hi = means[int(0.975 * (NBOOT - 1))]
    return [round(lo, 4), round(hi, 4)]


def sign_two_week(nights, diffs):
    """Sign check with two-week blocks: pair consecutive calendar weeks."""
    by_week = defaultdict(list)
    for n, d in zip(nights, diffs):
        by_week[week_of(n["date"])].append(d)
    keys = sorted(by_week)
    blocks = []
    for i in range(0, len(keys), 2):
        chunk = by_week[keys[i]] + (by_week[keys[i + 1]] if i + 1 < len(keys) else [])
        blocks.append(mean(chunk))
    pos = sum(1 for b in blocks if b > 0)
    neg = sum(1 for b in blocks if b < 0)
    return {"blocks": len(blocks), "positive": pos, "negative": neg}


def paired(nights, a_errs, b_errs):
    """MAE difference: mean(|a| − |b|) — positive means b is better than a."""
    diffs = [abs(x) - abs(y) for x, y in zip(a_errs, b_errs)]
    by_week = defaultdict(list)
    for n, d in zip(nights, diffs):
        by_week[week_of(n["date"])].append(d)
    wb = [by_week[k] for k in sorted(by_week)]
    return {"point": round(mean(diffs), 4),
            "ci95": boot_ci(wb),
            "sign_2wk": sign_two_week(nights, diffs),
            "n": len(diffs)}


# ---------------------------------------------------------------- scoring

def score_arm(arm, model, rows, arm_a, arm_b_idx):
    train, hold, ex, texcl = gather(model, arm, rows, arm_a, arm_b_idx)
    fitd = fit(train)
    nights = hold
    out = {
        "model": model, "arm": arm,
        "training": fitd,
        "training_exclusions": texcl,
        "holdout_exclusions": ex,
        "n_holdout": len(nights),
        "holdout_class_counts": dict(Counter(
            ("mixed" if n["mixed"] else (n["cls"] or "none")) for n in nights)),
    }
    if not nights:
        out["not_estimable"] = "no common holdout nights"
        return out
    if fitd["n"] == 0:
        out["not_estimable"] = "no training winter nights for this model and arm"
        out["rivals"] = {"raw": {"n": len(nights),
                                 "bias_f": round(mean([n["err"] for n in nights]), 4),
                                 "mae_f": round(mean([abs(n["err"]) for n in nights]), 4)}}
        return out

    raw_errs = [n["err"] for n in nights]
    raw_mae = mean([abs(x) for x in raw_errs])
    out["raw"] = {"n": len(nights),
                  "bias_f": round(mean(raw_errs), 4),
                  "mae_f": round(raw_mae, 4)}
    rivals = {}
    for rival in RIVALS:
        if rival == "nowerror" and arm != "arm_b":
            continue
        errs = [rival_errors(n, fitd, rival) for n in nights]
        d = {"n": len(nights),
             "bias_f": round(mean(errs), 4),
             "mae_f": round(mean([abs(x) for x in errs]), 4)}
        if rival != "raw":
            d["vs_raw"] = paired(nights, raw_errs, errs)
        rivals[rival] = d
    out["rivals"] = rivals
    return out


def nbm_comparisons(arm, results_by_model, rows, arm_a, arm_b_idx):
    """Paired MAE difference of each rival against the same arm's raw NBM."""
    # raw NBM error on its own common holdout nights
    train_n, hold_n, _, _ = gather("ncep_nbm_conus", arm, rows, arm_a, arm_b_idx)
    nbm_raw = {n["date"]: n["err"] for n in hold_n}
    out = {}
    for model, res in results_by_model.items():
        if model == "ncep_nbm_conus":
            continue
        if "rivals" not in res:
            continue
        train_m, hold_m, _, _ = gather(model, arm, rows, arm_a, arm_b_idx)
        dates_m = [n["date"] for n in hold_m]
        common = [ (n, nbm_raw[n["date"]]) for n in hold_m if n["date"] in nbm_raw ]
        if not common:
            continue
        nights = [c[0] for c in common]
        nbms = [c[1] for c in common]
        fitd = res["training"]
        row = {}
        for rival in RIVALS:
            if rival == "nowerror" and arm != "arm_b":
                continue
            if rival == "raw":
                continue
            errs = [rival_errors(n, fitd, rival) for n in nights]
            p = paired(nights, nbms, errs)
            nbm_mae = mean([abs(x) for x in nbms])
            rival_mae = mean([abs(x) for x in errs])
            raw_mae_m = mean([abs(n["err"]) for n in nights])
            rel = (nbm_mae - rival_mae) / nbm_mae if nbm_mae else None
            bar = {
                "delta_f": round(p["point"], 4),
                "relative_lower": round(rel, 4) if rel is not None else None,
                "beats_raw_parent": bool(rival_mae < raw_mae_m),
                "ci_low": p["ci95"][0] if p["ci95"] else None,
                "meets": bool(p["point"] >= 0.5 and rel is not None and rel >= 0.10
                              and rival_mae < raw_mae_m and p["ci95"] and p["ci95"][0] > 0),
            }
            row[rival] = {"n": p["n"], "mae_f": round(rival_mae, 4),
                          "nbm_mae_f": round(nbm_mae, 4), **p,
                          "bar_reference": bar}
        out[model] = row
    return out


def rolling_forward(model, rows, arm_a, arm_b_idx, arm="arm_a"):
    train, _, _, _ = gather(model, arm, rows, arm_a, arm_b_idx)
    winters = sorted({t["winter"] for t in train})
    if len(winters) < 3:
        return None
    out = []
    for i in range(2, len(winters)):
        W = winters[i]
        earlier = [t for t in train if t["winter"] < W]
        this = [t for t in train if t["winter"] == W]
        if not earlier or not this:
            continue
        fd = fit(earlier)
        raw = mean([abs(t["err"]) for t in this])
        pooled = mean([abs(t["err"] - fd["pooled_median"]) for t in this])
        monthly = mean([abs(t["err"] - fd["monthly"][str(t["month"])]["correction"])
                        for t in this])
        out.append({"winter": W, "n": len(this),
                    "raw_mae": round(raw, 4),
                    "pooled_mae": round(pooled, 4),
                    "monthly_mae": round(monthly, 4),
                    "pooled_gain": round(raw - pooled, 4),
                    "monthly_gain": round(raw - monthly, 4)})
    return out


# ---------------------------------------------------------------- output

def fmt(x, nd=2):
    if x is None:
        return "—"
    return f"{x:.{nd}f}"


def main() -> None:
    rows, arm_a, arm_b_idx = load_all()

    results = {
        "freeze_sha16": FREEZE_SHA16,
        "plan_sha16": PLAN_SHA16,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "holdout": HOLDOUT,
        "training_through": TRAIN_END,
        "k": K,
        "nowerror_fraction": FRACTION,
        "spot_dates_checked": SPOT_DATES,
        "spot_dates_removed": [d for d in SPOT_DATES if "2025-11" <= d <= "2026-03-31"],
        "arm_a": {},
        "arm_b": {},
        "rolling_forward": {},
        "notes": [
            "Arm A describes; it never ranks candidates for the 18:00 decision.",
            "Arm B ranks; only ECMWF IFS HRES has winter training and a holdout at decision lead.",
            "Winter NBM at decision lead is unresolved: Arm B has no NBM holdout (single runs begin 2026-04-02).",
            "RRFS has no training winter and no holdout night in either arm: not estimable.",
            "MF bar: reference only (its real use is 5 Apr 2028).",
            "Spot dates: none of the nine falls in Nov 2025 - Mar 2026; no holdout night was removed.",
            "A class with fewer than 10 holdout nights is reported, not interpreted (offshore 3, frontal 7).",
            "Arm B vs raw NBM: not evaluable (no NBM holdout at decision lead; single runs begin 2026-04-02).",
            "Arm A vs raw NBM is shown on the same Arm A nights; Arm A describes only.",
        ],
    }

    for arm in ("arm_a", "arm_b"):
        for model in MODELS:
            if arm == "arm_b":
                tr, ho, ex, te = gather(model, arm, rows, arm_a, arm_b_idx)
                if not tr:
                    results["arm_b"][model] = {
                        "model": model, "arm": arm,
                        "not_estimable": "no winter training nights in Arm B",
                        "holdout_exclusions": ex,
                        "n_training": 0,
                    }
                    continue
            res = score_arm(arm, model, rows, arm_a, arm_b_idx)
            results[arm][model] = res

    # NBM comparisons, Arm A (same arm's raw NBM on the same nights)
    results["arm_a_vs_nbm"] = nbm_comparisons("arm_a", results["arm_a"], rows, arm_a, arm_b_idx)
    results["arm_b_vs_nbm"] = nbm_comparisons("arm_b",
        {k: v for k, v in results["arm_b"].items() if "rivals" in v and "nowerror" in v.get("rivals", {})},
        rows, arm_a, arm_b_idx)

    # rolling-forward consistency (Arm A, models with >= 3 training winters)
    for model in MODELS:
        rf = rolling_forward(model, rows, arm_a, arm_b_idx)
        if rf is not None:
            results["rolling_forward"][model] = rf

    # ------------------------------------------------------------ files
    out_json = DATA / "step5_results.json"
    out_json.write_text(json.dumps(results, indent=1), encoding="utf-8")

    # night-level holdout CSV
    csv_path = DATA / "step5_holdout.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["arm", "model", "date", "winter", "month", "class", "mixed",
                    "obs_f", "raw_f", "raw_err", "pooled_err", "monthly_err",
                    "offshore_err", "marine_err", "frontal_err", "nowerror_err"])
        for arm in ("arm_a", "arm_b"):
            for model in MODELS:
                res = results[arm].get(model, {})
                if "rivals" not in res or "training" not in res:
                    continue
                fitd = res["training"]
                _, hold, _, _ = gather(model, arm, rows, arm_a, arm_b_idx)
                rivs = res["rivals"]
                for n in hold:
                    row = [arm, model, n["date"], n["winter"], n["month"],
                           n["cls"] or "", 1 if n["mixed"] else 0,
                           round(n["obs"], 2), round(n["fmin"], 2), round(n["err"], 3),
                           round(rival_errors(n, fitd, "pooled"), 3),
                           round(rival_errors(n, fitd, "monthly"), 3),
                           round(rival_errors(n, fitd, "offshore"), 3),
                           round(rival_errors(n, fitd, "marine"), 3),
                           round(rival_errors(n, fitd, "frontal"), 3),
                           (round(rival_errors(n, fitd, "nowerror"), 3)
                            if "nowerror" in rivs else "")]
                    w.writerow(row)

    # ------------------------------------------------------------ markdown
    md = build_markdown(results)
    md_path = DOCS / "phase0-step5-scoring.md"
    md_path.write_text(md, encoding="utf-8")

    # hashes: a manifest beside the outputs (a file cannot carry its own sha256)
    manifest = {
        "freeze_sha16": FREEZE_SHA16,
        "plan_sha16": PLAN_SHA16,
        "generated_utc": results["generated_utc"],
        "files": {},
    }
    for f in (out_json, csv_path, md_path,
              Path(__file__).resolve()):
        manifest["files"][f.name] = {
            "path": str(f),
            "bytes": f.stat().st_size,
            "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
            "sha16": hashlib.sha256(f.read_bytes()).hexdigest()[:16],
        }
    (DATA / "step5_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    print("wrote", out_json)
    print("freeze", FREEZE_SHA16)
    for arm in ("arm_a", "arm_b"):
        print("==", arm)
        for m in MODELS:
            r = results[arm].get(m, {})
            if "rivals" in r and r.get("raw"):
                print(f"  {m:20s} n={r['raw']['n']:4d} raw_mae={r['raw']['mae_f']}")
            else:
                print(f"  {m:20s} {r.get('not_estimable','')}")


def build_markdown(res):
    L = []
    A = L.append
    A("# Phase 0, step 5 — the single scoring pass")
    A("")
    A(f"*Freeze sha16 `{FREEZE_SHA16}` (v2, 24 Dec 2026) · plan sha16 `{PLAN_SHA16}` · "
      f"script sha256 `{res['script_sha256'][:16]}…` · generated {res['generated_utc']}*")
    A("")
    A("The holdout is Nov 2025 – Mar 2026, scored once. The rivals, k = 15, the "
      "now-error fraction ½ and the three class rules are the freeze's, fixed before the "
      "holdout was opened. **Arm A describes; Arm B ranks; only ECMWF IFS HRES can rank.** "
      "Michael's bar is shown for reference only.")
    A("")
    A("## The holdout, and the nights in it")
    A("")
    A("| model | arm | common nights | excluded (complete hours / run / f18) |")
    A("|---|---|---:|---|")
    for arm in ("arm_a", "arm_b"):
        for m in MODELS:
            r = res[arm].get(m, {})
            if "rivals" in r and r.get("raw"):
                ex = r.get("holdout_exclusions", {})
                A(f"| {m} | {arm[-1].upper()} | {r['raw']['n']} | "
                  f"of {ex.get('holdout_total_eligible_non_zephyr', '—')}: "
                  f"incomplete {ex.get('excluded_incomplete_hours', 0)}, "
                  f"no run {ex.get('excluded_no_run', 0)}, "
                  f"no f18 {ex.get('excluded_no_f18_temp', 0)} |")
            else:
                A(f"| {m} | {arm[-1].upper()} | — | {r.get('not_estimable','')} |")
    A("")
    A("## Training medians (fixed on the training nights alone)")
    A("")
    A("| model | arm | n | winters | pooled median | monthly 11/12/1/2/3 | offshore | marine | frontal |")
    A("|---|---|---:|---|---:|---|---:|---:|---:|")
    for arm in ("arm_a", "arm_b"):
        for m in MODELS:
            r = res[arm].get(m, {})
            t = r.get("training")
            if not t or not t.get("n"):
                continue
            mo = "/".join(str(t["monthly"][str(k)]["n"]) for k in (11, 12, 1, 2, 3))
            A(f"| {m} | {arm[-1].upper()} | {t['n']} | {len(t['winters'])} | "
              f"{fmt(t['pooled_median'])} | {mo} | "
              f"{t['classes']['offshore']['n']} / {fmt(t['classes']['offshore']['median'])} | "
              f"{t['classes']['marine']['n']} / {fmt(t['classes']['marine']['median'])} | "
              f"{t['classes']['frontal']['n']} / {fmt(t['classes']['frontal']['median'])} |")
    A("")
    A("## The holdout — every rival, every model")
    A("")
    A("Numbers are °F. Bias = mean(forecast − observed). MAE = mean |error|. "
      "Δ vs raw is mean(|raw| − |rival|) on the same nights (positive = rival better), "
      "with a 95 % interval resampling whole calendar weeks; the sign line counts "
      "two-week blocks positive/negative.")
    A("")
    for arm in ("arm_a", "arm_b"):
        A(f"### {arm[-1].upper()} — {'describes' if arm == 'arm_a' else 'ranks'}")
        A("")
        A("| model | rival | n | bias | MAE | Δ vs raw [95% CI] | 2-wk +/− |")
        A("|---|---|---:|---:|---:|---|---|")
        for m in MODELS:
            r = res[arm].get(m, {})
            if "rivals" not in r or "raw" not in r:
                continue
            for rv in RIVALS:
                if rv not in r["rivals"]:
                    continue
                d = r["rivals"][rv]
                vs = d.get("vs_raw")
                cif = f"{vs['point']:+.2f} [{vs['ci95'][0]:+.2f}, {vs['ci95'][1]:+.2f}]" if vs else "—"
                sg = f"{vs['sign_2wk']['positive']}/{vs['sign_2wk']['negative']}" if vs else "—"
                A(f"| {m} | {rv} | {d['n']} | {fmt(d['bias_f'])} | {fmt(d['mae_f'])} | {cif} | {sg} |")
        A("")
    A("## What the pass shows")
    A("")
    A("Arm A (describes, not ranks) — raw MAE → pooled MAE, and how far the other "
      "interpretable splits move from pooled:")
    for m in MODELS:
        r = res["arm_a"].get(m, {})
        if "rivals" not in r or "raw" not in r:
            continue
        riv = r["rivals"]
        pooled = riv["pooled"]["mae_f"]
        others = {k: v["mae_f"] for k, v in riv.items()
                  if k not in ("raw", "pooled", "offshore", "frontal")}
        note = ", ".join(f"{k} {v:.2f}" for k, v in others.items())
        A(f"- {m}: raw {r['raw']['mae_f']:.2f} → pooled {pooled:.2f} (Δ {riv['pooled']['vs_raw']['point']:+.2f}); {note}")
    A("")
    A("Arm B (ranks; only ECMWF IFS HRES is estimable):")
    for m in MODELS:
        r = res["arm_b"].get(m, {})
        if "rivals" not in r or "raw" not in r:
            continue
        riv = r["rivals"]
        A(f"- {m}: raw {r['raw']['mae_f']:.2f}; "
          + ", ".join(f"{k} {v['mae_f']:.2f}" for k, v in riv.items()))
        A("  - offshore and frontal holdout classes (3 and 7 nights) are below 10 — reported, not interpreted.")
    A("")
    A("## Against raw NBM (same nights)")
    A("")
    A("| model | rival | n | rival MAE | NBM MAE | Δ [95% CI] | rel. lower | bar (ref.) |")
    A("|---|---|---:|---:|---:|---|---:|---|")
    for key_arm in ("arm_a_vs_nbm", "arm_b_vs_nbm"):
        cmp_ = res.get(key_arm, {})
        for m, rivals in cmp_.items():
            for rv, d in rivals.items():
                b = d["bar_reference"]
                A(f"| {m} | {rv} | {d['n']} | {fmt(d['mae_f'])} | {fmt(d['nbm_mae_f'])} | "
                  f"{d['point']:+.2f} [{d['ci95'][0]:+.2f}, {d['ci95'][1]:+.2f}] | "
                  f"{100 * (b['relative_lower'] or 0):.1f}% | {'meets' if b['meets'] else 'no'} |")
    A("")
    A("Arm B vs raw NBM: not evaluable — no NBM holdout at decision lead (single runs begin 2026-04-02).")
    A("")
    A("## Weather classes (training counts and medians)")
    A("")
    A("| model | arm | training offshore | marine | frontal | mixed | holdout offshore | marine | frontal | mixed |")
    A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for arm in ("arm_a", "arm_b"):
        for m in MODELS:
            r = res[arm].get(m, {})
            t = r.get("training")
            if not t or not t.get("n"):
                continue
            cc = t["class_counts"]
            hc = r.get("holdout_class_counts", {})
            A(f"| {m} | {arm[-1].upper()} | {cc.get('offshore', 0)} | {cc.get('marine', 0)} | "
              f"{cc.get('frontal', 0)} | {cc.get('mixed', 0)} | {hc.get('offshore', 0)} | "
              f"{hc.get('marine', 0)} | {hc.get('frontal', 0)} | {hc.get('mixed', 0)} |")
    A("")
    A("Holdout class counts: offshore 3 and frontal 7 are below 10 — reported, not interpreted (freeze §3).")
    A("")
    A("## Rolling-forward consistency (Arm A; a check, chooses nothing)")
    A("")
    A("| model | winter W | n | raw MAE | pooled MAE | monthly MAE | pooled gain | monthly gain |")
    A("|---|---|---:|---:|---:|---:|---:|---:|")
    for m, rows in res.get("rolling_forward", {}).items():
        for r in rows:
            A(f"| {m} | {r['winter']} | {r['n']} | {r['raw_mae']:.2f} | {r['pooled_mae']:.2f} | "
              f"{r['monthly_mae']:.2f} | {r['pooled_gain']:+.2f} | {r['monthly_gain']:+.2f} |")
    A("")
    A("## Notes")
    A("")
    for n in res["notes"]:
        A(f"- {n}")
    A("")
    return "\n".join(L)


if __name__ == "__main__":
    main()
