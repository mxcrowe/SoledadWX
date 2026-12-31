"""Phase 2b §4: the checks before any parsed number is trusted.

    python -I -m unittest discover -s Dashboard/Forecast/collector/tests -v

Reads the live forecasts.db read-only (through the parser's guarded connection,
except one test that reads the contact to prove it is absent, and never prints
it). Writes only temporary values.db files, deleted afterwards. No network.

The pinned numbers are from the 30 Dec 07:00 PST capture (slot 15:00 UTC),
named by Volta (SWX 2068) and re-run by Fathom on 31 Dec.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import parse as P  # noqa: E402

PIN_SLOT = int(datetime(2026, 12, 30, 15, tzinfo=timezone.utc).timestamp())   # 07:00 PST
MM = 25.4


def utc(*a) -> int:
    return int(datetime(*a, tzinfo=timezone.utc).timestamp())


def differences(a: Path, b: Path) -> dict:
    """Rows in one store and not the other, per table, counted in SQL (both directions).

    parsed.rows is left out: it records what was written at parse time, which
    legitimately differs when a capture was inside the 7-day window then.
    """
    v = sqlite3.connect(P.collect.sqlite_uri(a, "ro"), uri=True)
    v.execute("attach database ? as other", (b.as_posix(),))
    cols = {"parsed": "capture_id, run_id, slot_utc, received_utc, source, product, ok, error"}
    out = {}
    for t in ("parsed", "vals", "aggregates", "periods", "alerts"):
        c = cols.get(t, "*")
        n1 = v.execute(f"select count(*) from (select {c} from main.{t} except select {c} from other.{t})").fetchone()[0]
        n2 = v.execute(f"select count(*) from (select {c} from other.{t} except select {c} from main.{t})").fetchone()[0]
        if n1 or n2:
            out[t] = (n1, n2)
    v.close()
    return out


class Store(unittest.TestCase):
    """Built once: a full rebuild, and the same record parsed incrementally in two halves."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.full, cls.inc = d / "full.db", d / "inc.db"
        P.rebuild(values_path=cls.full, quiet=True)
        src = P.open_source()
        ids = [r[0] for r in src.execute("select id from captures where ok = 1 order by id")]
        cls.pin = dict(src.execute("select product, id from captures where slot_utc = ? and ok = 1", (PIN_SLOT,)))
        src.close()
        cls.first_half = P.update(values_path=cls.inc, max_capture_id=ids[len(ids) // 2], quiet=True)
        cls.second_half = P.update(values_path=cls.inc, quiet=True)
        cls.again = P.update(values_path=cls.inc, quiet=True)
        cls.v = sqlite3.connect(P.collect.sqlite_uri(cls.full, "ro"), uri=True)

    @classmethod
    def tearDownClass(cls):
        cls.v.close()
        cls.tmp.cleanup()

    def agg(self, product, model, day, stat, cut="day"):
        return self.v.execute("""select value, hours_covered, hours_full from aggregates
                                 where capture_id = ? and model = ? and target_date = ? and statistic = ? and cut = ?""",
                              (self.pin[product], model, day, stat, cut)).fetchone()

    # §4.2 the full day reproduces (hour-ending), and the series is named
    # The stored millimetres are pinned, not just the rounded inches (Volta 2072).
    def test_full_day_reproduces(self):
        for model, mm, inches in (("ecmwf_ifs025", 75.1, 2.96), ("ncep_nbm_conus", 63.6, 2.50),
                                  ("ncep_gfs_global", 54.3, 2.14), ("ecmwf_ifs", 69.2, 2.72)):
            value, cov, full = self.agg("models", model, "2027-01-01", "rain")
            self.assertAlmostEqual(value, mm, places=6, msg=model)
            self.assertEqual(round(value / MM, 2), inches, model)
            self.assertEqual((cov, full), (24, 24), model)

    # §4.3 partial is partial
    def test_partial_day_is_partial(self):
        for model, mm, inches in (("ecmwf_ifs025", 28.2, 1.11), ("ncep_gfs_global", 10.5, 0.41),
                                  ("ncep_nbm_conus", 17.0, 0.67)):
            value, cov, full = self.agg("models", model, "2027-01-02", "rain")
            self.assertAlmostEqual(value, mm, places=6, msg=model)
            self.assertEqual(round(value / MM, 2), inches, model)
            self.assertEqual((cov, full), (15, 24), model)

    # §4.4 the NWS split, on the record
    def test_nws_split_on_record(self):
        value, cov, full = self.agg("gridpoint", "nws-grid", "2027-01-01", "rain")
        self.assertAlmostEqual(value, 71.882, places=6)
        self.assertEqual(round(value / MM, 2), 2.83)
        self.assertEqual((cov, full), (24, 24))

    # §4.6 idempotent: twice is the same, and rebuild equals incremental
    def test_parsing_again_reads_nothing(self):
        self.assertEqual(self.again["captures_read"], 0)

    def test_rebuild_equals_incremental(self):
        self.assertGreater(self.first_half["captures_read"], 0)
        self.assertGreater(self.second_half["pruned"], 0, "the first half's early hourly rows should age out")
        self.assertEqual(differences(self.full, self.inc), {})

    def test_no_parse_errors(self):
        self.assertEqual(self.v.execute("select capture_id, error from parsed where ok = 0").fetchall(), [])

    # §4.7 no value without its capture
    def test_every_row_has_its_capture(self):
        src = P.open_source()
        caps = {r[0] for r in src.execute("select id from captures where ok = 1")}
        src.close()
        for t in ("parsed", "vals", "aggregates", "periods", "alerts"):
            ids = {r[0] for r in self.v.execute(f"select distinct capture_id from {t}")}
            self.assertLessEqual(ids, caps, t)

    def test_hourly_rows_only_for_the_last_week(self):
        newest = self.v.execute("select max(slot_utc) from parsed").fetchone()[0]
        oldest_kept = self.v.execute("select min(p.slot_utc) from vals v join parsed p using (capture_id)").fetchone()[0]
        self.assertGreater(oldest_kept, newest - P.HOURLY_KEEP)

    # §4.8 no contact anywhere
    def test_meta_is_refused(self):
        src = P.open_source()
        with self.assertRaises(sqlite3.DatabaseError):
            src.execute("select value from meta").fetchall()
        src.close()

    def test_contact_absent_from_values(self):
        raw = sqlite3.connect(P.collect.sqlite_uri(P.SOURCE_DB, "ro"), uri=True)
        contact = raw.execute("select value from meta where key = 'contact'").fetchone()[0].encode()
        raw.close()
        self.assertTrue(contact)
        for f in self.full.parent.glob("full.db*"):
            # assertFalse, not assertNotIn, so a failure can never print the contact (Volta 2072)
            self.assertFalse(contact in f.read_bytes(), f"contact found in {f.name}")


class Conventions(unittest.TestCase):
    """Synthetic cases: the hour convention, the split, and the clock changes."""

    @staticmethod
    def om_body(start: int, hours: int, series: dict) -> dict:
        times = [datetime.fromtimestamp(start + 3600 * i, timezone.utc).strftime("%Y-%m-%dT%H:%M")
                 for i in range(hours)]
        return {"utc_offset_seconds": 0, "hourly": {"time": times, **series}, "hourly_units": {}}

    def aggs(self, rows):
        return {(m, cut, d, s): (v, cov, full) for m, cut, d, s, v, _u, cov, full in P.aggregate_rows(rows)}

    # §2.4: which Open-Meteo variables are hour-ending (docs, read 31 Dec)
    def test_open_meteo_kinds(self):
        t = utc(2027, 1, 15, 8)                                   # local midnight, 15 Jan
        body = self.om_body(t, 1, {f"{v}_ncep_nbm_conus": [1.0] for v in
                                   ("temperature_2m", "precipitation", "precipitation_probability", "wind_gusts_10m")})
        got = {r[1]: (r[2], r[3], r[4]) for r in P.om_rows(body)}
        self.assertEqual(got["temperature_2m"], ("point", t, t))
        self.assertEqual(got["precipitation"], ("sum", t - 3600, t))
        self.assertEqual(got["precipitation_probability"], ("prob", t - 3600, t))
        self.assertEqual(got["wind_gusts_10m"], ("max", t - 3600, t))

    def test_midnight_rain_belongs_to_the_day_before(self):
        t = utc(2027, 1, 15, 8)                                   # 00:00 PST on 15 Jan
        body = self.om_body(t, 1, {"precipitation_ncep_nbm_conus": [1.0], "temperature_2m_ncep_nbm_conus": [5.0]})
        a = self.aggs(P.om_rows(body))
        self.assertIn(("ncep_nbm_conus", "day", "2027-01-14", "rain"), a)
        self.assertNotIn(("ncep_nbm_conus", "day", "2027-01-15", "rain"), a)
        self.assertIn(("ncep_nbm_conus", "day", "2027-01-15", "temp_max"), a)
        self.assertNotIn(("ncep_nbm_conus", "day", "2027-01-14", "temp_max"), a)

    def test_model_names_do_not_collide(self):
        body = self.om_body(utc(2027, 1, 15), 1, {"temperature_2m_ecmwf_ifs025": [1.0], "temperature_2m_ecmwf_ifs": [2.0]})
        self.assertEqual({(r[0], r[5]) for r in P.om_rows(body)}, {("ecmwf_ifs025", 1.0), ("ecmwf_ifs", 2.0)})

    # §4.4 the split: by elapsed UTC hours, conserved, probabilities never split
    def block(self, start, hours, value=6.0, field="quantitativePrecipitation", kind="sum"):
        return [("nws-grid", field, kind, start, start + hours * 3600, value, "wmoUnit:mm")]

    def rain(self, rows):
        return {d: round(v, 9) for (m, cut, d, s), (v, c, f) in self.aggs(rows).items() if s == "rain" and cut == "day"}

    def test_split_pst(self):
        self.assertEqual(self.rain(self.block(utc(2027, 1, 15, 6), 6)), {"2027-01-14": 2.0, "2027-01-15": 4.0})

    def test_split_pdt(self):
        self.assertEqual(self.rain(self.block(utc(2027, 6, 15, 6), 6)), {"2027-06-14": 1.0, "2027-06-15": 5.0})

    def test_split_across_spring_forward(self):
        # 14 Mar 2027 is [08:00Z, 07:00Z next day), 23 h; the block runs 04:00-10:00Z on 15 Mar.
        self.assertEqual(self.rain(self.block(utc(2027, 3, 15, 4), 6)), {"2027-03-14": 3.0, "2027-03-15": 3.0})

    def test_split_conserves(self):
        rows = self.block(utc(2027, 1, 15, 6), 12, 7.7) + self.block(utc(2027, 1, 15, 18), 30, 1.778)
        self.assertAlmostEqual(sum(self.rain(rows).values()), 7.7 + 1.778, places=9)

    def test_probability_is_not_split(self):
        rows = self.block(utc(2027, 1, 15, 2), 12, 40.0, "probabilityOfPrecipitation", "prob")
        a = self.aggs(rows)
        self.assertEqual(a[("nws-grid", "day", "2027-01-14", "pop_max")][0], 40.0)
        self.assertEqual(a[("nws-grid", "day", "2027-01-15", "pop_max")][0], 40.0)

    def test_step_counts_in_each_day_it_overlaps(self):
        a = self.aggs(self.block(utc(2027, 1, 15, 4), 8, 12.0, "temperature", "step"))
        self.assertEqual(a[("nws-grid", "day", "2027-01-14", "temp_max")], (12.0, 4.0, 24.0))
        self.assertEqual(a[("nws-grid", "day", "2027-01-15", "temp_max")], (12.0, 4.0, 24.0))

    def test_official_windows_from_the_record(self):
        # A truncated first min period (04:00-10:00) belongs to the night before; tonight's starts 19:00.
        rows = [("nws-grid", "minTemperature", "official", utc(2027, 1, 15, 12), utc(2027, 1, 15, 18), 8.0, "u"),
                ("nws-grid", "minTemperature", "official", utc(2027, 1, 16, 3), utc(2027, 1, 16, 18), 9.0, "u"),
                ("nws-grid", "maxTemperature", "official", utc(2027, 1, 16, 1), utc(2027, 1, 16, 3), 17.0, "u")]
        a = self.aggs(rows)
        self.assertEqual(a[("nws-grid", "night", "2027-01-14", "temp_min_official")], (8.0, 6.0, 15.0))
        self.assertEqual(a[("nws-grid", "night", "2027-01-15", "temp_min_official")], (9.0, 15.0, 15.0))
        self.assertEqual(a[("nws-grid", "day", "2027-01-15", "temp_max_official")], (17.0, 2.0, 12.0))

    def test_official_min_on_the_spring_forward_morning(self):
        # The night of 13 Mar 2027 has 14 h in NWS's window; a piece from 09:00 PDT belongs to 13 Mar (Lucida 2073).
        d, a, b = P.official_window("minTemperature", utc(2027, 3, 14, 16))     # 09:00 PDT, 14 Mar
        self.assertEqual((d.isoformat(), (b - a) / 3600), ("2027-03-13", 14))

    def test_official_min_on_the_fall_back_morning(self):
        # The night of 6 Nov 2027 has 16 h in NWS's 19:00-10:00 window; a piece from 09:00 PST still belongs to 6 Nov.
        d, a, b = P.official_window("minTemperature", utc(2027, 11, 7, 17))     # 09:00 PST, 7 Nov
        self.assertEqual((d.isoformat(), (b - a) / 3600), ("2027-11-06", 16))

    # §4.5 the clock changes, by actual hours
    def test_window_lengths(self):
        h = lambda w: (w[1] - w[0]) / 3600
        self.assertEqual(h(P.day_window(date(2027, 3, 14))), 23)
        self.assertEqual(h(P.day_window(date(2027, 11, 7))), 25)
        self.assertEqual(h(P.day_window(date(2027, 1, 15))), 24)
        self.assertEqual(h(P.night_window(date(2027, 3, 13))), 11)
        self.assertEqual(h(P.night_window(date(2027, 11, 6))), 13)
        self.assertEqual(h(P.night_window(date(2027, 1, 15))), 12)

    def test_full_days_across_the_clock_changes(self):
        for start, day, night, dh, nh in ((utc(2027, 3, 13), "2027-03-14", "2027-03-13", 23, 11),
                                          (utc(2027, 11, 6), "2027-11-07", "2027-11-06", 25, 13)):
            body = self.om_body(start, 72, {"temperature_2m_ncep_nbm_conus": [10.0] * 72})
            a = self.aggs(P.om_rows(body))
            self.assertEqual(a[("ncep_nbm_conus", "day", day, "temp_max")][1:], (dh, dh), day)
            self.assertEqual(a[("ncep_nbm_conus", "night", night, "temp_min")][1:], (nh, nh), night)

    def test_both_autumn_one_oclocks_are_counted(self):
        a, b = P.day_window(date(2027, 11, 7))
        ones = [t for t in range(a, b, 3600) if datetime.fromtimestamp(t, P.TZ).hour == 1]
        self.assertEqual(len(ones), 2)
        body = self.om_body(a, 25, {"temperature_2m_ncep_nbm_conus": [float(i) for i in range(25)]})
        rows = [r for r in P.om_rows(body) if r[3] in ones]
        self.assertEqual(len(rows), 2)

    # §4.1 the hour convention against Open-Meteo's own daily sums (fixture, 31 Dec)
    def test_open_meteo_daily_sums_use_stamps_00_to_23(self):
        """Finding, 31 Dec: Open-Meteo's daily precipitation_sum is the sum of the values
        stamped 00:00-23:00, i.e. [23:00 the day before, 23:00) under its own hour-ending
        definition. So its daily sums cannot confirm our convention; the docs' wording does.
        ecmwf_ifs025's daily sum matches neither (it likely comes from the native 3-hour steps)."""
        f = json.loads((HERE / "fixtures" / "om-daily-sum-2026-12-31.json").read_text(encoding="utf-8"))
        h, d = f["hourly"], f["daily"]
        for m in ("ncep_nbm_conus", "ncep_hrrr_conus", "ncep_rrfs_conus", "ecmwf_ifs", "ncep_gfs_global"):
            for i, day in enumerate(d["time"]):
                daily = d[f"precipitation_sum_{m}"][i]
                if daily is None:
                    continue
                stamps = [v for t, v in zip(h["time"], h[f"precipitation_{m}"]) if t.startswith(day) and v is not None]
                self.assertAlmostEqual(sum(stamps), daily, places=1, msg=f"{m} {day}")



class Behaviour(unittest.TestCase):
    """Retries, pins, the one-run rule, latest, and the reset on a version change (Volta 2072, Lucida 2073)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "values.db"
        P.update(values_path=self.db, quiet=True)

    def tearDown(self):
        self.tmp.cleanup()

    def con(self):
        return sqlite3.connect(self.db)

    def test_a_failed_parse_is_retried(self):
        v = self.con()
        cid = v.execute("select capture_id from parsed where product = 'models' order by capture_id desc").fetchone()[0]
        v.execute("delete from aggregates where capture_id = ?", (cid,))
        v.execute("delete from vals where capture_id = ?", (cid,))
        v.execute("update parsed set ok = 0, rows = 0, error = 'simulated' where capture_id = ?", (cid,))
        v.commit()
        v.close()
        r = P.update(values_path=self.db, quiet=True)
        self.assertEqual((r["captures_read"], r["errors"], r["failing"]), (1, 0, 0))
        v = self.con()
        self.assertEqual(v.execute("select ok, error from parsed where capture_id = ?", (cid,)).fetchone(), (1, None))
        self.assertGreater(v.execute("select count(*) from aggregates where capture_id = ?", (cid,)).fetchone()[0], 0)
        v.close()

    def test_a_pin_keeps_hourly_rows_past_the_window_and_through_a_rebuild(self):
        v = self.con()
        old = v.execute("""select capture_id from parsed where product = 'models'
                           and capture_id not in (select distinct capture_id from vals) order by capture_id""").fetchone()
        v.close()
        self.assertIsNotNone(old, "the record should have a models capture older than 7 days")
        n = P.pin(old[0], "test", values_path=self.db)
        self.assertGreater(n, 1000)                      # captures before 31 Dec hold 4 days, not 10
        P.update(values_path=self.db, quiet=True)
        P.rebuild(values_path=self.db, quiet=True)
        v = self.con()
        self.assertEqual(v.execute("select count(*) from vals where capture_id = ?", old).fetchone()[0], n)
        self.assertEqual(v.execute("select why from pinned where capture_id = ?", old).fetchone()[0], "test")
        v.close()

    def test_pinning_before_parsing_does_not_fail_the_parse(self):
        src = P.open_source()
        newest = src.execute("select max(id) from captures where ok = 1 and product = 'models'").fetchone()[0]
        src.close()
        self.tmp2 = tempfile.TemporaryDirectory()
        db = Path(self.tmp2.name) / "values.db"
        P.update(values_path=db, max_capture_id=newest - 1, quiet=True)   # the record before the newest models
        P.pin(newest, "pinned before it was parsed", values_path=db)
        r = P.update(values_path=db, quiet=True)
        self.assertEqual((r["errors"], r["failing"]), (0, 0))
        self.tmp2.cleanup()

    def test_one_bad_capture_never_blocks_the_rest(self):
        v = self.con()
        bad = v.execute("select capture_id from parsed where product = 'gridpoint' order by capture_id desc").fetchone()[0]
        v.execute("delete from parsed where capture_id >= ?", (bad,))
        v.commit()
        v.close()
        real = P.parse_one

        def flaky(vconn, cap, body, keep_hourly):
            if cap[0] == bad:
                raise OverflowError("simulated: a value no one expected")
            return real(vconn, cap, body, keep_hourly)

        P.parse_one = flaky
        try:
            r = P.update(values_path=self.db, quiet=True)
        finally:
            P.parse_one = real
        self.assertEqual((r["errors"], r["failing"]), (1, 1))
        v = self.con()
        self.assertEqual(v.execute("select count(*) from parsed where capture_id > ? and ok = 1", (bad,)).fetchone()[0],
                         r["captures_read"] - 1)
        self.assertIn("OverflowError", v.execute("select error from parsed where capture_id = ?", (bad,)).fetchone()[0])
        v.close()
        self.assertEqual(P.update(values_path=self.db, quiet=True)["failing"], 0)   # and the retry heals it

    def test_a_hash_in_the_path_is_safe(self):
        d = Path(self.tmp.name) / "a#b"                   # Windows forbids ? in names; # is the real risk
        d.mkdir()
        src = d / "forecasts.db"
        live = sqlite3.connect(P.collect.sqlite_uri(P.SOURCE_DB, "ro"), uri=True)
        copy = sqlite3.connect(src)
        live.backup(copy)
        live.close()
        copy.close()
        r = P.update(source_path=src, values_path=d / "values.db", quiet=True)
        self.assertGreater(r["captures_read"], 0)
        self.assertEqual(r["errors"], 0)

    def test_overlapping_intervals_are_refused(self):
        rows = [("nws-grid", "quantitativePrecipitation", "sum", utc(2027, 1, 15, 0), utc(2027, 1, 15, 2), 2.0, "mm"),
                ("nws-grid", "quantitativePrecipitation", "sum", utc(2027, 1, 15, 1), utc(2027, 1, 15, 3), 2.0, "mm")]
        with self.assertRaises(ValueError):
            P.aggregate_rows(rows)

    def test_one_common_run_per_page(self):
        v = self.con()
        nws, om = P.complete_runs(v, "nws")[0], P.complete_runs(v, "open-meteo")[0]
        self.assertEqual(P.common_run(v), min(nws, om) if nws != om else nws)
        # make the newest NWS run incomplete: the page falls back to the newest run complete for both
        v.execute("update parsed set ok = 0 where run_id = ? and source = 'nws' and product = 'gridpoint'", (nws,))
        both = set(P.complete_runs(v, "nws")) & set(P.complete_runs(v, "open-meteo"))
        self.assertEqual(P.common_run(v), max(both))
        self.assertNotEqual(P.common_run(v), nws)
        self.assertIsNone(P.value_at(v, P.common_run(v), "open-meteo", "ecmwf_ifs025", "rain", "2099-01-01"))
        v.rollback()
        v.close()

    def test_failed_alerts_do_not_hide_a_complete_run(self):
        v = self.con()
        run = P.complete_runs(v, "nws")[0]
        v.execute("update parsed set ok = 0 where run_id = ? and product = 'alerts'", (run,))
        self.assertEqual(P.complete_runs(v, "nws")[0], run)
        v.execute("update parsed set ok = 0 where run_id = ? and product = 'gridpoint'", (run,))
        self.assertNotIn(run, P.complete_runs(v, "nws"))
        v.rollback()
        v.close()

    def test_latest_is_the_newest_complete_run_that_has_the_value(self):
        v = self.con()
        run = P.complete_runs(v, "open-meteo")[0]
        day = v.execute("""select target_date from aggregates where run_id = ? and model = 'ecmwf_ifs025'
                           and statistic = 'rain' and cut = 'day' order by target_date limit 1 offset 2""",
                        (run,)).fetchone()[0]
        got = P.latest(v, "open-meteo", "ecmwf_ifs025", "rain", day)
        self.assertEqual(got[0], run)
        # a target no run reaches
        self.assertIsNone(P.latest(v, "open-meteo", "ecmwf_ifs025", "rain", "2099-01-01"))
        v.close()

    def test_a_version_change_recreates_the_schema(self):
        v = self.con()
        v.execute("drop table pinned")                    # as a store from an older parser
        v.execute("update meta set value = 'p0' where key = 'parser_version'")
        v.commit()
        v.close()
        P.update(values_path=self.db, quiet=True)
        v = self.con()
        self.assertEqual(v.execute("select value from meta where key = 'parser_version'").fetchone()[0], P.PARSER_VERSION)
        self.assertEqual(v.execute("select count(*) from pinned").fetchone()[0], 0)
        self.assertGreater(v.execute("select count(*) from aggregates").fetchone()[0], 0)
        v.close()


if __name__ == "__main__":
    unittest.main()
