//! The Micro-forecast page's reads (Phase 2b plan §3.4).
//!
//! Everything here reads `values.db`, which the collector's parser (`parse.py`)
//! builds from the raw forecast record. It is opened read-only, like the
//! Archive's dashboard queries: the app has no write path into the forecasts.
//! `forecasts.db` itself is never opened here (its `meta` table holds the NWS
//! contact).
//!
//! One page shows one run (Meridian, SoledadWX 2076): `forecast_page` picks the
//! newest run complete for every source once, and every model value on the page
//! comes from that run. A value the run lacks stays missing.

use rusqlite::{params, Connection, OpenFlags, OptionalExtension};
use serde::Serialize;
use std::path::PathBuf;

/// The products a run needs, per source, before the page will use it. Alerts
/// are left out, so a failed alerts call never hides a complete forecast run.
/// Must match `NEED` in `parse.py`.
const NEED_NWS: [&str; 3] = ["gridpoint", "forecast", "forecast_hourly"];
const NEED_OPEN_METEO: [&str; 1] = ["models"];

/// The parser version this reader was written against.
const PARSER_VERSION: &str = "p3";

pub fn values_path() -> PathBuf {
    if let Ok(dir) = std::env::var("SOLEDADWX_FORECAST_DIR") {
        return PathBuf::from(dir).join("values.db");
    }
    PathBuf::from(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../data/forecasts/values.db"
    ))
}

fn open() -> Result<Connection, String> {
    let path = values_path();
    if !path.exists() {
        return Err(format!(
            "no forecasts yet: {} not found (the collector builds it each hour)",
            path.display()
        ));
    }
    let conn = Connection::open_with_flags(
        &path,
        OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_NO_MUTEX,
    )
    .map_err(|e| e.to_string())?;
    conn.busy_timeout(std::time::Duration::from_secs(10))
        .map_err(|e| e.to_string())?;
    let version: String = conn
        .query_row(
            "SELECT value FROM meta WHERE key = 'parser_version'",
            [],
            |r| r.get(0),
        )
        .map_err(|e| e.to_string())?;
    if version != PARSER_VERSION {
        return Err(format!(
            "values.db is parser {version}; this app reads {PARSER_VERSION}"
        ));
    }
    Ok(conn)
}

#[derive(Serialize, Debug, Clone, PartialEq)]
pub struct Aggregate {
    pub source: String,
    pub model: String,
    /// "day" (local midnight to midnight) or "night" (18:00 to 06:00, named for the evening).
    pub cut: String,
    pub target_date: String,
    pub statistic: String,
    pub value: f64,
    pub unit: String,
    pub hours_covered: f64,
    pub hours_full: f64,
}

#[derive(Serialize, Debug, Clone)]
pub struct Period {
    pub name: Option<String>,
    pub start_utc: i64,
    pub end_utc: i64,
    pub is_daytime: bool,
    pub temperature: Option<f64>,
    pub pop: Option<f64>,
    pub wind_speed: Option<String>,
    pub wind_direction: Option<String>,
    pub short_forecast: Option<String>,
    pub detailed_forecast: Option<String>,
}

#[derive(Serialize, Debug, Clone)]
pub struct Alert {
    pub event: Option<String>,
    pub headline: Option<String>,
    pub severity: Option<String>,
    pub onset: Option<String>,
    pub ends: Option<String>,
}

#[derive(Serialize, Debug, Clone)]
pub struct Call {
    pub variable: String,
    pub start_utc: i64,
    pub end_utc: i64,
    pub point: Option<f64>,
    pub low: Option<f64>,
    pub high: Option<f64>,
    pub unit: String,
}

#[derive(Serialize, Debug, Clone)]
pub struct Written {
    pub writer: String,
    pub model: Option<String>,
    pub based_on_run: Option<String>,
    pub written_at_utc: i64,
    /// When the collector recorded it: first availability to the page.
    pub received_utc: i64,
    pub summary: String,
    pub text: String,
    pub notes: Option<String>,
    pub calls: Vec<Call>,
}

#[derive(Serialize, Debug)]
pub struct ForecastPage {
    /// The one run every model value on the page comes from; None if no run is complete yet.
    pub run_id: Option<i64>,
    /// When that run's forecasts arrived (the latest receipt among them).
    pub received_utc: Option<i64>,
    /// The newest run with any forecast in it, so the page can say when it is behind.
    pub newest_run_id: Option<i64>,
    pub aggregates: Vec<Aggregate>,
    /// NWS's named periods ("Tonight", "Friday") from the same run.
    pub periods: Vec<Period>,
    /// Alerts in force in the same run (none if that run's alerts call failed).
    pub alerts: Vec<Alert>,
    /// The latest written forecast from each writer.
    pub written: Vec<Written>,
}

#[derive(Serialize, Debug, PartialEq)]
pub struct TrendPoint {
    pub received_utc: i64,
    pub value: f64,
    pub unit: String,
    pub hours_covered: f64,
    pub hours_full: f64,
}

/// Runs complete for one source: `need` products all parsed cleanly.
fn complete_runs_sql(source: &str, need: &[&str]) -> String {
    let list = need
        .iter()
        .map(|p| format!("'{p}'"))
        .collect::<Vec<_>>()
        .join(",");
    format!(
        "SELECT run_id FROM parsed WHERE source = '{source}' AND ok = 1 AND product IN ({list})
         GROUP BY run_id HAVING COUNT(DISTINCT product) = {}",
        need.len()
    )
}

/// The newest run complete for both NWS and Open-Meteo.
pub fn common_run(conn: &Connection) -> Result<Option<i64>, String> {
    let sql = format!(
        "SELECT MAX(run_id) FROM ({}) JOIN ({}) USING (run_id)",
        complete_runs_sql("nws", &NEED_NWS),
        complete_runs_sql("open-meteo", &NEED_OPEN_METEO)
    );
    conn.query_row(&sql, [], |r| r.get::<_, Option<i64>>(0))
        .map_err(|e| e.to_string())
}

fn aggregates_for(conn: &Connection, run_id: i64) -> Result<Vec<Aggregate>, String> {
    let mut stmt = conn
        .prepare(
            "SELECT source, model, cut, target_date, statistic, value, unit, hours_covered, hours_full
             FROM aggregates WHERE run_id = ?1
             ORDER BY source, model, target_date, cut, statistic",
        )
        .map_err(|e| e.to_string())?;
    let rows = stmt
        .query_map(params![run_id], |r| {
            Ok(Aggregate {
                source: r.get(0)?,
                model: r.get(1)?,
                cut: r.get(2)?,
                target_date: r.get(3)?,
                statistic: r.get(4)?,
                value: r.get(5)?,
                unit: r.get(6)?,
                hours_covered: r.get(7)?,
                hours_full: r.get(8)?,
            })
        })
        .map_err(|e| e.to_string())?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| e.to_string())?;
    Ok(rows)
}

fn periods_for(conn: &Connection, run_id: i64) -> Result<Vec<Period>, String> {
    let mut stmt = conn
        .prepare(
            "SELECT name, start_utc, end_utc, is_daytime, temperature, pop, wind_speed,
                    wind_direction, short_forecast, detailed_forecast
             FROM periods WHERE run_id = ?1 AND product = 'forecast' ORDER BY start_utc",
        )
        .map_err(|e| e.to_string())?;
    let rows = stmt
        .query_map(params![run_id], |r| {
            Ok(Period {
                name: r.get(0)?,
                start_utc: r.get(1)?,
                end_utc: r.get(2)?,
                is_daytime: r.get::<_, Option<i64>>(3)?.unwrap_or(0) == 1,
                temperature: r.get(4)?,
                pop: r.get(5)?,
                wind_speed: r.get(6)?,
                wind_direction: r.get(7)?,
                short_forecast: r.get(8)?,
                detailed_forecast: r.get(9)?,
            })
        })
        .map_err(|e| e.to_string())?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| e.to_string())?;
    Ok(rows)
}

fn alerts_for(conn: &Connection, run_id: i64) -> Result<Vec<Alert>, String> {
    let mut stmt = conn
        .prepare(
            "SELECT event, headline, severity, onset, ends FROM alerts
             WHERE run_id = ?1 ORDER BY onset",
        )
        .map_err(|e| e.to_string())?;
    let rows = stmt
        .query_map(params![run_id], |r| {
            Ok(Alert {
                event: r.get(0)?,
                headline: r.get(1)?,
                severity: r.get(2)?,
                onset: r.get(3)?,
                ends: r.get(4)?,
            })
        })
        .map_err(|e| e.to_string())?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| e.to_string())?;
    Ok(rows)
}

fn written_latest(conn: &Connection) -> Result<Vec<Written>, String> {
    let mut stmt = conn
        .prepare(
            "SELECT capture_id, writer, model, based_on_run, written_at_utc, received_utc,
                    summary, text, notes
             FROM written w
             WHERE capture_id = (SELECT capture_id FROM written x WHERE x.writer = w.writer
                                 ORDER BY received_utc DESC, capture_id DESC LIMIT 1)
             ORDER BY writer",
        )
        .map_err(|e| e.to_string())?;
    let heads = stmt
        .query_map([], |r| {
            Ok((
                r.get::<_, i64>(0)?,
                Written {
                    writer: r.get(1)?,
                    model: r.get(2)?,
                    based_on_run: r.get(3)?,
                    written_at_utc: r.get(4)?,
                    received_utc: r.get(5)?,
                    summary: r.get(6)?,
                    text: r.get(7)?,
                    notes: r.get(8)?,
                    calls: Vec::new(),
                },
            ))
        })
        .map_err(|e| e.to_string())?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| e.to_string())?;
    let mut calls = conn
        .prepare(
            "SELECT variable, start_utc, end_utc, point, low, high, unit
             FROM written_calls WHERE capture_id = ?1 ORDER BY n",
        )
        .map_err(|e| e.to_string())?;
    let mut out = Vec::with_capacity(heads.len());
    for (capture_id, mut w) in heads {
        w.calls = calls
            .query_map(params![capture_id], |r| {
                Ok(Call {
                    variable: r.get(0)?,
                    start_utc: r.get(1)?,
                    end_utc: r.get(2)?,
                    point: r.get(3)?,
                    low: r.get(4)?,
                    high: r.get(5)?,
                    unit: r.get(6)?,
                })
            })
            .map_err(|e| e.to_string())?
            .collect::<Result<Vec<_>, _>>()
            .map_err(|e| e.to_string())?;
        out.push(w);
    }
    Ok(out)
}

/// Everything the briefing and the sources tab show, from one run.
pub fn page() -> Result<ForecastPage, String> {
    let conn = open()?;
    let run_id = common_run(&conn)?;
    let newest_run_id: Option<i64> = conn
        .query_row(
            "SELECT MAX(run_id) FROM parsed WHERE source IN ('nws', 'open-meteo')",
            [],
            |r| r.get(0),
        )
        .map_err(|e| e.to_string())?;
    let written = written_latest(&conn)?;
    let Some(run) = run_id else {
        return Ok(ForecastPage {
            run_id: None,
            received_utc: None,
            newest_run_id,
            aggregates: Vec::new(),
            periods: Vec::new(),
            alerts: Vec::new(),
            written,
        });
    };
    let received_utc: Option<i64> = conn
        .query_row(
            "SELECT MAX(received_utc) FROM parsed
             WHERE run_id = ?1 AND ok = 1 AND source IN ('nws', 'open-meteo')",
            params![run],
            |r| r.get(0),
        )
        .optional()
        .map_err(|e| e.to_string())?
        .flatten();
    Ok(ForecastPage {
        run_id: Some(run),
        received_utc,
        newest_run_id,
        aggregates: aggregates_for(&conn, run)?,
        periods: periods_for(&conn, run)?,
        alerts: alerts_for(&conn, run)?,
        written,
    })
}

/// Every capture's value for one target, oldest first, each with its coverage, so
/// the page can keep partial days apart from full ones (Meridian 2076).
pub fn trend(
    model: &str,
    target_date: &str,
    statistic: &str,
    cut: &str,
) -> Result<Vec<TrendPoint>, String> {
    let conn = open()?;
    let mut stmt = conn
        .prepare(
            "SELECT p.received_utc, a.value, a.unit, a.hours_covered, a.hours_full
             FROM aggregates a JOIN parsed p ON p.capture_id = a.capture_id
             WHERE a.model = ?1 AND a.target_date = ?2 AND a.statistic = ?3 AND a.cut = ?4
             ORDER BY p.received_utc",
        )
        .map_err(|e| e.to_string())?;
    let rows = stmt
        .query_map(params![model, target_date, statistic, cut], |r| {
            Ok(TrendPoint {
                received_utc: r.get(0)?,
                value: r.get(1)?,
                unit: r.get(2)?,
                hours_covered: r.get(3)?,
                hours_full: r.get(4)?,
            })
        })
        .map_err(|e| e.to_string())?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| e.to_string())?;
    Ok(rows)
}

/// The hourly quantities the timeline draws: temperature, precipitation and gusts, under
/// each source's own variable name (NWS grid, Open-Meteo).
const TIMELINE_VARIABLES: [&str; 6] = [
    "temperature",
    "temperature_2m",
    "quantitativePrecipitation",
    "precipitation",
    "windGust",
    "wind_gusts_10m",
];

/// One forecast value over its valid interval, in the source's own units. `kind` says how
/// to read it: `point` (an instant), `step` (held over the interval) or `sum` (a total).
#[derive(Serialize, Debug, PartialEq)]
pub struct HourlyValue {
    pub model: String,
    pub variable: String,
    pub kind: String,
    pub start_utc: i64,
    pub end_utc: i64,
    pub value: f64,
    pub unit: String,
}

#[derive(Serialize, Debug)]
pub struct Hourly {
    pub run_id: i64,
    pub values: Vec<HourlyValue>,
}

/// The timeline's hourly values for the run the page already chose (`ForecastPage::run_id`),
/// so the timeline never mixes runs with the rest of the page (Meridian 2076).
pub fn hourly(run_id: i64) -> Result<Hourly, String> {
    let conn = open()?;
    Ok(Hourly {
        run_id,
        values: hourly_for(&conn, run_id)?,
    })
}

fn hourly_for(conn: &Connection, run: i64) -> Result<Vec<HourlyValue>, String> {
    let marks = vec!["?"; TIMELINE_VARIABLES.len()].join(", ");
    let sql = format!(
        "SELECT model, variable, kind, valid_start_utc, valid_end_utc, value, unit
         FROM vals WHERE run_id = ? AND variable IN ({marks})
         ORDER BY model, variable, valid_start_utc"
    );
    let mut stmt = conn.prepare(&sql).map_err(|e| e.to_string())?;
    let args: Vec<&dyn rusqlite::ToSql> = std::iter::once(&run as &dyn rusqlite::ToSql)
        .chain(TIMELINE_VARIABLES.iter().map(|v| v as &dyn rusqlite::ToSql))
        .collect();
    let rows = stmt
        .query_map(args.as_slice(), |r| {
            Ok(HourlyValue {
                model: r.get(0)?,
                variable: r.get(1)?,
                kind: r.get(2)?,
                start_utc: r.get(3)?,
                end_utc: r.get(4)?,
                value: r.get(5)?,
                unit: r.get(6)?,
            })
        })
        .map_err(|e| e.to_string())?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| e.to_string())?;
    Ok(rows)
}

#[derive(Serialize, Debug, PartialEq)]
pub struct WrittenPoint {
    pub writer: String,
    pub received_utc: i64,
    pub point: Option<f64>,
    pub low: Option<f64>,
    pub high: Option<f64>,
    pub unit: String,
}

/// Every written call for exactly this period, oldest first: how each writer's forecast
/// for one target changed. Bounds must match exactly (Meridian 2076).
pub fn written_history(
    variable: &str,
    start_utc: i64,
    end_utc: i64,
) -> Result<Vec<WrittenPoint>, String> {
    written_history_in(&open()?, variable, start_utc, end_utc)
}

fn written_history_in(
    conn: &Connection,
    variable: &str,
    start_utc: i64,
    end_utc: i64,
) -> Result<Vec<WrittenPoint>, String> {
    let mut stmt = conn
        .prepare(
            "SELECT w.writer, w.received_utc, c.point, c.low, c.high, c.unit
             FROM written_calls c JOIN written w ON w.capture_id = c.capture_id
             WHERE c.variable = ?1 AND c.start_utc = ?2 AND c.end_utc = ?3
             ORDER BY w.received_utc, w.capture_id",
        )
        .map_err(|e| e.to_string())?;
    let rows = stmt
        .query_map(params![variable, start_utc, end_utc], |r| {
            Ok(WrittenPoint {
                writer: r.get(0)?,
                received_utc: r.get(1)?,
                point: r.get(2)?,
                low: r.get(3)?,
                high: r.get(4)?,
                unit: r.get(5)?,
            })
        })
        .map_err(|e| e.to_string())?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| e.to_string())?;
    Ok(rows)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn store() -> Connection {
        let c = Connection::open_in_memory().unwrap();
        c.execute_batch(
            "CREATE TABLE parsed (capture_id INTEGER PRIMARY KEY, run_id INTEGER, slot_utc INTEGER,
                received_utc INTEGER, source TEXT, product TEXT, ok INTEGER, rows INTEGER, error TEXT);",
        )
        .unwrap();
        c
    }

    fn add(c: &Connection, run: i64, source: &str, product: &str, ok: i64) {
        c.execute(
            "INSERT INTO parsed (run_id, slot_utc, received_utc, source, product, ok, rows)
             VALUES (?1, 0, 0, ?2, ?3, ?4, 1)",
            params![run, source, product, ok],
        )
        .unwrap();
    }

    fn full(c: &Connection, run: i64) {
        for p in NEED_NWS {
            add(c, run, "nws", p, 1);
        }
        add(c, run, "open-meteo", "models", 1);
    }

    #[test]
    fn common_run_is_the_newest_complete_for_both_sources() {
        let c = store();
        full(&c, 1);
        full(&c, 2);
        // run 3: models only (Meridian's case); run 4: NWS grid failed
        add(&c, 3, "open-meteo", "models", 1);
        full(&c, 4);
        c.execute(
            "UPDATE parsed SET ok = 0 WHERE run_id = 4 AND product = 'gridpoint'",
            [],
        )
        .unwrap();
        assert_eq!(common_run(&c).unwrap(), Some(2));
    }

    #[test]
    fn alerts_are_not_needed_for_a_complete_run() {
        let c = store();
        full(&c, 7);
        add(&c, 7, "nws", "alerts", 0);
        assert_eq!(common_run(&c).unwrap(), Some(7));
    }

    /// Against the live values.db: `cargo test --lib forecast -- --ignored --nocapture`.
    #[test]
    #[ignore = "reads the live values.db"]
    fn live_page_reads() {
        let p = page().expect("live page");
        let run = p.run_id.expect("a complete run");
        println!(
            "run {run} (newest {:?}), received {:?}: {} aggregates, {} periods, {} alerts, {} written",
            p.newest_run_id,
            p.received_utc,
            p.aggregates.len(),
            p.periods.len(),
            p.alerts.len(),
            p.written.len()
        );
        assert!(p.aggregates.len() > 100);
        let h = written_history("rain", 1_798_790_400, 1_798_876_800).expect("history");
        println!("Fathom's New Year's Day rain calls: {h:?}");
        let t = trend("nws-grid", "2027-01-01", "rain", "day").expect("trend");
        println!("NWS 1 Jan rain: {} points, last {:?}", t.len(), t.last());
        assert!(t.len() > 10);
    }

    #[test]
    fn one_written_forecast_per_writer_even_in_the_same_second() {
        let c = Connection::open_in_memory().unwrap();
        c.execute_batch(
            "CREATE TABLE written (capture_id INTEGER PRIMARY KEY, writer TEXT, model TEXT, based_on_run TEXT,
                written_at_utc INTEGER, received_utc INTEGER, summary TEXT, text TEXT, notes TEXT);
             CREATE TABLE written_calls (capture_id INTEGER, n INTEGER, variable TEXT, start_utc INTEGER,
                end_utc INTEGER, point REAL, low REAL, high REAL, unit TEXT);
             INSERT INTO written VALUES (1, 'arthur', NULL, 'a', 0, 100, 'first', '', NULL);
             INSERT INTO written VALUES (2, 'arthur', NULL, 'a', 0, 100, 'second', '', NULL);
             INSERT INTO written VALUES (3, 'fathom', NULL, '120', 0, 90, 'mine', '', NULL);",
        )
        .unwrap();
        let w = written_latest(&c).unwrap();
        let got: Vec<(&str, &str)> = w
            .iter()
            .map(|x| (x.writer.as_str(), x.summary.as_str()))
            .collect();
        assert_eq!(got, vec![("arthur", "second"), ("fathom", "mine")]);
    }

    #[test]
    fn written_history_keeps_exact_bounds_oldest_first() {
        let c = Connection::open_in_memory().unwrap();
        c.execute_batch(
            "CREATE TABLE written (capture_id INTEGER PRIMARY KEY, writer TEXT, model TEXT, based_on_run TEXT,
                written_at_utc INTEGER, received_utc INTEGER, summary TEXT, text TEXT, notes TEXT);
             CREATE TABLE written_calls (capture_id INTEGER, n INTEGER, variable TEXT, start_utc INTEGER,
                end_utc INTEGER, point REAL, low REAL, high REAL, unit TEXT);
             INSERT INTO written VALUES (1, 'fathom', NULL, '1', 0, 200, '', '', NULL);
             INSERT INTO written VALUES (2, 'fathom', NULL, '1', 0, 100, '', '', NULL);
             INSERT INTO written_calls VALUES (1, 0, 'rain', 10, 20, 2.8, 1.8, 3.8, 'in');
             INSERT INTO written_calls VALUES (2, 0, 'rain', 10, 20, 2.7, 1.8, 3.8, 'in');
             INSERT INTO written_calls VALUES (2, 1, 'rain', 10, 21, 9.9, NULL, NULL, 'in');
             INSERT INTO written_calls VALUES (2, 2, 'gust_max', 10, 20, 40.0, NULL, NULL, 'mph');",
        )
        .unwrap();
        let h = written_history_in(&c, "rain", 10, 20).unwrap();
        let got: Vec<(i64, Option<f64>)> = h.iter().map(|p| (p.received_utc, p.point)).collect();
        assert_eq!(got, vec![(100, Some(2.7)), (200, Some(2.8))]);
    }

    #[test]
    fn hourly_keeps_one_run_and_the_timeline_variables() {
        let c = Connection::open_in_memory().unwrap();
        c.execute_batch(
            "CREATE TABLE vals (capture_id INTEGER, run_id INTEGER, source TEXT, model TEXT, variable TEXT,
                kind TEXT, valid_start_utc INTEGER, valid_end_utc INTEGER, value REAL, unit TEXT);
             INSERT INTO vals VALUES (1, 7, 'open-meteo', 'gfs', 'temperature_2m', 'point', 20, 20, 15.0, '°C');
             INSERT INTO vals VALUES (1, 7, 'open-meteo', 'gfs', 'temperature_2m', 'point', 10, 10, 14.0, '°C');
             INSERT INTO vals VALUES (1, 7, 'open-meteo', 'gfs', 'cloud_cover', 'point', 10, 10, 90.0, '%');
             INSERT INTO vals VALUES (2, 6, 'open-meteo', 'gfs', 'temperature_2m', 'point', 10, 10, 99.0, '°C');
             INSERT INTO vals VALUES (3, 7, 'nws', 'nws-grid', 'quantitativePrecipitation', 'sum', 0, 21600, 2.5, 'wmoUnit:mm');",
        )
        .unwrap();
        let h = hourly_for(&c, 7).unwrap();
        let got: Vec<(&str, &str, i64, f64)> = h
            .iter()
            .map(|v| (v.model.as_str(), v.variable.as_str(), v.start_utc, v.value))
            .collect();
        assert_eq!(
            got,
            vec![
                ("gfs", "temperature_2m", 10, 14.0),
                ("gfs", "temperature_2m", 20, 15.0),
                ("nws-grid", "quantitativePrecipitation", 0, 2.5),
            ]
        );
    }

    #[test]
    fn no_complete_run_is_none() {
        let c = store();
        add(&c, 1, "open-meteo", "models", 1);
        assert_eq!(common_run(&c).unwrap(), None);
    }
}
