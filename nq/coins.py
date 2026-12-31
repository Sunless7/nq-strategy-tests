# How many versions pass their own rules on coin flip days? The rules are in coin-flips.md: change that first, then this file.
import csv
import random
from concurrent.futures import ProcessPoolExecutor, as_completed

from . import confluence as C, first, ict, ideas, lucid, open_study, patty, prices, search, settings as S

SETS, WORKERS = 48, 8  # Each worker needs about 1 GB of memory
LUCID_LINE, CONFLUENCE_LINE, LATER_LINE, OPEN_LINE = 1.76, 2.41, 2.46, 2.33  # The luck lines that were used on the real prices
SEARCHES = ("known strategies", "Lucid account", "confluences", "patty swing", "ICT 2022", "first candle", "open study")
REAL = None  # (days, days with a new contract), so that a worker reads the files only once


def tick(x):
    return round(x * 4) / 4


def mix(days, seed):  # The same minutes, but a coin turns each one up or down. As a ratio, so prices can't go below zero
    rng, out = random.Random(seed), []
    last = price = days[0].bars[0][1]
    for d in days:
        bars = []
        for t, o, h, l, c in d.bars:
            if rng.random() < 0.5:
                start, up, down, end = price * o / last, price * h / last, price * l / last, price * c / last
            else:
                start, up, down, end = price * last / o, price * last / l, price * last / h, price * last / c
            bars.append((t, tick(start), tick(up), tick(down), tick(end)))
            price, last = end, c
        out.append(prices.Day(d.name, bars, d.volumes))
    return out


def judge(rows, names, line, halves=False):  # The slow parts only if the profit is above the luck line. Below it nothing can pass
    values = [a[0] for _, (a, _) in sorted(rows.items())]
    n = {"mean": sum(values) / len(values), "enough": lucid.times(values) > line}
    if n["enough"]:
        n.update(lucid.judge((0, 0, rows, names)))
        if halves:
            n["early_paid"], n["late_paid"] = C.halves((rows, names, n["size"]))
    return n


def shared(n, least):  # The rules that every search for the Lucid account has
    return n["enough"] and n["days"] >= least and n["paid"] >= 0.20 and n["early"] > 0 and n["late"] > 0 and n["fixed"] > 0


def halves_too(n):
    return shared(n, 150) and min(n["early_paid"], n["late_paid"]) >= 0.11


def known(views, order):  # Rules of new-strategies.md
    good = 0
    for number in range(len(ideas.IDEAS)):
        trades = ideas.trades(number, views, order)
        middle, error = search.average(search.results(trades))
        if middle / error >= 2.5:
            good += all(search.judge(trades, views, order)["rules"]) and all(x[2] > 0 for x in search.nearby(number, views, order))
    return good


def lucid_account(names):  # Rules of lucid-search.md
    found = {(e, k): judge(rows, names, LUCID_LINE) for e in range(len(lucid.ENTRIES))
             for k, rows in enumerate(lucid.one_entry(e)[0]) if len(rows) >= 2}
    good = 0
    for key, n in found.items():
        near = [found[x]["mean"] for x in lucid.neighbours(*key) if x in found]
        good += shared(n, 300) and bool(near) and all(x > 0 for x in near)
    return good


def confluences(names):  # Rules of confluence-search.md
    found = {v: judge(rows, names, CONFLUENCE_LINE, True) for v, rows in C.part((0, 1))[0].items() if len(rows) >= 20 and v[1] != "none"}
    good = 0
    for (group, k, way, kind), n in found.items():
        others = [found[group, k, way, x]["mean"] for x in range(4) if x != kind and (group, k, way, x) in found]
        good += halves_too(n) and sum(x > 0 for x in others) >= 2
    return good


def with_twin(module, names):  # Rules of patty-search.md and ict-2022.md. The twin is the same version with the other target
    found = {k: judge(rows, names, LATER_LINE, True) for k, rows in module.part((0, 1))[0].items() if len(rows) >= 20}
    return sum(halves_too(n) and k ^ 1 in found and found[k ^ 1]["mean"] > 0 for k, n in found.items())


def first_candle(views, names):  # Rules of first-candle.md
    return sum(judge(first.rows(views, v), names, first.LUCK)["enough"] and all(first.one(i)["rules"]) for i, v in enumerate(first.VERSIONS))


def at_the_open():  # Rules of open-study.md: the 5 best of 2016 to 2019 have to do it again in 2020 to 2022
    rows = [(d.name, None, open_study.versions(d)) for d in open_study.mornings(S.PRACTICE[0], S.PRACTICE[1], S.PRACTICE[0])]
    learn, check = open_study.collect(rows, ("2016", "2019")), open_study.collect(rows, ("2020", "2022"))
    return sum(lucid.times(check.get(k, [0, 0])) >= OPEN_LINE for k in open_study.best_five(learn))


def one_set(seed):  # Runs in its own process, because it puts the mixed days in the place of the real ones. Seed "real" = nothing is turned
    global REAL
    if REAL is None:
        days = prices.load(S.LONG_PRICES, *S.PRACTICE)
        REAL = days, prices.find_rolls(days, S.LONG_PRICES)
    days = REAL[0] if seed == "real" else mix(REAL[0], seed)
    views, order = ideas.views(days, REAL[1]), {d.name: i for i, d in enumerate(days)}
    prices.load, search.practice = lambda *_: days, lambda: (views, order)
    names = [v.name for v in views]
    return seed, [int(x) for x in (known(views, order), lucid_account(names), confluences(names), with_twin(patty, names),
                                   with_twin(ict, names), first_candle(views, names), at_the_open())]


def run(seeds=("real", *range(1, SETS + 1))):
    found = {}
    with ProcessPoolExecutor(WORKERS) as pool:
        for job in as_completed([pool.submit(one_set, s) for s in seeds]):
            seed, passed = job.result()
            found[seed] = passed
            print(f"{'Real prices' if seed == 'real' else f'Coin flip set {seed}'}: {sum(passed)} passed", flush=True)
    return [(s, found[s]) for s in seeds]


def show(found, path):
    mixed = [sum(passed) for seed, passed in found if seed != "real"]
    print(f"\nReal prices: {sum(dict(found)['real'])} passed. Coin flip days: {sum(x == 0 for x in mixed)} of {len(mixed)} sets with no pass, "
          f"{sum(mixed)} passes in all sets together.")
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["prices", *SEARCHES, "all"], *([f"coin flips {s}" if s != "real" else s, *p, sum(p)] for s, p in found)])
