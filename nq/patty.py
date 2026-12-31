# The patty swing. The rules are in patty-search.md: change that first, then this file.
import csv
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from . import confluence as C, ideas, lucid, prices, settings as S, strategy
from .candles import bias

LAST, CALM_DAYS, STRONG = 20, 14, 1.5
CHARTS = {60: 5, 15: 2, 5: 1}  # Chart in minutes: how many earlier days a gap may come from
VERSIONS = list(product((False, True), (False, True), (False, True), ("1x", "next level")))  # bias, calm, strong, target


def known(days, i, rolls):  # At 9:30: the 4-hour bias, and for each direction the gaps on the way
    day, start = days[i], i
    while start > 0 and i - start < 12 and days[start].name not in rolls:  # Never look back past a contract change
        start -= 1
    history, now = days[start:i], day.open
    candles = [c for d in history for c in d.candles(240)] + strategy.finished(day.candles(240), 240, now)
    before = [b for b in day.bars if b[0] < now]
    old, S.LEVEL_DAYS = S.LEVEL_DAYS, CHARTS
    try:
        gaps = {way: [g.high for g in strategy.key_levels(history, day, way, now, way * before[-1][4])] for way in (1, -1)}
    finally:
        S.LEVEL_DAYS = old
    return bias(candles, 240, S.BIAS_CANDLES[240]), gaps


def signal(s, levels, strong):  # (minute of the entry, low of the move), or None
    levels = [x for x in levels if x < s.o[0]]
    if not levels:
        return None
    chart = {1: ideas.candles(s, 1)}
    bodies = [abs(c - o) for _, o, _, _, c in s.pre[-14:]] + [abs(c - o) for o, c in zip(s.o, s.c)]
    skip = len(bodies) - ideas.MINUTES
    top, low, low_at, leg = s.h[0], float("inf"), 0, 0.0
    for now in range(1, LAST + 1):
        m = now - 1
        top = max(top, s.h[m])
        if s.l[m] < low:
            low, low_at, leg = s.l[m], m, top - s.l[m]
        reached = [x for x in levels if low <= x]
        if not reached:
            continue
        if max(reached) - low > C.TOO_DEEP * s.size:
            return None
        edge = C.inverse(chart, now, low, low_at, leg)
        if edge is None or s.c[m] <= edge:
            continue
        usual = sum(bodies[skip + m - 14:skip + m]) / 14
        if not strong or s.c[m] - s.o[m] >= STRONG * usual:
            return now, low
    return None


def trades(v, way, gaps, calm):  # {version: (real, other direction)}
    sides, out = {1: v, -1: v.flip()}, {}
    levels = {w: gaps[w] + C.low_liquidity(s) for w, s in sides.items()}
    for strong in (False, True):
        found = {w: hit for w, s in sides.items() if (hit := signal(s, levels[w], strong))}
        for number, (need_bias, need_calm, need_strong, target) in enumerate(VERSIONS):
            if need_strong != strong or need_calm and not calm:
                continue
            hits = sorted((hit[0], w, hit[1]) for w, hit in found.items() if not need_bias or w == way)
            if not hits or len(hits) == 2 and hits[0][0] == hits[1][0]:
                continue
            start, w, low = hits[0]
            s = sides[w]
            stop = (s.o[start] - low + ideas.TICK) / s.size
            if not C.STOP_RANGE[0] <= stop <= C.STOP_RANGE[1]:
                continue
            times = 1
            if target != "1x":
                done = max(s.h[:start])
                ahead = [(-x - s.o[start]) / s.size for x in levels[-w] if -x > done and -x - s.o[start] >= stop * s.size]
                if not ahead:
                    continue
                times = min(ahead) / stop
            out[number] = C.both(s, start, None, (stop, times, None))
    return out


def part(job):  # Every "count"th day
    first, count = job
    days = prices.load(S.LONG_PRICES, S.PRACTICE[0], S.PRACTICE[1])
    rolls = prices.find_rolls(days, S.LONG_PRICES)
    views, place, out = ideas.views(days, rolls), {d.name: i for i, d in enumerate(days)}, {}
    ranges = []
    for v in views:
        last = [x for x in v.pre if x[0] >= -30]
        ranges.append((max(x[2] for x in last) - min(x[3] for x in last)) / v.size if last else None)
    for i in range(first, len(views), count):
        earlier = [x for x in ranges[max(0, i - CALM_DAYS):i] if x is not None]
        calm = bool(earlier) and ranges[i] is not None and ranges[i] < sum(earlier) / len(earlier)
        way, gaps = known(days, place[views[i].name], rolls)
        for number, pair in trades(views[i], way, gaps, calm).items():
            out.setdefault(number, {})[i] = pair
    return out, [v.name for v in views]


def run():
    workers = max(1, min(12, (os.cpu_count() or 2) - 2))
    with ProcessPoolExecutor(workers) as pool:
        first = [pool.submit(lucid.one_entry, n) for n in range(len(lucid.ENTRIES))]
        second = [pool.submit(C.part, (n, workers)) for n in range(workers)]
        table, before = {}, {}
        for found, names in pool.map(part, [(n, workers) for n in range(workers)]):
            for number, rows in found.items():
                table.setdefault(number, {}).update(rows)
        for job in second:
            for version, rows in job.result()[0].items():
                if version[1] != "none":
                    before.setdefault(version, {}).update(rows)
        every = [rows for job in first for rows in job.result()[0] if len(rows) >= 300]
        every += [rows for rows in (*before.values(), *table.values()) if len(rows) >= 150]
        plain = [[(i, a[0], b[0]) for i, (a, b) in rows.items()] for rows in every]
        each = lucid.RUNS // workers + 1
        lucky = sorted(x for got in pool.map(lucid.luck, [(plain, len(names), seed, each) for seed in range(workers)]) for x in got)
        found = [{**n, "version": n["entry"]} for n in pool.map(lucid.judge, [(number, 0, rows, names) for number, rows in sorted(table.items()) if len(rows) >= 20])]
        for n, (early, late) in zip(found, pool.map(C.halves, [(table[n["version"]], names, n["size"]) for n in found])):
            n["early_paid"], n["late_paid"] = early, late
    line, best = lucky[int(0.95 * len(lucky))], {n["version"]: n for n in found}
    for n in found:
        other = best.get(n["version"] ^ 1)  # The same version with the other target
        n["beats"] = 100 * sum(x < n["times"] for x in lucky) / len(lucky)
        n["rules"] = [n["days"] >= 150, n["paid"] >= 0.20, n["times"] > line, n["early"] > 0 and n["late"] > 0, n["fixed"] > 0,
                      min(n["early_paid"], n["late_paid"]) >= 0.11, bool(other) and other["mean"] > 0]
    return found, line


def show(found, line, path):
    print(f"Best of all 404 versions by pure luck: 95% of the time below {line:.2f} times the margin of error\n")
    print(f"{'Version':<44}{'Target':<12}{'Days':>5}{'Win':>5}{'Per day':>9}{'Times':>7}{'>luck':>6}{'MNQ':>4}{'Pass':>6}{'Paid':>6}{'16-19':>7}{'20-22':>6}{'Coin':>6}  Rules 1-7")
    keys = ("days", "winners", "mean", "times", "beats", "early", "late", "fixed", "size", "passed", "paid", "early_paid", "late_paid", "coin", "wait")
    lines = []
    for n in found:
        *needs, target = VERSIONS[n["version"]]
        what = " + ".join(x for x, on in zip(("bias", "calm pre-market", "strong candle"), needs) if on) or "nothing extra"
        marks = "".join("y" if ok else "-" for ok in n["rules"])
        print(f"{what:<44}{target:<12}{n['days']:>5}{100 * n['winners']:>4.0f}%{n['mean']:>+9.4f}{n['times']:>+7.2f}{n['beats']:>5.0f}%{n['size']:>4}{100 * n['passed']:>5.0f}%"
              f"{100 * n['paid']:>5.0f}%{100 * n['early_paid']:>6.0f}%{100 * n['late_paid']:>5.0f}%{100 * n['coin']:>5.0f}%  {marks}")
        lines.append([what, target, *(round(n[k], 4) for k in keys), marks])
    print(f"\n{sum(all(n['rules']) for n in found)} of {len(found)} versions passed all 7 rules. {sum(n['mean'] > 0 for n in found)} made a profit.")
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["version", "target", *keys, "rules"], *lines])
