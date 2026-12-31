# Runs the 22 strategies of ideas.py and judges them with the rules from new-strategies.md.
import csv
import os
import random
from concurrent.futures import ProcessPoolExecutor
from statistics import mean, stdev

from . import ideas, prices, settings as S

COST = 0.0001  # Part of the price, for buying and selling together
RUNS = 1000


def results(trades, cost="price"):  # [(day, result in D)], all trades of a day together
    days = {}
    for t in trades:
        paid = {"price": COST * t.entry, "fixed": S.FEE + S.SLIP_ENTRY + (S.SLIP_STOP if t.stopped else S.SLIP_CLOSE), "none": 0}[cost]
        days[t.day] = days.get(t.day, 0) + (t.way * (t.exit - t.entry) - paid) / t.size
    return sorted(days.items())


def average(rows):  # Average per day, and its margin of error
    values = [r for _, r in rows]
    if len(values) < 2:
        return 0.0, 1.0
    return mean(values), stdev(values) / len(values) ** 0.5 or 1.0


def control(trades, views, order, runs=RUNS, seed=5):  # Percent of the random versions that did worse
    if not trades:
        return 0.0
    rng, moves = random.Random(seed), {}

    def options(way, start, end):  # The same trade on every day where it is possible
        if (way, start, end) not in moves:
            found = []
            for i, v in enumerate(views):
                begin = v.o[start]
                if end > ideas.MINUTES:
                    later = end // 1440
                    if i + later >= len(views) or order[views[i + later].name] != order[v.name] + later:
                        continue
                    leave = views[i + later].o[end % 1440]
                else:
                    leave = v.c[-1] if end == ideas.MINUTES else v.o[end]
                found.append((way * (leave - begin) - COST * begin) / v.size)
            moves[way, start, end] = found
        return moves[way, start, end]

    choices = [options(t.way, t.start, t.end) for t in trades]
    real = sum(r for _, r in results(trades))
    return 100 * sum(sum(rng.choice(c) for c in choices) < real for _ in range(runs)) / runs


def judge(trades, views, order):
    rows = results(trades)
    middle, error = average(rows)
    values = sorted((r for _, r in rows), reverse=True)
    n = {"trades": len(trades), "days": len(rows), "mean": middle, "error": error, "times": middle / error,
         "early": average([x for x in rows if x[0] < "2020"])[0], "late": average([x for x in rows if x[0] >= "2020"])[0],
         "fixed": average(results(trades, "fixed"))[0], "free": average(results(trades, "none"))[0],
         "control": control(trades, views, order), "without_best": sum(values[10:]), "total": sum(values),
         "years": {y: sum(r for d, r in rows if d[:4] == y) for y in sorted({d[:4] for d, _ in rows})}}
    drop = top = run = 0.0
    for _, r in rows:
        run += r
        top = max(top, run)
        drop = min(drop, run - top)
    n["worst"] = drop
    n["rules"] = [n["days"] >= 100, n["times"] >= 2.5, n["early"] > 0 and n["late"] > 0, n["fixed"] > 0,
                  n["control"] > 95, n["without_best"] > 0]
    return n


def nearby(number, views, order):  # Rule 7: every number 20% smaller and bigger, one at a time
    out = []
    for name in ideas.IDEAS[number][2]:
        old = ideas.N[name]
        for part in (0.8, 1.2):
            new = old * part
            if isinstance(old, int) and "target" not in name:
                new = round(new)
            ideas.N[name] = new
            try:
                out.append((name, new, average(results(ideas.trades(number, views, order)))[0]))
            finally:
                ideas.N[name] = old
    return out


def practice():  # Only the practice years. The locked ones are not even opened
    days = prices.load(S.LONG_PRICES, S.PRACTICE[0], S.PRACTICE[1])
    rolls = prices.find_rolls(days, S.LONG_PRICES)
    return ideas.views(days, rolls), {d.name: i for i, d in enumerate(days)}


def some(numbers):
    views, order = practice()
    out = []
    for number in numbers:
        n = judge(ideas.trades(number, views, order), views, order)
        n["nearby"] = nearby(number, views, order) if all(n["rules"]) else []
        n["rules"].append(bool(n["nearby"]) and all(x[2] > 0 for x in n["nearby"]))
        out.append((number, n))
    return out


def run():
    workers = min(6, os.cpu_count() or 1)
    with ProcessPoolExecutor(workers) as pool:
        parts = pool.map(some, [range(i, len(ideas.IDEAS), workers) for i in range(workers)])
        return [n for _, n in sorted((x for part in parts for x in part), key=lambda x: x[0])]


def show(found, path):
    print(f"{'Strategy':<30}{'Days':>6}{'Per day':>9}{'+-':>7}{'Times':>7}{'16-19':>8}{'20-22':>8}{'Fixed':>8}{'No cost':>8}{'>random':>8}"
          f"{'-10 best':>9}  Rules 1-7")
    lines = []
    for (name, _, _), n in zip(ideas.IDEAS, found):
        marks = "".join("y" if ok else "-" for ok in n["rules"])
        print(f"{name:<30}{n['days']:>6}{n['mean']:>+9.4f}{n['error']:>7.4f}{n['times']:>+7.2f}{n['early']:>+8.3f}{n['late']:>+8.3f}{n['fixed']:>+8.3f}"
              f"{n['free']:>+8.3f}{n['control']:>7.0f}%{n['without_best']:>+9.1f}  {marks}")
        lines.append([name, n["trades"], n["days"], *(round(n[k], 4) for k in ("mean", "error", "times", "early", "late", "fixed", "free", "control",
                      "without_best", "total", "worst")), marks, *(round(n["years"].get(str(y), 0), 2) for y in range(2016, 2023))])
        for x in n["nearby"]:
            print(f"      {x[0]} = {x[1]:g}: {x[2]:+.4f}")
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["strategy", "trades", "days", "per_day_in_D", "error", "times_error", "2016_2019", "2020_2022", "fixed_costs",
                                     "no_costs", "beats_random_percent", "without_10_best", "total", "worst_drop", "rules",
                                     *range(2016, 2023)], *lines])


def final(number):  # The one test on the locked years. December 2022 only fills the 14 days of history
    days = prices.load(S.LONG_PRICES, "2022-12-01", S.LOCKED[1])
    order = {d.name: i for i, d in enumerate(days)}
    views = [v for v in ideas.views(days, prices.find_rolls(days, S.LONG_PRICES)) if v.name >= S.LOCKED[0]]
    trades = ideas.trades(number, views, order)
    n = judge(trades, views, order)
    good_years = sum(x > 0 for x in n["years"].values())
    n["passed"] = {"profit of 1.65 times the margin of error": n["times"] >= 1.65, "profit in 3 of the 4 years": good_years >= 3,
                   "better than 90% of random": n["control"] > 90}
    return trades, n
