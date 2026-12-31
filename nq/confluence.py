# Liquidity sweeps with confluences. The rules are in confluence-search.md: change that first, then this file.
import csv
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

from . import ideas, lucid, search

LAST = lucid.LAST_ENTRY
CHART = 3
MIN_GAP, EQUAL, TOO_DEEP, STOP_RANGE = 0.02, 0.02, 0.3, (0.03, 0.25)
NAMES = {"S": "structure shift", "I": "inverse gap", "G": "gap", "O": "order block", "B": "breaker", "L": "liquidity ahead"}
COMBOS = [set(c) for size in (1, 2, 3) for c in combinations("SIGOB", size)]
WAYS = ("now", "pullback")
EXITS = ("under the sweep, 2x", "under the sweep, to liquidity", "0.12 D, 2x", "your own exits")
GAP_COMBOS = [set(c) for size in (1, 2, 3) for c in combinations("GOL", size)]
GAP_EXITS = [(0.12, 2, None), (0.12, 1.5, None), (0.08, 2, None), (0.18, 2, None)]


# ---------- Where the liquidity is ----------

def low_liquidity(s):  # Untaken points under the price, as they are known at 9:30
    levels = ideas.untouched_lows(s)
    chart = [x for x in ideas.candles(s, 5, pre=True) if x[0] <= 0]
    swings = [(i, chart[i][3]) for i in range(2, len(chart) - 2)
              if chart[i][3] < min(chart[k][3] for k in (i - 2, i - 1, i + 1, i + 2))]
    for (i, a), (_, b) in combinations(swings, 2):
        if abs(a - b) <= EQUAL * s.size and min(x[3] for x in chart[i:]) >= min(a, b):
            levels.append(min(a, b))
    return [x for x in levels if x < s.o[0]]


def high_liquidity(s):
    return [-x for x in low_liquidity(s.flip())]


# ---------- Confluences after a sweep: {letter: top of its zone} ----------

def swing_high(chart, before):  # Index of the last swing high that was finished before this candle
    return next((k for k in range(before - 2, 1, -1)
                 if chart[k][2] > max(chart[k - 1][2], chart[k - 2][2], chart[k + 1][2], chart[k + 2][2])), None)


def open_gap(chart, first, count, least):  # Top of the latest unfilled bullish gap, made of candles from "first" on
    for i in range(count - 1, first + 1, -1):
        bottom, top = chart[i - 2][2], chart[i][3]
        if top - bottom >= least and min((x[3] for x in chart[i + 1:count]), default=top) > bottom:
            return top
    return None


def inverse(charts, now, low, low_at, leg):  # Top of the user's gap, once a candle closed above it after the low
    for size, chart in charts.items():
        count, gaps = now // size, []
        for i in range(2, count):
            upper, lower = chart[i - 2][3], chart[i][2]
            if (upper - lower >= 0.1 * leg > 0 and chart[i][0] - size <= low_at
                    and all(chart[k][4] <= upper for k in range(i, count) if chart[k][0] <= low_at)):
                gaps.append((upper - lower, upper, i))
        if gaps:
            _, upper, i = max(gaps)
            return upper if any(chart[k][4] > upper for k in range(i + 1, count) if chart[k][0] > low_at) else None
    return None


def confirmed(s, chart, charts, zero, now, low, low_at, leg):  # zero: index of the first candle after 9:30
    out, count = {}, zero + now // CHART
    at = zero + low_at // CHART  # The candle with the low
    closes = [x[4] for x in chart[at:count]]
    if not closes:
        return out
    best = max(closes)
    top = swing_high(chart, at)
    if top is not None:
        if best > chart[top][2]:
            out["S"] = chart[top][2]
        rise = next((chart[k][2] for k in range(top, -1, -1) if chart[k][4] > chart[k][1]), None)
        if rise is not None and best > rise:
            out["B"] = rise
    fall = next((chart[k][2] for k in range(at, -1, -1) if chart[k][4] < chart[k][1]), None)
    if fall is not None and best > fall:
        out["O"] = fall
    gap = open_gap(chart, at, count, MIN_GAP * s.size)
    if gap is not None:
        out["G"] = gap
    turned = inverse(charts, now, low, low_at, leg)
    if turned is not None:
        out["I"] = turned
    return out


def follow_side(s):  # {combination number or "none": (minute, low of the sweep, zones)}, the first time each is complete
    levels, out = low_liquidity(s), {}
    if not levels:
        return out
    chart = ideas.candles(s, CHART, pre=True)
    zero = next(i for i, x in enumerate(chart) if x[0] > 0)
    charts = {size: ideas.candles(s, size) for size in (5, 3, 1)}
    top, level, low, low_at, leg = s.h[0], None, 0.0, 0, 0.0
    for now in range(1, LAST + 1):
        m = now - 1
        top = max(top, s.h[m])
        if level is None:
            taken = [x for x in levels if s.l[m] < x]
            if not taken:
                continue
            level, low, low_at, leg = max(taken), s.l[m], m, top - s.l[m]
        elif s.l[m] < low:
            low, low_at, leg = s.l[m], m, top - s.l[m]
        if level - low > TOO_DEEP * s.size:
            break
        if s.c[m] <= level:
            continue
        out.setdefault("none", (now, low, {}))
        zones = confirmed(s, chart, charts, zero, now, low, low_at, leg)
        for k, combo in enumerate(COMBOS):
            if k not in out and combo <= zones.keys():
                out[k] = now, low, zones
        if len(out) > len(COMBOS):
            break
    return out


def order(s, combo, way, signal):  # (minute, price of the waiting order or None), or None if it is never filled
    now, _, zones = signal
    if way == "now":
        return now, None
    price = next(zones[x] for x in "GIBOS" if x in combo)
    if price >= s.c[now - 1]:
        return now, None  # Price is already there
    return ideas.limit(s, now, LAST + 1, price)


def distances(s, start, price, low, highs, kind):  # (stop, target, break-even), or None
    if kind == 2:
        return 0.12, 2, None
    if kind == 3:
        return lucid.EXITS[-1]
    entry = s.o[start] if price is None else price
    stop = (entry - low + ideas.TICK) / s.size
    if not STOP_RANGE[0] <= stop <= STOP_RANGE[1]:
        return None
    if kind == 0:
        return stop, 2, None
    done = max(s.h[:start], default=entry)
    ahead = [(x - entry) / s.size for x in highs if x > done and x - entry >= stop * s.size]
    return (stop, min(ahead) / stop, None) if ahead else None


def both(s, start, price, exits):
    return lucid.in_d(s, start, price, exits), lucid.in_d(s.flip(), start, None if price is None else -price, exits)


def turning(v):  # Part A: {(combination, way, exits): (real, other direction)}
    sides, out = [(s, follow_side(s)) for s in (v, v.flip())], {}
    highs = {}
    for k in ["none", *range(len(COMBOS))]:
        for way in WAYS if k != "none" else WAYS[:1]:
            found = []
            for number, (s, signals) in enumerate(sides):
                hit = order(s, COMBOS[k] if k != "none" else set(), way, signals[k]) if k in signals else None
                if hit:
                    found.append((hit[0], number, hit[1]))
            if not found or len(found) == 2 and found[0][0] == found[1][0]:
                continue
            start, number, price = min(found, key=lambda x: x[0])
            s, signals = sides[number]
            if number not in highs:
                highs[number] = high_liquidity(s)
            for kind in range(len(EXITS)):
                exits = distances(s, start, price, signals[k][1], highs[number], kind)
                if exits:
                    out["A", k, way, kind] = both(s, start, price, exits)
    return out


def with_gap(v):  # Part B
    found = ideas.open_gap(v)
    if not found:
        return {}
    s, start = (v if found[0].way == 1 else v.flip()), found[0].start
    chart, count, true = ideas.candles(s, CHART), start // CHART, set()
    if open_gap(chart, 0, count, MIN_GAP * s.size) is not None:
        true.add("G")
    for i in range(count):
        if chart[i][4] < chart[i][1]:
            crossed = next((k for k in range(i + 1, count) if chart[k][4] > chart[i][2]), None)
            if crossed and all(chart[k][4] >= chart[i][3] for k in range(i + 1, count)) and s.o[start] > chart[i][2]:
                true.add("O")
    entry, done = s.o[start], max(s.h[:start])
    if any(x > done and 0.12 * s.size <= x - entry <= s.size for x in high_liquidity(s)):
        true.add("L")
    fits = [k for k, combo in enumerate(GAP_COMBOS) if combo <= true]
    out = {}
    for kind, exits in enumerate(GAP_EXITS):
        pair = both(s, start, None, exits)
        out["B", "none", "now", kind] = pair
        for k in fits:
            out["B", k, "now", kind] = pair
    return out


# ---------- The search ----------

def part(job):  # Every "count"th day
    first, count = job
    views, _ = search.practice()
    out = {}
    for i in range(first, len(views), count):
        for version, pair in {**turning(views[i]), **with_gap(views[i])}.items():
            out.setdefault(version, {})[i] = pair
    return out, [v.name for v in views]


def halves(job):  # Payouts in each half alone, with the size that was picked
    rows, names, size = job
    out = []
    for early in (True, False):
        real = [(a[0] * lucid.D_NOW * size, a[1] * lucid.D_NOW * size) for i, (a, _) in sorted(rows.items()) if (names[i] < "2020") == early]
        out.append(lucid.chances(real)[1] if real else 0)
    return out


def run():
    workers = max(1, min(12, (os.cpu_count() or 2) - 2))
    with ProcessPoolExecutor(workers) as pool:
        old = [pool.submit(lucid.one_entry, n) for n in range(len(lucid.ENTRIES))]
        table = {}
        for found, names in pool.map(part, [(n, workers) for n in range(workers)]):
            for version, rows in found.items():
                table.setdefault(version, {}).update(rows)
        table = {version: rows for version, rows in table.items() if len(rows) >= 20}
        plain = [[(i, a[0], b[0]) for i, (a, b) in rows.items()] for version, rows in table.items() if len(rows) >= 150 and version[1] != "none"]
        plain += [[(i, a[0], b[0]) for i, (a, b) in rows.items()] for f in old for rows in f.result()[0] if len(rows) >= 300]
        each = lucid.RUNS // workers + 1
        lucky = sorted(x for got in pool.map(lucid.luck, [(plain, len(names), seed, each) for seed in range(workers)]) for x in got)
        judged = pool.map(lucid.judge, [(n, 0, rows, names) for n, rows in enumerate(table.values())], chunksize=4)
        found = [{**n, "version": version} for version, n in zip(table, judged)]
        for n, (early, late) in zip(found, pool.map(halves, [(table[n["version"]], names, n["size"]) for n in found], chunksize=8)):
            n["early_paid"], n["late_paid"] = early, late
    line, best = lucky[int(0.95 * len(lucky))], {n["version"]: n for n in found}
    for n in found:
        group, k, way, kind = n["version"]
        others = [best[group, k, way, x]["mean"] for x in range(4) if x != kind and (group, k, way, x) in best]
        n["beats"] = 100 * sum(x < n["times"] for x in lucky) / len(lucky)
        n["rules"] = [n["days"] >= 150, n["paid"] >= 0.20, n["times"] > line, n["early"] > 0 and n["late"] > 0, n["fixed"] > 0,
                      min(n["early_paid"], n["late_paid"]) >= 0.11, sum(x > 0 for x in others) >= 2]
    return found, line


def name(version):
    group, k, way, kind = version
    letters = "nothing extra" if k == "none" else " + ".join(NAMES[x] for x in "SIGOBL" if x in (COMBOS if group == "A" else GAP_COMBOS)[k])
    if group == "A":
        return f"Sweep: {letters}", way, EXITS[kind]
    return f"Opening gap: {letters}", way, f"{GAP_EXITS[kind][0]} D, {GAP_EXITS[kind][1]}x"


def show(found, line, path):
    def text(n):
        what, way, exits = name(n["version"])
        return (f"{what:<60}{way:<10}{exits:<31}{n['days']:>5}{100 * n['winners']:>4.0f}%{n['mean']:>+9.4f}{n['times']:>+7.2f}{n['beats']:>5.0f}%{n['size']:>4}"
                f"{100 * n['passed']:>6.0f}%{100 * n['paid']:>6.0f}%{100 * n['early_paid']:>6.0f}%{100 * n['late_paid']:>5.0f}%{100 * n['coin']:>5.0f}%  "
                + "".join("y" if ok else "-" for ok in n["rules"]))
    real = [n for n in found if n["version"][1] != "none"]
    print(f"Best of all 388 versions by pure luck: 95% of the time below {line:.2f} times the margin of error\n")
    head = (f"{'Version':<60}{'Entry':<10}{'Exits':<31}{'Days':>5}{'Win':>5}{'Per day':>9}{'Times':>7}{'>luck':>6}{'MNQ':>4}{'Pass':>7}{'Paid':>7}"
            f"{'16-19':>7}{'20-22':>6}{'Coin':>6}  Rules 1-7")
    print("Without any confluence, for comparison:\n" + head)
    for n in found:
        if n["version"][1] == "none":
            print(text(n))
    print("\nMost payouts, with at least 150 days:")
    for n in sorted((n for n in real if n["rules"][0]), key=lambda n: -n["paid"])[:12]:
        print(text(n))
    print("\nHighest profit per margin of error, with at least 150 days:")
    for n in sorted((n for n in real if n["rules"][0]), key=lambda n: -n["times"])[:10]:
        print(text(n))
    print("\nEach confluence alone, entry now, stop 0.12 D and 2x:")
    for n in found:
        group, k, way, kind = n["version"]
        if k != "none" and way == "now" and (group, kind) in (("A", 2), ("B", 0)) and len((COMBOS if group == "A" else GAP_COMBOS)[k]) == 1:
            print(text(n))
    part_a = [n for n in real if n["version"][0] == "A"]
    print(f"\n{len(real)} versions had at least 20 days. {sum(all(n['rules']) for n in real)} passed all 7 rules. Of the {len(part_a)} sweep versions "
          f"{sum(n['mean'] > 0 for n in part_a)} made a profit. {sum(n['rules'][2] for n in real)} beat luck.")
    path.parent.mkdir(exist_ok=True)
    keys = ("days", "winners", "mean", "times", "beats", "early", "late", "fixed", "size", "passed", "paid", "early_paid", "late_paid", "coin", "wait")
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["version", "entry", "exits", *keys, "rules"],
                                    *([*name(n["version"]), *(round(n[k], 4) for k in keys), "".join("y" if ok else "-" for ok in n["rules"])]
                                      for n in sorted(found, key=lambda n: -n["paid"]))])
