# The rules from strategy-rules.md, written for a buy. For a sell the whole chart is turned upside down first.
from bisect import bisect_left
from dataclasses import dataclass

from . import settings as S
from .candles import bias, build, find_gaps, flip


@dataclass
class Setup:  # What you know at 9:30
    day: object
    way: int             # 1 = only buys, -1 = only sells
    levels: list         # Key levels, in the turned chart
    bars: list           # All candles of the day, in the turned chart
    times: list
    gaps: dict           # Chart in minutes: [(gap, when it was broken)]
    closes: dict         # Finished 5-minute candles: when they finished -> close
    scale: bool = False  # Should your own exits shrink with the price?


@dataclass
class Trade:
    date: str
    way: int
    kind: str            # A = key level hit, B = not hit
    chart: int           # Which chart the gap was on
    signal: int
    opened: int
    entry: float
    stop: float
    target: float
    closed: int
    exit: float
    reason: str
    points: float        # After fees
    r: float             # Points divided by the stop distance
    gap: tuple
    level: tuple
    leg: tuple           # (start time, price, end time, price)
    plan: tuple          # Points from the entry: (stop, target, break-even or None)


def finished(candles, minutes, now):
    return [c for c in candles if c[0] + minutes * 60 <= now]


def key_levels(history, today, way, now, price):  # The nearest untouched gap below the price on each chart
    levels = []
    for minutes, count in S.LEVEL_DAYS.items():
        candles = [c for day in history[-count:] for c in day.candles(minutes)]
        candles += build_until(today, minutes, now)
        if way == -1:
            candles = flip(candles)
        lowest_after, lowest = [0.0] * len(candles), float("inf")
        for i in range(len(candles) - 1, -1, -1):
            lowest_after[i] = lowest
            lowest = min(lowest, candles[i][3])
        good = [g for g in find_gaps(candles, minutes)
                if g.way == 1 and g.formed <= now and g.high < price and lowest_after[g.index] > g.high]
        if good:
            levels.append(max(good, key=lambda g: g.high))
    return levels


def build_until(day, minutes, now):  # Candles up to now. The last one may still be moving
    return build([b for b in day.bars if b[0] < now], minutes)


def prepare(days, i, rolls, scale=False):  # Returns (Setup, "") or (None, why there is nothing to do)
    day = days[i]
    problem = day.problem()
    if problem:
        return None, problem
    start = i
    while start > 0 and i - start < 12 and days[start].name not in rolls:  # Never look back past a contract change
        start -= 1
    history, now = days[start:i], day.open

    ways = {}
    for minutes, count in S.BIAS_CANDLES.items():
        candles = [c for d in history for c in d.candles(minutes)] + finished(day.candles(minutes), minutes, now)
        ways[minutes] = bias(candles, minutes, count)
    way = ways[240]
    if way == 0:
        return None, "no 4-hour bias"
    if S.HOUR_CHECK and ways[60] == -way:
        return None, "1-hour chart disagrees"
    if S.AGAINST_BIAS:
        way = -way

    bars = day.bars if way == 1 else flip(day.bars)
    before = [b for b in bars if b[0] < now]
    if not before:
        return None, "minutes are missing"
    levels = key_levels(history, day, way, now, before[-1][4]) if S.NEED_LEVEL else []
    if S.NEED_LEVEL and not levels:
        return None, "no key level"

    gaps, closes = {}, {}
    for minutes in S.ENTRY_CHARTS:
        candles = day.candles(minutes) if way == 1 else flip(day.candles(minutes))
        rows = []
        for gap in find_gaps(candles, minutes):
            if gap.way == -1 and gap.middle >= now and gap.formed <= day.midnight + S.LAST_ENTRY:
                broken = next((c[0] + minutes * 60 for c in candles[gap.index + 1:] if c[4] > gap.high), None)
                rows.append((gap, broken))
        gaps[minutes] = rows
        if minutes == 5:
            closes = {c[0] + 300: c[4] for c in candles}
    return Setup(day, way, levels, bars, [b[0] for b in bars], gaps, closes, scale), ""


def make_plan(setup, exits, entry, swing):  # Points to the stop, the target and the break-even move. None = skip
    price = abs(entry)
    if exits == "you":
        size = price / S.YOUR_PRICE if setup.scale else 1
        return S.YOUR_STOP * size, S.YOUR_TARGET * size, S.YOUR_BREAK_EVEN * size
    distance = entry - (swing - S.TICK)
    if not S.MIN_STOP * price <= distance <= S.MAX_STOP * price:
        return None
    return distance, exits * distance, None


def simulate(setup, index, plan):
    # Buys at the opening price of candle "index". Returns (entry, exit, when, why, points after costs)
    bars, flat = setup.bars, setup.day.flat
    entry = bars[index][1] + S.SLIP_ENTRY
    distance, far, safe = plan
    stop, target, moved = entry - distance, entry + far, False
    exit_price, when, reason = None, None, ""
    for t, o, h, l, c in bars[index:]:
        if t >= flat:
            exit_price, when, reason = o - S.SLIP_CLOSE, t, "End of day"
            break
        if l <= stop:  # Checked before the target, so a candle with both is a loss
            exit_price, when, reason = min(o, stop) - S.SLIP_STOP, t, "Break-even" if moved else "Stop"
            break
        if h >= target:
            exit_price, when, reason = target, t, "Target"
            break
        if safe is not None and h >= entry + safe:  # Works from the next candle on
            stop, moved = entry, True
    if exit_price is None:  # Prices end before 15:55
        exit_price, when, reason = bars[-1][4] - S.SLIP_CLOSE, bars[-1][0], "End of day"
    return entry, exit_price, when, reason, exit_price - entry - S.FEE


def find_leg(setup, now):  # The move against the bias since 9:30: (start time, high, end time, low)
    times, bars = setup.times, setup.bars
    first, end = bisect_left(times, setup.day.open), bisect_left(times, now)
    lowest = min(range(first, end), key=lambda i: bars[i][3])
    highest = max(range(first, lowest + 1), key=lambda i: bars[i][2])
    return times[highest], bars[highest][2], times[lowest], bars[lowest][3]


def pick_gap(setup, now, leg):  # The gap to watch now: biggest chart first, then the biggest gap on it
    smallest = S.PART_OF_LEG * (leg[1] - leg[3])
    for minutes in S.ENTRY_CHARTS:
        inside = [(gap, broken) for gap, broken in setup.gaps[minutes]
                  if gap.formed < now and (broken is None or broken >= now) and gap.high - gap.low >= smallest
                  and gap.middle + minutes * 60 > leg[0] and gap.middle <= leg[2]]
        if inside:
            return max(inside, key=lambda row: row[0].high - row[0].low)
    return None, None


def trade_day(setup, kinds, exits):
    day, trades, losses = setup.day, [], 0
    touched, dead, free_from = {}, set(), 0
    for now in range(day.open + 60, day.midnight + S.LAST_ENTRY + 1, 60):
        at = bisect_left(setup.times, now - 60)
        if at < len(setup.times) and setup.times[at] == now - 60:
            for n, level in enumerate(setup.levels):
                if n not in touched and setup.bars[at][3] <= level.high:
                    touched[n] = now - 60
        for n in touched:
            if setup.closes.get(now, float("inf")) < setup.levels[n].low:
                dead.add(n)
        if now < max(free_from, day.midnight + S.FIRST_ENTRY) or not (at < len(setup.times) and setup.times[at] < now):
            continue

        alive = [n for n in touched if n not in dead]
        if alive:
            hit = max(alive, key=lambda n: touched[n])
            kind, level = "A", setup.levels[hit]
        elif not touched:
            kind, level = "B", max(setup.levels, key=lambda g: g.high, default=None)
        else:
            continue
        if kind not in kinds:
            continue
        leg = find_leg(setup, now)
        gap, broken = pick_gap(setup, now, leg)
        if gap is None or broken != now:
            continue

        index = bisect_left(setup.times, now)
        if index >= len(setup.bars) or setup.times[index] > now + 5 * 60:
            continue
        entry = setup.bars[index][1] + S.SLIP_ENTRY
        plan = make_plan(setup, exits, entry, leg[3])
        if plan is None:
            continue
        entry, exit_price, when, reason, points = simulate(setup, index, plan)
        w = setup.way
        trades.append(Trade(day.name, w, kind, gap.minutes, now, setup.times[index], w * entry, w * (entry - plan[0]),
                            w * (entry + plan[1]), when, w * exit_price, reason, points, points / plan[0],
                            tuple(sorted((w * gap.low, w * gap.high))) + (gap.middle,),
                            tuple(sorted((w * level.low, w * level.high))) if level else (),
                            (leg[0], w * leg[1], leg[2], w * leg[3]), plan))
        free_from = when + 60
        if points > 0:
            break
        if reason == "Break-even":
            continue
        losses += 1
        if losses == S.MAX_LOSSES:
            break
    return trades
