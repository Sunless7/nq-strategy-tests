# Changes one part of the strategy at a time. The list and the way it is judged are in parts-test.md.
import csv
import os
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor
from statistics import mean, stdev

from . import prices, settings as S, strategy

FAR = 1_000_000
TESTS = [("Your strategy", {}),
         ("1  Without the 1-hour check", {"HOUR_CHECK": False}),
         ("2  Against the bias", {"AGAINST_BIAS": True}),
         ("3  Without key levels", {"NEED_LEVEL": False}),
         ("4  Gaps of any size", {"PART_OF_LEG": 0}),
         ("5  Only gaps of 20% or more", {"PART_OF_LEG": 0.20}),
         ("6  Only the 5-minute chart", {"ENTRY_CHARTS": (5,)}),
         ("7  Only the 1-minute chart", {"ENTRY_CHARTS": (1,)}),
         ("8  No gap, enter at 10:00", {"at_ten": True}),
         ("9  No break-even move", {"YOUR_BREAK_EVEN": FAR}),
         ("10 No target, hold to 15:55", {"YOUR_TARGET": FAR}),
         ("11 All distances twice as far", {"YOUR_STOP": 125, "YOUR_TARGET": 250, "YOUR_BREAK_EVEN": 150}),
         ("12 Entries until 10:00", {"LAST_ENTRY": 10 * 3600}),
         ("13 Entries after 10:00", {"FIRST_ENTRY": 10 * 3600 + 60})]
COSTS = ("SLIP_ENTRY", "SLIP_STOP", "SLIP_CLOSE", "FEE")


def at_ten(setup):  # Test 8: one trade with the bias at 10:00
    index = bisect_left(setup.times, setup.day.midnight + 10 * 3600)
    plan = strategy.make_plan(setup, "you", setup.bars[index][1] + S.SLIP_ENTRY, 0)
    return [strategy.simulate(setup, index, plan)[4] / plan[0]]


def one(number, days=None, rolls=None):  # Returns [(day, R after costs, R without costs)] per trade
    changes = dict(TESTS[number][1])
    fixed_time = changes.pop("at_ten", False)
    before = {name: getattr(S, name) for name in (*changes, *COSTS)}
    try:
        for name, value in changes.items():
            setattr(S, name, value)
        if days is None:  # Only the practice years. The locked ones are not even opened
            days = prices.load(S.LONG_PRICES, S.PRACTICE[0], S.PRACTICE[1])
            rolls = prices.find_rolls(days, S.LONG_PRICES)
        setups = [s for s in (strategy.prepare(days, i, rolls, True)[0] for i in range(len(days))) if s]
        both = []
        for free in (False, True):
            if free:
                for name in COSTS:
                    setattr(S, name, 0)
            both.append([(s.day.name, r) for s in setups for r in
                         (at_ten(s) if fixed_time else [t.r for t in strategy.trade_day(s, "AB", "you")])])
        return both
    finally:
        for name, value in before.items():
            setattr(S, name, value)


def run():
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        return list(pool.map(one, range(len(TESTS))))


def judge(rows):  # rows: [(day, R)]. Returns the numbers and if it is a candidate
    values = [r for _, r in rows]
    if len(values) < 2:
        return {"trades": len(values), "mean": 0, "error": 0, "total": sum(values), "early": 0, "late": 0, "candidate": False}
    error = stdev(values) / len(values) ** 0.5
    halves = [[r for day, r in rows if (day < "2020") == early] for early in (True, False)]
    early, late = (mean(h) if h else 0 for h in halves)
    return {"trades": len(values), "mean": mean(values), "error": error, "total": sum(values), "early": early, "late": late,
            "candidate": len(values) >= 100 and mean(values) >= 2 * error and early > 0 and late > 0}


def show(results, path):
    print(f"{'Test':<32}{'Trades':>7}{'R/trade':>9}{'+-':>7}{'Total R':>9}{'2016-19':>9}{'2020-22':>9}{'No costs':>10}  Candidate")
    lines = []
    for (name, _), (paid, free) in zip(TESTS, results):
        n, f = judge(paid), judge(free)
        print(f"{name:<32}{n['trades']:>7}{n['mean']:>+9.3f}{n['error']:>7.3f}{n['total']:>+9.1f}{n['early']:>+9.3f}{n['late']:>+9.3f}"
              f"{f['mean']:>+10.3f}  {'YES' if n['candidate'] else 'no'}")
        lines.append([name, n["trades"], round(n["mean"], 4), round(n["error"], 4), round(n["total"], 1), round(n["early"], 4),
                      round(n["late"], 4), round(f["mean"], 4), n["candidate"]])
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["test", "trades", "r_per_trade", "error", "total_r", "2016_2019", "2020_2022", "without_costs",
                                     "candidate"], *lines])
