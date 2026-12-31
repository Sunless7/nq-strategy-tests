# Made-up prices: a random walk with nothing to find in it. Used to check the program, never to judge the strategy.
import random
from datetime import date, timedelta

from .prices import EPOCH, Day


def random_days(count, seed=1, start=date(2020, 1, 6), price=15000.0, step=4.0):
    rng, days, day = random.Random(seed), [], start
    while len(days) < count:
        if day.weekday() < 5:
            midnight = (day - EPOCH.date()).days * 86400
            bars = []
            for t in range(midnight - 6 * 3600, midnight + 17 * 3600, 60):
                size = step * (2.5 if midnight + 34200 <= t < midnight + 57600 else 1)
                path = [price]
                for _ in range(8):
                    path.append(round((path[-1] + rng.gauss(0, size / 2.83)) * 4) / 4)
                price = path[-1]
                bars.append((t, path[0], max(path), min(path), price))
            days.append(Day(day.isoformat(), bars))
        day += timedelta(days=1)
    return days
