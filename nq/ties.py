# Could the failures be the fault of 1-minute candles? The rules are in tie-check.md: change that first, then this file.
# Mode 0: as published, stop and target in the same minute = a loss. Mode 1: the same minute = a win.
# Mode 2: everything that is unknown inside a minute goes our way.
import csv
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

from . import coins, confluence as C, first, ict, ideas, lucid, open_study, parts, patty, recent, search, settings as S, prices, strategy

WORKERS = 7  # Each one needs about 1 GB of memory
MODE, TIES = 0, 0
OLD_PLAY, T = lucid.play, ideas.TICK


def play(s, start, price, stop, target, even, mode):
    entry = s.o[start] if price is None else price
    line, goal = entry - stop * s.size, entry + target * stop * s.size
    move = entry + even * target * stop * s.size if even else None
    deep = 0.0
    for m in range(start, ideas.MINUTES):
        inside = m == start and price is not None
        low, up, known = s.l[m] <= line, s.h[m] >= goal + T, not inside and s.o[m] <= line
        if up and not known and (mode == 2 and (low or inside) or mode == 1 and low and not inside):
            return max(goal, entry if inside else s.o[m]) - entry, deep, False
        if low and mode == 2 and not known:
            if inside and s.o[m] < price and s.c[m] > line:
                low = False
            elif move and s.h[m] >= move:
                return 0.0, deep, True
        if low:
            leave = line if inside else min(line, s.o[m])
            return leave - entry, min(deep, leave - entry), True
        deep = min(deep, s.l[m] - entry)
        if not inside and up:
            return max(goal, s.o[m]) - entry, deep, False
        if move and s.h[m] >= move and not inside:
            line, move = max(line, entry), None
    return s.c[-1] - entry, deep, False


class Three(tuple):  # The published result, with the results of the other two modes attached
    pass


def in_d(s, start, price, exits):
    entry = abs(s.o[start] if price is None else price)
    got = []
    for mode in (0, 1, 2):
        won, deep, stopped = play(s, start, price, *exits, mode)
        if mode == 0:
            assert (won, deep, stopped) == OLD_PLAY(s, start, price, *exits)
        after = won - search.COST * entry
        fixed = S.FEE + S.SLIP_ENTRY + (S.SLIP_STOP if stopped else S.SLIP_CLOSE)
        got.append((after / s.size, min(deep, after) / s.size, (won - fixed) / s.size))
    out = Three(got[0])
    out.all = got
    return out


OLD_TRADE = ideas.trade


def trade(v, start, stop=None, target=None, end=ideas.MINUTES, price=None):
    if MODE == 0 or stop is None:
        return OLD_TRADE(v, start, stop, target, end, price)
    entry = v.o[start] if price is None else price
    if stop >= entry:
        return None if price is None else ideas.done(v, start, entry, start, entry, True)
    for m in range(start, min(end, ideas.MINUTES)):
        inside = m == start and price is not None
        low, up, known = v.l[m] <= stop, target is not None and v.h[m] >= target + T, not inside and v.o[m] <= stop
        if up and not known and (MODE == 2 and (low or inside) or MODE == 1 and low and not inside):
            return ideas.done(v, start, entry, m, target if inside else max(target, v.o[m]), False)
        if low and MODE == 2 and inside and v.o[m] < price and v.c[m] > stop:
            low = False
        if low:
            return ideas.done(v, start, entry, m, stop if inside else min(stop, v.o[m]), True)
        if up and not inside:
            return ideas.done(v, start, entry, m, max(target, v.o[m]), False)
    if end >= ideas.MINUTES:
        return ideas.done(v, start, entry, ideas.MINUTES, v.c[-1], False)
    return ideas.done(v, start, entry, end, v.o[end], False)


OLD_STUDY = open_study.play


def study(s, start, stop):
    if MODE == 0:
        return OLD_STUDY(s, start, stop)
    entry = s.o[start]
    risk = entry - stop
    if not open_study.SMALLEST <= risk <= open_study.BIGGEST:
        return None
    out = [None, None, None]
    for m in range(start, ideas.MINUTES):
        low = s.l[m] <= stop
        if not (low and s.o[m] <= stop):
            for k in (0, 1):
                goal = entry + (k + 1) * risk
                if out[k] is None and s.h[m] >= goal + s.tick:
                    out[k] = max(goal, s.o[m]) - entry
        if low:
            leave = min(stop, s.o[m]) - entry
            return [leave if x is None else x for x in out]
    return [s.c[-1] - entry if x is None else x for x in out]


OLD_SIMULATE = strategy.simulate


def simulate(setup, index, plan):  # The user's own strategy
    global TIES
    if MODE == 0:
        return OLD_SIMULATE(setup, index, plan)
    bars, flat = setup.bars, setup.day.flat
    entry = bars[index][1] + S.SLIP_ENTRY
    distance, far, safe = plan
    stop, target, moved = entry - distance, entry + far, False
    exit_price = None
    for t, o, h, l, c in bars[index:]:
        if t >= flat:
            exit_price, when, reason = o - S.SLIP_CLOSE, t, "End of day"
            break
        if l <= stop and not (h >= target and o > stop):
            if MODE == 2 and o > stop and safe is not None and not moved and h >= entry + safe:
                stop, moved = entry, True
            exit_price, when, reason = min(o, stop) - S.SLIP_STOP, t, "Break-even" if moved else "Stop"
            break
        if h >= target:
            TIES += l <= stop
            exit_price, when, reason = target, t, "Target"
            break
        if safe is not None and h >= entry + safe:
            stop, moved = entry, True
    if exit_price is None:
        exit_price, when, reason = bars[-1][4] - S.SLIP_CLOSE, bars[-1][0], "End of day"
    return entry, exit_price, when, reason, exit_price - entry - S.FEE



def switch():  # Only in the worker processes, so that the other commands keep the published rule
    lucid.in_d, ideas.trade, open_study.play, strategy.simulate = in_d, trade, study, simulate


OLD_YEARS = "NQ_YEARS" not in os.environ  # Only there the versions have rules to pass


def split(table, least):  # {version: rows} -> one table per mode, and {version: (trades, ties, changed in mode 2)}
    modes = [{k: {i: (a.all[m], b.all[m]) for i, (a, b) in rows.items()} for k, rows in table.items() if len(rows) >= least} for m in (0, 1, 2)]
    count = {k: (len(rows), sum(a.all[0] != a.all[1] for a, _ in rows.values()), sum(a.all[0] != a.all[2] for a, _ in rows.values())) for k, rows in table.items()}
    return modes, count


def title(label, k):
    if label == "lucid":
        return f"{lucid.ENTRIES[k[0]][0]}, {lucid.exit_name(k[1])}"
    if label == "confluence":
        return ", ".join(C.name(k))
    if label == "patty":
        *needs, target = patty.VERSIONS[k]
        return " + ".join(x for x, on in zip(("bias", "calm pre-market", "strong candle"), needs) if on) + f" {target}" if any(needs) else f"nothing extra {target}"
    if label == "ict":
        chart, bias, cheap, target = ict.VERSIONS[k]
        return f"{chart}-minute chart, bias {bias}, {'under both opens, ' if cheap else ''}{target}"
    return first.name(first.VERSIONS[k])


def pack(label, modes, count, names, passes):  # passes: function(table) -> versions that pass
    good = [passes(t, names) if OLD_YEARS else set() for t in modes]
    out = []
    for k in modes[0]:
        row = {"search": label, "version": title(label, k), "trades": count[k][0], "ties": count[k][1], "more": count[k][2], "mean": [], "times": [], "pass": []}
        for m in (0, 1, 2):
            values = [a[0] for _, (a, _) in sorted(modes[m][k].items())]
            row["mean"].append(sum(values) / len(values))
            row["times"].append(lucid.times(values))
            row["pass"].append(k in good[m])
        out.append(row)
    return out


def pass_lucid(table, names):
    found = {k: coins.judge(rows, names, coins.LUCID_LINE) for k, rows in table.items()}
    out = set()
    for key, n in found.items():
        near = [found[x]["mean"] for x in lucid.neighbours(*key) if x in found]
        if coins.shared(n, 300) and near and all(x > 0 for x in near):
            out.add(key)
    return out


def pass_conf(table, names):
    found = {v: coins.judge(rows, names, coins.CONFLUENCE_LINE, True) for v, rows in table.items()}
    out = set()
    for (g, k, way, kind), n in found.items():
        others = [found[g, k, way, x]["mean"] for x in range(4) if x != kind and (g, k, way, x) in found]
        if coins.halves_too(n) and sum(x > 0 for x in others) >= 2:
            out.add((g, k, way, kind))
    return out


def pass_twin(table, names):
    found = {k: coins.judge(rows, names, coins.LATER_LINE, True) for k, rows in table.items()}
    return {k for k, n in found.items() if coins.halves_too(n) and k ^ 1 in found and found[k ^ 1]["mean"] > 0}


def known():
    global MODE
    views, order = search.practice()
    out = []
    for number, (name, _, _) in enumerate(ideas.IDEAS):
        row, lists = {"search": "known", "version": name, "mean": [], "times": [], "pass": []}, []
        for MODE in (0, 1, 2):
            found = ideas.trades(number, views, order)
            middle, error = search.average(search.results(found))
            good = OLD_YEARS and middle / error >= 2.5 and all(search.judge(found, views, order)["rules"]) and all(x[2] > 0 for x in search.nearby(number, views, order))
            row["mean"].append(middle), row["times"].append(middle / error), row["pass"].append(bool(good))
            lists.append({(t.day, t.start, t.way): t.exit for t in found})
        row["trades"] = len(lists[0])
        row["ties"], row["more"] = (sum(x.get(k) != v for k, v in lists[0].items()) for x in lists[1:])
        out.append(row)
    return out


def finals():  # The final tests on 2023 to 2026
    global MODE
    out = {}
    for MODE in (0, 1, 2):
        trades, n = search.final(18)
        for name, trades, n in (*recent.official(*S.LOCKED, "2022-12-01"), ("Weak close, overnight", trades, n)):
            row = out.setdefault(name, {"search": "final test", "version": name, "trades": len(trades), "mean": [], "times": [], "pass": [], "exits": []})
            row["mean"].append(n["mean"]), row["times"].append(n["times"]), row["pass"].append(all(n["passed"].values()))
            row["exits"].append([t.exit for t in trades])
    for row in out.values():
        exits = row.pop("exits")
        row["ties"], row["more"] = (sum(a != b for a, b in zip(exits[0], x)) for x in exits[1:])
    return list(out.values())


def account(entries):
    table = {}
    for e in entries:
        rows, names = lucid.one_entry(e)
        table.update({(e, k): r for k, r in enumerate(rows)})
    modes, count = split(table, 2)
    return pack("lucid", modes, count, names, pass_lucid)


def small():
    views, _ = search.practice()
    names = [v.name for v in views]
    out = []
    for label, module in (("patty", patty), ("ict", ict)) if OLD_YEARS else (("patty", patty),):
        modes, count = split(module.part((0, 1))[0], 20)
        out += pack(label, modes, count, names, pass_twin)
    tables = [{i: first.rows(views, v, first.SIZE * x) for i, v in enumerate(first.VERSIONS)} for x in (1, 0.8, 1.2)]
    (modes, count), *near = [split(t, 2) for t in tables]

    def passes(table, names):
        m = next(i for i in (0, 1, 2) if table is modes[i])
        return {i for i, rows in table.items() if (n := coins.judge(rows, names, first.LUCK))["enough"] and n["days"] >= 300 and n["paid"] >= 0.20
                and n["early"] > 0 and n["late"] > 0 and all(sum(a[0] for a, _ in x[0][m][i].values()) > 0 for x in near)}
    return out + pack("first", modes, count, names, passes)


def conf(part):
    table, names = C.part(part)
    return {k: {i: (a.all, b.all) for i, (a, b) in rows.items()} for k, rows in table.items()}, names


def join_conf(pieces):
    table = {}
    for found, names in pieces:
        for k, rows in found.items():
            for i, pair in rows.items():
                three = [Three(x[0]) for x in pair]
                for t, x in zip(three, pair):
                    t.all = x
                table.setdefault(k, {})[i] = tuple(three)
    modes, count = split(table, 20)
    rows = pack("confluence", modes, count, names, lambda t, n: pass_conf({k: r for k, r in t.items() if k[1] != "none"}, n))
    return rows


def opening():
    global MODE
    days = open_study.mornings(S.PRACTICE[0], S.PRACTICE[1], S.PRACTICE[0])
    found = []
    for MODE in (0, 1):
        found.append([(d.name, None, open_study.versions(d)) for d in days])
    tables = [open_study.collect(rows, ("2016", "2026")) for rows in found]
    good = []
    for rows in found:
        learn, check = open_study.collect(rows, ("2016", "2019")), open_study.collect(rows, ("2020", "2022"))
        good.append({k for k in open_study.best_five(learn) if lucid.times(check.get(k, [0, 0])) >= coins.OPEN_LINE} if OLD_YEARS else set())
    out = []
    for k, a in tables[0].items():
        b = tables[1][k]
        ties = sum(x != y for x, y in zip(a, b))
        if len(a) > 1:
            out.append({"search": "open", "version": open_study.name(k), "trades": len(a), "ties": ties, "more": ties,
                        "mean": [sum(a) / len(a)] + [sum(b) / len(b)] * 2, "times": [lucid.times(a)] + [lucid.times(b)] * 2,
                        "pass": [k in good[0], k in good[1], k in good[1]]})
    return out


def own(numbers):  # 0 to 13: parts-test.md. 14: the nine versions
    global MODE, TIES
    days = prices.load(S.LONG_PRICES, *S.PRACTICE)
    rolls = prices.find_rolls(days, S.LONG_PRICES)
    out = []
    for number in numbers:
        changes = dict(parts.TESTS[number][1]) if number < 14 else {}
        fixed_time = changes.pop("at_ten", False)
        before = {name: getattr(S, name) for name in changes}
        for name, value in changes.items():
            setattr(S, name, value)
        setups = [s for s in (strategy.prepare(days, i, rolls, True)[0] for i in range(len(days))) if s]
        for name, (kind, exits) in {parts.TESTS[number][0]: ("AB", "you")}.items() if number < 14 else {f"{k}, {e}": (k, e) for k in S.KINDS for e in S.EXITS}.items():
            row = {"search": "parts" if number < 14 else "own", "version": name, "mean": [], "times": [], "pass": []}
            for MODE in (0, 1, 2):
                TIES = 0
                r = [(s.day.name, x) for s in setups for x in (parts.at_ten(s) if fixed_time else [t.r for t in strategy.trade_day(s, kind, exits)])]
                n = parts.judge(r)
                row["mean"].append(n["mean"]), row["times"].append(n["mean"] / (n["error"] or 1)), row["pass"].append(OLD_YEARS and n["candidate"])
                if MODE == 0:
                    row["trades"] = len(r)
                elif MODE == 1:
                    row["ties"] = TIES
            row["more"] = None
            out.append(row)
        for name, value in before.items():
            setattr(S, name, value)
    return out


def work(job):
    return globals()[job[0]](*job[1:])


def run():
    jobs = [("account", range(0, 8)), ("account", range(8, 13)), ("account", range(13, 16)), ("known",), ("small",), ("opening",), *[("conf", (n, 3)) for n in range(3)],
            *[("own", x) for x in ((0, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10, 11), (12, 13, 14))]]
    if OLD_YEARS:
        jobs.append(("finals",))
    rows, pieces = [], []
    with ProcessPoolExecutor(WORKERS, initializer=switch) as pool:
        waiting = {pool.submit(work, job): job[0] for job in jobs}
        for job in as_completed(waiting):
            (pieces if waiting[job] == "conf" else rows).extend([job.result()] if waiting[job] == "conf" else job.result())
    return sorted(rows + join_conf(pieces), key=lambda x: (x["search"], x["version"]))


def show(rows, path):
    print(f"{'Search':<12}{'Versions':>9}{'Trades':>9}{'Ties':>6}{'Ties %':>8}   Made a profit: normal / ties are wins / all in our favour   Passed")
    for name in [*dict.fromkeys(x["search"] for x in rows), "all"]:
        part = [x for x in rows if x["search"] == name or name == "all" and x["search"] != "final test"]
        trades, ties = (sum(x[k] for x in part) for k in ("trades", "ties"))
        print(f"{name:<12}{len(part):>9}{trades:>9}{ties:>6}{100 * ties / trades:>7.2f}%   " + " / ".join(str(sum(x["mean"][m] > 0 for x in part)) for m in (0, 1, 2))
              + "   " + " / ".join(str(sum(bool(x["pass"][m]) for x in part)) for m in (0, 1, 2)))
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["search", "version", "trades", "ties", "all_unclear_trades", *(f"{what}_{mode}" for what in ("result", "times_error", "passed")
                                                                                         for mode in ("published", "ties_win", "all_our_way"))],
                                    *([x["search"], x["version"], x["trades"], x["ties"], "" if x["more"] is None else x["more"], *(round(v, 5) for v in x["mean"]),
                                       *(round(v, 3) for v in x["times"]), *((bool(v) for v in x["pass"]) if OLD_YEARS else [""] * 3)] for x in rows)])
