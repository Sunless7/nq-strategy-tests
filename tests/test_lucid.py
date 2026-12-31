import unittest

from nq import lucid
from tests.test_ideas import path, view


class Entries(unittest.TestCase):
    def test_first_five_minutes(self):
        up = path(view(), [(0, 10000), (5, 10010), (390, 10010)])
        s, start, price = lucid.first_five(1)(up)
        self.assertEqual((s.way, start, price), (1, 5, None))
        self.assertEqual(lucid.first_five(-1)(up)[0].way, -1)
        self.assertIsNone(lucid.first_five(1)(view()))

    def test_range_only_until_eleven(self):
        early = path(view(), [(0, 10000), (15, 10010), (20, 10020), (390, 10020)])
        self.assertEqual(lucid.earlier(lucid.range15)(early)[1], 20)
        late = path(view(), [(0, 10000), (15, 10010), (91, 10010), (120, 10050), (390, 10050)])
        self.assertIsNone(lucid.earlier(lucid.range15)(late))

    def test_inverse_gap(self):  # A fall in one candle leaves a gap, then price closes above it
        v = path(view(), [(0, 10000), (5, 9998), (10, 9960), (15, 9950), (20, 9950), (40, 10010), (390, 10010)])
        s, start, _ = lucid.earlier(lucid.inverse_gap)(v)
        self.assertEqual((s.way, start % 5), (1, 0))
        self.assertGreater(v.c[start - 1], 9998)
        self.assertLessEqual(v.c[start - 6], 9998)
        stays = path(view(), [(0, 10000), (5, 9998), (10, 9960), (15, 9950), (390, 9950)])
        self.assertIsNone(lucid.earlier(lucid.inverse_gap)(stays))


class Exits(unittest.TestCase):
    def test_target_stop_and_break_even(self):
        win = path(view(), [(0, 10000), (60, 10060), (390, 10060)])
        self.assertAlmostEqual(lucid.play(win, 0, None, 0.12, 2, None)[0], 24)
        loss = path(view(), [(0, 10000), (60, 9940), (390, 9940)])
        self.assertEqual(lucid.play(loss, 0, None, 0.12, 2, None), (-12, -12, True))
        back = path(view(), [(0, 10000), (16, 10016), (60, 9940), (390, 9940)])  # 60% of the target, then back
        self.assertEqual(lucid.play(back, 0, None, 0.12, 2, 0.6)[0], 0)
        self.assertEqual(lucid.play(back, 0, None, 0.12, 2, None)[0], -12)

    def test_both_in_one_minute_is_a_loss(self):
        v = view()
        v.h[3], v.l[3] = 10100, 9900
        self.assertTrue(lucid.play(v, 0, None, 0.12, 1, None)[2])


class Account(unittest.TestCase):
    def test_evaluation(self):
        day = (320, 0)
        self.assertEqual(lucid.phase([day] * 5, 0, False), ("pass", 4, 0))
        self.assertEqual(lucid.phase([(1250, 0), (0, 0)], 0, False)[0], "open")  # One day made everything
        self.assertEqual(lucid.phase([(-500, -500), (-500, -500)], 0, False)[:2], ("fail", 2))

    def test_the_limit_follows_and_locks(self):
        self.assertEqual(lucid.phase([(600, 0), (-999, -999)], 0, False)[0], "open")
        self.assertEqual(lucid.phase([(600, 0), (-1000, -1000)], 0, False)[0], "fail")
        self.assertEqual(lucid.phase([(1200, 0), (1200, 0), (-1200, -1200), (-1000, -1000)], 0, True)[0], "open")
        self.assertEqual(lucid.phase([(1200, 0), (1200, 0), (-1200, -1200), (-1100, -1100)], 0, True)[0], "fail")

    def test_a_dip_inside_a_trade_counts(self):
        self.assertEqual(lucid.phase([(300, -1000)], 0, False)[0], "fail")

    def test_payout(self):
        self.assertEqual(lucid.phase([(250, 0)] * 6, 0, True), ("pass", 5, 625))
        self.assertEqual(lucid.phase([(600, 0)] * 6, 0, True), ("pass", 5, 1000))
        self.assertEqual(lucid.phase([(99, 0)] * 30, 0, True)[0], "open")


if __name__ == "__main__":
    unittest.main()
