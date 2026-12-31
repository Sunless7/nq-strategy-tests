# The recent years. The rules are in recent-years.md: change that first, then this file.
import csv
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from . import ideas, lucid, open_study, paper, prices, search, settings as S, strategy

BOTH = [("Opening gap that stays open", paper.gap_stays_open), ("5-minute opening range", ideas.orb5)]
# File: how many columns name the version, then the columns with days, result per day or trade, and times the margin of error
FILES = {"search": (1, "days", "per_day_in_D", "times_error"), "lucid": (2, "days", "per_day_in_D", "times_error"),
         "confluence": (3, "days", "mean", "times"), "patty": (2, "days", "mean", "times"), "parts": (1, "trades", "r_per_trade", None),
         "first": (1, "days", "mean", "times")}


def in_dollars(trades, views):  # (result, deepest point) of each trade with 1 MNQ, as big as it would be today
    days, rows = {v.name: v for v in views}, []
    for t in trades:
        v = days[t.day]
        won = (t.way * (t.exit - t.entry) - search.COST * t.entry) / t.size
        last = t.end if t.stopped else min(t.end + 1, ideas.MINUTES)
        dips = [(v.l[m] - t.entry if t.way == 1 else t.entry - v.h[m]) / t.size for m in range(t.start, last)]
        rows.append((won * lucid.D_NOW, min([won, *dips]) * lucid.D_NOW))
    return rows


def official(first, last, history):  # Part 1: [(name, trades, numbers)]
    days = prices.load(S.LONG_PRICES, history, last)
    order = {d.name: i for i, d in enumerate(days)}
    views = [v for v in ideas.views(days, prices.find_rolls(days, S.LONG_PRICES)) if v.name >= first]
    out = []
    for name, rule in BOTH:
        trades = [t for v in views for t in rule(v)]
        n = search.judge(trades, views, order)
        n["winners"] = sum(r > 0 for _, r in search.results(trades)) / len(trades)
        n["passes_evaluation"], n["reaches_payout"], _ = lucid.chances(in_dollars(trades, views))
        n["passed"] = {"1.65 times the margin of error": n["times"] >= 1.65, "profit in 3 of the 4 years": sum(x > 0 for x in n["years"].values()) >= 3,
                       "better than 90% of random": n["control"] > 90}
        n["answer"] = "passed" if all(n["passed"].values()) else "not proven" if n["mean"] > 0 else "failed"
        out.append((name, trades, n))
    return out


def wide_range(stop):  # The versions from the video: no target
    def rule(v):
        way = v.c[4] - v.o[0]
        if not way:
            return []
        s = v if way > 0 else v.flip()
        return [ideas.trade(s, 5, s.o[5] - stop * v.size)]
    return rule


def extra(period):  # What has no list of its own: the nine versions of the first strategy, the video's opening ranges, the study of the open
    days = prices.load(S.LONG_PRICES, *period)
    rolls = prices.find_rolls(days, S.LONG_PRICES)
    found = {}

    def add(test, version, values, paid=None):  # paid: None = not measured
        if len(values) > 1:
            found[test, version] = len(values), sum(values) / len(values), lucid.times(values), paid
    for i in range(len(days)):
        setup, _ = strategy.prepare(days, i, rolls, True)
        for kind in S.KINDS if setup else ():
            for exits in S.EXITS:
                found.setdefault(("first strategy", f"{kind}, {exits}"), []).extend(t.r for t in strategy.trade_day(setup, kind, exits))
    lists = dict(found)
    found.clear()
    for (test, version), values in lists.items():
        add(test, version, values)
    views = ideas.views(days, rolls)
    for stop in (0.05, 0.1):
        trades = [t for v in views for t in wide_range(stop)(v)]
        add("video range", f"stop {stop} D, no target", [r for _, r in search.results(trades)], lucid.chances(in_dollars(trades, views))[1])
    table = {}
    for d in open_study.mornings(period[0], period[1], period[0]):
        for key, r in open_study.versions(d).items():
            table.setdefault(key, []).append(r)
    for key, values in sorted(table.items()):
        add("open study", open_study.name(key), values)
    return found


def table(path, count, days, result, times):  # {name of the version: (days, result, times)}
    with open(path, encoding="utf-8") as file:
        return {" | ".join(list(row.values())[:count]): (int(row[days]), float(row[result]),
                float(row[times]) if times else float(row[result]) / (float(row["error"]) or 1), float(row.get("reaches_payout") or row["paid"]) if "reaches_payout" in row or "paid" in row else None)
                for row in csv.DictReader(file)}


def ranks(values):
    order, out = sorted(range(len(values)), key=lambda i: values[i]), [0] * len(values)
    for place, i in enumerate(order):
        out[i] = place
    return out


def alike(a, b):  # 1 = the same order in both periods, 0 = the old order says nothing about the new one
    a, b = ranks(a), ranks(b)
    middle = (len(a) - 1) / 2
    return sum((x - middle) * (y - middle) for x, y in zip(a, b)) / sum((x - middle) ** 2 for x in a)


def compare(old_folder, new_folder, more=({}, {})):  # Part 2: [test, version, old numbers, new numbers]
    rows = [(*key, more[0].get(key), more[1].get(key)) for key in dict.fromkeys([*more[0], *more[1]])]
    for name, columns in FILES.items():
        old, new = (table(folder / f"{name}.csv", *columns) for folder in (old_folder, new_folder))
        rows += [(name, version, old.get(version), new.get(version)) for version in dict.fromkeys([*old, *new])]
    return rows


def one_test(name):  # The same command as always, only on the recent years
    years = {**os.environ, "NQ_YEARS": " ".join(S.LOCKED)}
    done = subprocess.run([sys.executable, str(S.HERE / "run.py"), name], env=years, cwd=S.HERE, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise prices.PriceProblem(f"{name} stopped: {done.stderr or done.stdout}")


def record():
    (S.RESULTS / "recent").mkdir(exist_ok=True)
    with ProcessPoolExecutor(2) as pool, ThreadPoolExecutor(2) as tests:
        more = pool.map(extra, [S.PRACTICE, S.LOCKED])
        list(tests.map(one_test, FILES))
        rows = compare(S.RESULTS, S.RESULTS / "recent", tuple(more))
    save(rows, S.RESULTS / "recent" / "all.csv")
    show(rows)


def save(rows, path):
    none = ("", "", "", "")
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["test", "version", *(f"{what}_{years}" for years in ("2016_2022", "2023_2026") for what in ("days", "result", "times_error", "payouts"))],
                                    *([test, version, *(old or none), *(new or none)] for test, version, old, new in rows)])


def show(rows):
    print(f"{'Test':<12}{'Versions':>9}{'Profit before':>15}{'Profit now':>12}{'Both':>6}{'Same order':>12}")
    for name in [*dict.fromkeys(r[0] for r in rows), "all"]:
        pairs = [(old, new) for test, _, old, new in rows if name in (test, "all") and old and new and old[0] >= 20 and new[0] >= 20]
        if len(pairs) < 2:
            continue
        print(f"{name:<12}{len(pairs):>9}{sum(o[1] > 0 for o, _ in pairs):>15}{sum(n[1] > 0 for _, n in pairs):>12}"
              f"{sum(o[1] > 0 and n[1] > 0 for o, n in pairs):>6}{alike([o[2] for o, _ in pairs], [n[2] for _, n in pairs]):>+12.2f}")
