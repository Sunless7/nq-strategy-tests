# Looks for a 9:30 strategy that fits a Lucid Flex 25K. The rules are in lucid-search.md: change that first, then this file.
import csv
import os
import random
from concurrent.futures import ProcessPoolExecutor
from statistics import median

from . import ideas, search, settings as S

LAST_ENTRY = 90                       # Minutes after 9:30
D_NOW = 1106                          # Dollars, one MNQ, December 2026
TARGET, LIMIT, LOCK, BEST_DAY = 1250, 1000, 100, 0.4
GOOD_DAYS, GOOD_DAY, NEEDED, MOST = 5, 100, 1000, 1000
STOPS, TARGETS = (0.08, 0.12, 0.18), (1, 1.5, 2)
EXITS = [(stop, target, None) for stop in STOPS for target in TARGETS] + [(0.113, 2, 0.6)]  # The last one is the user's own
SIZES = (1, 2, 3)
RUNS = 0 if "NQ_YEARS" in os.environ else 1000  # Part 2 of recent-years.md is not a search, so it needs no luck line


# ---------- Entries: [(the day seen as a buy, minute, price of a waiting order or None)] ----------

def reuse(rule, waiting=False):  # The entry of a strategy that already exists
    def entry(v):
        found = rule(v)
        if not found or found[0].start > LAST_ENTRY:
            return None
        t = found[0]
        return (v if t.way == 1 else v.flip()), t.start, t.entry * t.way if waiting else None
    return entry


def first_five(way):
    def entry(v):
        move = (v.c[4] - v.o[0]) * way
        return ((v if move > 0 else v.flip()), 5, None) if move else None
    return entry


def earlier(rule):  # rule: minute of the buy on this side, or None. The earlier side wins
    def entry(v):
        found = [(m, s) for s in (v, v.flip()) if (m := rule(s)) is not None]
        if not found or len(found) == 2 and found[0][0] == found[1][0]:
            return None
        m, s = min(found, key=lambda x: x[0])
        return s, m, None
    return entry


def range15(s):
    high = max(s.h[:15])
    return next((m for m in range(20, LAST_ENTRY + 1, 5) if s.c[m - 1] > high), None)


def gap_goes_on(v):
    gap = v.o[0] - v.last_close
    return ((v if gap > 0 else v.flip()), 1, None) if abs(gap) >= 0.1 * v.size else None


def vwap_ten(v):
    away = v.c[29] - v.vwap[29]
    return ((v if away > 0 else v.flip()), 30, None) if away else None


def inverse_gap(s):
    charts = {size: ideas.candles(s, size) for size in (5, 3, 1)}
    top, low, low_at, leg_top = s.h[0], s.l[0], 0, s.h[0]
    for now in range(1, LAST_ENTRY + 1):  # "now" = this many minutes are finished
        m = now - 1
        top = max(top, s.h[m])
        if s.l[m] <= low:
            low, low_at, leg_top = s.l[m], m, top
        leg = leg_top - low
        for size, chart in charts.items():
            count, gaps = now // size, []
            for i in range(2, count):
                upper, lower = chart[i - 2][3], chart[i][2]
                # Made on the way down, big enough, and not broken before the candle that just closed
                if (upper - lower >= 0.1 * leg > 0 and chart[i][0] - size <= low_at
                        and all(chart[k][4] <= upper for k in range(i, count - 1))):
                    gaps.append((upper - lower, upper, i))
            if gaps:
                _, upper, i = max(gaps)
                if now % size == 0 and count - 1 > i and chart[count - 1][4] > upper:
                    return now
                break  # A gap on a bigger chart has priority
    return None


ENTRIES = [("1  With the first 5 minutes", first_five(1)), ("2  Against the first 5 minutes", first_five(-1)),
           ("3  15-minute range", earlier(range15)), ("4  30-minute range", reuse(ideas.orb30)),
           ("5  Gap goes on", gap_goes_on), ("6  Gap fill", reuse(ideas.gap_fill)),
           ("7  Break of a level", reuse(ideas.level_break)), ("8  Noise area", reuse(ideas.noise_area)),
           ("9  VWAP at 10:00", vwap_ten), ("10 London takes one side", reuse(ideas.london_asia)),
           ("11 Sweep, shift, gap", reuse(ideas.model_2022, True)), ("12 Silver Bullet", reuse(ideas.silver_bullet, True)),
           ("13 Simple sweep", reuse(ideas.simple_sweep)), ("14 First gap of the day", reuse(ideas.first_gap, True)),
           ("15 Opening gap stays open", reuse(ideas.open_gap)), ("16 Your inverse gap", earlier(inverse_gap))]


# ---------- One trade ----------

def play(s, start, price, stop, target, even):  # Distances in D. Returns (points won, deepest point, stopped), before costs
    entry = s.o[start] if price is None else price
    line, goal = entry - stop * s.size, entry + target * stop * s.size
    move = entry + even * target * stop * s.size if even else None
    deep = 0.0
    for m in range(start, ideas.MINUTES):
        inside = m == start and price is not None
        if s.l[m] <= line:
            leave = line if inside else min(line, s.o[m])
            return leave - entry, min(deep, leave - entry), True
        deep = min(deep, s.l[m] - entry)
        if not inside and s.h[m] >= goal + ideas.TICK:
            return max(goal, s.o[m]) - entry, deep, False
        if move and s.h[m] >= move and not inside:
            line, move = max(line, entry), None  # From the next minute on
    return s.c[-1] - entry, deep, False


def in_d(s, start, price, exits):  # (result, deepest point, result with the fixed costs), in D
    won, deep, stopped = play(s, start, price, *exits)
    entry = abs(s.o[start] if price is None else price)
    fixed = S.FEE + S.SLIP_ENTRY + (S.SLIP_STOP if stopped else S.SLIP_CLOSE)
    won_after = won - search.COST * entry
    return won_after / s.size, min(deep, won_after) / s.size, (won - fixed) / s.size


# ---------- The account ----------

def phase(rows, i, funded):  # rows: [(result, deepest point)] in dollars. Returns ("pass", "fail" or "open", next day, payout)
    total = top = best = 0.0
    good = 0
    for n in range(i, len(rows)):
        won, deep = rows[n]
        if min(total + deep, total + won) <= min(top - LIMIT, LOCK):
            return "fail", n + 1, 0
        total += won
        top, best, good = max(top, total), max(best, won), good + (won >= GOOD_DAY)
        if total <= min(top - LIMIT, LOCK):
            return "fail", n + 1, 0
        if not funded and total >= TARGET and best <= BEST_DAY * total:
            return "pass", n + 1, 0
        if funded and good >= GOOD_DAYS and total >= NEEDED:
            return "pass", n + 1, min(MOST, total / 2)
    return "open", len(rows), 0


def chances(rows, step=1):  # Parts of the starts that pass the evaluation and that reach a payout, and the days until the payout
    ended = passed = paid = 0
    days = []
    for i in range(0, len(rows), step):
        state, n, _ = phase(rows, i, False)
        if state == "pass":
            second, end, _ = phase(rows, n, True)
            if second == "open":
                continue  # The prices ended first, so nobody knows
            passed += 1
            if second == "pass":
                paid += 1
                days.append(end - i)
        elif state == "open":
            continue
        ended += 1
    return (passed / ended, paid / ended, median(days) if days else 0) if ended else (0, 0, 0)


# ---------- The search ----------

def one_entry(number):  # For all exits: {day number: (real, other direction)}
    views, _ = search.practice()
    out = [{} for _ in EXITS]
    for i, v in enumerate(views):
        found = ENTRIES[number][1](v)
        if not found:
            continue
        s, start, price = found
        other = s.flip()
        for k, exits in enumerate(EXITS):
            out[k][i] = in_d(s, start, price, exits), in_d(other, start, None if price is None else -price, exits)
    return out, [v.name for v in views]


def times(values):  # Profit divided by the margin of error
    n = len(values)
    middle = sum(values) / n
    spread = sum((x - middle) ** 2 for x in values) / (n - 1)
    return middle / (spread / n) ** 0.5 if spread else 0.0


def luck(job):  # The best of all versions when a coin decides the direction of every day
    versions, days, seed, runs = job
    rng, out = random.Random(seed), []
    for _ in range(runs):
        coins = [rng.random() < 0.5 for _ in range(days)]
        out.append(max(times([a if coins[i] else b for i, a, b in rows]) for rows in versions))
    return out


def run():
    workers = max(1, min(12, (os.cpu_count() or 2) - 2))
    with ProcessPoolExecutor(workers) as pool:
        parts = list(pool.map(one_entry, range(len(ENTRIES))))
        names = parts[0][1]
        table = {(e, k): rows for e, (found, _) in enumerate(parts) for k, rows in enumerate(found) if len(rows) >= 2}
        plain = [[(i, real[0], other[0]) for i, (real, other) in rows.items()] for rows in table.values() if len(rows) >= 300]
        each = RUNS // workers + 1
        lucky = sorted(x for part in pool.map(luck, [(plain, len(names), seed, each) for seed in range(workers)]) for x in part)
        found = list(pool.map(judge, [(e, k, rows, names) for (e, k), rows in table.items()]))
    line = lucky[int(0.95 * len(lucky))]
    best = {(n["entry"], n["exit"]): n for n in found}
    for n in found:
        near = [best[key]["mean"] for key in neighbours(n["entry"], n["exit"]) if key in best]
        n["beats"] = 100 * sum(x < n["times"] for x in lucky) / len(lucky)
        n["rules"] = [n["days"] >= 300, n["paid"] >= 0.20, n["times"] > line, n["early"] > 0 and n["late"] > 0, n["fixed"] > 0,
                      bool(near) and all(x > 0 for x in near)]
    return found, line


def neighbours(entry, exit_number):
    if exit_number == 9:
        return [(entry, 4), (entry, 5)]
    a, b = divmod(exit_number, 3)
    return [(entry, x * 3 + y) for x, y in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)) if 0 <= x < 3 and 0 <= y < 3]


def judge(job):
    entry, exit_number, rows, names = job
    real = [(names[i], *a) for i, (a, _) in sorted(rows.items())]
    other = [b for _, (_, b) in sorted(rows.items())]
    values = [x[1] for x in real]
    n = {"entry": entry, "exit": exit_number, "days": len(real), "mean": sum(values) / len(values), "times": times(values),
         "early": sum(x[1] for x in real if x[0] < "2020"), "late": sum(x[1] for x in real if x[0] >= "2020"),
         "fixed": sum(x[3] for x in real), "winners": sum(x > 0 for x in values) / len(values)}
    tried = [(*chances([(x[1] * D_NOW * size, x[2] * D_NOW * size) for x in real]), size) for size in SIZES]
    n["passed"], n["paid"], n["wait"], n["size"] = max(tried, key=lambda x: x[1])
    rng, coin = random.Random(entry * 100 + exit_number), []
    for _ in range(10):  # What a coin gets with the same exits and the same size
        mixed = [(a[1:3] if rng.random() < 0.5 else b[:2]) for a, b in zip(real, other)]
        coin.append(chances([(x * D_NOW * n["size"], y * D_NOW * n["size"]) for x, y in mixed], 5)[1])
    n["coin"] = sum(coin) / len(coin)
    return n


def exit_name(k):
    stop, target, even = EXITS[k]
    return "your own exits" if even else f"stop {stop} D, target {target}x"


def show(found, line, path):
    print(f"Best of all versions by pure luck: 95% of the time below {line:.2f} times the margin of error\n")
    print(f"{'Entry':<32}{'Exits':<26}{'Days':>5}{'Win':>5}{'Per day':>9}{'Times':>7}{'>luck':>7}{'MNQ':>4}{'Passes':>8}{'Payout':>8}{'Coin':>6}  Rules 1-6")
    order = sorted(found, key=lambda n: -n["paid"])
    shown = order[:15] + [max((n for n in found if n["entry"] == e), key=lambda n: n["paid"]) for e in range(len(ENTRIES)) if any(n["entry"] == e for n in found)]
    lines = []
    for i, n in enumerate(shown):
        if i == 15:
            print("\nThe best version of each entry:")
        marks = "".join("y" if ok else "-" for ok in n["rules"])
        print(f"{ENTRIES[n['entry']][0]:<32}{exit_name(n['exit']):<26}{n['days']:>5}{100 * n['winners']:>4.0f}%{n['mean']:>+9.4f}{n['times']:>+7.2f}{n['beats']:>6.0f}%"
              f"{n['size']:>4}{100 * n['passed']:>7.0f}%{100 * n['paid']:>7.0f}%{100 * n['coin']:>5.0f}%  {marks}")
    for n in order:
        lines.append([ENTRIES[n["entry"]][0], exit_name(n["exit"]), *(round(n[k], 4) for k in
                      ("days", "winners", "mean", "times", "beats", "early", "late", "fixed", "size", "passed", "paid", "coin", "wait")),
                      "".join("y" if ok else "-" for ok in n["rules"])])
    good = [n for n in order if all(n["rules"])]
    print(f"\n{len(found)} versions tested. {len(good)} passed all 6 rules. "
          f"{sum(n['mean'] > 0 for n in found)} made a profit, {sum(n['rules'][1] for n in found)} reached 20% payouts, {sum(n['rules'][2] for n in found)} beat luck.")
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["entry", "exits", "days", "winners", "per_day_in_D", "times_error", "beats_luck_percent", "2016_2019", "2020_2022",
                                     "fixed_costs", "mnq", "passes_evaluation", "reaches_payout", "coin_reaches_payout", "days_to_payout", "rules"], *lines])
