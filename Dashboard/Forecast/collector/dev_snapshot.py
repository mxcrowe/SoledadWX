"""A snapshot of the forecast page's data, for the dev harness (soledadwx-ui/forecast.html).

    python -I Dashboard/Forecast/collector/dev_snapshot.py

Reads values.db (read-only) the way the app's forecast.rs does, and the Archive's
wettest days the way db.rs does, and writes soledadwx-ui/dev/forecast-snapshot.json
(git-ignored). Dev only: the app never uses it.
"""
import json
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect  # noqa: E402
import parse    # noqa: E402

ROOT = HERE.parents[2]
OUT = ROOT / "soledadwx-ui" / "dev" / "forecast-snapshot.json"


def rows(conn, sql, args=()):
    cur = conn.execute(sql, args)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def main():
    v = sqlite3.connect(collect.sqlite_uri(parse.VALUES_DB, "ro"), uri=True)
    run = parse.common_run(v)
    newest = v.execute("select max(run_id) from parsed where source in ('nws','open-meteo')").fetchone()[0]
    received = v.execute("select max(received_utc) from parsed where run_id = ? and ok = 1 and source in ('nws','open-meteo')",
                         (run,)).fetchone()[0]
    aggs = rows(v, """select source, model, cut, target_date, statistic, value, unit, hours_covered, hours_full
                      from aggregates where run_id = ?""", (run,))
    periods = rows(v, """select name, start_utc, end_utc, is_daytime, temperature, pop, wind_speed, wind_direction,
                         short_forecast, detailed_forecast from periods where run_id = ? and product = 'forecast'
                         order by start_utc""", (run,))
    for p in periods:
        p["is_daytime"] = bool(p["is_daytime"])
    alerts = rows(v, "select event, headline, severity, onset, ends from alerts where run_id = ?", (run,))
    written = rows(v, """select capture_id, writer, model, based_on_run, written_at_utc, received_utc, summary, text, notes
                         from written w where capture_id = (select capture_id from written x where x.writer = w.writer
                                                             order by received_utc desc, capture_id desc limit 1)""")
    for w in written:
        w["calls"] = rows(v, """select variable, start_utc, end_utc, point, low, high, unit from written_calls
                                where capture_id = ? order by n""", (w.pop("capture_id"),))
    # trends for the next five days, keyed as the harness asks for them
    from datetime import date, timedelta
    today = date.today()
    trends, history = {}, {}
    models = [r[0] for r in v.execute("select distinct model from aggregates")]
    for n in range(5):
        d = (today + timedelta(days=n)).isoformat()
        for stat in ("rain", "gust_max"):
            for m in models:
                trends[f"{m}|{d}|{stat}|day"] = [
                    {"received_utc": r[0], "value": r[1], "unit": r[2], "hours_covered": r[3], "hours_full": r[4]}
                    for r in parse.trend(v, m, d, stat, "day")]
        a0, b0 = parse.day_window(today + timedelta(days=n))
        for var in ("rain", "gust_max"):
            history[f"{var}|{a0}|{b0}"] = rows(v, """select w.writer, w.received_utc, c.point, c.low, c.high, c.unit
                from written_calls c join written w on w.capture_id = c.capture_id
                where c.variable = ? and c.start_utc = ? and c.end_utc = ? order by w.received_utc, w.capture_id""",
                (var, a0, b0))
    hourly = {"run_id": run, "values": rows(v, """select model, variable, kind, valid_start_utc as start_utc,
        valid_end_utc as end_utc, value, unit from vals where run_id = ? and variable in
        ('temperature','temperature_2m','quantitativePrecipitation','precipitation','windGust','wind_gusts_10m')
        order by model, variable, valid_start_utc""", (run,))}
    a = sqlite3.connect(collect.sqlite_uri(ROOT / "data" / "soledadwx.db", "ro"), uri=True)
    # the station's last 48 hours in 10-minute buckets (simplified: no source ranking; dev only)
    import time
    since = int(time.time()) - 48 * 3600
    station = {m: rows(a, """select (o.ts_utc / 600) * 600 as t, avg(o.value) as avg, min(o.value) as min,
                              max(o.value) as max, count(*) as n
                              from observations o where o.metric_id = (select id from metrics where name = ?)
                              and o.ts_utc >= ? group by 1 order by 1""", (m, since))
               for m in ("tempf", "windgustmph")}
    wettest = rows(a, """select r.qc_max as value, r.day_local as day from daily_rollups r join metrics m on m.id = r.metric_id
                         where m.name = 'dailyrainin' and r.qc_max is not null and r.day_local < date('now','localtime') order by r.qc_max desc, r.day_local limit 8""")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"forecast_page": {"run_id": run, "received_utc": received, "newest_run_id": newest,
                                                  "aggregates": aggs, "periods": periods, "alerts": alerts,
                                                  "written": written},
                               "wettest_days": wettest, "forecast_trend": trends,
                               "forecast_written_history": history, "forecast_hourly": hourly,
                               "series_window": station}), encoding="utf-8")
    print(f"run {run}: {len(aggs)} aggregates, {len(periods)} periods, {len(written)} written -> {OUT}")


if __name__ == "__main__":
    main()
