# Candles, gaps (FVG) and the bias. A candle is (start, open, high, low, close).
from dataclasses import dataclass

from .settings import AVERAGE_CANDLES, MIN_GAP

DAY = 86400


def flip(candles):  # Turns the chart upside down, so a sell can use exactly the same code as a buy
    return [(t, -o, -l, -h, -c) for t, o, h, l, c in candles]


def build(bars, minutes):  # Bigger candles out of 1-minute ones, counted from the 18:00 session open
    size, out = minutes * 60, []
    for t, o, h, l, c in bars:
        start = t - (t + 6 * 3600) % DAY % size
        if out and out[-1][0] == start:
            _, first, high, low, _ = out[-1]
            out[-1] = (start, first, max(high, h), min(low, l), c)
        else:
            out.append((start, o, h, l, c))
    return out


@dataclass(frozen=True)
class Gap:
    way: int       # 1 = bullish (made by a move up), -1 = bearish
    low: float
    high: float
    middle: int    # When the middle candle started
    formed: int    # When the third candle was finished. Nobody can know about the gap before this
    index: int     # Which candle was the third one
    minutes: int


def find_gaps(candles, minutes):
    found, ranges = [], []
    for i, (t, _, high, low, _) in enumerate(candles):
        ranges.append(high - low)
        if i < 2:
            continue
        recent = ranges[-AVERAGE_CANDLES:]
        smallest = MIN_GAP * sum(recent) / len(recent)
        _, _, first_high, first_low, _ = candles[i - 2]
        middle, formed = candles[i - 1][0], t + minutes * 60
        if low > first_high and low - first_high >= smallest:
            found.append(Gap(1, first_high, low, middle, formed, i, minutes))
        elif high < first_low and first_low - high >= smallest:
            found.append(Gap(-1, high, first_low, middle, formed, i, minutes))
    return found


def bias(candles, minutes, look_back):
    # 1 = bullish, -1 = bearish, 0 = no signal. Uses the latest gap that was held or broken.
    # "candles" must only hold finished ones
    candles = candles[-(look_back + AVERAGE_CANDLES):]
    first = max(0, len(candles) - look_back)
    fresh = {}
    for gap in find_gaps(candles, minutes):
        if gap.index - 2 >= first:
            fresh.setdefault(gap.index, []).append(gap)
    active, latest = [], 0
    for i in range(first, len(candles)):
        _, _, high, low, close = candles[i]
        signals, still = set(), []
        for gap in active:
            if gap.way == 1 and close < gap.low:
                signals.add(-1)
            elif gap.way == -1 and close > gap.high:
                signals.add(1)
            else:
                still.append(gap)
                if gap.way == 1 and low <= gap.high < close:
                    signals.add(1)
                elif gap.way == -1 and high >= gap.low > close:
                    signals.add(-1)
        active = still + fresh.get(i, [])
        if signals:
            latest = signals.pop() if len(signals) == 1 else 0  # Both on one candle says nothing
    return latest
