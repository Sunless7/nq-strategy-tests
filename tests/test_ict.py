import random
import unittest

from nq import ict, ideas
from nq.prices import Day
from tests.test_ideas import view


def day_with(points, gap=None):  # Straight lines from midnight on through (minute after 9:30, price)
    v = view()
    rows = []
    for (a, p), (b, q) in zip(points, points[1:]):
        for m in range(a, b):
            o, c = p + (q - p) * (m - a) / (b - a), p + (q - p) * (m + 1 - a) / (b - a)
            wick = 0.5 if m == a else 0  # So that every turning point is one clear candle
            rows.append((m, o, max(o, c) + wick, min(o, c) - wick, c))
    v.pre = [r for r in rows if r[0] < 0]
    v.o, v.h, v.l, v.c = ([r[k] for r in rows if r[0] >= 0] for k in range(1, 5))
    return v


# Swing low 9,980 at 7:30, swing high 10,040 at 8:00. Sweep to 9,975, a small swing high, a jump up, back into the gap, then up
SETUP = [(-570, 10020), (-120, 9980), (-90, 10040), (-60, 10000), (0, 9990), (6, 9982), (8, 9984), (12, 9975), (13, 9977), (14, 9986),
         (15, 9995), (20, 9996), (30, 9979), (32, 9977), (60, 10050), (390, 10050)]


class Ict(unittest.TestCase):
    def test_level(self):
        v = day_with(SETUP)
        self.assertEqual(ict.swing_low(v), 9979.5)
        self.assertEqual(ict.swing_low(v.flip()), -10040.5)

    def test_entry(self):
        v = day_with(SETUP)
        start, price, low = ict.signal(v, 1, 9979.5)
        self.assertEqual(low, 9974.5)
        self.assertTrue(15 < start <= 30)
        self.assertTrue(9977 <= price <= (9975 + 9996) / 2)  # In the cheaper half
        self.assertIsNone(ict.signal(v, 1, 9970))  # Never swept

    def test_never_looks_ahead(self):
        rng = random.Random(3)
        hits = 0
        for _ in range(400):
            price, points = 10000.0, []
            for m in range(-570, 391, 3):
                points.append((m, price))
                price += rng.gauss(0, 6)
            v = day_with(points)
            level = ict.swing_low(v)
            hit = level is not None and ict.signal(v, 1, level)
            if not hit:
                continue
            hits += 1
            start = hit[0]
            for row in (v.o, v.h, v.l, v.c):  # Everything after the entry becomes something else
                row[start + 1:] = [x + rng.gauss(0, 40) for x in row[start + 1:]]
            self.assertEqual(ict.signal(v, 1, level), hit)
        self.assertGreater(hits, 10)

    def test_mirror_and_versions(self):
        v = day_with(SETUP)
        ways = {"4-hour": 1, "daily trend": -1}
        got = ict.trades(v, ways)
        other = ict.trades(v.flip(), {k: -x for k, x in ways.items()})
        self.assertEqual({k: round(a[0], 9) for k, (a, _) in got.items()}, {k: round(a[0], 9) for k, (a, _) in other.items()})
        self.assertTrue(got)
        self.assertFalse([k for k in got if ict.VERSIONS[k][1] == "daily trend"])
        self.assertTrue(all(a[0] > 0 for a, _ in got.values()))

    def test_daily_trend(self):
        days = [Day(f"2020-01-{n:02}", [(0, x, x + 5, x - 5, x)]) for n, x in enumerate((100, 110, 100, 90, 112, 117, 80, 80), 1)]
        trend = list(ict.daily_trend(days, set()).values())
        self.assertEqual(trend, [0, 0, 0, 0, 0, 0, 1, -1])  # Over 115 on day 6, known from day 7 on


if __name__ == "__main__":
    unittest.main()
