# The first candle, 1:1. The rules are in first-candle.md: change that first, then this file.
import csv
from concurrent.futures import ProcessPoolExecutor

from . import ideas, lucid, paper, search

SIZE, LUCK = 0.113, 2.46
VERSIONS = [(minutes, wait) for wait in (False, True) for minutes in (1, 5, 15)]


def entry(v, minutes, wait):  # (the day seen as a buy, minute, price or None), or None
    move = v.c[minutes - 1] - v.o[0]
    if not move:
        return None
    s = v if move > 0 else v.flip()
    if not wait:
        return s, minutes, None
    order = max(s.h[:minutes]) + ideas.TICK
    m = next((m for m in range(minutes, lucid.LAST_ENTRY + 1) if s.h[m] >= order), None)
    return None if m is None else (s, m, None if s.o[m] >= order else order)


def rows(views, version, size=SIZE):  # {day number: (real, other direction)}
    out = {}
    for i, v in enumerate(views):
        if found := entry(v, *version):
            s, start, price = found
            exits = (size, 1, None)
            out[i] = lucid.in_d(s, start, price, exits), lucid.in_d(s.flip(), start, None if price is None else -price, exits)
    return out


def one(number):
    views, _ = search.practice()
    names = [v.name for v in views]
    n = lucid.judge((number, 0, rows(views, VERSIONS[number]), names))
    near = [sum(a[0] for a, _ in rows(views, VERSIONS[number], SIZE * part).values()) for part in (0.8, 1.2)]
    n["rules"] = [n["days"] >= 300, n["paid"] >= 0.20, n["times"] > LUCK, n["early"] > 0 and n["late"] > 0, all(x > 0 for x in near)]
    return n


def now(views):  # The days of the paper trading, in dollars with 2 MNQ and 62.5 points: [(trades, winners, dollars)]
    out = []
    for version in VERSIONS:
        won = []
        for v in views:
            if found := entry(v, *version):
                s, start, price = found
                begin = abs(s.o[start] if price is None else price)
                won.append(4 * (lucid.play(s, start, price, 62.5 / v.size, 1, None)[0] - search.COST * begin))
        out.append((len(won), sum(x > 0 for x in won), sum(won)))
    return out


def name(version):
    return f"{version[0]}-minute candle, {'break' if version[1] else 'right away'}"


def run():
    with ProcessPoolExecutor(6) as pool:
        found = list(pool.map(one, range(len(VERSIONS))))
    return found, now([v for v in paper.get_views()[1] if v.name >= paper.START])


def show(found, recent, path):
    print(f"{'Version':<30}{'Trades':>7}{'Win':>7}{'Per trade':>11}{'Times':>7}{'16-19':>8}{'20-22':>8}{'MNQ':>5}{'Pass':>6}{'Paid':>6}{'Coin':>6}  Rules   | since 28 Sept 2026, 2 MNQ")
    lines = []
    for version, n, (trades, winners, dollars) in zip(VERSIONS, found, recent):
        marks = "".join("y" if ok else "-" for ok in n["rules"])
        print(f"{name(version):<30}{n['days']:>7}{100 * n['winners']:>6.1f}%{n['mean']:>+11.4f}{n['times']:>+7.2f}{n['early']:>+8.1f}{n['late']:>+8.1f}{n['size']:>5}"
              f"{100 * n['passed']:>5.0f}%{100 * n['paid']:>5.0f}%{100 * n['coin']:>5.0f}%  {marks}   | {trades} trades, {winners} winners, {dollars:+,.0f} dollars")
        lines.append([name(version), *(round(n[k], 4) for k in ("days", "winners", "mean", "times", "early", "late", "fixed", "size", "passed", "paid", "coin")),
                      marks, trades, winners, round(dollars)])
    print(f"\n{sum(all(n['rules']) for n in found)} of {len(found)} versions passed all 5 rules.")
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["version", "days", "winners", "mean", "times", "2016_2019", "2020_2022", "fixed", "mnq", "passes_evaluation", "reaches_payout",
                                     "coin_reaches_payout", "rules", "new_trades", "new_winners", "new_dollars"], *lines])
