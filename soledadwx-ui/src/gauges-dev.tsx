// Stand-alone page for the dial gauges (gauges.html, dev server only): made-up
// readings that drift, so the hands can be watched without the Monitor.
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { DialGauge } from "./DialGauge";

function Page() {
  const [t, setT] = useState(0);
  useEffect(() => { const id = setInterval(() => setT((x) => x + 1), 3000); return () => clearInterval(id); }, []);
  const press = 30.02 + 0.09 * Math.sin(t / 3);
  const press3h = 30.02 + 0.09 * Math.sin(t / 3 - 1.2);
  return (
    <div className="row">
      <section className="card"><header>Pressure Gauge</header>
        <DialGauge gauge="barometer" main={press} tell={press3h} sub={press - press3h} />
      </section>
      <section className="card"><header>Wind Speed</header>
        <DialGauge gauge="wind" main={8 + 6 * Math.abs(Math.sin(t / 2))} tell={24} sub={12 + 8 * Math.abs(Math.sin(t / 1.3))} />
      </section>
      <section className="card"><header>Pressure Gauge (no data)</header>
        <DialGauge gauge="barometer" main={null} tell={null} sub={null} />
      </section>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<Page />);
