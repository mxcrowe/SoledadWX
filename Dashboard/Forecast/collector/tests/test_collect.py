"""Breadboard-4: the collector's four fixes (Volta SWX 1870, 2068), checked offline.

    python -I -m unittest discover -s Dashboard/Forecast/collector/tests -v

Each test points the collector at a temporary store and replaces its fetch, so
nothing here touches the live forecasts.db or the network. The live store is
read only for real stored bodies (read-only, through the parser's guarded
connection, which refuses the meta table).
"""

from __future__ import annotations

import contextlib
import gzip
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import collect as C  # noqa: E402
import parse as P  # noqa: E402

LIVE = C.STORE
GRID = {"forecast": "u1", "forecastHourly": "u2", "forecastGridData": "u3", "office": "SGX"}


def fake_fetch(points_ok: bool, calls: list):
    def fetch(url, ua, accept):
        calls.append((url, ua))
        if "/points/" in url:
            if not points_ok:
                return C.Fetched(503, None, "http 503")
            body = {"properties": {"forecast": "u1", "forecastHourly": "u2", "forecastGridData": "u3", "gridId": "SGX"}}
            return C.Fetched(200, json.dumps(body).encode(), None)
        body = {"issuanceTime": "2026-12-31T10:00:00Z"} if "AFD" in url else {"hourly": {}}
        return C.Fetched(200, json.dumps(body).encode(), None)
    return fetch


class Collector(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = (C.STORE, C.STORE_DIR, C.fetch)
        C.STORE_DIR = Path(self.tmp.name)
        C.STORE = C.STORE_DIR / "forecasts.db"
        self.assertNotEqual(C.STORE.resolve(), LIVE.resolve())
        c = sqlite3.connect(C.STORE)
        c.executescript(C.SCHEMA)
        c.execute("insert into meta values ('contact', 'test@example.invalid')")
        c.commit()
        c.close()
        self.calls = []

    def tearDown(self):
        C.STORE, C.STORE_DIR, C.fetch = self.saved
        self.tmp.cleanup()

    def conn(self):
        return sqlite3.connect(C.STORE)

    # fixes 1 and 2, on real stored bodies
    def test_issued_from_real_bodies(self):
        src = P.open_source(LIVE)

        def last(product):
            gz = src.execute("""select b.gz from captures c join bodies b on b.sha256 = c.body_sha256
                                where c.product = ? and c.ok = 1 order by c.slot_utc desc limit 1""",
                             (product,)).fetchone()[0]
            return gzip.decompress(gz)

        self.assertTrue(C.issued_time("nws", "afd", last("afd")))
        om = C.issued_time("open-meteo", "models", last("models"))
        self.assertIsNone(om)
        self.assertEqual(C.issued_kind("open-meteo", om), "receipt only")
        for p in ("forecast", "gridpoint"):
            self.assertEqual(C.issued_kind("nws", C.issued_time("nws", p, last(p))), "source", p)
        src.close()

    def test_migration_adds_issued_kind_and_keeps_rows(self):
        old_schema = "\n".join(line for line in C.SCHEMA.splitlines() if "issued_kind" not in line)
        self.assertNotIn("issued_kind", old_schema)
        C.STORE.unlink()
        c = sqlite3.connect(C.STORE)
        c.executescript(old_schema)                       # a breadboard-3 store
        c.execute("insert into runs (id, started_utc, version) values (1, 0, 'breadboard-3')")
        c.execute("insert into captures (run_id, slot_utc, source, product, api, ok) values (1, 0, 'nws', 'afd', '-', 1)")
        c.commit()
        c.close()
        conn = C.open_store()
        self.assertIn("issued_kind", {r[1] for r in conn.execute("pragma table_info(captures)")})
        self.assertEqual(conn.execute("select count(*), max(issued_kind) from captures").fetchone(), (1, None))
        conn.close()

    # fix 3: a failed /points lookup
    def test_points_failure_without_cached_grid_writes_nws_gaps(self):
        C.fetch = fake_fetch(False, self.calls)
        C.cmd_collect()
        c = self.conn()
        nws = c.execute("select ok, gap_reason from captures where source = 'nws'").fetchall()
        self.assertEqual(len(nws), 5)
        self.assertTrue(all(r == (0, "points lookup failed: http 503") for r in nws))
        self.assertEqual(c.execute("select ok, issued, issued_kind from captures where source = 'open-meteo'").fetchone(),
                         (1, None, "receipt only"))
        c.close()
        self.assertFalse(any("example.invalid" in ua for url, ua in self.calls if "open-meteo" in url),
                         "the contact must go to NWS only")
        # breadboard-5: the parser ran on this (temporary) store, and its failures on the fake bodies were kept
        v = sqlite3.connect(C.STORE_DIR / "values.db")
        self.assertEqual(v.execute("select count(*) from parsed where product = 'models' and ok = 0").fetchone()[0], 1)
        v.close()
        self.assertTrue((C.STORE_DIR / "parse-errors.log").exists())

    def test_points_failure_with_cached_grid_fetches_and_notes(self):
        c = self.conn()
        c.execute("insert into meta values ('points_urls', ?)", (json.dumps(GRID),))
        c.execute("insert into meta values ('points_fetched_utc', '0')")
        c.commit()
        c.close()
        C.fetch = fake_fetch(False, self.calls)
        C.cmd_collect()
        c = self.conn()
        self.assertEqual(c.execute("select count(*) from captures where source = 'nws' and ok = 1").fetchone()[0], 5)
        self.assertEqual(c.execute("select issued_kind from captures where product = 'afd'").fetchone()[0], "source")
        self.assertIn("points refresh failed (http 503)", c.execute("select note from runs").fetchone()[0])
        c.close()

    # fix 4: the 60-day cap, and the note naming what it dropped
    def test_long_silence_is_capped_and_named(self):
        conn = C.open_store()
        slot = C.slot_of(C.now())
        old = slot - 70 * 86400
        for i in (1, 2, 3):
            conn.execute("insert into runs (id, started_utc, version) values (?, ?, 't')", (i, old))
        for s, p in C.ALL_PRODUCTS:
            conn.execute("insert into captures (run_id, slot_utc, source, product, api, ok) values (1, ?, ?, ?, '-', 1)",
                         (old, s, p))
        conn.commit()
        total, note = C.record_gaps(conn, 2, slot)
        self.assertEqual(total, len(C.ALL_PRODUCTS) * C.MAX_GAP_SLOTS)
        self.assertIn(C.iso(old + 3600), note)
        self.assertIn(C.iso(slot - C.MAX_GAP_SLOTS * 3600 - 3600), note)
        self.assertEqual(conn.execute("select min(slot_utc) from captures where ok = 0").fetchone()[0],
                         slot - C.MAX_GAP_SLOTS * 3600)
        self.assertIsNone(C.record_gaps(conn, 3, slot)[1])
        conn.close()



class Written(unittest.TestCase):
    """Breadboard-6 and parser p3: written forecasts, recorded and parsed (Phase 2b §3.4)."""

    GOOD = {"run_id": 120, "written_at": "2026-12-31T13:00:00-08:00", "writer": "fathom", "model": "claude-opus-5-5",
            "summary": "Rain.", "text": "Heavy rain on New Year's Day.", "notes": "test",
            "calls": [{"variable": "rain", "period_start_utc": "2027-01-01T08:00:00Z",
                       "period_end_utc": "2027-01-02T08:00:00Z", "point": 2.6, "low": 2.1, "high": 3.0, "unit": "in"}]}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = (C.STORE, C.STORE_DIR)
        C.STORE_DIR = Path(self.tmp.name)
        C.STORE = C.STORE_DIR / "forecasts.db"
        self.assertNotEqual(C.STORE.resolve(), LIVE.resolve())
        c = sqlite3.connect(C.STORE)
        c.executescript(C.SCHEMA)
        c.execute("insert into meta values ('contact', 'test@example.invalid')")
        c.commit()
        c.close()
        (C.STORE_DIR / "fathom").mkdir()

    def tearDown(self):
        C.STORE, C.STORE_DIR = self.saved
        self.tmp.cleanup()

    def drop(self, name, d, age=60, writer="fathom"):
        f = C.STORE_DIR / writer / name
        f.write_text(json.dumps(d) if isinstance(d, dict) else d, encoding="utf-8")
        old = time.time() - age
        os.utime(f, (old, old))
        return f

    def run_capture(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            C.cmd_capture_written()
        return out.getvalue()

    def rows(self):
        c = sqlite3.connect(C.STORE)
        r = c.execute("select source, product, ok, gap_reason, url from captures order by id").fetchall()
        c.close()
        return r

    def test_good_file_is_recorded_once_and_parsed(self):
        self.drop("f1.json", self.GOOD)
        self.assertIn("ok f1.json", self.run_capture())
        self.assertIn("nothing new", self.run_capture().replace("no new written forecasts", "nothing new"))
        self.assertEqual(self.rows(), [("fathom", "written", 1, None, "f1.json")])
        v = sqlite3.connect(C.STORE_DIR / "values.db")
        w = v.execute("select writer, based_on_run, summary from written").fetchall()
        calls = v.execute("select variable, start_utc, end_utc, point, low, high, unit from written_calls").fetchall()
        v.close()
        self.assertEqual(w, [("fathom", "120", "Rain.")])
        self.assertEqual(calls, [("rain", 1798790400, 1798876800, 2.6, 2.1, 3.0, "in")])

    def test_bad_files_are_kept_but_rejected(self):
        self.drop("notjson.json", "{oops")
        self.drop("wrongwriter.json", dict(self.GOOD, writer="arthur"))
        self.drop("nooffset.json", dict(self.GOOD, written_at="2026-12-31T13:00:00"))
        self.drop("badcall.json", dict(self.GOOD, calls=[{"variable": "rain", "point": "lots"}]))
        out = self.run_capture()
        self.assertEqual(out.count("REJECTED"), 4, out)
        reasons = {r[4]: r[3] for r in self.rows()}
        self.assertIn("not JSON", reasons["notjson.json"])
        self.assertIn("writer 'arthur' in the fathom folder", reasons["wrongwriter.json"])
        self.assertIn("offset", reasons["nooffset.json"])
        self.assertIn("call 0", reasons["badcall.json"])
        self.assertTrue(all(r[2] == 0 for r in self.rows()))

    def test_bad_calls_are_rejected(self):
        call = self.GOOD["calls"][0]
        self.drop("backwards.json", dict(self.GOOD, calls=[dict(call, period_end_utc="2027-01-01T07:00:00Z")]))
        self.drop("furlongs.json", dict(self.GOOD, calls=[dict(call, unit="furlongs")]))
        self.drop("mood.json", dict(self.GOOD, calls=[dict(call, variable="mood")]))
        self.run_capture()
        reasons = {r[4]: r[3] for r in self.rows()}
        self.assertIn("ends before it starts", reasons["backwards.json"])
        self.assertIn("unit 'furlongs'", reasons["furlongs.json"])
        self.assertIn("variable 'mood'", reasons["mood.json"])

    def test_a_tmp_file_is_never_read(self):
        self.drop("half.json.tmp", "{\"run_id\": 1")
        self.run_capture()
        self.assertEqual(self.rows(), [])

    def test_a_file_still_being_written_waits(self):
        self.drop("young.json", self.GOOD, age=0)
        self.run_capture()
        self.assertEqual(self.rows(), [])

    def test_two_files_in_one_second_both_kept(self):
        self.drop("a.json", self.GOOD)
        self.drop("b.json", dict(self.GOOD, summary="Rain, revised."))
        self.run_capture()
        self.assertEqual([r[4] for r in self.rows()], ["a.json", "b.json"])


if __name__ == "__main__":
    unittest.main()
