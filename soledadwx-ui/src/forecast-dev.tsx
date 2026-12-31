// Stand-alone page for the forecast page (forecast.html, dev server only). It answers
// the page's invoke() calls from a snapshot of the live values, dev/forecast-snapshot.json
// (git-ignored; made by Dashboard/Forecast/collector/dev_snapshot.py), so the page can be
// seen without the Monitor.
import { createRoot } from "react-dom/client";
import Forecast from "./Forecast";
import "./App.css";

const snap = await fetch("/dev/forecast-snapshot.json").then((r) => r.json());
(window as unknown as { __TAURI_INTERNALS__: unknown }).__TAURI_INTERNALS__ = {
  invoke: async (cmd: string) => {
    if (!(cmd in snap)) throw new Error(`no snapshot for ${cmd}`);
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
