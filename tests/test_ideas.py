import random
import unittest

from nq import ideas, search
from nq.madeup import random_days
from nq.prices import Day


def view(**changes):  # A flat day at 10,000 with D = 100 points. Changes: minute -> (open, high, low, close)
    v = ideas.View()
    v.name, v.size, v.noise, v.ranges = "2020-01-10", 100.0, [0.002] * 390, [0.01] * 30
    v.o, v.h, v.l, v.c = ([10000.0] * 390 for _ in range(4))
    v.last_close, v.last_high, v.last_low = 10000.0, 10050.0, 9950.0
    v.night_high, v.night_low, v.asia_high, v.asia_low = 10040.0, 9960.0, 10040.0, 9960.0
    v.early_high, v.early_low, v.london_high, v.london_low = 10030.0, 9970.0, 10030.0, 9970.0
    v.after_high, v.after_low, v.quarter, v.place = 10020.0, 9980.0, 0, 0
    v.pre = [(m, 10000.0, 10000.0, 10000.0, 10000.0) for m in range(-210, 0)]
    v.vwap = [10000.0] * 390
    for name, value in changes.items():
        setattr(v, name, value)
    return v


def path(v, points):  # Straight lines through (minute, price)
    for (a, p), (b, q) in zip(points, points[1:]):
        for m in range(a, b):
            v.o[m], v.c[m] = p + (q - p) * (m - a) / (b - a), p + (q - p) * (m + 1 - a) / (b - a)
            v.h[m], v.l[m] = max(v.o[m], v.c[m]), min(v.o[m], v.c[m])
    return v


class Rules(unittest.TestCase):
    def test_noise_area(self):  # Goes over 10,020 before 10:00, back under it at 11:15
        v = path(view(), [(0, 10000), (25, 10040), (90, 10040), (105, 10000), (390, 10000)])
        trade, = ideas.noise_area(v)
        self.assertEqual((trade.way, trade.start, trade.entry, trade.end), (1, 30, 10040, 120))
        down = path(view(), [(0, 10000), (25, 9960), (90, 9960), (105, 10000), (390, 10000)])
        self.assertEqual([t.way for t in ideas.noise_area(down)], [-1])
        self.assertEqual(ideas.noise_buy(down), [])

    def test_last_half_hour(self):
        v = path(view(), [(0, 10000), (30, 10010), (300, 9900), (390, 9900)])
        self.assertEqual([(t.way, t.start, t.end) for t in ideas.late_morning(v)], [(1, 360, 390)])
        self.assertEqual([t.way for t in ideas.late_day(v)], [-1])

    def test_opening_ranges(self):
        v = path(view(), [(0, 10000), (5, 10010), (30, 10020), (60, 10050), (390, 10200)])
        five, = ideas.orb5(v)
        self.assertEqual((five.way, five.start, five.stopped), (1, 5, False))
        self.assertAlmostEqual(five.exit, 10110)  # 10 times the 10 points of risk
        thirty, = ideas.orb30(v)
        self.assertEqual((thirty.way, thirty.start, thirty.end), (1, 35, 150))

    def test_stop_comes_before_the_target(self):
        v = view()
        v.h[10], v.l[10] = 10100, 9900
        self.assertTrue(ideas.trade(v, 5, 9950, 10050).stopped)

    def test_a_jump_over_the_stop_costs_more(self):
        v = path(view(), [(0, 10000), (10, 10000)])
        for m in range(10, 390):
            v.o[m] = v.h[m] = v.l[m] = v.c[m] = 9900
        self.assertEqual(ideas.trade(v, 5, 9950).exit, 9900)

    def test_sweep_shift_gap(self):
        v = path(view(), [(0, 10000), (12, 9980), (22, 9990), (35, 9975), (40, 9950), (45, 9955), (50, 9990), (55, 10020),
                          (65, 10020), (75, 9985), (95, 10200), (390, 10200)])
        trade, = ideas.model_2022(v)
        self.assertEqual((trade.way, trade.stopped), (1, False))
        self.assertAlmostEqual(trade.entry, 9990)  # The top of the gap between 9,955 and 9,990
        self.assertAlmostEqual(trade.exit, 9990 + 2 * (9990 - 9949.75), delta=11)  # The price moves 11 points a minute here
        self.assertTrue(65 < trade.start < 75)

    def test_simple_sweep(self):
        v = path(view(), [(0, 10000), (8, 9955), (15, 9970), (100, 10100), (390, 10100)])
        trade, = ideas.simple_sweep(v)
        self.assertEqual((trade.way, trade.start, trade.entry), (1, 15, 9970))
        self.assertAlmostEqual(trade.exit, 9970 + 2 * (9970 - 9954.75), delta=2)

    def test_gap_fill_and_big_gap(self):
        self.assertEqual([(t.way, t.exit) for t in ideas.gap_fill(path(view(last_close=10030.0), [(0, 10000), (60, 10050), (390, 10050)]))], [(1, 10030)])
        self.assertEqual(ideas.gap_fill(view(last_close=10060.0)), [])
        self.assertEqual([t.way for t in ideas.big_gap(view(last_close=10060.0))], [-1])

    def test_ict_video(self):
        v = path(view(last_close=9960.0), [(0, 10000), (5, 10005), (10, 9990), (20, 10010), (60, 10030), (390, 9000)])
        trade, = ideas.open_gap(v)
        self.assertEqual((trade.way, trade.end), (1, 60))
        self.assertTrue(15 < trade.start <= 20)
        self.assertEqual(ideas.open_gap(path(view(last_close=9960.0), [(0, 10000), (10, 9979), (20, 10010), (390, 10010)])), [])
        self.assertEqual(ideas.open_gap_quarter(v), [])
        v.quarter = v.place = -1
        self.assertEqual(len(ideas.open_gap_quarter(v)), 1)
        self.assertEqual([t.way for t in ideas.against_quarter(v)], [1])
        v.quarter = v.place = 1
        self.assertEqual(ideas.open_gap_quarter(v), [])
        self.assertEqual([t.way for t in ideas.against_quarter(v)], [-1])

    def test_weak_overnight(self):
        weak = path(view(name="a"), [(0, 10000), (390, 9900)])
        flat, strong = view(name="b"), path(view(name="c"), [(0, 10000), (390, 10100)])
        trades = ideas.weak_overnight([weak, strong, flat, flat], {"a": 0, "c": 1, "b": 2})
        self.assertEqual([(t.day, t.end) for t in trades], [("a", 1440 + 389)])
        self.assertEqual(ideas.weak_overnight([weak, strong, flat, flat], {"a": 0, "c": 1, "b": 3}), [])


class Future(unittest.TestCase):
    def test_later_prices_never_change_an_earlier_trade(self):
        days, rng = random_days(84, 3), random.Random(9)
        for number in range(62, 84):  # A new quarter starts here
            before, day = days[number - 17:number], days[number]
            usual = ideas.views(before + [day], set())[-1]
            for cut in (20, 47, 75, 133, 250, 361):
                shift, bars = 0, []
                for t, o, h, l, c in day.bars:
                    if t >= day.open + cut * 60:
                        shift += rng.choice((-6, 6))
                    bars.append((t, o + shift, h + shift, l + shift, c + shift))
                changed = ideas.views(before + [Day(day.name, bars)], set())[-1]
                self.assertEqual((usual.name, changed.name), (day.name, day.name))
                for name, rule, _ in ideas.IDEAS:
                    if rule is not ideas.weak_overnight:
                        a, b = ([(t.way, t.start, t.entry) for t in rule(v) if t.start < cut] for v in (usual, changed))
                        self.assertEqual(a, b, name)

    def test_only_full_days_of_the_same_contract(self):
        days = random_days(30, 4)
        days[20] = Day(days[20].name, days[20].bars[:1000])
        names = [v.name for v in ideas.views(days, {days[25].name})]
        self.assertEqual(names, [d.name for i, d in enumerate(days) if i >= 14 and i not in (20, 21, 25)])


class Judge(unittest.TestCase):
    def trades(self, count, gain):
        days = random_days(count, 6)
        return [ideas.Trade(d.name, 1, 0, 10000.0, 390, 10000.0 + gain + (i % 2) * 2, False, 100.0) for i, d in enumerate(days)]

    def test_costs_and_days(self):
        trade = self.trades(1, 11)[0]
        self.assertAlmostEqual(search.results([trade, trade])[0][1], 0.20)
        self.assertAlmostEqual(search.results([trade], "fixed")[0][1], 0.0975)

    def test_nearby_puts_the_numbers_back(self):
        before = dict(ideas.N)
        views = ideas.views(random_days(20, 2), set())
        self.assertEqual(len(search.nearby(4, views, {})), 4)
        self.assertEqual(before, ideas.N)

    def test_luck_is_near_the_middle(self):
        days = random_days(150, 8)
        views, order = ideas.views(days, set()), {d.name: i for i, d in enumerate(days)}
        self.assertTrue(2 < search.control(ideas.trades(2, views, order), views, order, 200) < 98)


if __name__ == "__main__":
    unittest.main()
