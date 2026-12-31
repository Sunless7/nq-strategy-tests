import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from nq import luck, prices, settings as S, strategy
from nq.candles import Gap, bias, build, find_gaps, flip
from nq.madeup import random_days

M = 10 * 86400            # Midnight of a made-up day
OPEN = M + S.OPEN


def candle(n, o, h, l, c, minutes=60):
    return (n * minutes * 60, o, h, l, c)


class Candles(unittest.TestCase):
    def test_four_hour_candles_start_at_18(self):
        start = M - 6 * 3600
        bars = [(start + 60 * i, 1, 1, 1, 1) for i in range(23 * 60)]
        hours = [(c[0] - M) // 3600 % 24 for c in build(bars, 240)]
        self.assertEqual(hours, [18, 22, 2, 6, 10, 14])

    def test_big_candle_keeps_open_high_low_close(self):
        bars = [(M, 10, 12, 9, 11), (M + 60, 11, 15, 10, 14), (M + 120, 14, 14, 5, 6)]
        self.assertEqual(build(bars, 5), [(M, 10, 15, 5, 6)])

    def test_bullish_and_bearish_gap(self):
        up = [candle(0, 1, 10, 0, 9), candle(1, 9, 20, 8, 19), candle(2, 19, 25, 14, 24)]
        gap, = find_gaps(up, 60)
        self.assertEqual((gap.way, gap.low, gap.high, gap.formed), (1, 10, 14, 3 * 3600))
        gap, = find_gaps(flip(up), 60)
        self.assertEqual((gap.way, gap.low, gap.high), (-1, -14, -10))

    def test_tiny_gap_is_ignored(self):
        self.assertEqual(find_gaps([candle(0, 1, 10, 0, 9), candle(1, 9, 20, 8, 19), candle(2, 19, 25, 10.5, 24)], 60), [])


class Bias(unittest.TestCase):
    up = [candle(0, 1, 10, 0, 9), candle(1, 9, 20, 8, 19), candle(2, 19, 25, 14, 24)]  # Bullish gap from 10 to 14

    def test_gap_alone_says_nothing(self):
        self.assertEqual(bias(self.up, 60, 24), 0)

    def test_held_gap_is_bullish_and_mirror_is_bearish(self):
        held = self.up + [candle(3, 24, 24, 12, 18)]
        self.assertEqual(bias(held, 60, 24), 1)
        self.assertEqual(bias(flip(held), 60, 24), -1)

    def test_broken_gap_turns_it_around(self):
        self.assertEqual(bias(self.up + [candle(3, 24, 24, 5, 8)], 60, 24), -1)

    def test_closing_inside_the_gap_is_no_signal(self):
        self.assertEqual(bias(self.up + [candle(3, 24, 24, 11, 12)], 60, 24), 0)

    def test_old_signals_are_forgotten(self):
        quiet = [candle(n, 20, 21, 19, 20) for n in range(4, 40)]
        self.assertEqual(bias(self.up + [candle(3, 24, 24, 12, 18)] + quiet, 60, 24), 0)


def make_setup(path, levels=((900, 905),), way=1):
    # "path" is a list of (open, high, low, close) from 9:30 on. After it the price stands still
    before = [(OPEN - 60 * n, 1000, 1000.5, 999.5, 1000) for n in range(90, 0, -1)]
    bars = before + [(OPEN + 60 * i, *p) for i, p in enumerate(path)]
    last = bars[-1][4]
    while bars[-1][0] < M + S.FLAT + 300:
        bars.append((bars[-1][0] + 60, last, last + .25, last - .25, last))
    day = prices.Day("1970-01-11", bars if way == 1 else flip(bars))
    gaps = {}
    for minutes in S.ENTRY_CHARTS:
        candles = build(bars, minutes)
        gaps[minutes] = [(g, next((c[0] + minutes * 60 for c in candles[g.index + 1:] if c[4] > g.high), None))
                         for g in find_gaps(candles, minutes) if g.way == -1]
    closes = {c[0] + 300: c[4] for c in build(bars, 5)}
    return strategy.Setup(day, way, [Gap(1, a, b, 0, 0, 0, 60) for a, b in levels], bars, [b[0] for b in bars], gaps, closes)


# A leg down with a 1-minute bearish gap from 996 to 998, a low at 994, then back up through the gap
LEG = [(1000, 1000, 999, 999), (999, 999, 998, 998), (998, 998, 995, 995), (995, 996, 994, 995)]
UP = [(995, 999, 995, 998.5), (999, 1001, 999, 1000), (1000, 1010, 1000, 1009)]


class Entries(unittest.TestCase):
    def setUp(self):  # These prices are near 1,000, so a normal stop is a bigger part of the price than on NQ
        limit = mock.patch.object(S, "MAX_STOP", 0.05)
        limit.start()
        self.addCleanup(limit.stop)

    def test_entry_b(self):
        trade, = strategy.trade_day(make_setup(LEG + UP), "AB", 1)
        self.assertEqual((trade.kind, trade.chart, trade.way), ("B", 1, 1))
        self.assertEqual(trade.signal, OPEN + 5 * 60)       # The candle that closed at 998.5 was finished then
        self.assertEqual(trade.entry, 999 + S.SLIP_ENTRY)   # The next opening price, one tick worse
        self.assertEqual(trade.stop, 994 - S.TICK)
        self.assertEqual(trade.target, trade.entry + (trade.entry - trade.stop))
        self.assertEqual(trade.reason, "Target")
        self.assertAlmostEqual(trade.points, trade.target - trade.entry - S.FEE)

    def test_sell_is_the_mirror(self):
        trade, = strategy.trade_day(make_setup(LEG + UP, way=-1), "AB", 1)
        self.assertEqual((trade.way, trade.entry, trade.stop), (-1, -(999 + S.SLIP_ENTRY), -(994 - S.TICK)))
        self.assertLess(trade.target, trade.entry)

    def test_touching_the_level_makes_it_entry_a(self):
        setup = make_setup(LEG + UP, levels=((990, 994.5),))
        trade, = strategy.trade_day(setup, "AB", 1)
        self.assertEqual(trade.kind, "A")
        self.assertEqual(strategy.trade_day(setup, "B", 1), [])

    def test_switches_for_the_parts_test(self):
        path = LEG + UP
        self.assertEqual(strategy.trade_day(make_setup(path, levels=()), "AB", "you")[0].level, ())  # Works without levels
        first = strategy.trade_day(make_setup(path), "AB", "you")[0].signal
        with mock.patch.object(S, "FIRST_ENTRY", S.OPEN + first - OPEN + 60):
            self.assertEqual([t for t in strategy.trade_day(make_setup(path), "AB", "you") if t.signal == first], [])
        days = random_days(60, seed=5)
        def ways():
            return {s.day.name: s.way for s in (strategy.prepare(days, i, set())[0] for i in range(12, 60)) if s}
        with mock.patch.object(S, "NEED_LEVEL", False):
            normal = ways()
            with mock.patch.object(S, "AGAINST_BIAS", True):
                self.assertEqual(ways(), {name: -way for name, way in normal.items()})
            with mock.patch.object(S, "HOUR_CHECK", False):
                self.assertGreater(len(ways()), len(normal))
        self.assertGreater(len(normal), 0)

    def test_small_gap_is_ignored(self):  # The 2-point gap is a third of the 6-point move, but not a tenth of a 25-point one
        deep = LEG + [(995, 995, 975, 976), (976, 1001, 976, 1000), (1000, 1010, 1000, 1009)]
        self.assertEqual([t for t in strategy.trade_day(make_setup(deep), "AB", "you") if t.gap[:2] == (996, 998)], [])
        with mock.patch.object(S, "PART_OF_LEG", 0.05):
            self.assertEqual(strategy.trade_day(make_setup(deep), "AB", "you")[0].gap[:2], (996, 998))

    def test_gap_from_before_the_open_is_ignored(self):
        setup = make_setup(LEG + UP)
        early = Gap(-1, 990, 998.25, OPEN - 300, OPEN + 300, 0, 5)
        with mock.patch.object(strategy, "find_gaps", return_value=[early]), mock.patch.object(strategy, "bias", return_value=1), \
                mock.patch.object(strategy, "key_levels", return_value=setup.levels):
            ready, _ = strategy.prepare([setup.day], 0, set())
        self.assertEqual(ready.gaps[5], [])

    def test_biggest_gap_on_the_chart_is_used(self):
        small, big = Gap(-1, 996, 997, OPEN + 60, OPEN + 180, 0, 1), Gap(-1, 997, 999.5, OPEN, OPEN + 120, 0, 1)
        setup = make_setup(LEG + UP)
        setup.gaps = {5: [], 3: [], 1: [(small, None), (big, None)]}
        self.assertEqual(strategy.pick_gap(setup, OPEN + 240, strategy.find_leg(setup, OPEN + 240))[0], big)

    def test_broken_level_means_no_trade(self):
        path = LEG + [(995, 995, 990, 990)] + [(990, 999, 990, 998.5)] + UP[1:]  # The first 5 minutes close at 990
        self.assertEqual(strategy.trade_day(make_setup(path, levels=((992, 996),)), "AB", "you"), [])   # Closed below it
        held = strategy.trade_day(make_setup(path, levels=((985, 996),)), "AB", "you")                  # Closed inside it
        self.assertEqual(held[0].kind, "A")

    def test_five_minute_gap_has_priority(self):
        path = []
        for o, h, l, c in ((1000, 1000, 998, 998), (998, 998, 990, 990), (990, 992, 988, 990)):  # 5m gap from 992 to 998
            path += [(o, h, l, (o + c) / 2)] + [((o + c) / 2, h, l, (o + c) / 2)] * 3 + [((o + c) / 2, h, l, c)]
        small_gap_up = [(990, 995, 990, 995)] * 5             # Closes above every small gap, not above 998
        through = [(995, 999, 995, 999)] * 5
        setup = make_setup(path + small_gap_up + through + [(999, 1030, 999, 1030)])
        self.assertTrue(any(g.low == 992 and g.high == 998 for g, _ in setup.gaps[5]))
        trade = strategy.trade_day(setup, "AB", 1)[0]
        self.assertEqual((trade.chart, trade.signal), (5, OPEN + 25 * 60))

    def test_stop_and_target_in_one_candle_is_a_loss(self):
        trade = strategy.trade_day(make_setup(LEG + UP[:1] + [(999, 1020, 980, 1000)]), "AB", 1)[0]
        self.assertEqual(trade.reason, "Stop")
        self.assertEqual(trade.exit, 994 - S.TICK - S.SLIP_STOP)

    def test_no_entry_after_eleven(self):
        wait = [(1000, 1000.25, 999.75, 1000)] * 90
        self.assertEqual(strategy.trade_day(make_setup(wait + LEG + UP), "AB", 1), [])

    def test_open_trade_is_closed_at_1555(self):
        flat = strategy.trade_day(make_setup(LEG + UP[:1] + [(999, 999.5, 998.5, 999)]), "AB", 1)[0]
        self.assertEqual((flat.reason, flat.closed), ("End of day", M + S.FLAT))

    def test_your_exits(self):
        up = LEG + UP[:1]                                    # Entry at 999.25, so 1074.25 moves the stop
        def run(*later):
            return strategy.trade_day(make_setup(up + list(later)), "AB", "you")[0]
        won = run((999, 1000, 999, 1000), (1000, 1125, 1000, 1125))
        self.assertEqual((won.stop, won.target, won.reason), (999.25 - 62.5, 999.25 + 125, "Target"))
        self.assertEqual(won.points * S.POINT * S.CONTRACTS, 500 - 3)      # $500 minus the fees of 2 contracts
        lost = run((999, 1000, 999, 1000), (1000, 1074, 930, 930))         # 1074 is just too low to move the stop
        self.assertEqual((lost.reason, lost.exit), ("Stop", 999.25 - 62.5 - S.SLIP_STOP))
        even = run((999, 1000, 999, 1000), (1000, 1074.25, 1000, 1070), (1070, 1070, 930, 930))
        self.assertEqual((even.reason, even.exit), ("Break-even", 999.25 - S.SLIP_STOP))

    def test_your_exits_shrink_on_older_years(self):
        setup = make_setup(LEG + UP)
        setup.scale = True
        stop, target, safe = strategy.make_plan(setup, "you", 15000, 0)
        self.assertEqual((stop, target, safe), (31.25, 62.5, 37.5))

    def test_too_wide_stop_is_skipped(self):
        with mock.patch.object(S, "MAX_STOP", 0.001):
            self.assertEqual(strategy.trade_day(make_setup(LEG + UP), "AB", 1), [])


class WholeRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.days = random_days(500)
        cls.setups = {}
        for i in range(12, len(cls.days)):
            setup, _ = strategy.prepare(cls.days, i, set())
            if setup:
                cls.setups[setup.day.name] = setup

    def test_daily_limits(self):
        for setup in self.setups.values():
            trades = strategy.trade_day(setup, "AB", 1)
            self.assertLessEqual(len(trades), 2)
            self.assertTrue(all(t.points <= 0 for t in trades[:-1]))
            for a, b in zip(trades, trades[1:]):
                self.assertGreater(b.opened, a.closed)

    def test_random_prices_make_nothing(self):  # A profit here would mean the program looks into the future
        with mock.patch.multiple(S, SLIP_ENTRY=0, SLIP_STOP=0, SLIP_CLOSE=0, FEE=0):
            for size in S.EXITS:
                r = [t.r for setup in self.setups.values() for t in strategy.trade_day(setup, "AB", size)]
                mean = sum(r) / len(r)
                error = (sum((x - mean) ** 2 for x in r) / len(r) / len(r)) ** .5
                print(f"\n  random prices, exits {size}: {len(r)} trades, {mean:+.3f} R, error {error:.3f}")
                self.assertGreater(len(r), 100)
                self.assertLess(abs(mean), 3 * error)

    def test_later_prices_never_change_an_entry(self):
        checked = 0
        for i in range(12, 150):
            setup = self.setups.get(self.days[i].name)
            trades = strategy.trade_day(setup, "AB", 1) if setup else []
            if not trades:
                continue
            seen = trades[0]
            # Same day, but every price after the entry is different
            bars = [b if b[0] <= seen.opened else (b[0], *(p + 777 for p in b[1:])) for b in self.days[i].bars]
            changed = self.days[:i] + [prices.Day(self.days[i].name, bars)]
            again = strategy.trade_day(strategy.prepare(changed, i, set())[0], "AB", 1)[0]
            self.assertEqual((again.kind, again.chart, again.signal, again.entry, again.stop),
                             (seen.kind, seen.chart, seen.signal, seen.entry, seen.stop))
            checked += 1
        self.assertGreater(checked, 20)

    def test_luck_can_not_be_beaten_on_random_prices(self):
        trades = [t for s in self.setups.values() for t in strategy.trade_day(s, "AB", 1)]
        result = luck.compare(trades, self.setups, runs=200)
        self.assertTrue(0.1 < result["entry"] < 99.9 and 0.1 < result["way"] < 99.9, result)


class Prices(unittest.TestCase):
    def test_databento_style_file(self):
        with tempfile.TemporaryDirectory() as folder:
            file, out = Path(folder) / "nq.csv", Path(folder) / "out"
            with open(file, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["ts_event", "rtype", "publisher_id", "instrument_id", "open", "high", "low", "close", "volume", "symbol"])
                w.writerow(["2024-07-01T13:30:00.000000000Z", 33, 1, 111, 100, 102, 99, 101, 5, "NQU4"])   # Summer: 9:30
                w.writerow(["2024-12-02T14:30:00.000000000Z", 33, 1, 222, 100, 102, 99, 101, 5, "NQH5"])   # Winter: 9:30
                w.writerow(["2024-12-02T14:31:00.000000000Z", 33, 1, 222, 100, 90, 99, 101, 5, "NQH5"])    # High too low
            self.assertEqual(prices.import_csv(file, out), (2, 2, 1))
            for day in prices.load(out):
                self.assertEqual(day.bars[0][0], day.open)
            self.assertEqual(prices.find_rolls(prices.load(out), out), {"2024-12-02"})

    def load_rows(self, rows, head="ts_event,instrument_id,open,high,low,close,volume,symbol"):
        with tempfile.TemporaryDirectory() as folder:
            file, out = Path(folder) / "nq.csv", Path(folder) / "out"
            file.write_text(head + "\n" + "\n".join(rows))
            prices.import_csv(file, out)
            days = prices.load(out)
            return {d.name: [bar[1] for bar in d.bars] for d in days}, prices.find_rolls(days, out)

    def test_file_with_every_contract(self):  # Moves on the day after the new contract traded the most, and stays there
        def rows(day, old, new):
            return [f"2024-12-{day}T15:00:00Z,1,100,100,100,100,{old},NQZ4", f"2024-12-{day}T15:00:00Z,2,120,120,120,120,{new},NQH5",
                    f"2024-12-{day}T15:00:00Z,3,20,20,20,20,9999,NQZ4-NQH5"]
        days, rolls = self.load_rows(rows(11, 90, 10) + rows(12, 40, 60) + rows(13, 50, 40) + rows(16, 90, 10) + rows(17, 90, 10))
        self.assertEqual(days, {"2024-12-11": [100], "2024-12-12": [100], "2024-12-13": [120], "2024-12-16": [120], "2024-12-17": [120]})
        self.assertEqual(rolls, {"2024-12-13"})

    def test_contract_names_come_back_after_ten_years(self):
        days, _ = self.load_rows([f"{d}T15:00:00Z,{i},{p},{p},{p},{p},{v},{n}" for d, i, p, v, n in (
            ("2016-03-10", 1, 100, 50, "NQH6"), ("2016-03-10", 2, 110, 90, "NQM6"), ("2016-03-11", 2, 110, 90, "NQM6"),
            ("2016-06-10", 2, 110, 10, "NQM6"), ("2016-06-10", 3, 120, 90, "NQU6"), ("2016-06-13", 3, 120, 90, "NQU6"),
            ("2026-03-02", 9, 500, 90, "NQH6"), ("2026-03-02", 8, 510, 10, "NQM6"))])
        self.assertEqual(days["2026-03-02"], [500])

    def test_several_contracts_without_names_are_refused(self):
        with self.assertRaises(prices.PriceProblem):
            self.load_rows(["2024-12-11T15:00:00Z,1,1,1,1,1,1", "2024-12-11T15:00:00Z,2,1,1,1,1,1"],
                           "ts_event,instrument_id,open,high,low,close,volume")

    def test_prices_that_are_not_decimal_are_refused(self):
        with self.assertRaises(prices.PriceProblem):
            self.load_rows(["2024-12-11T15:00:00Z,1,21000000000000,21000000000000,21000000000000,21000000000000,1,NQZ4"])

    def test_two_contracts_in_one_file_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "nq.csv"
            line = "2024-07-01T13:30:00Z,100,102,99,101\n"
            file.write_text("ts_event,open,high,low,close\n" + line * 2)
            with self.assertRaises(prices.PriceProblem):
                prices.import_csv(file, Path(folder) / "out")

    def test_history_stops_at_a_contract_change(self):
        days = random_days(30)
        with mock.patch.object(strategy, "bias", side_effect=lambda c, m, n: self.seen.append(c[0][0]) or 1):
            self.seen = []
            strategy.prepare(days, 25, {days[23].name})
        self.assertGreaterEqual(min(self.seen), days[23].bars[0][0])

    def test_short_day_is_skipped(self):
        day = random_days(1)[0]
        short = prices.Day(day.name, [b for b in day.bars if b[0] < day.midnight + 13 * 3600])
        self.assertEqual(day.problem(), "")
        self.assertIn("closed early", short.problem())


if __name__ == "__main__":
    unittest.main()
