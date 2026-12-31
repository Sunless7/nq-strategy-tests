import csv
import tempfile
import unittest
from pathlib import Path

from nq import recent


class Recent(unittest.TestCase):
    def test_order(self):
        self.assertAlmostEqual(recent.alike([1, 2, 3, 4], [10, 20, 30, 40]), 1)
        self.assertAlmostEqual(recent.alike([1, 2, 3, 4], [4, 3, 2, 1]), -1)

    def test_versions_that_are_missing_stay_in_the_list(self):
        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder) / "old", Path(folder) / "new"
            for path, names in ((old, "ab"), (new, "bc")):
                path.mkdir()
                for name, (count, days, result, times) in recent.FILES.items():
                    head = [*(f"n{i}" for i in range(count)), days, result, times or "error"]
                    with open(path / f"{name}.csv", "w", newline="", encoding="utf-8") as file:
                        csv.writer(file).writerows([head, *([x] * count + [30, 0.5, 2] for x in names)])
            rows = recent.compare(old, new)
        self.assertEqual(len(rows), 3 * len(recent.FILES))
        self.assertEqual([(r[2] is None, r[3] is None) for r in rows[:3]], [(False, True), (False, False), (True, False)])


if __name__ == "__main__":
    unittest.main()
