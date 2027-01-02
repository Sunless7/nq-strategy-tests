import unittest
from datetime import date

from nq import ideas, paper
from nq.madeup import random_days
from tests.test_ideas import path, view


def day(name, end):  # A day that goes from 10,000 to "end" in a straight line
    return path(view(name=name), [(0, 10000), (390, end)])


WEAK, STRONG = 9900, 10100


class Following(unittest.TestCase):
    def rows(self, *days):
        return paper.follow([day(*d) for d in days], "2026-10-01")

    def test_sells_the_next_day_after_a_strong_close(self):  # From Friday to Monday
        row, = self.rows(("2026-10-09", WEAK), ("2026-10-12", STRONG))
        self.assertEqual((row["status"], row["exit_day"], row["nights"]), ("closed", "2026-10-12", 1))

    def test_waits_one_more_day_after_another_weak_close(self):
        rows = self.rows(("2026-10-06", WEAK), ("2026-10-07", WEAK), ("2026-10-08", WEAK))
        self.assertEqual([(r["day"], r["status"], r.get("exit_day")) for r in rows],
                         [("2026-10-06", "closed", "2026-10-08"), ("2026-10-08", "open", None)])

    def test_stays_open_until_the_prices_are_there(self):
        self.assertEqual(self.rows(("2026-10-06", WEAK))[0]["status"], "open")
        self.assertEqual(self.rows(("2026-10-06", WEAK), ("2026-10-07", WEAK))[0]["status"], "open")

    def test_missing_day_is_not_counted(self):
        row = self.rows(("2026-10-06", WEAK), ("2026-10-08", STRONG))[0]
        self.assertEqual(row["status"], "missing")
        self.assertEqual(paper.as_trades([row]), [])

    def test_no_trade_before_holidays_and_contract_changes(self):
        for name in ("2026-11-24", "2026-11-25", "2026-12-10", "2026-12-14", "2026-12-15", "2026-12-22"):
            self.assertEqual(self.rows((name, WEAK))[0]["status"], "skipped", name)
        self.assertEqual(self.rows(("2026-12-16", WEAK))[0]["status"], "open")

    def test_strong_close_is_no_signal_and_old_days_do_not_count(self):
        self.assertEqual(self.rows(("2026-10-06", STRONG), ("2026-09-30", WEAK)), [])


class List(unittest.TestCase):
    def test_the_list_only_gets_results(self):
        first = {"day": "2026-10-06", "status": "open", "why": "", "entry": 100.0, "size": 10.0}
        rows = paper.update([], [first], "monday")
        self.assertEqual((rows[0]["live"], rows[0]["added"]), (True, "monday"))
        closed = {**first, "entry": 90.0, "status": "closed", "exit_day": "2026-10-07", "exit": 110.0, "nights": 1}
        rows = paper.update(rows, [closed], "friday")
        self.assertEqual((rows[0]["entry"], rows[0]["exit"], rows[0]["live"], rows[0]["added"]), (100.0, 110.0, True, "monday"))
        self.assertEqual(paper.update(rows, [{**closed, "exit": 500.0}], "later"), rows)
        self.assertEqual(paper.update(rows, [], "later"), rows)
        self.assertFalse(paper.update([], [closed], "now")[0]["live"])
        self.assertEqual(paper.update([], [{**first, "status": "skipped"}], "now"), [])

    def test_verdict(self):
        def trades(count, gain):
            return [ideas.Trade(f"{i:04}", 1, 389, 10000.0, 1829, 10000.0 + gain + i % 2, False, 100.0) for i in range(count)]
        self.assertEqual(paper.verdict([], [], {})[0], "Not known yet")
        self.assertEqual(paper.verdict(trades(20, 30), [], {})[0], "Not known yet")
        self.assertEqual(paper.verdict(trades(60, 0), [], {})[0], "Give up")
        self.assertEqual(paper.verdict(trades(10, -100), [], {})[0], "Give up")


class Opening(unittest.TestCase):
    def test_follows_the_first_five_minutes(self):
        up = path(view(name="2026-10-06"), [(0, 10000), (5, 10010), (390, 10050)])
        down = path(view(name="2026-10-07"), [(0, 10000), (5, 9990), (100, 10005), (390, 10005)])
        rows = paper.follow_open([up, down, view(name="2026-10-08")])
        self.assertEqual([(r["day"], r["way"], r["entry"], r["why"]) for r in rows],
                         [("2026-10-06", 1, 10010, "16:00"), ("2026-10-07", -1, 9990, "stop")])
        win, loss = paper.open_trades(rows)
        self.assertAlmostEqual(paper.dollars(win), (40 - 1.001) * 2)
        self.assertAlmostEqual(paper.dollars(loss), (-10 - 0.999) * 2, delta=0.5)

    def test_own_limits(self):
        def trades(count, gain):
            return [ideas.Trade(f"{i:04}", -1, 5, 10000.0, 390, 10000.0 - gain - i % 2, False, 100.0) for i in range(count)]
        self.assertEqual(paper.verdict(trades(499, 0), [], {}, paper.OPENING)[0], "Not known yet")
        self.assertEqual(paper.verdict(trades(500, 0), [], {}, paper.OPENING)[0], "Give up")
        self.assertEqual(paper.verdict(trades(8, -100), [], {}, paper.OPENING)[0], "Give up")


class Gap(unittest.TestCase):
    def test_gap_that_stays_open(self):  # Opens 20 points up, breaks the first 5 minutes, then reaches the target
        v = path(view(name="2026-10-06", last_close=9980.0), [(0, 10000), (5, 10005), (10, 10010), (60, 10060), (390, 10060)])
        trade, = paper.gap_stays_open(v)
        self.assertEqual((trade.way, trade.stopped), (1, False))
        self.assertAlmostEqual(trade.exit - trade.entry, 24)
        self.assertEqual(paper.gap_stays_open(view()), [])


class NoTrade(unittest.TestCase):
    def gap(self, points, close=9980.0):
        return path(view(name="2026-10-06", last_close=close), points)

    def check(self, v, reason, start, way):
        found, begin = paper.gap_no(v)
        self.assertEqual((found, begin), (reason, start))
        self.assertEqual(paper.gap_stays_open(v), [])
        row, = paper.no_trades([v], paper.gap_stays_open, paper.gap_no)
        self.assertEqual((row["no"], row["status"], row["start"], row["way"], row["entry"]), (reason, "none", start, way, v.o[start]))
        return row

    def test_reasons_of_the_gap(self):
        self.check(self.gap([(0, 10000), (390, 10000)], 9995.0), paper.SMALL, 6, 1)
        self.check(self.gap([(0, 10000), (5, 10005), (60, 10000), (390, 10000)]), paper.NO_BREAK, 60, 1)
        self.check(self.gap([(0, 10000), (3, 9985), (390, 9985)]), paper.BACK, 6, 1)  # Known before 9:36, but no trade before that
        self.check(self.gap([(0, 10000), (20, 10000), (30, 9980), (390, 9980)]), paper.BACK, 25, 1)  # At 9990 in minute 24
        self.check(self.gap([(0, 10000), (20, 10000), (30, 10020), (390, 10020)], 10020.0), paper.BACK, 25, -1)  # The mirror

    def test_what_if_uses_the_same_stop_and_target(self):
        row = self.check(self.gap([(0, 10000), (6, 10000), (60, 10054), (390, 10054)], 9995.0), paper.SMALL, 6, 1)
        self.assertEqual((row["exit"], row["why"]), (10024, "target"))
        self.assertAlmostEqual(paper.dollars(paper.open_trades([row])[0]), (24 - 1) * 2)

    def test_no_gap_has_no_what_if(self):
        row, = paper.no_trades([view(name="2026-10-06")], paper.gap_stays_open, paper.gap_no)
        self.assertEqual(row["no"], paper.SMALL)
        self.assertNotIn("entry", row)

    def test_reasons_of_the_opening_range(self):
        flat = view(name="2026-10-06")
        past = path(view(name="2026-10-07"), [(0, 10000), (5, 10010), (390, 10010)])
        past.o[5] = past.l[5] = 9990.0
        rows = paper.no_trades([flat, past], ideas.orb5, paper.open_no)
        self.assertEqual([r["no"] for r in rows], [paper.FLAT, paper.PAST])
        self.assertTrue(all("entry" not in r for r in rows))

    def test_every_day_has_a_trade_or_a_reason(self):
        views = ideas.views(random_days(400, seed=4), set())
        for rule, no in ((paper.gap_stays_open, paper.gap_no), (ideas.orb5, paper.open_no)):
            for v in views:
                self.assertEqual(bool(rule(v)), no(v)[0] is None, v.name)
            days = sorted([r["day"] for r in paper.follow_open(views, "2020", rule)] + [r["day"] for r in paper.no_trades(views, rule, no, "2020")])
            self.assertEqual(days, [v.name for v in views])

    def test_what_if_does_not_use_the_future(self):  # Changing the prices before the entry's end must not move the entry
        for v in ideas.views(random_days(300, seed=9), set()):
            reason, start = paper.gap_no(v)
            if reason in (None, paper.NO_BREAK) or start >= 390:
                continue
            later = path(v, [(start, v.o[start] + 500), (390, v.o[start] + 900)])
            self.assertEqual(paper.gap_no(later), (reason, start))

    def test_days_without_a_verdict(self):
        seen = [view(name=n) for n in ("2026-11-24", "2026-11-25", "2026-12-01")]
        self.assertEqual(paper.not_judged(seen, "2026-12-02", "2026-11-23"),
                         ["2026-11-23", "2026-11-26", "2026-11-27", "2026-11-30", "2026-12-02"])

    def test_the_log_is_never_changed(self):
        v = self.gap([(0, 10000), (390, 10000)], 9995.0)
        rows = paper.update([], paper.no_trades([v], paper.gap_stays_open, paper.gap_no), "monday")
        self.assertEqual((rows[0]["added"], rows[0]["live"]), ("monday", False))
        self.assertEqual(paper.update(rows, [{**rows[0], "no": "other", "exit": 1.0}], "friday"), rows)


class Lost(unittest.TestCase):
    def test_market_day_before(self):
        for name, before in (("2026-11-06", "2026-11-05"), ("2026-11-09", "2026-11-06"), ("2026-12-28", "2026-12-24"), ("2027-01-04", "2026-12-31")):
            self.assertEqual(paper.day_before(name), before)

    def test_normal_days_and_lost_days(self):
        whole = {"2026-11-04", "2026-11-06", "2026-11-09", "2026-11-25", "2026-11-30", "2026-12-11", "2026-12-14"}
        unknown = ["2026-11-05", "2026-11-06", "2026-11-09", "2026-11-26", "2026-11-27", "2026-11-30", "2026-12-14"]
        why = paper.why_unknown(unknown, whole, {"2026-12-14"})
        self.assertEqual(list(why), unknown)
        self.assertEqual(why["2026-11-05"], (True, "prices are missing"))
        self.assertEqual(why["2026-11-06"], (True, "prices for 2026-11-05 are missing"))
        self.assertEqual(why["2026-11-09"], (True, "prices before 9:30 are missing"))  # Both days are whole from 9:30 to 16:00
        self.assertEqual(why["2026-11-26"], (False, "a short day"))
        self.assertEqual(why["2026-11-27"], (False, "a short day"))
        self.assertEqual(why["2026-11-30"], (False, "the day after a short day"))
        self.assertEqual(why["2026-12-14"], (False, "a new contract"))

    def test_a_lost_day_stays_on_the_list(self):
        rows = paper.update([], paper.lost_days({"2026-11-05": (True, "prices are missing"), "2026-11-26": (False, "a short day")}), "monday")
        self.assertEqual([(r["day"], r["why"]) for r in rows], [("2026-11-05", "prices are missing")])
        self.assertEqual(paper.update(rows, [], "friday"), rows)

    def test_with_and_without_the_days_that_came_later(self):
        trades = [ideas.Trade(f"2026-11-{d:02}", 1, 5, 10000.0, 390, 10000.0 + gain, False, 100.0) for d, gain in ((4, 51), (5, -99), (6, 11))]
        rows = [{"day": "2026-11-05"}, {"day": "2026-11-12"}]
        self.assertEqual(paper.without_late(trades, rows, ["2026-11-05", "2026-11-12"]), [])  # Still lost
        line, = paper.without_late(trades, rows, ["2026-11-12"])
        self.assertIn("2026-11-05", line)
        self.assertIn(paper.score([trades[0], trades[2]]), line)
        self.assertNotIn("2026-11-12", line)
        self.assertIn("no trade on them", paper.without_late(trades[:1], rows, ["2026-11-12"])[0])

    def test_summary_splits_them(self):
        why = {"2026-11-05": (True, "prices are missing"), "2026-11-26": (False, "a short day"), "2026-11-27": (False, "a short day")}
        text = " ".join(paper.no_summary([], why, []))
        self.assertIn("3 days can't be judged", text)
        self.assertIn("2 normal", text)
        self.assertIn("1 lost to missing prices: 2026-11-05", text)

    def test_no_trade_without_yesterday(self):  # A day that is not in the files at all also loses the day after it
        views = [view(name=n) for n in ("2026-11-04", "2026-11-06", "2026-11-09")]
        kept = paper.with_yesterday(views, {"2026-11-03", "2026-11-04", "2026-11-06", "2026-11-09"})
        self.assertEqual([v.name for v in kept], ["2026-11-04", "2026-11-09"])


class Account(unittest.TestCase):
    def line(self, *points):  # One trade a day with this many points
        trades = [ideas.Trade(f"{i:04}", 1, 5, 10000.0, 390, 10000.0 + p + 1, p < 0, 100.0) for i, p in enumerate(points)]
        return paper.account(trades, [])

    def test_counts_and_goes_on(self):
        self.assertIn("1 evaluations failed, 0 passed", self.line(-250, -250, 50))
        self.assertIn("an evaluation at +100 dollars, 1,000 dollars above", self.line(-250, -250, 50))
        self.assertIn("0 evaluations failed, 1 passed", self.line(160, 160, 160, 160, 50))
        self.assertIn("a funded account at +100", self.line(160, 160, 160, 160, 50))
        self.assertIn("1 payouts", self.line(*[160] * 9))


class Calendar(unittest.TestCase):
    def test_holidays(self):
        for day_off in ((2026, 4, 3), (2026, 7, 3), (2026, 11, 26), (2026, 11, 27), (2026, 12, 24), (2026, 12, 25), (2027, 1, 1), (2027, 3, 26)):
            self.assertIn(date(*day_off), paper.holidays(day_off[0]))
        self.assertNotIn(date(2021, 12, 31), paper.holidays(2021))

    def test_closed_days_are_jumped_over(self):
        self.assertEqual(paper.next_days("2026-12-31"), [date(2027, 1, 4), date(2027, 1, 5)])
        self.assertEqual(paper.next_days("2027-03-25"), [date(2027, 3, 29), date(2027, 3, 30)])  # Good Friday
        self.assertEqual(paper.next_days("2026-04-02")[0], date(2026, 4, 3))  # Good Friday with a short session


if __name__ == "__main__":
    unittest.main()
