// The watch-dial gauges: Blender renders, with live hands.
//
// Dashboard/Gauges/model/build_gauge.py --layers renders each gauge as a dial
// without hands (base.png) and each hand alone pointing to twelve (main, tell,
// sub). Here they are stacked, and the hands are turned to the readings. The
// scales come from public/gauges/spec.json, written from the same
// gauges_spec.py that drew the dial, so the hands always agree with the print.
//
// Click a gauge to change the dial style; every gauge follows, and the choice is
// remembered.

import { useEffect, useState } from "react";

export type DialStyle = "opaline" | "navy" | "anthracite";
const STYLES: DialStyle[] = ["anthracite", "opaline", "navy"];
const STYLE_KEY = "gauges.style";
const ASSETS = `${import.meta.env.BASE_URL}gauges/`;

interface GaugeSpec {
  range: [number, number];
  sweep: number;
  sub_range: [number, number];
  sub_sweep: number;
  sub_pivot: [number, number];
  hands: { main: string; tell: string; sub: string };
}

let specs: Promise<Record<string, GaugeSpec>> | null = null;
function loadSpecs() {
  specs ??= fetch(`${ASSETS}spec.json`).then((r) => r.json());
  return specs;
}

// One dial style for every gauge on the page.
const listeners = new Set<(s: DialStyle) => void>();
function readStyle(): DialStyle {
  try {
    const s = localStorage.getItem(STYLE_KEY) as DialStyle | null;
    if (s && STYLES.includes(s)) return s;
  } catch { /* storage may be unavailable */ }
  return STYLES[0];
}
function setStyle(s: DialStyle) {
  try { localStorage.setItem(STYLE_KEY, s); } catch { /* not remembered, still shown */ }
  listeners.forEach((fn) => fn(s));
}
function useDialStyle(): DialStyle {
  const [style, set] = useState(readStyle);
  useEffect(() => { listeners.add(set); return () => { listeners.delete(set); }; }, []);
  return style;
}

/** Angle clockwise from twelve; a little over-range at each end, like a real stop pin. */
function angle(v: number, [lo, hi]: [number, number], sweep: number) {
  const span = hi - lo;
  const c = Math.min(Math.max(v, lo - 0.02 * span), hi + 0.02 * span);
  return -sweep / 2 + (sweep * (c - lo)) / span;
}

function Hand({ src, deg, pivot, shadow }: { src: string; deg: number | null; pivot: [number, number]; shadow: string }) {
  if (deg == null) return null;
  // The shadow sits on a wrapper that does not turn, so it always falls the same way.
  return (
    <div style={{ position: "absolute", inset: 0, filter: `drop-shadow(${shadow})` }}>
      <img src={src} alt="" draggable={false} style={{
        position: "absolute", inset: 0, width: "100%", height: "100%",
        transformOrigin: `${pivot[0] * 100}% ${pivot[1] * 100}%`,
        transform: `rotate(${deg}deg)`,
        transition: "transform 1.6s cubic-bezier(0.3, 1.25, 0.5, 1)",
      }} />
    </div>
  );
}

export function DialGauge({ gauge, main, tell, sub, size = 220, title }: {
  gauge: string;
  main: number | null | undefined;
  tell?: number | null;
  sub?: number | null;
  size?: number;
  title?: string;
}) {
  const style = useDialStyle();
  const [spec, setSpec] = useState<GaugeSpec | null>(null);
  useEffect(() => { loadSpecs().then((all) => setSpec(all[gauge] ?? null)).catch(() => {}); }, [gauge]);

  const dir = `${ASSETS}${gauge}_small/${style}/`;
  const centre: [number, number] = [0.5, 0.5];
  const k = size / 220;
  const next = STYLES[(STYLES.indexOf(style) + 1) % STYLES.length];
  return (
    <div
      role="img"
      aria-label={title ?? gauge}
      title={`Dial: ${style}. Click for ${next}.`}
      onClick={() => setStyle(next)}
      style={{ position: "relative", width: size, height: size, margin: "0 auto", cursor: "pointer", userSelect: "none" }}
    >
      <img src={`${dir}base.png`} alt="" draggable={false}
           style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
      {spec && <>
        <Hand src={`${dir}sub.png`} pivot={spec.sub_pivot} shadow={`${0.6 * k}px ${0.9 * k}px ${0.8 * k}px rgba(0,0,0,0.45)`}
              deg={sub != null ? angle(sub, spec.sub_range, spec.sub_sweep) : null} />
        <Hand src={`${dir}tell.png`} pivot={centre} shadow={`${0.9 * k}px ${1.4 * k}px ${1.2 * k}px rgba(0,0,0,0.45)`}
              deg={tell != null ? angle(tell, spec.range, spec.sweep) : null} />
        <Hand src={`${dir}main.png`} pivot={centre} shadow={`${1.3 * k}px ${2.0 * k}px ${1.6 * k}px rgba(0,0,0,0.5)`}
              deg={angle(main ?? spec.range[0], spec.range, spec.sweep)} />
      </>}
    </div>
  );
}
