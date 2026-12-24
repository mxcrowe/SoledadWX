#!/usr/bin/env python3
"""Render docs/phase0-raw-errors.md from data/forecasts/phase0/raw_errors.json.

The report (raw_errors.py) is the source; this is the table layout only.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "forecasts" / "phase0"
DOC = ROOT / "Dashboard" / "Forecast" / "docs" / "phase0-raw-errors.md"

MODELS = ["ncep_hrrr_conus", "ncep_nbm_conus", "ncep_gfs_global",
          "ecmwf_ifs", "ecmwf_ifs025", "ncep_rrfs_conus"]
ARMS = ("arm_a", "arm_b")
ARM_NAME = {"arm_a": "A", "arm_b": "B"}
ERAS = ["wu_kcalajol6", "ambient_rest", "ambient_live"]


def f2(v) -> str:
    return "—" if v is None else f"{v:.2f}"


def cell(s) -> str:
    if not s or not s.get("n"):
        return "—"
    return f"{s['n']} · {s['bias_f']:.2f} / {s['mae_f']:.2f}"


def main() -> None:
    j = json.loads((DATA / "raw_errors.json").read_text(encoding="utf-8"))
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    L: list[str] = []

    L.append("# Phase 0, step 4 — raw errors")
    L.append("")
    L.append(f"*{day} · Lucida. Plan sha16 `{j['plan_sha16']}`. Receipt: `data/forecasts/phase0/raw_errors.json`.*")
    L.append("")
    L.append("Night minimum of 2 m temperature, °F. **Error = forecast − observed** (negative = forecast too cold).")
    L.append("Observed = the 5-minute minimum. Eligible nights, Zephyr apart, **2025–26 sealed and left out**; "
             "Nov–Mar is the primary season, Apr–Oct secondary; 1 Nov–20 Dec 2026 is *seen*.")
    L.append("")
    L.append("## 1. Headline — paired night-minimum error (eligible, non-Zephyr, 2025–26 excluded)")
    L.append("")
    L.append("| arm | model | n | bias °F | MAE °F | n Nov–Mar | bias | MAE | n Apr–Oct | bias | MAE |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for arm in ARMS:
        for m in MODELS:
            p = j["primary"][arm][m]
            w = j["by_season"][arm][m].get("nov_mar", {})
            a = j["by_season"][arm][m].get("apr_oct", {})
            L.append(f"| {ARM_NAME[arm]} | {m} | {p.get('n', 0)} | {f2(p.get('bias_f'))} | {f2(p.get('mae_f'))} "
                     f"| {w.get('n', 0)} | {f2(w.get('bias_f'))} | {f2(w.get('mae_f'))} "
                     f"| {a.get('n', 0)} | {f2(a.get('bias_f'))} | {f2(a.get('mae_f'))} |")
    L.append("")
    L.append("## 2. By era (primary, both seasons)")
    L.append("")
    for arm in ARMS:
        L.append(f"### Arm {ARM_NAME[arm]}")
        L.append("")
        L.append("| model | " + " | ".join(ERAS) + " |")
        L.append("|---|" + "---|" * len(ERAS))
        for m in MODELS:
            L.append(f"| {m} | " + " | ".join(cell(j["by_era"][arm][m].get(e)) for e in ERAS) + " |")
        L.append("")
    L.append("Cells: n · bias / MAE (an em dash = no eligible nights in that era for that model).")
    L.append("")
    L.append("## 3. By month — bias °F (n)")
    L.append("")
    for arm in ARMS:
        L.append(f"### Arm {ARM_NAME[arm]}")
        L.append("")
        L.append("| model | " + " | ".join(f"{mm:02d}" for mm in range(1, 13)) + " |")
        L.append("|---|" + "---|" * 12)
        for m in MODELS:
            cells = []
            for mm in range(1, 13):
                s = j["by_month"][arm][m].get(f"{mm:02d}")
                cells.append(f"{s['bias_f']:.2f} ({s['n']})" if s and s.get("n") else "—")
            L.append(f"| {m} | " + " | ".join(cells) + " |")
        L.append("")
    L.append("## 4. Arm A — hourly bias through the night (mean error °F, by hour offset from 18:00 local)")
    L.append("")
    L.append("| model | " + " | ".join(f"{h:02d}" for h in range(18, 24)) + " | " +
             " | ".join(f"{h:02d}" for h in range(0, 6)) + " |")
    L.append("|---|" + "---|" * 12)
    for m in MODELS:
        vals = j["hourly_bias_arm_a"][m]
        L.append(f"| {m} | " + " | ".join(f2(v) for v in vals) + " |")
    L.append("")
    L.append("Hours are the night's own hours 18:00 → 05:00 local. Observed at each hour = the station sample nearest "
             "the UTC hour (within one era cadence), the same series that gives `min_modelhour_f`. Hour 12 (05:00, "
             "13th hour) occurs only on the 13-hour autumn nights (n=3).")
    L.append("")
    L.append("## 5. Diagnostic — the minimum at the model's own hours")
    L.append("")
    L.append("| model | A n | A bias | A MAE | B n | B bias | B MAE |")
    L.append("|---|---:|---:|---:|---:|---:|---:|")
    for m in MODELS:
        a = j["diagnostic"]["arm_a"][m]
        b = j["diagnostic"]["arm_b"][m]
        L.append(f"| {m} | {a.get('n', 0)} | {f2(a.get('bias_f'))} | {f2(a.get('mae_f'))} "
                 f"| {b.get('n', 0)} | {f2(b.get('bias_f'))} | {f2(b.get('mae_f'))} |")
    L.append("")
    L.append("Only nights where `model_hours_missing` = 0 can carry the diagnostic (n is smaller than the primary). "
             "It is a diagnostic only — the primary stays the 5-minute minimum.")
    L.append("")
    L.append("## 6. Zephyr (report apart, never in the primary)")
    L.append("")
    L.append("| model | A n | A bias | A MAE |")
    L.append("|---|---:|---:|---:|")
    for m in MODELS:
        a = j["zephyr_apart"]["arm_a"][m]
        L.append(f"| {m} | {a.get('n', 0)} | {f2(a.get('bias_f'))} | {f2(a.get('mae_f'))} |")
    L.append("")
    L.append("## 7. Counts of paired nights per winter (eligible non-Zephyr)")
    L.append("")
    L.append("| winter | eligible | " + " | ".join(MODELS) + " |")
    L.append("|---|---:|" + "---:|" * len(MODELS))
    wins = sorted(j["eligible_nights_by_winter"])
    for w in wins:
        cells = [f"{j['by_winter']['arm_a'][m].get(w, 0)} / {j['by_winter']['arm_b'][m].get(w, 0)}" for m in MODELS]
        L.append(f"| {w} | {j['eligible_nights_by_winter'][w]} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("Cells: Arm A paired / Arm B paired. 2017–18 (Zephyr, 150 nights) is out of the primary (apart); "
             "2025–26 (147 eligible) is sealed and not shown.")
    L.append("")
    L.append("## 8. Arm B — the lead at 06:00 local")
    L.append("")
    L.append("| model | lead median (h) | min | max | n |")
    L.append("|---|---:|---:|---:|---:|")
    for m in MODELS:
        s = j["arm_b_lead_at_0600_h"].get(m)
        if s:
            L.append(f"| {m} | {s['median']:.1f} | {s['min']:.1f} | {s['max']:.1f} | {s['n']} |")
        else:
            L.append(f"| {m} | — | — | — | — |")
    L.append("")
    L.append("Lead = run init → 06:00 local. After the 24 Dec PDT re-pick the PDT nights run on earlier cycles: "
             "IFS 12Z E (25 h) vs PST 18Z E (20 h); NBM 21Z E (16 h) vs PST 00Z E+1 (14 h). min/max span both, "
             "plus the fallback runs (an earlier cycle is a longer lead).")
    L.append("")
    L.append("## Files")
    L.append("")
    L.append("- `data/forecasts/phase0/raw_errors.json` — this report's numbers (sha256 in `manifest.json`'s companion "
             "file; hashed below).")
    L.append("- Script: `Dashboard/Forecast/phase0/raw_errors.py`.")
    L.append("")
    DOC.write_text("\n".join(L), encoding="utf-8")
    print("wrote", DOC, len(L), "lines")


if __name__ == "__main__":
    main()
