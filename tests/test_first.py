import unittest

from nq import first
from tests.test_ideas import path, view


class First(unittest.TestCase):
    def test_bearish_candle_sells(self):
        v = path(view(), [(0, 10000), (5, 9990), (20, 9970), (390, 9970)])
        s, start, price = first.entry(v, 5, False)
        self.assertEqual((s.way, start, price), (-1, 5, None))
        real, other = first.rows([v], (5, False))[0]
        self.assertAlmostEqual(real[0], (11.3 - 0.999) / 100, 3)  # 11.3 points won, 1 point of costs
        self.assertAlmostEqual(other[0], (-11.3 - 0.999) / 100, 1)

    def test_bullish_candle_buys_the_break(self):
        v = path(view(), [(0, 10000), (5, 10010), (10, 10000), (20, 10020), (390, 10020)])
        s, start, price = first.entry(v, 5, True)
        self.assertEqual((s.way, price), (1, 10010.25))
        self.assertTrue(v.l[start] <= 10010.25 <= v.h[start])

    def test_no_trade(self):
        self.assertIsNone(first.entry(view(), 5, False))
        never = path(view(), [(0, 10000), (5, 10010), (10, 10000), (390, 10000)])
        self.assertIsNone(first.entry(never, 5, True))


if __name__ == "__main__":
    unittest.main()
