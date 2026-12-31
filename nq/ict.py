# The ICT 2022 model. The rules are in ict-2022.md: change that first, then this file.
import csv
import os
import random
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from . import confluence as C, ideas, lucid, patty, prices, settings as S

NEWS, UNTIL, SMALLEST, BIGGEST, GAP, LINE = -60, 90, 0.03, 0.25, 0.02, 2.46  # Minutes after 9:30: 8:30 = -60
BIASES = ("none", "4-hour", "daily trend")
VERSIONS = list(product((1, 3, 5), BIASES, (False, True), ("2x", "other side")))  # chart, bias, under both opens, target


def daily_trend(days, rolls):  # {day: 1 up, -1 down, 0 unknown}, only from the days before it
    out, rows, trend, factor, last = {}, [], 0, 1.0, None
    top = bottom = None
    for day in days:
        out[day.name] = trend
        if last and day.name in rolls:
            factor *= last / day.bars[0][1]
        last = day.bars[-1][4]
        rows.append((factor * max(b[2] for b in day.bars), factor * min(b[3] for b in day.bars), factor * last))
        if len(rows) >= 3:
            a, b, c = rows[-3:]
            top = b[0] if b[0] > max(a[0], c[0]) else top
            bottom = b[1] if b[1] < min(a[1], c[1]) else bottom
        if top is not None and rows[-1][2] > top:
            trend = 1
        elif bottom is not None and rows[-1][2] < bottom:
            trend = -1
    return out


def swing_low(s):  # The latest 15-minute swing low before 8:30 that is still untouched at 8:30
    chart = [x for x in ideas.candles(s, 15, pre=True) if x[0] <= NEWS]
    for k in range(len(chart) - 2, 0, -1):
        low = chart[k][3]
        if low < min(chart[k - 1][3], chart[k + 1][3]) and min(x[3] for x in chart[k + 1:]) >= low:
            return low
    return None


def signal(s, size, level):  # (minute of the entry, price, low of the sweep), or None
    chart = ideas.candles(s, size, pre=True)
    low_at = None
    for i, (finished, _, _, bottom, _) in enumerate(chart):
        if finished <= NEWS:
            continue
        if finished >= UNTIL:
            return None
        if low_at is None:
            if bottom >= level:
                continue
            low_at = i
        elif bottom < chart[low_at][3]:
            low_at = i
        if finished < 0 or i < low_at + 1:
            continue
        shift = next((chart[k][2] for k in range(low_at - 1, 0, -1) if chart[k][2] > max(chart[k - 1][2], chart[k + 1][2])), None)
        if shift is None or max(x[4] for x in chart[low_at:i + 1]) <= shift:
            continue
        low = chart[low_at][3]
        middle = (low + max(x[2] for x in chart[low_at:i + 1])) / 2
        gaps = [chart[k][3] for k in range(low_at + 2, i + 1)
                if chart[k][3] - chart[k - 2][2] >= GAP * s.size and chart[k][3] <= middle
                and min((x[3] for x in chart[k + 1:i + 1]), default=chart[k][3]) >= chart[k][3]]
        if gaps:
            hit = ideas.limit(s, finished, UNTIL, max(gaps))
            return (*hit, low) if hit else None
    return None


def trades(v, ways):  # ways: {bias: direction}. Returns {version number: (real, other direction)}
    sides, out = {1: v, -1: v.flip()}, {}
    levels = {w: swing_low(s) for w, s in sides.items()}
    opens = {w: min(s.pre[0][1], next((b[1] for b in s.pre if b[0] >= NEWS), s.o[0])) for w, s in sides.items()}
    for size in (1, 3, 5):
        found = {w: hit for w, s in sides.items() if levels[w] is not None and (hit := signal(s, size, levels[w]))}
        for number, (chart, bias, cheap, target) in enumerate(VERSIONS):
            if chart != size:
                continue
            hits = sorted((hit[0], w) for w, hit in found.items()
                          if (bias == "none" or w == ways[bias]) and (not cheap or hit[1] < opens[w]))
            if not hits or len(hits) == 2 and hits[0][0] == hits[1][0]:
                continue
            start, w = hits[0]
            s, (_, price, low) = sides[w], found[w]
            stop, times = (price - low + ideas.TICK) / s.size, 2
            if not SMALLEST <= stop <= BIGGEST:
                continue
            if target != "2x":
                goal = None if levels[-w] is None else -levels[-w]
                seen = max([b[2] for b in s.pre if b[0] >= NEWS] + s.h[:start])
                if goal is None or goal <= seen or goal - price < stop * s.size:
                    continue
                times = (goal - price) / s.size / stop
            out[number] = C.both(s, start, price, (stop, times, None))
    return out


def part(job):  # Every "count"th day
    first, count = job
    days = prices.load(S.LONG_PRICES, *S.PRACTICE)
    rolls = prices.find_rolls(days, S.LONG_PRICES)
    trend, place, out = daily_trend(days, rolls), {d.name: i for i, d in enumerate(days)}, {}
    views = ideas.views(days, rolls)
    for i in range(first, len(views), count):
        v = views[i]
        day = days[place[v.name]]
        v.pre = [((b[0] - day.open) // 60, *b[1:]) for b in day.bars if day.midnight <= b[0] < day.open]
        way, _ = patty.known(days, place[v.name], rolls)
        for number, pair in trades(v, {"4-hour": way, "daily trend": trend[v.name]}).items():
            out.setdefault(number, {})[i] = pair
    return out, [v.name for v in views]


def run():
    workers = max(1, min(12, (os.cpu_count() or 2) - 2))
    with ProcessPoolExecutor(workers) as pool:
        table = {}
        for found, names in pool.map(part, [(n, workers) for n in range(workers)]):
            for number, rows in found.items():
                table.setdefault(number, {}).update(rows)
        found = list(pool.map(lucid.judge, [(number, 0, rows, names) for number, rows in sorted(table.items()) if len(rows) >= 20]))
        for n, (early, late) in zip(found, pool.map(C.halves, [(table[n["entry"]], names, n["size"]) for n in found])):
            n["early_paid"], n["late_paid"] = early, late
    best = {n["entry"]: n for n in found}
    for n in found:
        other = best.get(n["entry"] ^ 1)  # The same version with the other target
        n["rules"] = [n["days"] >= 150, n["paid"] >= 0.20, n["times"] > LINE, n["early"] > 0 and n["late"] > 0, n["fixed"] > 0,
                      min(n["early_paid"], n["late_paid"]) >= 0.11, bool(other) and other["mean"] > 0]
        n["luck"] = coin([table[n["entry"]][i] for i in sorted(table[n["entry"]])], n["times"])
    return found


def coin(rows, times):  # How many of 1,000 tries with a coin for the direction did worse
    rng = random.Random(5)
    return sum(lucid.times([(a if rng.random() < 0.5 else b)[0] for a, b in rows]) < times for _ in range(1000)) / 10


def show(found, path):
    print(f"{'Chart':<6}{'Bias':<13}{'Under opens':<12}{'Target':<11}{'Days':>5}{'Win':>5}{'Per day':>9}{'Times':>7}{'>coin':>6}{'Pass':>6}{'Paid':>6}{'16-19':>7}{'20-22':>7}  Rules 1-7")
    keys = ("days", "winners", "mean", "times", "luck", "early", "late", "fixed", "size", "passed", "paid", "early_paid", "late_paid", "coin", "wait")
    lines = []
    for n in found:
        chart, bias, cheap, target = VERSIONS[n["entry"]]
        marks = "".join("y" if ok else "-" for ok in n["rules"])
        print(f"{chart:<6}{bias:<13}{'yes' if cheap else 'no':<12}{target:<11}{n['days']:>5}{100 * n['winners']:>4.0f}%{n['mean']:>+9.4f}{n['times']:>+7.2f}{n['luck']:>5.0f}%"
              f"{100 * n['passed']:>5.0f}%{100 * n['paid']:>5.0f}%{n['early']:>+7.2f}{n['late']:>+7.2f}  {marks}")
        lines.append([chart, bias, cheap, target, *(round(n[k], 4) for k in keys), marks])
    print(f"\n{sum(all(n['rules']) for n in found)} of {len(found)} versions passed all 7 rules. {sum(n['mean'] > 0 for n in found)} made a profit.")
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["chart", "bias", "under_both_opens", "target", *keys, "rules"], *lines])
