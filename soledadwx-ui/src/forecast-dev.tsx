// Stand-alone page for the forecast page (forecast.html, dev server only). It answers
// the page's invoke() calls from a snapshot of the live values, dev/forecast-snapshot.json
// (git-ignored; made by Dashboard/Forecast/collector/dev_snapshot.py), so the page can be
// seen without the Monitor. "On the hill now" shows a made-up reading here.
import { createRoot } from "react-dom/client";
import Forecast from "./Forecast";
import "./App.css";

fetch("/dev/forecast-snapshot.json").then((r) => r.json()).then((snap: Record<string, unknown>) => {
  (window as unknown as { __TAURI_INTERNALS__: unknown }).__TAURI_INTERNALS__ = {
    invoke: async (cmd: string, args: Record<string, unknown> = {}) => {
      if (!(cmd in snap)) throw new Error(`no snapshot for ${cmd}`);
      const keyed = snap[cmd] as Record<string, unknown>;
      if (cmd === "forecast_trend") return keyed[`${args.model}|${args.targetDate}|${args.statistic}|${args.cut}`] ?? [];
      if (cmd === "series_window") return keyed[String(args.metric)] ?? [];
      if (cmd === "forecast_written_history") return keyed[`${args.variable}|${args.startUtc}|${args.endUtc}`] ?? [];
      return snap[cmd];
    },
    transformCallback: () => 0,
  };
  const reading = { dateutc: Date.now(), tempf: 57.4, dailyrainin: 0.11, humidity: 94, baromrelin: 29.88, windgustmph: 12 };
  createRoot(document.getElementById("root")!).render(
    <div className="content" style={{ background: "#121212", color: "#eae8e2", minHeight: "100vh" }}>
      <Forecast reading={reading} />
    </div>,
  );
});
