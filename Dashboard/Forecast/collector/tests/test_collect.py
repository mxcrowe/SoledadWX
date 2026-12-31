"""Breadboard-4: the collector's four fixes (Volta SWX 1870, 2068), checked offline.

    python -I -m unittest discover -s Dashboard/Forecast/collector/tests -v

Each test points the collector at a temporary store and replaces its fetch, so
nothing here touches the live forecasts.db or the network. The live store is
read only for real stored bodies (read-only, through the parser's guarded
connection, which refuses the meta table).
"""

from __future__ import annotations

import gzip
import json
import sqlite3
import sys
import tempfile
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


if __name__ == "__main__":
    unittest.main()
