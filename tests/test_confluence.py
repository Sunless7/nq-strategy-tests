import unittest

from nq import confluence as C
from tests.test_ideas import path, view


def sweep_day():  # Falls from 10,000 through the overnight low at 9,960 to 9,950, then turns up to 10,010
    return path(view(), [(0, 10000), (12, 9985), (17, 9992), (24, 9962), (30, 9950), (42, 9980), (60, 10010), (390, 10010)])


class Liquidity(unittest.TestCase):
    def test_untaken_points(self):
        self.assertEqual(sorted(set(C.low_liquidity(view()))), [9950, 9960, 9970])  # Yesterday, overnight, London
        self.assertEqual(sorted(set(C.high_liquidity(view()))), [10030, 10040, 10050])
        self.assertNotIn(9970, C.low_liquidity(view(after_low=9965.0)))  # London's low is already taken

    def test_equal_lows(self):
        v = view()
        for m, low in ((-100, 9985.0), (-60, 9986.0)):
            i = m + 210
            v.pre[i] = (m, 10000.0, 10000.0, low, 10000.0)
        self.assertIn(9985.0, C.low_liquidity(v))


class Sweep(unittest.TestCase):
    def test_confluences_after_the_low(self):
        signals = C.follow_side(sweep_day())
        now, low, _ = signals["none"]
        self.assertEqual(low, 9950)
        self.assertGreater(now, 30)
        shift = signals[C.COMBOS.index({"S"})]
        self.assertGreater(shift[0], now)
        both = signals[C.COMBOS.index({"S", "O"})]
        self.assertEqual(both[0], max(shift[0], signals[C.COMBOS.index({"O"})][0]))

    def test_no_sweep_and_too_deep(self):
        self.assertEqual(C.follow_side(view()), {})
        deep = path(view(), [(0, 10000), (20, 9900), (60, 10010), (390, 10010)])  # 0.7 D under the first level
        self.assertEqual(C.follow_side(deep), {})

    def test_target_is_the_next_liquidity(self):
        s = sweep_day()
        stop, target, _ = C.distances(s, 40, None, 9972.0, [10030.0, 10040.0], 1)
        self.assertAlmostEqual(s.o[40] + stop * target * 100, 10030)
        self.assertIsNone(C.distances(s, 40, None, 9972.0, [], 1))
        self.assertIsNone(C.distances(s, 40, None, 9900.0, [10030.0], 0))  # The stop would be too far away

    def test_a_sell_is_the_mirror(self):
        v = sweep_day()
        a, b = C.turning(v), C.turning(v.flip())
        self.assertEqual({k: round(x[0][0], 9) for k, x in a.items() if k[3] != 9}.keys(), b.keys())
        for key in a:
            self.assertAlmostEqual(a[key][0][0], b[key][0][0], places=3)


class Gap(unittest.TestCase):
    def test_only_with_liquidity_ahead(self):
        v = path(view(last_close=9980.0), [(0, 10000), (5, 10005), (10, 10010), (60, 10060), (390, 10060)])
        keys = {k[1] for k in C.with_gap(v)}
        self.assertIn(C.GAP_COMBOS.index({"L"}), keys)
        near = path(view(last_close=9980.0, last_high=10012.0, night_high=10012.0, london_high=10012.0),
                    [(0, 10000), (5, 10005), (10, 10010), (60, 10060), (390, 10060)])
        self.assertNotIn(C.GAP_COMBOS.index({"L"}), {k[1] for k in C.with_gap(near)})


if __name__ == "__main__":
    unittest.main()
