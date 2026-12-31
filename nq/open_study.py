# How the market moves at 9:30. The rules are in open-study.md: change that first, then this file.
import csv
import os
import random
from concurrent.futures import ProcessPoolExecutor
from statistics import median

from . import ideas, lucid, patty, prices, search, settings as S

MIXED = 100
FIRST, MOVES = (0.05, 0.1, 0.15, 0.2), (0.08, 0.15, 0.25)
SIGNALS = ("right away", "back at the open", "half back", "5-minute break", "VWAP", "10 minutes no new low", "20 minutes no new low", "volume")
EXITS = ("1x", "2x", "16:00")
CONDITIONS = ("none", "with the 4-hour bias", "overnight low taken", "opened above yesterday's close", "opened below yesterday's close",
              "yesterday closed up", "calm pre-market")
SMALLEST, BIGGEST, LAST = 0.05, 0.35, 90


class Morning:  # A day in D, counted from the open. "low" side = the move goes down first
    pass


def morning(v, volumes, bias, calm, yesterday):
    d, zero = Morning(), v.o[0]
    d.name, d.volumes, d.tick, d.cost = v.name, volumes, ideas.TICK / v.size, search.COST * zero / v.size
    d.o, d.h, d.l, d.c = ([(x - zero) / v.size for x in row] for row in (v.o, v.h, v.l, v.c))
    d.night_low, d.night_high = (v.night_low - zero) / v.size, (v.night_high - zero) / v.size
    d.gap, d.bias, d.calm, d.yesterday = (zero > v.last_close) - (zero < v.last_close), bias, calm, yesterday
    return d


def flip(d):
    f = Morning()
    f.__dict__.update(d.__dict__)
    f.o, f.h, f.l, f.c = ([-x for x in row] for row in (d.o, d.l, d.h, d.c))
    f.night_low, f.night_high = -d.night_high, -d.night_low
    f.gap, f.bias, f.yesterday = -d.gap, -d.bias, -d.yesterday
    return f


def mix(d, rng):  # The same day, but a coin turns every minute up or down
    f = Morning()
    f.__dict__.update(d.__dict__)
    f.o, f.h, f.l, f.c = [], [], [], []
    price = last = 0.0
    for o, h, l, c in zip(d.o, d.h, d.l, d.c):
        way = 1 if rng.random() < 0.5 else -1
        start = price + way * (o - last)
        ends = start + way * (h - o), start + way * (l - o)
        price, last = start + way * (c - o), c
        f.o.append(start), f.h.append(max(ends)), f.l.append(min(ends)), f.c.append(price)
    return f


def first_move(d, x):  # (the day seen as "down first", minute), or None
    for m in range(ideas.MINUTES):
        down, up = d.l[m] <= -x, d.h[m] >= x
        if down or up:
            return None if down and up else (d if down else flip(d), m)
    return None


def race(d, start, up, down):  # Which price comes first from this minute on: 1, -1, or 0 if none or both at once
    for m in range(start, ideas.MINUTES):
        high, low = d.h[m] >= up, d.l[m] <= down
        if high or low:
            return high - low
    return 0


# ---------- Part 1 ----------

def facts(d):  # {question: 1 or 0, or a minute}
    out = {}
    top, bottom = d.h.index(max(d.h)), d.l.index(min(d.l))
    for n in (5, 15, 30, 60):
        out["extreme", n] = int(min(top, bottom) < n)
    for x in FIRST:
        found = first_move(d, x)
        if not found or found[1] >= LAST:
            continue
        s, m = found
        back = race(s, m + 1, 0, -2 * x)
        if back:
            out["back", x] = int(back == 1)
        out["other side", x] = int(s.c[-1] > 0)
        again = next((k for k in range(m + 1, ideas.MINUTES) if s.h[k] >= 0), None)
        if again is not None and again < ideas.MINUTES - 1:
            low = min(s.l[:again + 1])
            if on := race(s, again + 1, -low, low):
                out["goes on", x] = int(on == 1)
        if s.c[-1] >= x:
            out["turning point", x] = s.l.index(min(s.l[:m + 180]))
    return out


# ---------- Part 2 ----------

def signals(s, m0, x):  # {signal: (minute of the entry, stop in D)}
    out = {}
    if m0 < LAST:
        out[0] = m0 + 1, s.o[m0 + 1] - x
    low, low_at = min(s.l[:m0 + 1]), 0
    low_at = s.l.index(low)
    money = volume = 0.0
    average = []
    for m in range(LAST):
        money += (s.h[m] + s.l[m] + s.c[m]) / 3 * s.volumes[m]
        volume += s.volumes[m]
        average.append((money / volume if volume else s.c[m], volume / (m + 1)))
        if m < m0:
            continue
        if s.l[m] < low:
            low, low_at = s.l[m], m
        c, stands = s.c[m], m - low_at
        now = {1: c > 0, 2: c >= low / 2, 4: c > average[m][0], 5: stands >= 10 and c >= low * 0.75, 6: stands >= 20,
               3: m % 5 == 4 and m >= 9 and c > max(s.h[m - 9:m - 4]),
               7: low_at > 0 and m > low_at and s.volumes[low_at] >= 1.5 * average[low_at - 1][1] and c > s.h[low_at]}
        for number, on in now.items():
            if on and number not in out:
                out[number] = m + 1, low - s.tick
        if len(out) == len(SIGNALS):
            break
    return out


def play(s, start, stop):  # Results before costs for the three exits, in D, or None
    entry = s.o[start]
    risk = entry - stop
    if not SMALLEST <= risk <= BIGGEST:
        return None
    out = [None, None, None]
    for m in range(start, ideas.MINUTES):
        if s.l[m] <= stop:
            leave = min(stop, s.o[m]) - entry
            return [leave if x is None else x for x in out]
        for k in (0, 1):
            goal = entry + (k + 1) * risk
            if out[k] is None and s.h[m] >= goal + s.tick:
                out[k] = max(goal, s.o[m]) - entry
    return [s.c[-1] - entry if x is None else x for x in out]


def versions(d):  # {(signal, move, exit, condition): result after costs}
    out = {}
    for k, x in enumerate(MOVES):
        found = first_move(d, x)
        if not found or found[1] >= LAST:
            continue
        s, m0 = found
        for signal, (start, stop) in signals(s, m0, x).items():
            won = play(s, start, stop)
            if won is None:
                continue
            fits = (True, s.bias == 1, min(s.l[:start]) <= s.night_low, s.gap == 1, s.gap == -1, s.yesterday == 1, s.calm)
            for e, result in enumerate(won):
                for c, ok in enumerate(fits):
                    if ok:
                        out[signal, k, e, c] = result - d.cost
    return out


# ---------- Running it ----------

def mornings(first, last, history, part=0, count=1):
    days = prices.load(S.LONG_PRICES, history, last)
    rolls, place = prices.find_rolls(days, S.LONG_PRICES), {d.name: i for i, d in enumerate(days)}
    views = [v for v in ideas.views(days, rolls)]
    ranges = []
    for v in views:
        pre = [x for x in v.pre if x[0] >= -30]
        ranges.append((max(x[2] for x in pre) - min(x[3] for x in pre)) / v.size if pre else None)
    out = []
    for i in range(part, len(views), count):
        v = views[i]
        if v.name < first:
            continue
        earlier = [x for x in ranges[max(0, i - 14):i] if x is not None]
        calm = bool(earlier) and ranges[i] is not None and ranges[i] < sum(earlier) / len(earlier)
        n = place[v.name]
        before = ideas.cash(days[n - 1])
        yesterday = ideas.sign(before[3][-1] - before[0][0]) if before else 0
        out.append(morning(v, ideas.cash(days[n])[4], patty.known(days, n, rolls)[0], calm, yesterday))
    return out


def summary(days):  # Of mixed days only sums are kept: facts, minutes of the turning points, versions 2016-19, and all results of each signal
    asked, minutes, table, pool = {}, {}, {}, {}
    for d in days:
        for key, value in facts(d).items():
            if key[0] == "turning point":
                minutes.setdefault(key, []).append(value)
            else:
                add(asked, key, value)
        for key, r in versions(d).items():
            if d.name < "2020":
                add(table, key, r)
            if key[3] == 0:
                add(pool, key[0], r)
    return asked, minutes, table, pool


def add(table, key, r, n=1, square=None):
    old = table.get(key, (0, 0.0, 0.0))
    table[key] = old[0] + n, old[1] + r, old[2] + (r * r if square is None else square)


def join(parts):
    asked, minutes, table, pool = {}, {}, {}, {}
    for a, b, c, d in parts:
        for whole, piece in ((asked, a), (table, c), (pool, d)):
            for key, (n, total, square) in piece.items():
                add(whole, key, total, n, square)
        for key, values in b.items():
            minutes.setdefault(key, []).extend(values)
    return asked, minutes, table, pool


def times_of(n, total, square):  # The same as lucid.times, from the sums
    spread = (square - total * total / n) / (n - 1)
    return total / n / (spread / n) ** 0.5 if spread > 0 else 0.0


def work(job):  # Real days: [(day, facts, versions)], and the sums of each set of mixed days
    part, count = job
    real = mornings(S.PRACTICE[0], S.PRACTICE[1], S.PRACTICE[0], part, count)
    mixed = []
    for number in range(MIXED):
        rng = random.Random(1000 * number + part)
        mixed.append(summary(mix(d, rng) for d in real))
    return [(d.name, facts(d), versions(d)) for d in real], mixed


def collect(rows, years):  # {version: [result of every trade in these years]}
    table = {}
    for name, _, found in rows:
        if years[0] <= name[:4] <= years[1]:
            for key, r in found.items():
                table.setdefault(key, []).append(r)
    return table


def best_five(table):
    order = sorted((k for k, r in table.items() if len(r) >= 150), key=lambda k: -lucid.times(table[k]))
    out = []
    for k in order:
        if all((k[0], k[1], k[3]) != (b[0], b[1], b[3]) for b in out):
            out.append(k)
    return out[:5]


def name(key):
    signal, move, leave, condition = key
    return f"{SIGNALS[signal]}, move {MOVES[move]} D, exit {EXITS[leave]}" + (f", {CONDITIONS[condition]}" if condition else "")


def run():
    workers = max(1, min(12, (os.cpu_count() or 2) - 2))
    with ProcessPoolExecutor(workers) as pool:
        parts = list(pool.map(work, [(n, workers) for n in range(workers)]))
    real = [x for part, _ in parts for x in part]
    return real, [join(mixed[n] for _, mixed in parts) for n in range(MIXED)]


def show_facts(real, mixed):
    def share(rows, key):
        values = [f[key] for _, f, _ in rows if key in f]
        return (sum(values) / len(values), len(values)) if values else (0, 0)
    texts = {"extreme": "High or low of the day in the first {} minutes", "back": "After {} D: back at the open before {} D more",
             "other side": "After {} D: the day closes on the other side", "goes on": "Back at the open after {} D: goes on to the other side"}
    print(f"{'':<62}{'Days':>6}{'Real':>8}{'Mixed':>8}{'Mixed range':>15}")
    for kind, text in texts.items():
        for n in (5, 15, 30, 60) if kind == "extreme" else FIRST:
            value, count = share(real, (kind, n))
            other = sorted(m[0][kind, n][1] / m[0][kind, n][0] for m in mixed)
            print(f"{text.format(n, n):<62}{count:>6}{100 * value:>7.1f}%{100 * sum(other) / len(other):>7.1f}%{100 * other[2]:>8.1f}-{100 * other[-3]:.1f}%")
    for x in FIRST:
        a = [f["turning point", x] for _, f, _ in real if ("turning point", x) in f]
        b = [t for m in mixed for t in m[1]["turning point", x]]
        spread = [sum(low <= t < high for t in a) / len(a) for low, high in ((0, 5), (5, 15), (15, 30), (30, 60), (60, 999))]
        print(f"Days that turned after {x} D: {len(a)}, turning point in the middle at minute {median(a):.0f} (mixed {median(b):.0f}). "
              "First 5 / 15 / 30 / 60 minutes / later: " + " / ".join(f"{100 * s:.0f}%" for s in spread))
    print("\nBy year, first move 0.1 D: back at the open first / closes on the other side")
    for year in sorted({d[:4] for d, _, _ in real}):
        rows = [r for r in real if r[0][:4] == year]
        print(f"  {year}: {100 * share(rows, ('back', 0.1))[0]:.0f}% / {100 * share(rows, ('other side', 0.1))[0]:.0f}%")


def show_versions(real, mixed, path):
    learn, check = collect(real, ("2016", "2019")), collect(real, ("2020", "2022"))
    lucky = sorted(max(times_of(*r) for r in m[2].values() if r[0] >= 150) for m in mixed)
    print(f"\n{len(learn)} versions on 2016 to 2019: {sum(sum(r) > 0 for r in learn.values())} made a profit after costs. "
          f"On the mixed days the best one gets {lucky[len(lucky) // 2]:.2f} times the margin of error in the middle, and in 5 of {len(lucky)} tries more than {lucky[-6]:.2f}.")
    print("\nEach signal without a condition, all moves and exits together, per trade in D after costs (2016 to 2022):")
    for n, signal in enumerate(SIGNALS):
        a = [r for _, _, found in real for k, r in found.items() if k[0] == n and k[3] == 0]
        b = sorted(m[3][n][1] / m[3][n][0] for m in mixed)
        print(f"  {signal:<26}{len(a):>6} results  real {sum(a) / len(a):+.4f}  mixed {sum(b) / len(b):+.4f} ({b[2]:+.4f} to {b[-3]:+.4f})")
    print("\nThe 5 best of 2016 to 2019, and what they did in 2020 to 2022:")
    for k in best_five(learn):
        a, b = learn[k], check.get(k, [0, 0])
        print(f"  {name(k)}\n     2016-19: {len(a)} trades, {sum(a) / len(a):+.4f} D, {lucid.times(a):+.2f} times   2020-22: {len(b)} trades, {sum(b) / len(b):+.4f} D, "
              f"{lucid.times(b):+.2f} times  {'CANDIDATE' if lucid.times(b) >= 2.33 else 'no'}")
    with open(path, "w", newline="", encoding="utf-8") as file:
        rows = [["signal", "move", "exit", "condition", "trades_2016_2019", "per_trade", "times", "trades_2020_2022", "per_trade", "times"]]
        for k in sorted(learn):
            row = [SIGNALS[k[0]], MOVES[k[1]], EXITS[k[2]], CONDITIONS[k[3]]]
            for r in (learn[k], check.get(k, [])):
                row += [len(r), round(sum(r) / len(r), 5) if r else "", round(lucid.times(r), 3) if len(r) > 1 else ""]
            rows.append(row)
        csv.writer(file).writerows(rows)
