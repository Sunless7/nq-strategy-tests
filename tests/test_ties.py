import unittest

from nq import ideas, lucid, open_study, strategy, ties
from nq.madeup import random_days
from tests.test_ideas import view


def day(minute, *candle):  # Flat at 10,000 with D = 100, except for one minute: open, high, low, close
    v = view()
    v.o[minute], v.h[minute], v.l[minute], v.c[minute] = candle
    return v


class Ties(unittest.TestCase):  # Every trade buys in minute 5 at 10,000, stop 9,990, target 10,020
    def tearDown(self):
        ties.MODE = 0

    def check(self, v, expected, price=None, even=None):
        self.assertEqual([round(ties.play(v, 5, price, 0.1, 2, even, mode)[0], 2) for mode in (0, 1, 2)], expected)
        if even is None:
            for ties.MODE in (0, 1, 2):
                t = ties.trade(v, 5, 9990.0, 10020.0, price=price)
                self.assertAlmostEqual(t.exit - t.entry, expected[ties.MODE])

    def test_same_minute(self):
        self.check(day(9, 10000, 10021, 9989, 10000), [-10, 20, 20])
        self.check(day(9, 10000, 10005, 9989, 10000), [-10, -10, -10])  # Only the stop
        self.check(day(9, 9985, 10021, 9980, 10000), [-15, -15, -15])   # It opens past the stop, so the order is known

    def test_minute_of_a_waiting_order(self):
        self.check(day(5, 10000, 10021, 9989, 10000), [-10, -10, 20], 10000.0)
        self.check(day(5, 10000, 10021, 9995, 10000), [0, 0, 20], 10000.0)
        self.check(day(5, 9985, 10005, 9985, 10000), [-10, -10, 0], 10000.0)  # The low can be before the breakout

    def test_break_even_in_the_same_minute(self):
        self.check(day(9, 10000, 10013, 9989, 10000), [-10, -10, 0], None, 0.6)

    def test_study_of_the_open(self):
        v = view(tick=0.0025, **{k: [0.0] * 390 for k in "ohlc"})  # This study counts in D from the open
        v.h[9], v.l[9] = 0.21, -0.11
        for ties.MODE, expected in ((0, [-0.1, -0.1, -0.1]), (1, [0.1, 0.2, -0.1])):
            self.assertEqual(ties.study(v, 5, -0.1), expected)

    def test_the_published_rule_is_the_same_and_ties_only_help(self):
        for v in ideas.views(random_days(120, seed=6), set()):
            for stop, target, even in lucid.EXITS:
                normal = lucid.play(v, 5, None, stop, target, even)
                self.assertEqual(ties.play(v, 5, None, stop, target, even, 0), normal)
                self.assertGreaterEqual(ties.play(v, 5, None, stop, target, even, 1)[0], normal[0])

    def test_other_commands_keep_the_published_rule(self):
        for function in (lucid.in_d, ideas.trade, open_study.play, strategy.simulate):
            self.assertNotEqual(function.__module__, "nq.ties")


if __name__ == "__main__":
    unittest.main()
