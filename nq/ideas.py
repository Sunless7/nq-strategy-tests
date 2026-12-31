# The 22 strategies from new-strategies.md. Change the document first, then this file.
# Every rule is written for a buy. A sell runs the same code on the day turned upside down.
from dataclasses import dataclass

MINUTES = 390        # 9:30 to 16:00
BEFORE = 210         # Minutes from 6:00 to 9:30, for the swings of the ICT strategies
LOOK_BACK = 14
TICK = 0.25

# Every number that rule 7 makes 20% smaller and bigger. Times are minutes after 9:30, distances are parts of D
N = {"noise_step": 30, "noise_width": 1.0, "late_length": 30, "morning": 30, "orb5": 5, "orb5_target": 10,
     "orb30": 30, "orb30_end": 150, "vwap_step": 15, "break_stop": 0.25, "break_until": 270,
     "quiet_days": 7, "quiet_stop": 0.5, "quiet_until": 270, "big_gap": 0.5, "big_gap_stop": 0.5,
     "sweep_target": 2, "min_gap": 0.02, "sweep_until": 90, "sweep_entry": 150, "simple_target": 2, "simple_until": 150,
     "asia_stop": 0.5, "first_target": 2, "first_until": 90, "first_entry": 150,
     "fill_low": 0.1, "fill_high": 0.5, "stretch": 0.5, "stretch_stop": 0.25, "stretch_from": 60, "stretch_until": 300,
     "weak": 0.2, "weak_stop": 1.0, "weak_half": 0.5,
     "quarter_stop": 0.25, "ict_end": 60, "open_gap": 0.1, "open_range": 5}


@dataclass(frozen=True)
class Trade:
    day: str
    way: int
    start: int       # Minute after 9:30 of the entry
    entry: float
    end: int         # Minute after 9:30 of the exit. More than 390 = on a later day
    exit: float
    stopped: bool
    size: float      # D in points on that day


class View:  # One day from 9:30 to 16:00, with everything that is known when it opens
    way = 1

    def flip(self):
        other = View()
        other.__dict__.update(self.__dict__)
        other.way = -self.way
        for a, b in (("o", "o"), ("c", "c"), ("h", "l"), ("l", "h"), ("vwap", "vwap")):
            setattr(other, a, [-x for x in getattr(self, b)])
        for a, b in (("last_close", "last_close"), ("last_high", "last_low"), ("last_low", "last_high"),
                     ("night_high", "night_low"), ("night_low", "night_high"), ("asia_high", "asia_low"),
                     ("asia_low", "asia_high"), ("early_high", "early_low"), ("early_low", "early_high"),
                     ("london_high", "london_low"), ("london_low", "london_high"),
                     ("after_high", "after_low"), ("after_low", "after_high"),
                     ("quarter", "quarter"), ("place", "place")):
            setattr(other, a, -getattr(self, b))
        other.pre = [(m, -o, -l, -h, -c) for m, o, h, l, c in self.pre]
        return other


def cash(day):  # 390 candles from 9:30 to 16:00, or None. A minute without trades repeats the last price
    rows = [(int(t - day.open) // 60, o, h, l, c, v) for (t, o, h, l, c), v in zip(day.bars, day.volumes)
            if day.open <= t < day.open + MINUTES * 60]
    if day.problem() or rows[-1][0] < MINUTES - 5:
        return None
    o, h, l, c, v = ([None] * MINUTES for _ in range(5))
    for m, *row in rows:
        o[m], h[m], l[m], c[m], v[m] = row
    for m in range(MINUTES):
        if o[m] is None:
            o[m] = h[m] = l[m] = c[m] = c[m - 1]
            v[m] = 0
    return o, h, l, c, v


def views(days, rolls):  # Only days with 14 full days before them, and a full day of the same contract just before
    out, past, before = [], [], None
    factor, last, quarters = 1.0, None, {}  # quarters: (year, quarter) -> [open, high, low, close], without the contract jumps
    for day in days:
        if last and day.name in rolls:
            factor *= last / day.bars[0][1]
        last = day.bars[-1][4]
        year, number = int(day.name[:4]), (int(day.name[5:7]) - 1) // 3
        whole = quarters.setdefault((year, number), [day.bars[0][1] * factor, 0, 1e9, 0])
        whole[1] = max(whole[1], factor * max(b[2] for b in day.bars))
        whole[2] = min(whole[2], factor * min(b[3] for b in day.bars))
        whole[3] = factor * last
        earlier = quarters.get((year, number - 1) if number else (year - 1, 3))
        table = cash(day)
        if table is None:
            before = None
            continue
        o, h, l, c, volume = table
        if before and day.name not in rolls and len(past) >= LOOK_BACK:
            view = View()
            view.name, view.o, view.h, view.l, view.c = day.name, o, h, l, c
            view.size = sum(p["range"] for p in past[-LOOK_BACK:]) / LOOK_BACK * o[0]
            view.noise = [sum(p["away"][m] for p in past[-LOOK_BACK:]) / LOOK_BACK for m in range(MINUTES)]
            view.quarter = view.place = 0  # Did the last quarter go up or down, and is today's open in its upper or lower half
            if earlier:
                view.quarter = sign(earlier[3] - earlier[0])
                view.place = sign(o[0] * factor - (earlier[1] + earlier[2]) / 2)
            view.vwap, money, total = [], 0.0, 0
            for m in range(MINUTES):
                money += (h[m] + l[m] + c[m]) / 3 * volume[m]
                total += volume[m]
                view.vwap.append(money / total if total else c[m])
            ranges = [p["range"] for p in past]
            view.ranges = ranges[-30:]
            _, bh, bl, bc = before
            view.last_close, view.last_high, view.last_low = bc[-1], max(bh), min(bl)
            midnight, early = day.midnight, [b for b in day.bars if b[0] < day.open]
            # If a part of the night has no prices, its high and low can't be passed or swept
            def edges(first, last):
                part = [b for b in early if midnight + first * 60 <= b[0] < midnight + last * 60]
                return (max(b[2] for b in part), min(b[3] for b in part)) if part else None
            night, asia = edges(-360, 570), edges(-360, 0)
            morning, london, after = edges(0, 570), edges(120, 300), edges(300, 570)
            if None in (night, asia, morning, london, after):
                before = (o, h, l, c)
                past.append(facts(o, h, l, c))
                continue
            (view.night_high, view.night_low), (view.asia_high, view.asia_low) = night, asia
            (view.early_high, view.early_low), (view.london_high, view.london_low) = morning, london
            view.after_high, view.after_low = after
            view.pre = [((b[0] - day.open) // 60, *b[1:]) for b in early if b[0] >= day.open - BEFORE * 60]
            out.append(view)
        past.append(facts(o, h, l, c))
        before = (o, h, l, c)
    return out


def sign(x):
    return (x > 0) - (x < 0)


def facts(o, h, l, c):
    return {"range": (max(h) - min(l)) / o[0], "away": [abs(x / o[0] - 1) for x in c]}


# ---------- Trading ----------

def trade(v, start, stop=None, target=None, end=MINUTES, price=None):
    # Buys at the open of minute "start", or at "price" inside it. Inside the entry minute only the stop counts then
    entry = v.o[start] if price is None else price
    if stop is not None and stop >= entry:  # An order that was waiting is filled and stopped at once
        return None if price is None else done(v, start, entry, start, entry, True)
    for m in range(start, min(end, MINUTES)):
        inside = m == start and price is not None
        if stop is not None and v.l[m] <= stop:
            return done(v, start, entry, m, stop if inside else min(stop, v.o[m]), True)
        if target is not None and not inside and v.h[m] >= target + TICK:
            return done(v, start, entry, m, max(target, v.o[m]), False)
    if end >= MINUTES:
        return done(v, start, entry, MINUTES, v.c[-1], False)
    return done(v, start, entry, end, v.o[end], False)


def done(v, start, entry, end, leave, stopped):
    return Trade(v.name, v.way, start, entry * v.way, end, leave * v.way, stopped, v.size)


def limit(v, first, last, price):  # The first minute from "first" to "last" in which price goes a tick under a buy order
    for m in range(first, min(last, MINUTES)):
        if v.l[m] <= price - TICK:
            return m, min(price, v.o[m])
    return None


def first_of(v, rule):  # The earlier one of the buy and the sell
    found = [t for t in (rule(v), rule(v.flip())) if t]
    if len(found) == 2 and found[0].start == found[1].start:
        return []  # Both in the same minute: no way to know which one was first
    return [min(found, key=lambda t: t.start)] if found else []


def candles(v, size, pre=False):  # (minute it is finished, open, high, low, close)
    out = []
    if pre:
        groups = {}
        for m, o, h, l, c in v.pre:
            groups.setdefault(m // size, []).append((o, h, l, c))
        out = [(g * size + size, r[0][0], max(x[1] for x in r), min(x[2] for x in r), r[-1][3]) for g, r in sorted(groups.items())]
    for m in range(0, MINUTES - size + 1, size):
        out.append((m + size, v.o[m], max(v.h[m:m + size]), min(v.l[m:m + size]), v.c[m + size - 1]))
    return out


# ---------- Following the move ----------

def noise_area(v, buy_only=False):
    out, step = [], N["noise_step"]
    sides = [v] if buy_only else [v, v.flip()]
    held = None  # (side, start)
    for m in range(step, MINUTES, step):
        lines = []
        for s in sides:
            base = max(s.o[0], s.last_close)
            lines.append(base + abs(base) * v.noise[m - 1] * N["noise_width"])
        if held:
            side, start = held
            s = sides[side]
            if s.c[m - 1] < max(lines[side], s.vwap[m - 1]):
                out.append(done(s, start, s.o[start], m, s.o[m], False))
                held = None
        if not held:
            for side, s in enumerate(sides):
                if s.c[m - 1] > lines[side]:
                    held = (side, m)
    if held:
        s = sides[held[0]]
        out.append(done(s, held[1], s.o[held[1]], MINUTES, s.c[-1], False))
    return out


def noise_buy(v):
    return noise_area(v, True)


def late(v, minute):
    way = v.c[minute - 1] - v.last_close
    return [] if not way else [trade(v if way > 0 else v.flip(), MINUTES - N["late_length"])]


def late_morning(v):
    return late(v, N["morning"])


def late_day(v):
    return late(v, MINUTES - N["late_length"])


def orb5(v):
    size = N["orb5"]
    way = v.c[size - 1] - v.o[0]
    if not way:
        return []
    s = v if way > 0 else v.flip()
    stop = min(s.l[:size])
    t = trade(s, size, stop, s.o[size] + N["orb5_target"] * (s.o[size] - stop))
    return [t] if t else []


def orb30(v):
    size = N["orb30"]
    way = v.c[size - 1] - v.o[0]
    if not way:
        return []
    s = v if way > 0 else v.flip()
    high, low = max(s.h[:size]), min(s.l[:size])
    for m in range(size + 5, N["orb30_end"], 5):
        if s.c[m - 1] > high:
            t = trade(s, m, low, end=N["orb30_end"])
            return [t] if t else []
    return []


def vwap_trend(v):
    out, held, step, other = [], None, N["vwap_step"], v.flip()
    for m in range(step, MINUTES, step):
        s = v if v.c[m - 1] > v.vwap[m - 1] else other
        if held and held[0] is not s:
            out.append(done(held[0], held[1], held[0].o[held[1]], m, held[0].o[m], False))
            held = None
        if not held:
            held = (s, m)
    s, start = held
    return out + [done(s, start, s.o[start], MINUTES, s.c[-1], False)]


def level_break(v):
    def rule(s):
        level = max(s.last_high, s.night_high)
        for m in range(15, N["break_until"] + 1, 15):
            if s.c[m - 1] > level:
                return trade(s, m, s.o[m] - N["break_stop"] * s.size)
    return first_of(v, rule)


def quiet_break(v):
    if v.ranges[-1] > min(v.ranges[-N["quiet_days"]:]):
        return []

    def rule(s):
        for m in range(N["quiet_until"]):
            if s.h[m] >= s.last_high + TICK:
                price = max(s.last_high + TICK, s.o[m])
                return trade(s, m, price - N["quiet_stop"] * s.size, price=price)
    return first_of(v, rule)


def big_gap(v):
    gap = v.o[0] - v.last_close
    if abs(gap) <= N["big_gap"] * v.size:
        return []
    s = v if gap > 0 else v.flip()
    return [trade(s, 1, s.o[1] - N["big_gap_stop"] * s.size)]


# ---------- ICT ----------

def untouched_lows(s):
    lows = [s.night_low]
    if s.night_low > s.last_low:
        lows.append(s.last_low)
    if s.after_low > s.london_low:
        lows.append(s.london_low)
    return lows


def sweep_shift_gap(v, size, first, until, last_entry, end, opening):
    def rule(s):
        chart = candles(s, size, pre=True)
        start = next(i for i, x in enumerate(chart) if x[0] > 0)
        lows = untouched_lows(s)
        swept, low, low_at, shift = False, 0, 0, None
        for i in range(start, len(chart)):
            finished, _, high, bottom, close = chart[i]
            if finished > until:
                return None
            if opening and finished == first + size:  # From 10:00 on, the first half hour is a level too
                lows = lows + [min(s.l[:first])]
            if not swept:
                if any(bottom < x for x in lows):
                    swept, low, low_at = True, bottom, i
                    shift = next((chart[k][2] for k in range(i - 3, 1, -1)
                                  if chart[k][2] > max(chart[k - 1][2], chart[k - 2][2], chart[k + 1][2], chart[k + 2][2])), None)
                    if shift is None:
                        return None
                continue
            if bottom < low:
                low, low_at = bottom, i
            shifted = any(chart[k][4] > shift for k in range(low_at, i + 1))
            if not shifted or finished <= first:
                continue
            for k in range(i, low_at + 1, -1):  # The latest gap made after the low
                edge = chart[k][3]
                if edge - chart[k - 2][2] >= N["min_gap"] * s.size and (not opening or chart[k][0] > first):
                    if min((x[3] for x in chart[k + 1:i + 1]), default=edge) < edge:
                        continue  # Price was already back in this gap
                    hit = limit(s, finished, last_entry, edge)
                    if not hit:
                        return None
                    stop = low - TICK
                    return trade(s, hit[0], stop, hit[1] + N["sweep_target"] * (hit[1] - stop), end, hit[1])
        return None
    return first_of(v, rule)


def model_2022(v):
    return sweep_shift_gap(v, 5, 0, N["sweep_until"], N["sweep_entry"], MINUTES, False)


def silver_bullet(v):
    return sweep_shift_gap(v, 1, 30, 90, 90, 150, True)


def simple_sweep(v):
    def rule(s):
        levels = [s.night_low] + ([s.last_low] if s.night_low > s.last_low else [])
        for finished, o, _, low, close in candles(s, 15):
            if finished > N["simple_until"]:
                return None
            if any(o >= x and low < x < close for x in levels):
                stop, entry = low - TICK, s.o[finished]
                return trade(s, finished, stop, entry + N["simple_target"] * (entry - stop))
    return first_of(v, rule)


def london_asia(v):
    under, over = v.early_low < v.asia_low, v.early_high > v.asia_high
    if under == over:
        return []
    s = v if under else v.flip()
    return [trade(s, 0, s.o[0] - N["asia_stop"] * s.size)]


def first_gap(v):
    def rule(s):
        chart = candles(s, 5)
        for i in range(2, len(chart)):
            if chart[i][0] > N["first_until"]:
                return None
            if chart[i][3] - chart[i - 2][2] >= N["min_gap"] * s.size:
                return i
    found = [(i, s) for s in (v, v.flip()) if (i := rule(s)) is not None]
    if not found:
        return []
    i, s = min(found, key=lambda x: x[0])
    chart = candles(s, 5)
    hit = limit(s, chart[i][0], N["first_entry"], chart[i][3])
    if not hit:
        return []
    stop = chart[i - 2][3] - TICK
    t = trade(s, hit[0], stop, hit[1] + N["first_target"] * (hit[1] - stop), price=hit[1])
    return [t] if t else []


def quarter_side(v):  # The day seen from the side that goes against the last quarter, or None
    if not v.quarter or v.quarter != v.place:
        return None
    return v if v.quarter < 0 else v.flip()


def against_quarter(v):
    s = quarter_side(v)
    return [trade(s, 0, s.o[0] - N["quarter_stop"] * s.size, end=N["ict_end"])] if s else []


def open_gap(v):
    s = v if v.o[0] > v.last_close else v.flip()
    gap, first = s.o[0] - s.last_close, N["open_range"]
    if gap < N["open_gap"] * s.size:
        return []
    high = max(s.h[:first])
    for m in range(first + 1, N["ict_end"]):
        low = min(s.l[:m])
        if low <= s.last_close + gap / 2:
            return []
        if s.c[m - 1] > high:
            t = trade(s, m, low, end=N["ict_end"])
            return [t] if t else []
    return []


def open_gap_quarter(v):
    s = quarter_side(v)
    return [t for t in open_gap(v) if s and t.way == s.way]


# ---------- Going back to normal ----------

def gap_fill(v):
    gap = v.last_close - v.o[0]
    if not N["fill_low"] * v.size <= abs(gap) <= N["fill_high"] * v.size:
        return []
    s = v if gap > 0 else v.flip()
    entry = s.o[1]
    if entry >= s.last_close:
        return []
    return [trade(s, 1, 2 * entry - s.last_close, s.last_close)]


def stretched(v):
    def rule(s):
        for m in range(N["stretch_from"], N["stretch_until"] + 1, 15):
            if s.c[m - 1] <= s.vwap[m - 1] - N["stretch"] * s.size:
                return trade(s, m, s.o[m] - N["stretch_stop"] * s.size, s.vwap[m - 1])
    return first_of(v, rule)


def weak_close(v):
    spread = v.last_high - v.last_low
    if v.last_close > v.last_low + N["weak"] * spread:
        return []
    return [trade(v, 0, v.o[0] - N["weak_stop"] * v.size)]


def place_in_range(v):  # Where the price is one minute before 16:00: 0 = at the low of the day, 1 = at the high
    low, high = min(v.l[:-1]), max(v.h[:-1])
    return (v.c[-2] - low) / (high - low) if high > low else 0.0


def weak_overnight(all_views, order):  # order: day name -> its place among all days in the files
    out, busy = [], -1
    for i, v in enumerate(all_views[:-2]):
        place = order[v.name]
        following = all_views[i + 1:i + 3]
        if place < busy or [order[f.name] for f in following] != [place + 1, place + 2]:
            continue  # Still in a trade, or a short day or a new contract is coming, which is known in advance
        if place_in_range(v) > N["weak"]:
            continue
        for n, f in enumerate(following, 1):
            if n == 2 or place_in_range(f) >= N["weak_half"]:
                out.append(Trade(v.name, 1, MINUTES - 1, v.o[-1], n * 1440 + MINUTES - 1, f.o[-1], False, v.size))
                busy = place + n
                break
    return out


IDEAS = [("1  Noise area", noise_area, ("noise_step", "noise_width")),
         ("2  Noise area, buy only", noise_buy, ("noise_step", "noise_width")),
         ("3  Last half hour, morning", late_morning, ("late_length", "morning")),
         ("4  Last half hour, whole day", late_day, ("late_length",)),
         ("5  5-minute opening range", orb5, ("orb5", "orb5_target")),
         ("6  30-minute opening range", orb30, ("orb30", "orb30_end")),
         ("7  VWAP trend", vwap_trend, ("vwap_step",)),
         ("8  Break of a level", level_break, ("break_stop", "break_until")),
         ("9  Quiet day, then a break", quiet_break, ("quiet_days", "quiet_stop", "quiet_until")),
         ("10 Big gap keeps going", big_gap, ("big_gap", "big_gap_stop")),
         ("11 Sweep, shift, gap", model_2022, ("sweep_target", "min_gap", "sweep_until", "sweep_entry")),
         ("12 Silver Bullet", silver_bullet, ("sweep_target", "min_gap")),
         ("13 Simple sweep", simple_sweep, ("simple_target", "simple_until")),
         ("14 London takes one side", london_asia, ("asia_stop",)),
         ("15 First gap of the day", first_gap, ("first_target", "min_gap", "first_until", "first_entry")),
         ("16 Gap fill", gap_fill, ("fill_low", "fill_high")),
         ("17 Stretched from VWAP", stretched, ("stretch", "stretch_stop", "stretch_from", "stretch_until")),
         ("18 Weak close, day trade", weak_close, ("weak", "weak_stop")),
         ("19 Weak close, overnight", weak_overnight, ("weak", "weak_half")),
         ("20 Against the last quarter", against_quarter, ("quarter_stop", "ict_end")),
         ("21 Opening gap stays open", open_gap, ("open_gap", "open_range", "ict_end")),
         ("22 20 and 21 together", open_gap_quarter, ("open_gap", "open_range", "ict_end"))]


def trades(number, all_views, order):  # number: 0 to 21
    rule = IDEAS[number][1]
    if rule is weak_overnight:
        return rule(all_views, order)
    return [t for v in all_views for t in rule(v)]
