# The whole way from a price file to the final test, on made-up years.
import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import run
from nq import prices, settings as S
from nq.madeup import random_days


class WholeWay(unittest.TestCase):
    def test_practice_then_final_only_once(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for day in random_days(620, seed=3, start=date(2021, 6, 1)):
                (folder / "prices").mkdir(exist_ok=True)
                (folder / "prices" / f"{day.name}.json").write_text(json.dumps(day.bars))
            seen = []
            real_load = prices.load

            def load(*arguments, **names):
                days = real_load(*arguments, **names)
                seen.append(days[-1].name)
                return days

            with mock.patch.multiple(S, LONG_PRICES=folder / "prices", RESULTS=folder / "results", RANDOM_RUNS=20), \
                    mock.patch.multiple(run, CHOICE=folder / "results" / "choice.json", FINAL=folder / "results" / "final.json"), \
                    mock.patch.object(prices, "load", load), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(prices.PriceProblem):  # Nothing was picked yet
                    run.main(["final", "yes"])
                run.main(["practice"])
                self.assertLessEqual(max(seen), S.PRACTICE[1])  # The locked years were not even opened
                self.assertTrue(run.CHOICE.exists())
                run.main(["final"])                             # Only asks
                self.assertFalse(run.FINAL.exists())
                run.main(["final", "yes"])
                self.assertIn("passed", json.loads(run.FINAL.read_text()))
                self.assertIn("Verdict", (S.RESULTS / "final.html").read_text("utf-8"))
                for again in (["final", "yes"], ["practice"]):
                    with self.assertRaises(prices.PriceProblem):
                        run.main(again)


if __name__ == "__main__":
    unittest.main()
