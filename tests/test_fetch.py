import contextlib
import io
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from nq import fetch
from nq.prices import PriceProblem, load, new_york

HEAD = "ts_event,rtype,publisher_id,instrument_id,open,high,low,close,volume,symbol\n"
NOW = datetime(2027, 1, 4, 12)


class Fake:  # Stands in for Databento
    def __init__(self, cost=0.04, until="2027-01-04T00:00:00.000000000Z"):
        self.cost, self.until, self.downloads = cost, until, []

    def __call__(self, key, name, values, target=None):
        if name == "metadata.get_dataset_range":
            return {"end": "2030-01-01T00:00:00Z", "schema": {"ohlcv-1m": {"end": self.until}}}
        if name == "metadata.get_cost":
            return self.cost
        self.downloads.append((values["start"], values["end"]))
        moment, lines = datetime.fromisoformat(values["start"]), [HEAD]
        while moment < datetime.fromisoformat(values["end"]):
            if (new_york(moment) + timedelta(hours=6)).weekday() < 5:  # The market is closed from Friday evening to Sunday evening
                for symbol, volume in (("NQH7", 10), ("NQM7", 1), ("NQH7-NQM7", 99)):
                    lines.append(f"{moment.isoformat()}.000000000Z,33,1,5,28000.0,28001.0,27999.0,28000.5,{volume},{symbol}\n")
            moment += timedelta(minutes=30)
        Path(target).write_text("".join(lines), "utf-8")


class Download(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        home = Path(self.folder.name) / "new"
        for name, value in {"HOME": home, "RAW": home / "raw", "NEW_PRICES": home / "NQ_1m", "SPENT": home / "spent.json",
                            "KEY": home.parent / "key.bin"}.items():
            patcher = patch.object(fetch, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_with(self, fake, now=NOW):
        with patch.object(fetch, "ask", fake), patch.object(fetch, "read_key", lambda: "db-x"):
            return fetch.download(now)

    def test_two_downloads_fit_together(self):
        fake = Fake()
        self.assertIn("$0.040", self.run_with(fake))
        fake.until = "2027-01-30T00:00:00.000000000Z"
        self.run_with(fake, datetime(2027, 1, 30))
        self.assertEqual(fake.downloads, [("2026-12-20T23:00", "2026-12-27T23:00"), ("2026-12-27T23:00", "2027-01-03T23:00")])
        days = load(fetch.NEW_PRICES)
        self.assertEqual((days[0].name, days[-1].name), ("2026-12-21", "2027-01-01"))
        self.assertEqual(len(json.loads(fetch.SPENT.read_text("utf-8"))), 2)

    def test_nothing_new_costs_nothing(self):
        fake = Fake()
        with patch.object(fetch, "ask", fake), patch.object(fetch, "read_key", lambda: "db-x"):
            self.assertEqual(len(list(fetch.download_all(NOW))), 2)
            self.assertEqual(list(fetch.download_all(NOW)), [])
        self.assertEqual(len(fake.downloads), 2)

    def test_a_long_break_stops_at_the_month_limit(self):
        fake, seen = Fake(0.09, "2027-04-20T00:00:00.000000000Z"), []
        with patch.object(fetch, "ask", fake), patch.object(fetch, "read_key", lambda: "db-x"), self.assertRaises(PriceProblem):
            for line in fetch.download_all(datetime(2027, 4, 20)):
                seen.append(line)
        self.assertEqual((len(seen), len(fake.downloads)), (5, 5))

    def test_too_expensive_is_refused(self):
        for cost in (0.11, 5, -1, float("nan")):
            fake = Fake(cost)
            with self.assertRaises(PriceProblem):
                self.run_with(fake)
            self.assertEqual(fake.downloads, [])

    def test_month_limit_counts_broken_downloads(self):
        fetch.HOME.mkdir()
        fetch.SPENT.write_text(json.dumps([{"when": "2027-01-02 10:00", "cost": 0.47}]), "utf-8")
        fake = Fake()
        with self.assertRaises(PriceProblem):
            self.run_with(fake)
        self.assertEqual(fake.downloads, [])
        fetch.SPENT.write_text(json.dumps([{"when": "2026-12-31 10:00", "cost": 0.47}]), "utf-8")

        def breaks(key, name, values, target=None):
            if target:
                raise PriceProblem("broken off")
            return fake(key, name, values)
        with self.assertRaises(PriceProblem):
            self.run_with(breaks)
        self.assertEqual(len(json.loads(fetch.SPENT.read_text("utf-8"))), 2)
        self.assertEqual(list(fetch.RAW.glob("*.csv")), [])

    def test_stops_before_the_credit_ends(self):
        with self.assertRaises(PriceProblem):
            self.run_with(Fake(), datetime(2027, 5, 1))

    def test_day_ends_at_18_in_winter_and_summer(self):
        self.assertEqual(fetch.day_end(datetime(2027, 1, 5, 22, 59)), datetime(2027, 1, 4, 23))
        self.assertEqual(fetch.day_end(datetime(2027, 4, 6, 22, 30)), datetime(2027, 4, 6, 22))

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_key_is_locked_and_not_shown(self):
        key, shown = "db-" + "a" * 29, io.StringIO()
        with patch.object(fetch.getpass, "getpass", lambda _: key), patch.object(fetch, "ask", Fake()), contextlib.redirect_stdout(shown):
            fetch.save_key()
        self.assertNotIn(key.encode(), fetch.KEY.read_bytes())
        self.assertNotIn(key, shown.getvalue())
        self.assertEqual(fetch.read_key(), key)


if __name__ == "__main__":
    unittest.main()
