use futures_util::{SinkExt, StreamExt};
use serde_json::json;
use std::env;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Mutex;
use std::time::Duration;
use tauri::menu::{Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Emitter, Manager};
use tokio_tungstenite::{connect_async, tungstenite::protocol::Message};

const MPH_TO_KT: f64 = 0.868_976_241_900_647_9;

/// If the socket is alive but the station has sent no DATA for this long, the
/// connection is a zombie: it will never error, so the outer reconnect loop
/// would wait forever. Ambient pushes roughly once a minute, so ten minutes of
/// silence means something is wrong, not quiet weather. This is the failure
/// that produced two multi-week holes in the archive.
const DATA_STALL_SECS: u64 = 600;

/// Set only by the tray's Quit item. Everything else that looks like an exit —
/// notably closing the dashboard window — must NOT stop the recorder.
static QUITTING: AtomicBool = AtomicBool::new(false);

/// What the tray tooltip reports. Deliberately small and lock-light: the
/// websocket task writes it, a timer task reads it.
struct LiveState {
    last_data_epoch: Option<i64>,
    /// Last reading actually SAVED to the Archive. Distinct from arrival: on
    /// 2026-09-22 nothing could tell "receiving" from "recording".
    last_write_epoch: Option<i64>,
    /// Consecutive failed Archive writes; 0 when healthy.
    write_failures: u32,
    tempf: Option<f64>,
    humidity: Option<f64>,
    wind_mph: Option<f64>,
    recorded: u64,
    connected: bool,
}

static LIVE: Mutex<LiveState> = Mutex::new(LiveState {
    last_data_epoch: None,
    last_write_epoch: None,
    write_failures: 0,
    tempf: None,
    humidity: None,
    wind_mph: None,
    recorded: 0,
    connected: false,
});

/// Windows tray tooltips are capped at **64 UTF-16 code units** including the
/// null terminator (`NOTIFYICONDATA.szTip`), and the shell truncates silently
/// rather than complaining. The first version of this ran to 93 characters and
/// lost its last line mid-word. Everything below is written to fit 63, and
/// `clamp_tip` enforces it so a long value can never quietly eat a line again.
const TIP_MAX: usize = 63;

/// Consecutive failed Archive writes before the Recorder reopens its
/// connection. Readings arrive ~1/min, so this is ~5 minutes of trouble.
const REOPEN_AFTER: u32 = 5;

fn clamp_tip(s: String) -> String {
    // Count UTF-16 units, which is what the shell counts — '°' and '⚠' are one
    // unit each but two and three UTF-8 bytes, so byte length would mislead.
    if s.encode_utf16().count() <= TIP_MAX {
        return s;
    }
    let mut out = String::new();
    let mut n = 0usize;
    for ch in s.chars() {
        let w = ch.len_utf16();
        if n + w > TIP_MAX - 1 {
            break;
        }
        out.push(ch);
        n += w;
    }
    out.push('…');
    out
}

fn tooltip_text() -> String {
    let st = match LIVE.lock() {
        Ok(g) => g,
        Err(p) => p.into_inner(),
    };

    // Line 1: the conditions, compactly. No units spelled out — the numbers
    // and suffixes carry it, and every character is contended.
    let mut line1 = String::from("SoledadWX");
    if let Some(t) = st.tempf {
        line1.push_str(&format!(" {:.1}°F", t));
    }
    if let Some(h) = st.humidity {
        line1.push_str(&format!(" {:.0}%", h));
    }
    if let Some(w) = st.wind_mph {
        line1.push_str(&format!(" {:.1}kt", w * MPH_TO_KT));
    }

    // Line 2: the line that actually matters — proof the archive is being fed.
    // "running" and "recording" are different things, and this is the only
    // place the difference is visible without opening anything.
    // Ages are measured from the last SAVED reading, not the last one
    // received: the tray is what Michael actually checks, so it must report
    // recording. "Running" and "recording" are different things.
    let age_of = |ts: i64| -> (String, i64) {
        let age = (chrono::Utc::now().timestamp() - ts).max(0);
        let s = if age < 90 {
            format!("{}s", age)
        } else if age < 5400 {
            format!("{}m", age / 60)
        } else if age < 172_800 {
            format!("{:.1}h", age as f64 / 3600.0)
        } else {
            format!("{}d", age / 86_400)
        };
        (s, age)
    };
    let line2 = if st.write_failures > 0 {
        // Data is arriving but not landing. Say so plainly.
        match st.last_write_epoch {
            Some(ts) => format!("NOT SAVING ⚠ {}× · last {}", st.write_failures, age_of(ts).0),
            None => format!("NOT SAVING ⚠ {}×", st.write_failures),
        }
    } else {
        match st.last_write_epoch {
            Some(ts) => {
                let (ago, age) = age_of(ts);
                let warn = if age > DATA_STALL_SECS as i64 { " ⚠" } else { "" };
                format!("Saved {} ago{} · {} rec", ago, warn, st.recorded)
            }
            None => String::from(if st.connected {
                "Connected — no reading yet"
            } else {
                "NOT CONNECTED ⚠"
            }),
        }
    };

    clamp_tip(format!("{}
{}", line1, line2))
}

/// Build the dashboard window on demand, or focus it if it already exists.
///
/// `tauri.conf.json` declares NO windows on purpose (the JSON schema forbids
/// comments, so the reason lives here): the app starts as a tray-resident
/// recorder with no webview at all — about 20 MB — and the ~490 MB of
/// WebView2 processes measured on 2026-09-21 are only paid while someone is
/// actually looking at the dashboard.
///
/// The window is genuinely destroyed when closed rather than hidden, so the
/// WebView2 processes (~490 MB, measured) exist only while the dashboard is
/// open. The recorder runs in its own task and is untouched either way.
fn open_dashboard(app: &AppHandle) {
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.unminimize();
        let _ = w.show();
        let _ = w.set_focus();
        return;
    }
    match tauri::WebviewWindowBuilder::new(app, "main", tauri::WebviewUrl::App("index.html".into()))
        .title("SoledadWX")
        .inner_size(1800.0, 1150.0)
        .maximized(true)
        .build()
    {
        Ok(_) => println!("Dashboard window opened."),
        Err(e) => println!("Could not open dashboard: {:?}", e),
    }
}

pub mod db;
pub mod forecast;
pub mod models;
use models::AmbientReading;

/// Run Archive work on a blocking worker thread.
///
/// A plain sync `#[tauri::command] fn` runs on the MAIN thread — the same one
/// that pumps the tray icon — so one slow query can freeze the whole Monitor,
/// and Windows kills it as hung (2026-09-22 10:26, during a 2.1M-row import).
/// Every Archive-touching command goes through here instead.
async fn off_main<T, F>(f: F) -> Result<T, String>
where
    F: FnOnce() -> Result<T, String> + Send + 'static,
    T: Send + 'static,
{
    tauri::async_runtime::spawn_blocking(f)
        .await
        .map_err(|e| format!("worker failed: {e}"))?
}

#[tauri::command]
fn greet(name: &str) -> String {
    format!("Hello, {}! You've been greeted from Rust!", name)
}

#[tauri::command]
async fn db_status() -> Result<db::DbStatus, String> {
    off_main(|| db::status().map_err(|e| e.to_string())).await
}

#[tauri::command]
async fn series_window(
    metric: String,
    start_ts: i64,
    end_ts: i64,
    max_points: i64,
) -> Result<Vec<db::SeriesPoint>, String> {
    off_main(move || db::series_window(&metric, start_ts, end_ts, max_points)).await
}

#[tauri::command]
async fn query_series(metric: String, start: String, end: String) -> Result<Vec<db::SeriesPoint>, String> {
    off_main(move || db::series_daily(&metric, &start, &end)).await
}

#[tauri::command]
async fn range_stats(metric: String, start: String, end: String) -> Result<db::RangeStats, String> {
    off_main(move || db::range_stats(&metric, &start, &end)).await
}

#[tauri::command]
async fn console_stats() -> Result<db::ConsoleStats, String> {
    off_main(|| db::console_stats().map_err(|e| e.to_string())).await
}

#[tauri::command]
async fn wind_rose(hours: i64) -> Result<db::WindRose, String> {
    off_main(move || db::wind_rose(hours).map_err(|e| e.to_string())).await
}

#[tauri::command]
async fn series_hours(metric: String, hours: i64) -> Result<Vec<db::SeriesPoint>, String> {
    off_main(move || db::series_hours(&metric, hours)).await
}

#[tauri::command]
async fn records() -> Result<Vec<db::RecordCategory>, String> {
    off_main(|| db::records().map_err(|e| e.to_string())).await
}

#[tauri::command]
async fn extremes() -> Result<db::ExtremesReport, String> {
    off_main(db::extremes).await
}

#[tauri::command]
async fn synopsis(start: String, end: String) -> Result<db::Synopsis, String> {
    off_main(move || db::synopsis(&start, &end)).await
}

#[tauri::command]
async fn forecast_page() -> Result<forecast::ForecastPage, String> {
    off_main(forecast::page).await
}

#[tauri::command]
async fn forecast_trend(
    model: String,
    target_date: String,
    statistic: String,
    cut: String,
) -> Result<Vec<forecast::TrendPoint>, String> {
    off_main(move || forecast::trend(&model, &target_date, &statistic, &cut)).await
}

#[tauri::command]
async fn forecast_hourly(run_id: i64) -> Result<forecast::Hourly, String> {
    off_main(move || forecast::hourly(run_id)).await
}

#[tauri::command]
async fn forecast_written_history(
    variable: String,
    start_utc: i64,
    end_utc: i64,
) -> Result<Vec<forecast::WrittenPoint>, String> {
    off_main(move || forecast::written_history(&variable, start_utc, end_utc)).await
}

#[tauri::command]
async fn wettest_days(n: i64) -> Result<Vec<db::DayValue>, String> {
    off_main(move || db::wettest_days(n)).await
}

#[tauri::command]
async fn day_compare() -> Result<db::DayCompare, String> {
    off_main(|| db::day_compare().map_err(|e| e.to_string())).await
}

async fn run_websocket(app_handle: AppHandle, recorder: &mut Option<db::Recorder>) {
    dotenvy::dotenv().ok();
    // Missing keys end this attempt quietly (the caller retries), as backfill
    // does; they used to panic the task.
    let (Ok(api_key), Ok(app_key)) = (env::var("AMBIENT_API_KEY"), env::var("AMBIENT_APP_KEY")) else {
        println!("Ambient keys not set (AMBIENT_API_KEY / AMBIENT_APP_KEY); live feed idle.");
        return;
    };

    let ws_url = format!(
        "wss://rt2.ambientweather.net/?api=1&applicationKey={}&EIO=4&transport=websocket",
        app_key
    );

    // Never print the URL: it carries the application key (Volta's review, 2026-12-20).
    println!("Attempting direct WebSocket connection to Ambient (rt2.ambientweather.net)...");

    match connect_async(&ws_url).await {
        Ok((ws_stream, _response)) => {
            println!("WebSocket Handshake successful!");
            if let Ok(mut g) = LIVE.lock() {
                g.connected = true;
            }
            let (mut write, mut read) = ws_stream.split();

            println!("Sending Socket.IO connect packet (40)...");
            if let Err(e) = write.send(Message::Text("40".into())).await {
                println!("Error sending 40 connect: {}", e);
                return;
            }

            let sub_payload = json!(["subscribe", { "apiKeys": [api_key] }]);
            let sub_msg = format!("42{}", sub_payload);
            println!("Sending subscription packet...");
            
            if let Err(e) = write.send(Message::Text(sub_msg.into())).await {
                println!("Error sending subscription: {}", e);
                return;
            }

            // Listen for incoming packets.
            //
            // Two independent stall guards, because a dead Ambient socket does
            // not error — it simply goes quiet, and the outer reconnect loop
            // never fires. (1) a hard timeout on ANY frame catches a severed
            // socket; (2) `last_data` catches the nastier case where the server
            // keeps answering pings but the station has stopped reporting.
            let mut last_data = std::time::Instant::now();
            loop {
                let next = tokio::time::timeout(
                    Duration::from_secs(DATA_STALL_SECS),
                    read.next(),
                )
                .await;
                let msg = match next {
                    Err(_) => {
                        println!("No frames for {}s — socket is a zombie, reconnecting.", DATA_STALL_SECS);
                        break;
                    }
                    Ok(None) => break,
                    Ok(Some(m)) => m,
                };
                if last_data.elapsed() > Duration::from_secs(DATA_STALL_SECS) {
                    println!(
                        "Socket alive but no station data for {}s — reconnecting.",
                        DATA_STALL_SECS
                    );
                    break;
                }
                match msg {
                    Ok(Message::Text(text)) => {
                        if text == "2" {
                            // println!("Received Ping (2), sending Pong (3)...");
                            let _ = write.send(Message::Text("3".into())).await;
                        } 
                        else if text.starts_with("42") {
                            // The payload is 42["data", { ... }]
                            // Strip the "42" so we have a valid JSON array
                            let json_str = &text[2..];
                            
                            // Parse into a generic JSON Value first
                            if let Ok(parsed) = serde_json::from_str::<serde_json::Value>(json_str) {
                                // The Ambient API sends an array: ["data", { actual_reading }]
                                if parsed.is_array() && parsed[0] == "data" {
                                    // Extract the inner object
                                    let reading_data = &parsed[1];
                                    
                                    // Deserialize exactly into our Rust struct
                                    if let Ok(reading) = serde_json::from_value::<AmbientReading>(reading_data.clone()) {
                                        println!("Successfully parsed weather reading! Temp: {:?}", reading.tempf);

                                        // Persist to the archive. A DB error must
                                        // never take down the live stream: log and
                                        // carry on; INSERT OR IGNORE makes retries
                                        // safe after reconnects. But a failure must
                                        // be VISIBLE (tooltip) and self-healing:
                                        // after REOPEN_AFTER consecutive failures the
                                        // Recorder's connection is discarded and
                                        // reopened — which also rescues a Recorder
                                        // that failed to open at launch.
                                        let saved = match recorder.as_mut() {
                                            Some(rec) => match rec.record(&reading) {
                                                Ok(n) => {
                                                    println!("Recorded {} metrics to archive.", n);
                                                    true
                                                }
                                                Err(e) => {
                                                    println!("Archive write failed: {:?}", e);
                                                    false
                                                }
                                            },
                                            None => false,
                                        };

                                        // Arrival resets the stream Watchdog; saving
                                        // is tracked separately for the tooltip.
                                        last_data = std::time::Instant::now();
                                        let mut reopen = false;
                                        if let Ok(mut g) = LIVE.lock() {
                                            let now = chrono::Utc::now().timestamp();
                                            g.last_data_epoch = Some(now);
                                            g.tempf = reading.tempf;
                                            g.humidity = reading.humidity.map(f64::from);
                                            g.wind_mph = reading.windspeedmph;
                                            if saved {
                                                g.last_write_epoch = Some(now);
                                                g.write_failures = 0;
                                                g.recorded += 1;
                                            } else {
                                                g.write_failures += 1;
                                                reopen = g.write_failures % REOPEN_AFTER == 0;
                                            }
                                        }
                                        if reopen {
                                            println!("{} failed writes in a row — reopening the Recorder.", REOPEN_AFTER);
                                            *recorder = db::Recorder::open().ok();
                                        }

                                        // Emit it over the bridge to React!
                                        if let Err(e) = app_handle.emit("weather-reading", reading) {
                                            println!("Failed to emit to frontend: {:?}", e);
                                        }
                                    } else {
                                        println!("Failed to map JSON to AmbientReading struct.");
                                    }
                                }
                            }
                        }
                    }
                    Ok(_) => {} // Ignore non-text messages
                    Err(e) => {
                        println!("WebSocket read error: {:?}", e);
                        break;
                    }
                }
            }
        }
        Err(e) => {
            println!("Failed to connect: {:?}", e);
        }
    }
    if let Ok(mut g) = LIVE.lock() {
        g.connected = false;
    }
}

fn start_weather_listener(app_handle: AppHandle) {
    tauri::async_runtime::spawn(async move {
        let mut recorder = match db::Recorder::open() {
            Ok(r) => {
                println!("Archive recorder ready at {:?}", db::db_path());
                Some(r)
            }
            Err(e) => {
                println!("Archive recorder unavailable ({:?}) — streaming without persistence.", e);
                None
            }
        };
        loop {
            run_websocket(app_handle.clone(), &mut recorder).await;
            println!("Connection dropped. Reconnecting in 5 seconds...");
            tokio::time::sleep(Duration::from_secs(5)).await;

            // Every dropped connection leaves a hole — a sleep, a network
            // outage, a Watchdog-forced reconnect. Go and look for it now
            // rather than waiting up to half an hour for the timer, because
            // the interesting weather is often exactly what we just missed.
            // Cheap and self-guarding when there is nothing to fill.
            let bf = app_handle.clone();
            tauri::async_runtime::spawn(async move {
                tokio::time::sleep(Duration::from_secs(30)).await;
                db::backfill(bf).await;
            });
        }
    });
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        // MUST be registered first. Once the app autostarts at login it is
        // easy to launch a second copy from a shortcut; both would open the
        // archive and both would subscribe to the Ambient socket. INSERT OR
        // IGNORE keeps the data clean, but two tray icons and two recorders
        // make the next fault much harder to read. A second launch now just
        // opens the dashboard on the instance already running.
        .plugin(tauri_plugin_single_instance::init(|app, _argv, _cwd| {
            open_dashboard(app);
        }))
        .setup(|app| {
            println!("Starting SoledadWX backend...");

            // ---- Tray: the app's actual face. There is no window at startup.
            let open_i = MenuItem::with_id(app, "open", "Open Dashboard", true, None::<&str>)?;
            let sep = PredefinedMenuItem::separator(app)?;
            let quit_i = MenuItem::with_id(app, "quit", "Quit SoledadWX", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&open_i, &sep, &quit_i])?;

            let tray = TrayIconBuilder::with_id("main")
                .icon(app.default_window_icon().unwrap().clone())
                .tooltip("SoledadWX — starting…")
                .menu(&menu)
                // Left click opens the dashboard; the menu is right-click only,
                // which is the Windows convention.
                .show_menu_on_left_click(false)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "open" => open_dashboard(app),
                    "quit" => {
                        // The ONLY path that is allowed to stop the recorder.
                        QUITTING.store(true, Ordering::SeqCst);
                        app.exit(0);
                    }
                    _ => {}
                })
                .on_tray_icon_event(|tray, event| {
                    if let TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        ..
                    } = event
                    {
                        open_dashboard(tray.app_handle());
                    }
                })
                .build(app)?;

            // Refresh the tooltip on a slow timer — the data arrives about once
            // a minute, and the "last reading" age needs to keep ticking even
            // when nothing arrives at all. That is the whole point of it.
            tauri::async_runtime::spawn(async move {
                loop {
                    let _ = tray.set_tooltip(Some(tooltip_text()));
                    tokio::time::sleep(Duration::from_secs(20)).await;
                }
            });

            // Catch the archive up from the cloud for any time the app wasn't
            // running, concurrently with starting the live stream.
            // Backfill on launch, then on a slow timer forever.
            //
            // Running it ONLY at launch was the bug behind the 2026-09-22
            // finding: the Monitor survives sleep, so it never restarts, so
            // the 8.6-hour hole sleep left was never even looked for. It is
            // cheap to repeat — the scan is one indexed window query, and it
            // exits immediately when there is nothing to fill.
            let bf_handle = app.handle().clone();
            tauri::async_runtime::spawn(async move {
                loop {
                    db::backfill(bf_handle.clone()).await;
                    tokio::time::sleep(Duration::from_secs(1800)).await;
                }
            });
            start_weather_listener(app.handle().clone());

            // Keep daily_rollups current without anyone running a script.
            // Cheap because it only touches days the triggers flagged: a
            // recompute is ~6 ms, and a quiet minute marks at most one day.
            // Runs shortly after launch so the backfill's days are picked up,
            // then every few minutes forever.
            tauri::async_runtime::spawn(async move {
                tokio::time::sleep(Duration::from_secs(90)).await;
                loop {
                    match db::refresh_dirty_rollups() {
                        Ok((0, _)) => {}
                        Ok((days, rows)) => {
                            println!("Rollups refreshed: {} day(s), {} rows.", days, rows)
                        }
                        Err(e) => println!("Rollup refresh failed: {}", e),
                    }
                    tokio::time::sleep(Duration::from_secs(300)).await;
                }
            });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            greet, db_status, query_series, series_window, range_stats, console_stats, wind_rose, series_hours,
            records, day_compare, synopsis, extremes, forecast_page, forecast_trend,
            forecast_written_history, forecast_hourly, wettest_days
        ])
        .build(tauri::generate_context!())
        .expect("error while building tauri application")
        .run(|_app, event| {
            // Closing the dashboard destroys the last window, which Tauri would
            // normally treat as "quit". It is not: the recorder is the point of
            // this program and the window is just a viewer. Only the tray's
            // Quit item is allowed through.
            if let tauri::RunEvent::ExitRequested { api, .. } = event {
                if !QUITTING.load(Ordering::SeqCst) {
                    api.prevent_exit();
                }
            }
        });
}








