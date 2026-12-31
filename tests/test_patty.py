import unittest

from nq import patty
from tests.test_ideas import path, view


def swing(v=None):  # Down through 9,975 with a jump that leaves a gap, then a strong move up
    v = path(v or view(), [(0, 10000), (3, 9988), (5, 9976), (7, 9972), (10, 9985), (12, 10000), (40, 10040), (390, 10040)])
    return v


class Patty(unittest.TestCase):
    def test_enters_after_the_inversion(self):
        s = swing()
        start, low = patty.signal(s, [9975.0], False)
        self.assertEqual(low, 9972)
        self.assertTrue(7 < start <= 12)
        self.assertGreater(s.c[start - 1], 9985)

    def test_needs_the_key_level(self):
        self.assertIsNone(patty.signal(swing(), [9960.0], False))
        self.assertIsNone(patty.signal(swing(), [], False))

    def test_strong_candle_and_time(self):
        self.assertIsNotNone(patty.signal(swing(), [9975.0], True))
        slow = path(view(), [(0, 10000), (3, 9994), (5, 9976), (7, 9972), (60, 10000), (390, 10000)])
        self.assertIsNone(patty.signal(slow, [9975.0], False))  # Not back above the gap before 9:50

    def test_versions(self):
        s = swing()
        out = patty.trades(s, 1, {1: [9975.0], -1: []}, False)
        for number, (need_bias, need_calm, _, _) in enumerate(patty.VERSIONS):
            self.assertEqual(number in out, not need_calm, number)
        against = patty.trades(s, -1, {1: [9975.0], -1: []}, True)
        self.assertEqual({patty.VERSIONS[n][0] for n in against}, {False})


if __name__ == "__main__":
    unittest.main()
