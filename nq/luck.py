# Compares the strategy with luck: random entry times, and random directions.
import random
from bisect import bisect_left

from . import settings as S
from .strategy import simulate, Setup
from .candles import flip


def turned(setup):  # The same day, seen from the other direction
    return Setup(setup.day, -setup.way, [], flip(setup.bars), setup.times, {}, {})


def beaten(real, runs):  # Percent of the random runs that did worse than the strategy
    return 100 * sum(run < real for run in runs) / len(runs)


def compare(trades, setups, runs=None, seed=7):
    if not trades:
        return None
    runs = runs or S.RANDOM_RUNS
    rng = random.Random(seed)
    real = sum(t.r for t in trades) / len(trades)
    entry_options, way_options = [], []
    for trade in trades:
        setup, plan = setups[trade.date], trade.plan

        def result(where, index):
            return simulate(where, index, plan)[4] / plan[0]

        first = bisect_left(setup.times, setup.day.open + 60)
        last = bisect_left(setup.times, setup.day.midnight + S.LAST_ENTRY + 1)
        entry_options.append([result(setup, i) for i in range(first, last)])
        way_options.append((trade.r, result(turned(setup), bisect_left(setup.times, trade.opened))))

    def random_runs(options):
        return [sum(rng.choice(o) for o in options) / len(options) for _ in range(runs)]

    entries, ways = random_runs(entry_options), random_runs(way_options)
    return {"entry": beaten(real, entries), "entry_mean": sum(entries) / runs,
            "way": beaten(real, ways), "way_mean": sum(ways) / runs}
