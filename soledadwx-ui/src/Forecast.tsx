// The Micro-forecast page (Phase 2b step 4): the briefing, the timeline, and
// sources and context. Every model value on the page comes from ONE collector
// run, chosen by the backend (`forecast_page`, Meridian's rule); a value that
// run lacks stays missing. Units are converted here, at the render boundary,
// and wind is shown in knots like every other page (units.ts).

import { useEffect, useMemo, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import type { WeatherReading } from "./App";
import { toKt, WIND_UNIT } from "./units";
import "./Forecast.css";

// ---------------------------------------------------------------- backend types

interface Aggregate {
  source: string; model: string; cut: "day" | "night"; target_date: string;
  statistic: string; value: number; unit: string; hours_covered: number; hours_full: number;
}
interface Period {
  name: string | null; start_utc: number; end_utc: number; is_daytime: boolean;
  temperature: number | null; pop: number | null; wind_speed: string | null;
  wind_direction: string | null; short_forecast: string | null; detailed_forecast: string | null;
}
interface Alert { event: string | null; headline: string | null; severity: string | null; onset: string | null; ends: string | null }
interface Call { variable: string; start_utc: number; end_utc: number; point: number | null; low: number | null; high: number | null; unit: string }
interface Written {
  writer: string; model: string | null; based_on_run: string | null; written_at_utc: number;
  received_utc: number; summary: string; text: string; notes: string | null; calls: Call[];
}
interface ForecastPage {
  run_id: number | null; received_utc: number | null; newest_run_id: number | null;
  aggregates: Aggregate[]; periods: Period[]; alerts: Alert[]; written: Written[];
}
interface DayValue { value: number; day: string }

// ---------------------------------------------------------------- sources

/** Display order, label and colour of every forecast source. */
const SOURCES: { model: string; label: string; color: string }[] = [
  { model: "nws-grid", label: "NWS grid", color: "#d9d9d9" },
  { model: "ecmwf_ifs025", label: "ECMWF 0.25°", color: "#338ced" },
  { model: "ecmwf_ifs", label: "ECMWF 9 km", color: "#eb6263" },
  { model: "ncep_gfs_global", label: "GFS", color: "#00a888" },
  { model: "ncep_nbm_conus", label: "NBM", color: "#c9b458" },   // orange is kept for "ours" alone (Kestrel 2087)
  { model: "ncep_rrfs_conus", label: "RRFS", color: "#e24d8b" },
  { model: "ncep_hrrr_conus", label: "HRRR", color: "#9887ef" },
];
const OURS = "#ff8c1a";

// ---------------------------------------------------------------- units (render boundary)

const isC = (u: string) => u.endsWith("degC") || u.endsWith("°C");
const toF = (v: number, u: string) => (isC(u) ? v * 9 / 5 + 32 : v);
const toIn = (v: number, u: string) => (/mm/.test(u) ? v / 25.4 : v);
/** km/h (either source) -> mph -> knots, through units.ts. */
const toKnots = (v: number, u: string) => {
  const mph = /km/.test(u) ? v / 1.609344 : v;
  return toKt(mph) ?? 0;
};
function inDisplay(a: Aggregate): number {
  switch (a.statistic) {
    case "rain": return toIn(a.value, a.unit);
    case "gust_max": return toKnots(a.value, a.unit);
    case "temp_max": case "temp_min": case "temp_max_official": case "temp_min_official": return toF(a.value, a.unit);
    default: return a.value;
  }
}
/** A written call's value in display units (inches, °F, knots); the collector only admits these units. */
const callIn = (c: Call, v: number) =>
  c.unit === "mm" ? v / 25.4 : c.unit === "°C" ? v * 9 / 5 + 32 : c.unit === "mph" ? toKt(v) ?? v : v;
/** A high whose window the source covers only partly says so (Lucida 2079). */
const hiText = (a: Aggregate | undefined) => (a ? `${f0(inDisplay(a))}°` : "—");

// ---------------------------------------------------------------- local time

const pad = (n: number) => String(n).padStart(2, "0");
const ymd = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const dateOf = (s: string) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
const addDays = (s: string, n: number) => { const d = dateOf(s); d.setDate(d.getDate() + n); return ymd(d); };
const at = (s: string, hour: number) => { const d = dateOf(s); d.setHours(hour); return Math.round(d.getTime() / 1000); };
const dayWindow = (s: string): [number, number] => [at(s, 0), at(addDays(s, 1), 0)];
const nightWindow = (s: string): [number, number] => [at(s, 18), at(addDays(s, 1), 6)];
/** "Tonight" is named for its evening: before 06:00 it is still last night. */
const tonightDate = () => { const n = new Date(); if (n.getHours() < 6) n.setDate(n.getDate() - 1); return ymd(n); };
const fmtTime = (t: number) => new Date(t * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
const fmtStamp = (t: number) => new Date(t * 1000).toLocaleString([], { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
const dayName = (s: string, today: string) => {
  if (s === today) return "Today";
  if (s.endsWith("-01-01")) return "New Year's Day";
  return dateOf(s).toLocaleDateString([], { weekday: "long" });
};
const shortDate = (s: string) => dateOf(s).toLocaleDateString([], { month: "short", day: "numeric" });
const hoursAgo = (t: number) => (Date.now() / 1000 - t) / 3600;

// ---------------------------------------------------------------- reading the run

type Index = Map<string, Aggregate>;
const key = (model: string, cut: string, date: string, stat: string) => `${model}|${cut}|${date}|${stat}`;
function indexOf(aggs: Aggregate[]): Index {
  const m: Index = new Map();
  for (const a of aggs) m.set(key(a.model, a.cut, a.target_date, a.statistic), a);
  return m;
}
const full = (a: Aggregate | undefined) => !!a && a.hours_covered >= a.hours_full;

interface Spread { lo: number; hi: number; mid: number; n: number; models: string[] }
/** Middle and range across the sources that cover the whole window. */
function spread(ix: Index, cut: string, date: string, stat: string, models = SOURCES.map((s) => s.model)): Spread | null {
  const vals: [string, number][] = [];
  for (const m of models) {
    const a = ix.get(key(m, cut, date, stat));
    if (full(a)) vals.push([m, inDisplay(a!)]);
  }
  if (!vals.length) return null;
  const xs = vals.map((v) => v[1]).sort((a, b) => a - b);
  const mid = xs.length % 2 ? xs[(xs.length - 1) / 2] : (xs[xs.length / 2 - 1] + xs[xs.length / 2]) / 2;
  return { lo: xs[0], hi: xs[xs.length - 1], mid, n: xs.length, models: vals.map((v) => v[0]) };
}

/** A written call whose period is exactly this window (scoring matches bounds, Meridian 2076). */
function callFor(w: Written | undefined, variable: string, win: [number, number]): Call | undefined {
  return w?.calls.find((c) => c.variable === variable && c.start_utc === win[0] && c.end_utc === win[1]);
}

/** NWS's named period that starts within the local date (daytime or night). */
function nwsPeriod(periods: Period[], date: string, daytime: boolean): Period | undefined {
  const [a, b] = dayWindow(date);
  return periods.find((p) => p.is_daytime === daytime && p.start_utc >= a && p.start_utc < b)
    ?? (daytime ? periods.find((p) => p.is_daytime && p.end_utc > a && p.start_utc < b) : undefined);
}

const f0 = (v: number | null | undefined) => (v == null ? "—" : Math.round(v).toString());
const in2 = (v: number | null | undefined) => (v == null ? "—" : v < 0.005 ? "0" : v.toFixed(2));

// ---------------------------------------------------------------- the page

type Tab = "briefing" | "timeline" | "sources";

export default function Forecast({ reading }: { reading: WeatherReading | null }) {
  const [page, setPage] = useState<ForecastPage | null>(null);
  const [wettest, setWettest] = useState<DayValue[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("briefing");
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const load = () => invoke<ForecastPage>("forecast_page").then((p) => { setPage(p); setErr(null); }).catch((e) => setErr(String(e)));
    load();
    invoke<DayValue[]>("wettest_days", { n: 8 }).then(setWettest).catch(() => {});
    const id = setInterval(load, 5 * 60_000);          // the collector runs hourly; a new run shows within 5 min
    const tick = setInterval(() => setNow(new Date()), 30_000);
    return () => { clearInterval(id); clearInterval(tick); };
  }, []);

  const ix = useMemo(() => indexOf(page?.aggregates ?? []), [page]);
  const today = ymd(now);
  const ours = page?.written.find((w) => w.writer === "fathom");

  return (
    <div className="fc">
      <div className="fc-header">
        <div>
          <h2>Forecast · Mount Soledad</h2>
          <div className="fc-sub">For the station on the hill: 32° 49′ 09″ N, 117° 14′ 26″ W · six models and NWS, beside our own station</div>
        </div>
        <div className="fc-clock">
          <div className="fc-time">{now.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}</div>
          {page?.received_utc != null && (
            <div>forecasts received {fmtStamp(page.received_utc)} · run {page.run_id}
              {page.newest_run_id != null && page.run_id != null && page.newest_run_id > page.run_id && (
                <span className="fc-warn"> · newest run {page.newest_run_id} incomplete</span>)}
            </div>
          )}
        </div>
      </div>

      {page && page.run_id != null && <HazardBanner page={page} ix={ix} today={today} wettest={wettest} ours={ours} />}

      <div className="fc-tabs">
        {([["briefing", "The briefing"], ["timeline", "The timeline"], ["sources", "Sources and context"]] as [Tab, string][]).map(([t, l]) => (
          <button key={t} className={tab === t ? "fc-tab active" : "fc-tab"} onClick={() => setTab(t)}>{l}</button>
        ))}
      </div>

      {err && <div className="fc-panel fc-empty">{err}</div>}
      {!err && !page && <div className="fc-panel fc-empty">Reading the forecasts…</div>}
      {page && page.run_id == null && <div className="fc-panel fc-empty">No complete forecast run yet. The collector runs every hour.</div>}

      {page && page.run_id != null && tab === "briefing" && (
        <Briefing page={page} ix={ix} today={today} ours={ours} reading={reading} />
      )}
      {page && page.run_id != null && tab === "timeline" && (
        <div className="fc-panel fc-empty">
          The timeline (hour by hour: temperature, rain, wind and chance, every source) is next, on the hourly values.
        </div>
      )}
      {page && page.run_id != null && tab === "sources" && (
        <Sources page={page} ix={ix} today={today} ours={ours} wettest={wettest} />
      )}
    </div>
  );
}

// ---------------------------------------------------------------- hazardous weather

/** Gust (knots) at which the models' middle counts as near the hill's strongest credible gusts (about 37-40 kt;
 * the 46 kt on the Records page, 2 Feb 2019, is thought inflated: BACKLOG). */
const GUST_HAZARD_KT = 40;

/**
 * The banner: shown only when weather at the extremes is likely. Two triggers, each said
 * in plain words: an NWS alert rated Severe or Extreme still in force, or a day whose
 * middle forecast would rank among the hill's wettest on record (or gusts near the record).
 * Steady red, never flashing (Michael, 31 Dec: "not flashing unless a comet is inbound").
 */
function HazardBanner({ page, ix, today, wettest, ours }: {
  page: ForecastPage; ix: Index; today: string; wettest: DayValue[]; ours: Written | undefined;
}) {
  // A headline, not a report (Michael, 31 Dec): name the extreme event and point to the forecast,
  // where the ranges, sources and hedges are shown.
  const now = Date.now();
  const lines: string[] = [];
  let nwsAlert = false;
  const alerts = dedupeAlerts(page.alerts).filter((a) => !a.ends || Date.parse(a.ends) > now);
  for (const a of alerts) {
    const sev = (a.severity ?? "").toLowerCase();
    if (sev === "severe" || sev === "extreme") {
      nwsAlert = true;
      const from = a.onset && Date.parse(a.onset) > now ? ` from ${fmtStamp(Date.parse(a.onset) / 1000)}` : "";
      lines.push(`NWS ${a.event}${from}${a.ends ? ` until ${fmtStamp(Date.parse(a.ends) / 1000)}` : ""}`);
    }
  }
  const floor = wettest.length ? wettest[wettest.length - 1].value : Infinity;
  for (let n = 0; n < 7; n++) {
    const d = addDays(today, n);
    const r = spread(ix, "day", d, "rain");
    if (r && r.n >= 3 && r.mid >= floor) {
      const call = callFor(ours, "rain", dayWindow(d));
      lines.push(call?.point != null
        ? `${dayName(d, today)}: Fathom's current rain forecast calls for ${in2(callIn(call, call.point))} inches`
        : `${dayName(d, today)}: the forecasts' middle is ${in2(r.mid)} inches of rain (range ${in2(r.lo)}–${in2(r.hi)})`);
    }
    const g = spread(ix, "day", d, "gust_max");
    if (g && g.n >= 3 && g.mid >= GUST_HAZARD_KT) {
      lines.push(`${dayName(d, today)}: possible peak gusts to ${f0(g.mid)} ${WIND_UNIT} (range ${f0(g.lo)}–${f0(g.hi)})`);
    }
  }
  if (!lines.length) return null;
  const others = alerts.length - lines.filter((l) => l.startsWith("NWS ")).length;
  return (
    <div className="fc-hazard" role="alert">
      <div className="fc-hazard-title">{nwsAlert ? "⚠ Hazardous weather: NWS alert in force" : "⚠ Hazardous weather possible"}</div>
      <ul>
        {lines.map((l) => <li key={l}>{l}</li>)}
        {others > 0 && <li>See additional advisories in the full forecast</li>}
      </ul>
    </div>
  );
}

// ---------------------------------------------------------------- the briefing

function Briefing({ page, ix, today, ours, reading }: {
  page: ForecastPage; ix: Index; today: string; ours: Written | undefined; reading: WeatherReading | null;
}) {
  const days = [0, 1, 2, 3].map((n) => addDays(today, n));
  const ten = Array.from({ length: 10 }, (_, n) => addDays(today, n));
  const others = page.written.filter((w) => w.writer !== "fathom");
  return (
    <>
      <div className="fc-grid fc-top">
        <div className="fc-panel">
          <h3>Our forecast</h3>
          <WrittenBlock w={ours} runId={page.run_id!} />
          {others.map((w) => (
            <div key={w.writer} className="fc-other">
              <div className="fc-other-head">{w.writer[0].toUpperCase() + w.writer.slice(1)}'s assessment</div>
              <WrittenBlock w={w} runId={page.run_id!} compact />
            </div>
          ))}
          {page.alerts.length > 0 && (
            <>
              <div className="fc-mini">From NWS San Diego, in force this run:</div>
              <div className="fc-chips">
                {dedupeAlerts(page.alerts).map((a) => (
                  <span key={a.event! + a.ends} className={`fc-chip sev-${(a.severity ?? "").toLowerCase()}`}>
                    <b>{a.event}</b>{a.ends ? ` · until ${fmtStamp(Date.parse(a.ends) / 1000)}` : ""}
                  </span>
                ))}
              </div>
            </>
          )}
        </div>

        <div className="fc-col">
          <div className="fc-panel">
            <h3>On the hill now</h3>
            <Row l="Temperature" v={reading?.tempf != null ? reading.tempf.toFixed(1) : "—"} u="°F" />
            <Row l="Rain today" v={reading?.dailyrainin != null ? reading.dailyrainin.toFixed(2) : "—"} u="in" />
            <Row l="Humidity" v={reading?.humidity != null ? String(reading.humidity) : "—"} u="%" />
            <Row l="Pressure" v={reading?.baromrelin != null ? reading.baromrelin.toFixed(2) : "—"} u="inHg" />
            <Row l="Gust" v={reading?.windgustmph != null ? (toKt(reading.windgustmph) ?? 0).toFixed(0) : "—"} u={WIND_UNIT} />
            {!reading && <div className="fc-mini">Waiting for the station…</div>}
          </div>
          <TonightLow ix={ix} ours={ours} />
          <Agreement ix={ix} days={days} />
        </div>
      </div>

      <div className="fc-days">
        {days.map((d) => <DayCard key={d} d={d} today={today} ix={ix} page={page} ours={ours} reading={reading} />)}
      </div>
      <div className="fc-note">
        Rain is for the whole calendar day. Where marked "ours" it is Fathom's call with its own range; otherwise it is
        the middle of the sources that cover the whole day, with their range (a spread between sources, not a confidence
        interval). High and night low are NWS's grid. Sky and chance are NWS's own words for its named period. Gusts in knots.
      </div>

      <TenDay ten={ten} ix={ix} page={page} />
    </>
  );
}

function dedupeAlerts(alerts: Alert[]): Alert[] {
  const by = new Map<string, Alert>();
  for (const a of alerts) {
    const k = a.event ?? "";
    const prev = by.get(k);
    if (!prev || (a.ends ?? "") > (prev.ends ?? "")) by.set(k, a);
  }
  const rank: Record<string, number> = { extreme: 0, severe: 1, moderate: 2, minor: 3 };
  return [...by.values()].sort((a, b) => (rank[(a.severity ?? "").toLowerCase()] ?? 9) - (rank[(b.severity ?? "").toLowerCase()] ?? 9));
}

function WrittenBlock({ w, runId, compact }: { w: Written | undefined; runId: number; compact?: boolean }) {
  if (!w) {
    return <p className="fc-prose fc-dim">No written forecast yet. When Fathom writes one, it appears here with its time.</p>;
  }
  const age = hoursAgo(w.received_utc);
  const stale = age > 12;
  return (
    <>
      <div className={compact ? "fc-headline small" : "fc-headline"}>{w.summary}</div>
      {w.text.split(/\n\s*\n/).map((p, i) => {
        // A short lead-in ("Wind:", "Tonight's low:") is set bold so a morning glance can find it (Kestrel 2087).
        const m = /^([^:.\n]{2,32}):\s/.exec(p);
        return <p key={i} className="fc-prose">{m ? <><b className="fc-lead">{m[1]}:</b> {p.slice(m[0].length)}</> : p}</p>;
      })}
      <div className="fc-byline">
        Written by {w.writer[0].toUpperCase() + w.writer.slice(1)}{w.model ? ` (${w.model})` : ""} at {fmtStamp(w.written_at_utc)}
        {w.based_on_run ? `, from run ${w.based_on_run}` : ""}; recorded {fmtTime(w.received_utc)}.
        {stale && <span className="fc-warn"> Written {Math.round(age)} h ago: newer forecasts have arrived since (run {runId}).</span>}
      </div>
    </>
  );
}

function Agreement({ ix, days }: { ix: Index; days: string[] }) {
  const rows: { what: string; level: string; why: string }[] = [];
  for (const d of days) {
    const s = spread(ix, "day", d, "rain");
    if (!s || s.hi < 0.1) continue;
    const wet = s.models.filter((m) => inDisplay(ix.get(key(m, "day", d, "rain"))!) >= 0.1).length;
    const agreeRain = wet === s.n;
    rows.push({ what: `Rain ${dayName(d, days[0])}`, level: agreeRain ? "Agree" : "Split", why: `${wet} of ${s.n} full-day sources show 0.1 in or more` });
    const ratio = s.hi / Math.max(s.lo, 0.01);
    rows.push({ what: "  how much", level: ratio <= 1.5 ? "Agree" : "Spread", why: `${in2(s.lo)}–${in2(s.hi)} in across ${s.n} sources` });
    const g = spread(ix, "day", d, "gust_max");
    if (g && g.hi >= 25) rows.push({ what: "  peak gusts", level: g.hi - g.lo <= 8 ? "Agree" : "Spread", why: `${f0(g.lo)}–${f0(g.hi)} ${WIND_UNIT} across ${g.n} sources` });
    if (rows.length >= 6) break;
  }
  if (!rows.length) return null;
  return (
    <div className="fc-panel">
      <h3>Where the forecasts agree</h3>
      <div className="fc-conf">
        {rows.map((r, i) => (
          <div key={i} className="fc-conf-row">
            <span>{r.what}</span><span className={r.level === "Agree" ? "lvl agree" : "lvl spread"}>{r.level}</span><span className="fc-dim">{r.why}</span>
          </div>
        ))}
      </div>
      <div className="fc-mini">Agreement between sources, not a track record. Once forecasts are scored, this can say how often each was right on the hill.</div>
    </div>
  );
}

function Row({ l, v, u }: { l: string; v: string; u: string }) {
  return <div className="fc-row"><span className="l">{l}</span><span className="v">{v}</span><span className="u">{u}</span></div>;
}

function TonightLow({ ix, ours, big }: { ix: Index; ours: Written | undefined; big?: boolean }) {
  const d = tonightDate();
  const pts = SOURCES.map((s) => ({ s, a: ix.get(key(s.model, "night", d, "temp_min")) }))
    .filter((p) => full(p.a)).map((p) => ({ ...p, v: inDisplay(p.a!) }));
  const call = callFor(ours, "temp_min", nightWindow(d));
  const oursV = call?.point != null ? callIn(call, call.point) : null;
  const all = pts.map((p) => p.v).concat(oursV != null ? [oursV] : []);
  if (!all.length) return <div className="fc-panel"><h3>Tonight's low · 6 PM to 6 AM</h3><div className="fc-dim">No source covers tonight in this run.</div></div>;
  const lo = Math.floor(Math.min(...all) - 0.5), hi = Math.ceil(Math.max(...all) + 0.5);
  const W = big ? 620 : 380, x = (v: number) => 16 + (v - lo) / (hi - lo) * (W - 32);
  const sorted = [...pts].sort((a, b) => a.v - b.v).map((p) => ({ ...p, name: p.s.label.replace(" 0.25°", "").replace(" 9 km", " 9") }));
  // Labels go on the lowest row where they don't touch the previous label on that row.
  const ends: number[] = [];
  const rows = sorted.map((p) => {
    const half = p.name.length * 3.3 + 4;
    let r = ends.findIndex((e) => e < x(p.v) - half);
    if (r < 0) { r = ends.length; ends.push(0); }
    ends[r] = x(p.v) + half;
    return r;
  });
  const top = 14 + 13 * Math.max(0, ends.length - 1), axis = top + 18, H = axis + 22;
  return (
    <div className="fc-panel">
      <h3>Tonight's low · 6 PM to 6 AM · {shortDate(d)}</h3>
      <div className="fc-big-row">
        <span className="fc-big">{oursV != null ? `${Math.round(oursV)}°` : `${f0(spread(ix, "night", d, "temp_min")?.mid)}°`}</span>
        <span className="fc-dim">{oursV != null ? "°F on the hill · Fathom's call" : "°F · the middle of the sources (no written call)"}</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} className="fc-strip" role="img" aria-label="Tonight's low by source">
        <line x1={16} x2={W - 16} y1={axis} y2={axis} className="fc-gl" />
        {Array.from({ length: hi - lo + 1 }, (_, i) => lo + i).filter((t) => (t - lo) % (hi - lo > 8 ? 2 : 1) === 0).map((t) => (
          <g key={t}><line x1={x(t)} x2={x(t)} y1={axis - 3} y2={axis + 3} className="fc-gl" /><text x={x(t)} y={axis + 16} textAnchor="middle" className="fc-tick">{t}°</text></g>
        ))}
        {sorted.map((p, i) => {
          const ly = top - 13 * rows[i];
          return (
            <g key={p.s.model}>
              <title>{`${p.s.label}: ${p.v.toFixed(1)} °F`}</title>
              <line x1={x(p.v)} x2={x(p.v)} y1={axis} y2={ly + 3} stroke={p.s.color} strokeWidth={1} opacity={0.55} />
              <circle cx={x(p.v)} cy={axis} r={4.5} fill={p.s.color} stroke="#1b1b1b" strokeWidth={2} />
              <text x={x(p.v)} y={ly} textAnchor="middle" className="fc-lab">{p.name}</text>
            </g>
          );
        })}
        {oursV != null && <path d={`M${x(oursV) - 6},${axis + 10} L${x(oursV) + 6},${axis + 10} L${x(oursV)},${axis + 1} Z`} fill={OURS}><title>{`Fathom: ${oursV.toFixed(1)} °F`}</title></path>}
      </svg>
      {big && (
        <p className="fc-prose small">
          Each dot is one source's low for tonight, 6 pm to 6 am, from the same run. Phase 0 found most models run
          3½–4¼ °F colder than the hill on winter nights, while GFS runs about 2 °F warm. I expect the cold miss to be
          smaller on wet, windy nights; that is a judgment, not yet a finding. NWS's own "low" is a different window (7 pm to 10 am) and is not shown here.
        </p>
      )}
    </div>
  );
}

function DayCard({ d, today, ix, page, ours, reading }: {
  d: string; today: string; ix: Index; page: ForecastPage; ours: Written | undefined; reading: WeatherReading | null;
}) {
  const p = nwsPeriod(page.periods, d, true) ?? nwsPeriod(page.periods, d, false);
  const hiA = ix.get(key("nws-grid", "day", d, "temp_max"));
  const loA = ix.get(key("nws-grid", "night", d, "temp_min"));
  const rain = spread(ix, "day", d, "rain");
  const call = callFor(ours, "rain", dayWindow(d));
  const partial = !rain ? partialRain(ix, d) : null;
  const gust = spread(ix, "day", d, "gust_max");
  const pop = ix.get(key("nws-grid", "day", d, "pop_max"));
  const shown = call?.point != null ? callIn(call, call.point) : rain?.mid ?? partial?.v ?? null;
  return (
    <div className="fc-panel fc-day">
      <div className="dn">{dayName(d, today)}</div>
      <div className="dd">{dateOf(d).toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" })}</div>
      <div className="temps">{hiText(hiA)} <span>/ {loA && full(loA) ? `${f0(inDisplay(loA))}°` : "—"}</span></div>
      <div className="fc-dim small">high / night low · NWS{hiA && !full(hiA) ? ` · high from ${Math.round(hiA.hours_covered)} of ${hiA.hours_full} h` : ""}</div>
      <div className="sky">{p?.short_forecast ?? ""}</div>
      <div className="fc-kv"><span>Rain, whole day{d === today && reading?.dailyrainin != null ? ` · ${reading.dailyrainin.toFixed(2)} so far` : ""}</span>
        <span><b>{in2(shown)} in</b>
          {call?.point != null
            ? <>{call.low != null && call.high != null ? ` (${in2(callIn(call, call.low))}–${in2(callIn(call, call.high))})` : ""}<span className="fc-ours"> ours</span></>
            : rain ? <>{rain.n > 1 ? ` (${in2(rain.lo)}–${in2(rain.hi)})` : ""}<span className="fc-dim"> middle</span></> : ""}
          {!rain && partial && <span className="fc-dim"> · {partial.h} h</span>}</span></div>
      <div className="fc-meter"><i style={{ width: `${Math.min(100, (shown ?? 0) / 3 * 100)}%` }} /></div>
      <div className="fc-kv">
        {p?.pop != null
          ? <><span>Chance · NWS {p.name}</span><span>{f0(p.pop)} %</span></>
          : <><span>Chance · grid max</span><span>{pop ? `${f0(pop.value)} %` : "—"}</span></>}
      </div>
      <div className="fc-kv"><span>Peak gusts</span><span>{gust ? `${f0(gust.lo)}–${f0(gust.hi)} ${WIND_UNIT}` : "—"}</span></div>
    </div>
  );
}

/** When no source covers the whole day (the end of the run), the best partial figure and its hours. */
function partialRain(ix: Index, d: string): { v: number; h: number } | null {
  let best: Aggregate | undefined;
  for (const s of SOURCES) {
    const a = ix.get(key(s.model, "day", d, "rain"));
    if (a && (!best || a.hours_covered > best.hours_covered)) best = a;
  }
  return best ? { v: inDisplay(best), h: Math.round(best.hours_covered) } : null;
}

function TenDay({ ten, ix, page }: { ten: string[]; ix: Index; page: ForecastPage }) {
  const rains = ten.map((d) => spread(ix, "day", d, "rain"));
  const maxRain = Math.max(0.5, ...rains.map((r) => r?.hi ?? 0));
  return (
    <div className="fc-panel fc-ten">
      <h3>The next ten days</h3>
      <div className="fc-ten-scale">Rain bars: full height = {maxRain.toFixed(1)} in</div>
      <div className="fc-ten-grid">
        {ten.map((d, i) => {
          const p = nwsPeriod(page.periods, d, true);
          const hi = ix.get(key("nws-grid", "day", d, "temp_max"));
          const hiS = hi ? null : spread(ix, "day", d, "temp_max");
          const lo = ix.get(key("nws-grid", "night", d, "temp_min"));
          const loS = lo && full(lo) ? null : spread(ix, "night", d, "temp_min");
          const r = rains[i];
          return (
            <div key={d} className="fc-ten-cell" title={r ? `${r.n} sources: ${in2(r.lo)}–${in2(r.hi)} in` : "no source covers the whole day"}>
              <div className="dn">{i === 0 ? "Today" : dateOf(d).toLocaleDateString([], { weekday: "short" })}</div>
              <div className="dd">{shortDate(d)}</div>
              <div className="sky small">{p?.short_forecast ?? (hi ? "" : "models only")}</div>
              <div className="t">{hi ? f0(inDisplay(hi)) : f0(hiS?.mid)}° <span>{lo && full(lo) ? f0(inDisplay(lo)) : f0(loS?.mid)}°</span></div>
              <div className="rbar" aria-hidden>
                {r && <i className="range" style={{ bottom: `${r.lo / maxRain * 100}%`, height: `${Math.max(2, (r.hi - r.lo) / maxRain * 100)}%` }} />}
                {r && <i className="mid" style={{ bottom: `${r.mid / maxRain * 100}%` }} />}
              </div>
              <div className="rv">{r ? `${in2(r.mid)} in` : "—"}</div>
              <div className="fc-dim small">{r ? `${r.n} src` : ""}{hi && !full(hi) ? `${r ? " · " : ""}high ${Math.round(hi.hours_covered)}h` : ""}</div>
            </div>
          );
        })}
      </div>
      <div className="fc-note">
        Highs and lows are NWS's grid for seven days, then the middle of the models ("models only"). The bar is the
        range of rain across sources covering the whole day, the tick their middle. Far days have wider error bars;
        watch how the bars narrow as a storm gets closer.
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- sources and context

function Sources({ page, ix, today, ours, wettest }: {
  page: ForecastPage; ix: Index; today: string; ours: Written | undefined; wettest: DayValue[];
}) {
  const days = Array.from({ length: 5 }, (_, n) => addDays(today, n));
  const present = SOURCES.filter((s) => days.some((d) => ix.has(key(s.model, "day", d, "rain"))));
  const shade = (v: number | null) => (v == null ? undefined : `rgba(51,140,237,${Math.min(0.85, 0.08 + v / 3 * 0.8)})`);
  const oursRow = days.map((d) => { const c = callFor(ours, "rain", dayWindow(d)); return c?.point != null ? callIn(c, c.point) : null; });
  // the wettest upcoming day, for the record context
  const peak = days.map((d) => ({ d, s: spread(ix, "day", d, "rain") })).filter((x) => x.s).sort((a, b) => b.s!.mid - a.s!.mid)[0];
  const rank = peak && wettest.length ? wettest.filter((w) => w.value > peak.s!.mid).length + 1 : null;
  const maxBar = Math.max(...wettest.map((w) => w.value), peak?.s?.hi ?? 0, 1);
  return (
    <>
      <div className="fc-grid fc-top">
        <TonightLow ix={ix} ours={ours} big />
        <div className="fc-panel">
          <h3>Rain by day: what each source says (inches)</h3>
          <table className="fc-heat">
            <thead><tr><th className="src">Source</th>{days.map((d) => <th key={d}>{dateOf(d).toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" })}</th>)}<th>Total</th></tr></thead>
            <tbody>
              {oursRow.some((v) => v != null) && (
                <tr className="ours"><td className="src"><i className="sw" style={{ background: OURS }} />Ours · Fathom</td>
                  {oursRow.map((v, i) => <td key={i} style={{ background: shade(v) }}>{in2(v)}</td>)}
                  <td>{oursRow.every((v) => v != null) ? in2(oursRow.reduce<number>((a, v) => a + (v ?? 0), 0)) : "—"}</td></tr>
              )}
              {present.map((s) => {
                const cells = days.map((d) => ix.get(key(s.model, "day", d, "rain")));
                const total = cells.every((a) => full(a)) ? cells.reduce((t, a) => t + inDisplay(a!), 0) : null;
                return (
                  <tr key={s.model}>
                    <td className="src"><i className="sw" style={{ background: s.color }} />{s.label}</td>
                    {cells.map((a, i) => (
                      <td key={i} style={{ background: a ? shade(inDisplay(a)) : undefined }} title={a ? `${a.hours_covered} of ${a.hours_full} h` : "not in this run"}>
                        {a ? in2(inDisplay(a)) : "—"}{a && !full(a) && <span className="fc-h fc-badge">{Math.round(a.hours_covered)} h</span>}
                      </td>
                    ))}
                    <td>{total != null ? in2(total) : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <div className="fc-note">
            Local calendar days, midnight to midnight, all from run {page.run_id}. "15 h" marks a day the source only partly
            covers (its run ends); those are left out of every middle and range. Totals only where every day is whole.
          </div>
        </div>
      </div>

      {wettest.length > 0 && (
        <div className="fc-panel">
          <h3>In context: the wettest days in 17 years on the hill</h3>
          <div className="fc-bars">
            {[...wettest.map((w) => ({ kind: "obs" as const, label: dateOf(w.day).toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" }), v: w.value })),
              ...(peak && peak.s!.mid >= 0.5 ? [{ kind: "fc" as const, label: `${shortDate(peak.d)} · forecast`, v: peak.s!.mid }] : [])]
              .sort((a, b) => b.v - a.v)
              .map((b) => (
                <div key={b.label} className={`fc-bar-row ${b.kind === "fc" ? "fcst" : "obs"}`}>
                  <span className="bl">{b.label}</span>
                  <span className="bt"><i style={{ width: `${b.v / maxBar * 100}%` }} />
                    {b.kind === "fc" && peak && (
                      <em style={{ left: `${peak.s!.lo / maxBar * 100}%`, width: `${(peak.s!.hi - peak.s!.lo) / maxBar * 100}%` }} />
                    )}</span>
                  <span className="bv">{b.v.toFixed(2)} in{b.kind === "fc" && peak ? ` (${in2(peak.s!.lo)}–${in2(peak.s!.hi)})` : ""}</span>
                </div>
              ))}
          </div>
          <div className="fc-note">
            From the Archive, 2009 to now, on the same quality-checked basis as the Records page. Solid bars are measured.
            {peak && peak.s!.mid >= 0.5 && rank != null && ` The hatched bar is ${dayName(peak.d, today)}'s forecast: the middle of ${peak.s!.n} sources, with the bracket showing their range. ${rank <= wettest.length ? `At its middle it would rank ${ordinal(rank)} on record.` : `At its middle it would sit outside the top ${wettest.length}.`}`}
          </div>
        </div>
      )}
    </>
  );
}

function ordinal(n: number): string {
  const s = ["th", "st", "nd", "rd"], v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
}
