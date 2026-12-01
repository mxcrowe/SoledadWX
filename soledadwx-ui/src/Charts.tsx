// Charts — multi-metric overlay at adaptive resolution.
//
// Built the evening of the 2026-08-26 dry line, which is the argument for it:
// the story of that event was dewpoint COLLAPSING while temperature ROSE and
// solar fell off a cliff, all inside 28 minutes. No single-metric daily chart
// can show that, and neither can an hourly one. What matters is several
// traces on ONE time axis at the finest resolution the window allows.
//
// Traces in DIFFERENT units keep their own y-scale (normalised into the same
// box) because the point is correlation in TIME — °F and W/m² share no axis
// worth drawing. Traces in the SAME unit share one scale: temperature and
// apparent temp on separate scales made a 1.6 F drift and a 4 F swing look
// the same size (Michael, 2026-10-26; Cumulus never did that). Each trace
// carries its own labelled value and range in the readout so no number is
// lost to the normalising.
//
// Backend: db::series_window, which snaps to a legible bucket and returns raw
// observations whenever the window is short enough to allow it.

import { useEffect, useMemo, useRef, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { displayUnit, unitFactor } from "./units";

interface SeriesPoint { t: number; avg: number; min: number; max: number; n: number }

// How a trace turns buckets into values:
//   avg   the bucket mean (most metrics)
//   max   the bucket peak: gusts and rain rate are peaks, and a mean hides them
//   total rain since the window began, built from the station's daily total,
//         which resets at local midnight
//   dir   a bearing: fixed 0-360 scale, dots not a line (a line would draw
//         a false sweep every time the wind crosses north)
//   daily rain per local day, drawn as bars: each day's peak of the station's
//         daily total, which is that day's rain (Michael, 2026-12-01)
type Mode = "avg" | "max" | "total" | "dir" | "daily";

// `id` names the trace when two traces read the same metric (both rain views
// read dailyrainin); otherwise the metric is the name.
interface Trace { id?: string; metric: string; label: string; unit: string; colour: string; mode: Mode; digits: number }
const traceId = (tr: Trace) => tr.id ?? tr.metric;

const TRACES: Trace[] = [
  { metric: "tempf", label: "Temperature", unit: "F", colour: "#ff8b3d", mode: "avg", digits: 1 },
  { metric: "dewpointf", label: "Dew point", unit: "F", colour: "#4dd0a1", mode: "avg", digits: 1 },
  { metric: "humidity", label: "Humidity", unit: "%", colour: "#4da3ff", mode: "avg", digits: 0 },
  { metric: "apparenttempf", label: "Apparent temp", unit: "F", colour: "#ff5f7e", mode: "avg", digits: 1 },
  { metric: "tempinf", label: "Inside temp", unit: "F", colour: "#d9a066", mode: "avg", digits: 1 },
  { metric: "humidityin", label: "Inside humidity", unit: "%", colour: "#8fb9d9", mode: "avg", digits: 0 },
  { metric: "solarradiation", label: "Solar", unit: "W/m²", colour: "#ffd24d", mode: "avg", digits: 0 },
  { metric: "windspeedmph", label: "Wind", unit: "mph", colour: "#b388ff", mode: "avg", digits: 1 },
  { metric: "windgustmph", label: "Gust", unit: "mph", colour: "#7a5cd6", mode: "max", digits: 1 },
  { metric: "winddir", label: "Wind direction", unit: "°", colour: "#e6c3ff", mode: "dir", digits: 0 },
  { metric: "dailyrainin", label: "Rain total", unit: "in", colour: "#3d7cff", mode: "total", digits: 2 },
  { id: "dailyrain", metric: "dailyrainin", label: "Daily rain", unit: "in", colour: "#6f8fff", mode: "daily", digits: 2 },
  // The Ambient station reports its rain RATE in the field it calls hourlyrainin.
  { metric: "hourlyrainin", label: "Rain rate", unit: "in/hr", colour: "#29c4e0", mode: "max", digits: 2 },
  { metric: "baromrelin", label: "Pressure", unit: "inHg", colour: "#9aa7b4", mode: "avg", digits: 2 },
];

// The chips: two right-aligned rows of seven beside the ranges, so they take
// no extra height (Michael, 2026-12-01). Each row is a few related groups,
// set a little apart: the air, then what moves through it.
const CHIP_ROWS: string[][][] = [
  [["tempf", "dewpointf", "apparenttempf", "tempinf"], ["humidity", "humidityin"], ["baromrelin"]],
  [["windspeedmph", "windgustmph", "winddir"], ["dailyrainin", "dailyrain", "hourlyrainin"], ["solarradiation"]],
];

const COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];
const compass = (deg: number) => COMPASS[Math.round(deg / 22.5) % 16];

interface DayBar { start: number; end: number; total: number }

/** Local midnight at or before `t` (epoch seconds). */
const dayStart = (t: number) => {
  const d = new Date(t * 1000);
  d.setHours(0, 0, 0, 0);
  return d.getTime() / 1000;
};

/** Rain per local day. Buckets start on whole hours or finer, so none spans
 *  midnight; a day's rain is the peak of its daily total. */
function dayBars(s: SeriesPoint[]): DayBar[] {
  const bars: DayBar[] = [];
  for (const p of s) {
    const start = dayStart(p.t);
    const last = bars[bars.length - 1];
    if (last && last.start === start) last.total = Math.max(last.total, p.max);
    else {
      const next = new Date(start * 1000);
      next.setDate(next.getDate() + 1);   // the next local midnight, DST-safe
      bars.push({ start, end: next.getTime() / 1000, total: p.max });
    }
  }
  return bars;
}

/** Display values for one trace, one per bucket. */
function traceValues(tr: Trace, s: SeriesPoint[]): number[] {
  const uk = unitFactor(tr.unit);
  switch (tr.mode) {
    case "daily": {
      // Each bucket carries its day's total, so scales and the readout work as usual.
      const totals = new Map(dayBars(s).map(b => [b.start, b.total]));
      return s.map(p => (totals.get(dayStart(p.t)) ?? 0) * uk);
    }
    case "avg": return s.map(p => p.avg * uk);
    case "max": return s.map(p => p.max * uk);
    case "dir": return s.map(p => p.avg);
    case "total": {
      // Accumulate increases; a drop is the midnight reset, after which the
      // new day's reading is all fresh rain.
      let total = 0;
      return s.map((p, i) => {
        if (i > 0) {
          const prev = s[i - 1].max;
          total += p.max >= prev ? p.max - prev : p.max;
        }
        return total;
      });
    }
  }
}

const RANGES: [string, number][] = [
  ["1 h", 1], ["3 h", 3], ["6 h", 6], ["12 h", 12],
  ["24 h", 24], ["3 d", 72], ["7 d", 168], ["30 d", 720], ["60 d", 1440], ["90 d", 2160],
];

const fmtClock = (ts: number, spanH: number) => {
  const d = new Date(ts * 1000);
  if (spanH <= 24) return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
  if (spanH <= 168) return d.toLocaleString(undefined, { weekday: "short", hour: "2-digit" });
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
};

// The page remembers the last window and traces, across page changes and
// restarts (Michael, 2026-12-01). The first visit opens on 24 hours,
// temperature and humidity (Michael, 2026-11-27).
const SAVED_KEY = "charts.view";
const DEFAULT_VIEW = { hours: 24, active: ["tempf", "humidity"] };

function loadView(): { hours: number; active: string[] } {
  try {
    const v = JSON.parse(localStorage.getItem(SAVED_KEY) ?? "null");
    const hours = RANGES.some(([, h]) => h === v?.hours) ? v.hours : DEFAULT_VIEW.hours;
    const active = Array.isArray(v?.active)
      ? v.active.filter((m: unknown) => TRACES.some(t => traceId(t) === m))
      : DEFAULT_VIEW.active;
    return { hours, active };
  } catch {
    return DEFAULT_VIEW;
  }
}

export default function Charts() {
  const [hours, setHours] = useState(() => loadView().hours);
  const [active, setActive] = useState<string[]>(() => loadView().active);
  useEffect(() => {
    try { localStorage.setItem(SAVED_KEY, JSON.stringify({ hours, active })); } catch { /* not saved; fine */ }
  }, [hours, active]);
  const [data, setData] = useState<Record<string, SeriesPoint[]>>({});
  const [busy, setBusy] = useState(false);
  const [hoverX, setHoverX] = useState<number | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);

  const activeKey = active.join(",");
  const traceOf = (id: string) => TRACES.find(tr => traceId(tr) === id);
  const metrics = [...new Set(active.map(id => traceOf(id)?.metric).filter((m): m is string => !!m))];
  const metricsKey = metrics.join(",");

  useEffect(() => {
    let dead = false;
    const load = () => {
      const end = Math.floor(Date.now() / 1000);
      const start = end - hours * 3600;
      setBusy(true);
      Promise.all(
        metrics.map(m =>
          invoke<SeriesPoint[]>("series_window", {
            // At least one point per hour: hourly buckets never straddle local
            // midnight, which the daily rain bars rely on (a 3-hour UTC bucket
            // would, on the 60 and 90 day windows).
            metric: m, startTs: start, endTs: end, maxPoints: Math.max(1200, hours),
          })
            .then(s => [m, s] as const)
            .catch(() => [m, [] as SeriesPoint[]] as const)
        )
      )
        .then(pairs => { if (!dead) setData(Object.fromEntries(pairs)); })
        .finally(() => { if (!dead) setBusy(false); });
    };
    load();
    // Live tail: only worth re-polling on short windows.
    const id = hours <= 24 ? setInterval(load, 60_000) : null;
    return () => { dead = true; if (id) clearInterval(id); };
  }, [hours, metricsKey]);

  const toggle = (m: string) =>
    setActive(a => (a.includes(m) ? a.filter(x => x !== m) : [...a, m]));

  const W = 1000, H = 420, PL = 8, PR = 8, PT = 16, PB = 30;

  const view = useMemo(() => {
    const all = metrics.map(m => data[m] ?? []).filter(s => s.length > 0);
    if (all.length === 0) return null;
    const t0 = Math.min(...all.map(s => s[0].t));
    const tEnd = Math.max(...all.map(s => s[s.length - 1].t));
    return { t0, t1: tEnd > t0 ? tEnd : t0 + 1 };
  }, [data, activeKey]);

  // One [lo, hi] per display unit across the active traces; bearings keep a
  // fixed compass scale.
  const scales = useMemo(() => {
    const out: Record<string, [number, number]> = {};
    for (const id of active) {
      const def = traceOf(id);
      const s = def && data[def.metric];
      if (!s || s.length === 0 || !def || def.mode === "dir") continue;
      const vals = traceValues(def, s);
      const key = displayUnit(def.unit);
      // Bars stand on zero.
      const [lo, hi] = out[key] ?? (def.mode === "daily" ? [0, -Infinity] : [Infinity, -Infinity]);
      out[key] = [Math.min(lo, ...vals), Math.max(hi, ...vals)];
    }
    return out;
  }, [data, activeKey]);

  const x = (t: number) =>
    view ? PL + ((t - view.t0) / (view.t1 - view.t0)) * (W - PL - PR) : 0;

  // Bucket actually returned, inferred from consecutive timestamps — this is
  // how the footer reports resolution honestly instead of claiming "raw".
  const bucketS = useMemo(() => {
    for (const m of metrics) {
      const s = data[m];
      if (s && s.length > 2) return s[1].t - s[0].t;
    }
    return null;
  }, [data, activeKey]);

  const hoverT = hoverX != null && view
    ? view.t0 + ((hoverX - PL) / (W - PL - PR)) * (view.t1 - view.t0)
    : null;

  const nx = 6;
  const xticks = view
    ? Array.from({ length: nx }, (_, i) => view.t0 + ((view.t1 - view.t0) * i) / (nx - 1))
    : [];

  return (
    <div className="charts">
      <h2 className="page-title">Charts</h2>
      <p className="page-sub">
        Several metrics on one time axis, at the finest resolution the window allows.
        Traces in the same unit share a scale; different units are each scaled to fit —
        the point is when things move together.
      </p>

      <div className="ch-controls">
        <div className="ch-ranges">
          {RANGES.map(([label, h]) => (
            <button key={h} className={h === hours ? "on" : ""} onClick={() => setHours(h)}>
              {label}
            </button>
          ))}
        </div>
        <div className="ch-legend">
          {CHIP_ROWS.map((groups, r) => (
            <div key={r} className="ch-chip-row">
              {groups.map(ids => (
              <div key={ids[0]} className="ch-group">
              {ids.map(m => traceOf(m)).filter((tr): tr is Trace => !!tr).map(tr => {
                const m = traceId(tr), on = active.includes(m);
                return (
                  <button
                    key={m}
                    className={`ch-chip ${on ? "on" : ""}`}
                    style={on ? { borderColor: tr.colour, color: tr.colour } : undefined}
                    onClick={() => toggle(m)}
                  >
                    <span className="ch-swatch" style={{ background: tr.colour }} />{tr.label}
                  </button>
                );
              })}
              </div>
              ))}
            </div>
          ))}
        </div>
      </div>

      {!view ? (
        <div className="chart-empty">{busy ? "Loading…" : "No data in range."}</div>
      ) : (
        <svg
          ref={svgRef}
          viewBox={`0 0 ${W} ${H}`}
          className="ch-svg"
          onMouseMove={e => {
            const r = svgRef.current?.getBoundingClientRect();
            if (r) setHoverX(((e.clientX - r.left) / r.width) * W);
          }}
          onMouseLeave={() => setHoverX(null)}
        >
          {xticks.map((t, i) => (
            <g key={i}>
              <line x1={x(t)} x2={x(t)} y1={PT} y2={H - PB} className="gridline" />
              <text x={x(t)} y={H - 10} className="tick" textAnchor="middle">
                {fmtClock(t, hours)}
              </text>
            </g>
          ))}

          {active.map(m => {
            const def = traceOf(m);
            const s = def && data[def.metric];
            if (!s || s.length === 0 || !def) return null;
            const vals = traceValues(def, s);
            const [lo, hi] = def.mode === "dir" ? [0, 360] : scales[displayUnit(def.unit)];
            const span = hi - lo || 1;
            // Each trace gets 88% of the box, inset, so a flat trace does not
            // sit welded to the frame edge.
            const y = (v: number) =>
              PT + (1 - (v - lo) / span) * (H - PT - PB) * 0.88 + (H - PT - PB) * 0.06;
            if (def.mode === "daily" && view) {
              const uk = unitFactor(def.unit);
              const left = x(view.t0), right = x(view.t1);
              return (
                <g key={m} fill={def.colour} fillOpacity={0.55} stroke={def.colour} strokeWidth={1}>
                  {dayBars(s).map(b => {
                    const x0 = Math.max(left, x(b.start)), x1 = Math.min(right, x(b.end));
                    const gap = Math.min(2, (x1 - x0) * 0.15);
                    const top = y(b.total * uk), base = y(lo);
                    if (x1 - x0 - 2 * gap <= 0) return null;
                    return <rect key={b.start} x={x0 + gap} width={x1 - x0 - 2 * gap}
                                 y={Math.min(top, base)} height={Math.abs(base - top)} />;
                  })}
                </g>
              );
            }
            if (def.mode === "dir")
              return (
                <g key={m} fill={def.colour}>
                  {s.map((p, i) => <circle key={p.t} cx={x(p.t)} cy={y(vals[i])} r={1.6} />)}
                </g>
              );
            const line = s
              .map((p, i) => `${x(p.t).toFixed(1)},${y(vals[i]).toFixed(1)}`)
              .join(" ");
            return (
              <polyline
                key={m}
                points={line}
                fill="none"
                stroke={def.colour}
                strokeWidth={1.8}
                strokeLinejoin="round"
              />
            );
          })}

          {hoverT != null && (
            <line x1={x(hoverT)} x2={x(hoverT)} y1={PT} y2={H - PB} className="ch-cursor" />
          )}
        </svg>
      )}

      <div className="ch-readout">
        {active.map(m => {
          const def = traceOf(m);
          const s = def && data[def.metric];
          if (!s || s.length === 0 || !def) return null;
          const unit = displayUnit(def.unit);
          const vals = traceValues(def, s);
          let cur = vals[vals.length - 1];
          if (hoverT != null) {
            let best = 0, bd = Infinity;
            s.forEach((p, i) => {
              const d = Math.abs(p.t - hoverT);
              if (d < bd) { bd = d; best = i; }
            });
            cur = vals[best];
          }
          return (
            <div key={m} className="ch-stat" style={{ borderLeftColor: def.colour }}>
              <span className="ch-stat-label">{def.label}</span>
              <span className="ch-stat-val">
                {def.mode === "dir" ? `${compass(cur)} ` : ""}{cur.toFixed(def.digits)}<em>{unit}</em>
              </span>
              <span className="ch-stat-range">
                {def.mode === "dir" ? "bearing"
                  : def.mode === "total" ? "since window start"
                  : def.mode === "daily" ? `per day · wettest ${Math.max(...vals).toFixed(def.digits)}`
                  : `${Math.min(...vals).toFixed(def.digits)} – ${Math.max(...vals).toFixed(def.digits)}`}
              </span>
            </div>
          );
        })}
      </div>

      {/* The cursor's moment, prominent. The line keeps its height when the
          mouse leaves so the page doesn't jump. */}
      <div className="ch-hover-time">
        {hoverT != null
          ? new Date(hoverT * 1000).toLocaleString(undefined, {
              weekday: "short", month: "short", day: "numeric", year: "numeric",
              hour: "numeric", minute: "2-digit",
            })
          : " "}
      </div>

      <p className="chart-note">
        {bucketS != null &&
          (bucketS <= 1
            ? "Raw observations — no averaging."
            : `Bucketed to ${bucketS < 3600 ? `${Math.round(bucketS / 60)} min` : `${Math.round(bucketS / 3600)} h`}.`)}
      </p>
    </div>
  );
}
