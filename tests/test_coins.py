import unittest

from nq import coins
from nq.madeup import random_days


class Coins(unittest.TestCase):
    def setUp(self):
        self.days = random_days(3)
        self.mixed = coins.mix(self.days, 7)

    def moves(self, days):  # From one close to the next, as a ratio of at least 1, and which way
        closes = [b[4] for d in days for b in d.bars]
        return [(max(a, b) / min(a, b), b > a) for a, b in zip(closes, closes[1:])]

    def test_same_size_other_way(self):
        real, mixed = self.moves(self.days), self.moves(self.mixed)
        for (a, _), (b, _) in zip(real, mixed):
            self.assertAlmostEqual(a, b, delta=0.0001)  # Only rounded to ticks
        clear = [(x[1], y[1]) for x, y in zip(real, mixed) if x[0] > 1.0002]
        turned = sum(a != b for a, b in clear) / len(clear)
        self.assertTrue(0.45 < turned < 0.55)

    def test_candles_are_possible(self):
        for d, m in zip(self.days, self.mixed):
            self.assertEqual([b[0] for b in d.bars], [b[0] for b in m.bars])
            self.assertEqual(d.volumes, m.volumes)
            for _, o, h, l, c in m.bars:
                self.assertTrue(l <= min(o, c) and max(o, c) <= h)

    def test_seed(self):
        self.assertEqual(self.mixed[2].bars, coins.mix(self.days, 7)[2].bars)
        self.assertNotEqual(self.mixed[2].bars, coins.mix(self.days, 8)[2].bars)

    def test_below_the_luck_line_nothing_passes(self):
        rows = {i: ((x, x, x), (-x, -x, -x)) for i, x in enumerate([1, -1] * 200)}
        n = coins.judge(rows, ["2016-01-04"] * 400, 1.76, True)
        self.assertFalse(coins.shared(n, 150) or coins.halves_too(n))


if __name__ == "__main__":
    unittest.main()
