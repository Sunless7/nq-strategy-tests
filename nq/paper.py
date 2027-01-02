# Paper trading for strategy 19 (weak close, overnight). The rules are in paper-rules.md.
# It only reads prices and writes a list. It can't place orders.
import json
import os
from datetime import date, datetime, timedelta
from html import escape

from . import fetch, ideas, lucid, prices, report, search, settings as S

DAY = timedelta(days=1)


def closed(year):  # The holidays on which NQ doesn't trade at all. The others are short days
    def friday_or_monday(day):
        return day + {5: -DAY, 6: DAY}.get(day.weekday(), 0 * DAY)
    good_friday = easter(year) - 2 * DAY  # Open for a short time when it is also the day of the US jobs report
    days = {friday_or_monday(date(year, 12, 25)), friday_or_monday(date(year, 1, 1))} & holidays(year)
    return days | ({good_friday} if (good_friday.month, good_friday.day) > (4, 7) or good_friday.month == 3 else set())


def easter(year):
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    x = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * x) // 451
    return date(year, (h + x - 7 * m + 114) // 31, (h + x - 7 * m + 114) % 31 + 1)


def holidays(year):  # Weekdays on which NQ is closed or closes early
    def nth(month, weekday, number):
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (number - 1))

    def moved(day):  # Saturday -> Friday, Sunday -> Monday
        return day + {5: -DAY, 6: DAY}.get(day.weekday(), 0 * DAY)

    thanksgiving = nth(11, 3, 4)
    last_may = date(year, 5, 31)
    july, christmas = moved(date(year, 7, 4)), moved(date(year, 12, 25))
    days = {nth(1, 0, 3), nth(2, 0, 3), easter(year) - 2 * DAY, last_may - timedelta(days=last_may.weekday()), july, nth(9, 0, 1),
            thanksgiving, thanksgiving + DAY, christmas}
    if date(year, 1, 1).weekday() != 5:  # A New Year on Saturday is not moved to Friday
        days.add(moved(date(year, 1, 1)))
    if year >= 2022:
        days.add(moved(date(year, 6, 19)))
    if date(year, 7, 4).weekday() in (1, 2, 3, 4):
        days.add(date(year, 7, 3))
    if date(year, 12, 25).weekday() in (1, 2, 3, 4):
        days.add(date(year, 12, 24))
    return days


START = "2026-09-28"           # The first day after the locked years
FOLLOW_WEAK_CLOSE = False       # Off since 2026-12-31: it holds overnight, which the funded account doesn't allow
LIST, OPEN_LIST, GAP_LIST = S.RESULTS / "paper.json", S.RESULTS / "paper-open.json", S.RESULTS / "paper-gap.json"
LOST_LIST = S.RESULTS / "paper-lost.json"
# Give up after a drop of this many D, or below zero after this many trades. Proven after this many trades at the earliest
WEAK_CLOSE, OPENING, GAP = (9.2, 60, 100), (7.2, 500, 500), (3.1, 100, 200)


def next_days(name, count=2):  # The next days on which NQ trades
    day, out = date.fromisoformat(name), []
    while len(out) < count:
        day += DAY
        if day.weekday() < 5 and day not in closed(day.year):
            out.append(day)
    return out


def day_before(name):  # The last day before this one on which NQ trades
    day = date.fromisoformat(name) - DAY
    while day.weekday() > 4 or day in closed(day.year):
        day -= DAY
    return day.isoformat()


def blocked(day):  # Why no trade may be open on this day, or ""
    if day in holidays(day.year):
        return f"{day} is a short day"
    if day.month % 3 == 0 and 0 <= (day - prices.roll_monday(day.year, day.month)).days <= 2:
        return f"NQ changes to a new contract around {day}"
    return ""


def follow(views, start=START):  # Every signal since the start, as a list of dicts. "views" are the full days, oldest first
    by_name = {v.name: v for v in views}
    out, free = [], ""
    for v in views:
        if v.name < start or v.name < free or ideas.place_in_range(v) > ideas.N["weak"]:
            continue
        days = next_days(v.name)
        why = next((w for w in map(blocked, days) if w), "")
        row = {"day": v.name, "status": "skipped" if why else "open", "why": why, "entry": v.o[-1], "size": round(v.size, 2)}
        out.append(row)
        if why:
            continue
        free = days[1].isoformat()
        for number, day in enumerate(days, 1):
            name = day.isoformat()
            if name not in by_name:
                if views[-1].name > name:  # Later days are there, so this one is not coming anymore
                    row.update(status="missing", why=f"prices for {name} are missing")
                break
            if number == 2 or ideas.place_in_range(by_name[name]) >= ideas.N["weak_half"]:
                row.update(status="closed", exit_day=name, exit=by_name[name].o[-1], nights=number)
                free = name
                break
    return out


def update(old, new, now):  # Adds to the list. What is already on it stays as it is, only a missing result is filled in
    kept = {row["day"]: dict(row) for row in old}
    for row in new:
        before = kept.get(row["day"])
        if before is None:
            if row["status"] != "skipped":
                kept[row["day"]] = {**row, "added": now, "live": row["status"] == "open"}
        elif before["status"] in ("open", "missing") and row["status"] in ("closed", "missing"):
            kept[row["day"]] = {**before, **{k: row[k] for k in ("status", "why", "exit_day", "exit", "nights") if k in row}}
    return [kept[day] for day in sorted(kept)]


def as_trades(rows):  # The closed ones, in the form that search.py judges
    return [ideas.Trade(r["day"], 1, ideas.MINUTES - 1, r["entry"], r["nights"] * 1440 + ideas.MINUTES - 1, r["exit"], False, r["size"])
            for r in rows if r["status"] == "closed"]


def gap_stays_open(v):  # Number 15 of lucid-search.md with stop 0.12 D and target 2
    found = ideas.open_gap(v)
    if not found:
        return []
    s, start = (v if found[0].way == 1 else v.flip()), found[0].start
    return [gap_trade(s, start)]


def gap_trade(s, start):
    stop = 0.12 * s.size
    return ideas.trade(s, start, s.o[start] - stop, s.o[start] + 2 * stop)


def follow_open(views, start=START, rule=ideas.orb5):  # A strategy whose result is known on the same day
    return [{"day": v.name, "status": "closed", **numbers(t)} for v in views if v.name >= start for t in rule(v)]


def numbers(t):
    why = "stop" if t.stopped else "16:00" if t.end == ideas.MINUTES else "target"
    return {"why": why, "way": t.way, "start": t.start, "entry": t.entry, "end": t.end, "exit": t.exit, "size": round(t.size, 2)}


# ---------- Days without a trade, see paper-rules.md. Only information ----------

SMALL, BACK, NO_BREAK = "gap too small", "price came back to the middle of the gap", "no breakout before 10:30"
FLAT, PAST = "the first candle ended where it started", "price was already past the stop at 9:35"


def gap_no(v):  # Why the opening gap doesn't trade, and the first minute in which that is certain. None = it trades
    s = v if v.o[0] > v.last_close else v.flip()
    gap, first = s.o[0] - s.last_close, ideas.N["open_range"]
    if gap < ideas.N["open_gap"] * s.size:
        return SMALL, first + 1
    high = max(s.h[:first])
    for m in range(first + 1, ideas.N["ict_end"]):
        if min(s.l[:m]) <= s.last_close + gap / 2:
            return BACK, m
        if s.c[m - 1] > high:
            return None, m
    return NO_BREAK, ideas.N["ict_end"]


def open_no(v):  # The same for the opening range. There is no "what if" here
    if v.c[ideas.N["orb5"] - 1] == v.o[0]:
        return FLAT, None
    return (None if ideas.orb5(v) else PAST), None


def no_trades(views, rule, no, start=START):  # The other days of follow_open, with the reason and what a trade would have done
    out = []
    for v in views:
        if v.name < start or rule(v):
            continue
        reason, begin = no(v)
        row = {"day": v.name, "status": "none", "no": reason}
        if begin is not None and v.o[0] != v.last_close:
            row.update(numbers(gap_trade(v if v.o[0] > v.last_close else v.flip(), begin)))
        out.append(row)
    return out


def not_judged(views, last, start=START):  # Days until "last" on which NQ trades, but the program can't say yes or no
    seen, day, out = {v.name for v in views}, date.fromisoformat(start), []
    while day.isoformat() <= last:
        if day.weekday() < 5 and day not in closed(day.year) and day.isoformat() not in seen:
            out.append(day.isoformat())
        day += DAY
    return out


def why_unknown(unknown, whole, rolls):  # {day: (lost, why)}. Lost = it could have been judged if all prices were there. whole: the complete days
    out = {}
    for name in unknown:
        before = day_before(name)
        short, after = (day in holidays(day.year) for day in map(date.fromisoformat, (name, before)))
        out[name] = ((False, "a short day") if short else (False, "the day after a short day") if after else (False, "a new contract") if name in rolls
                     else (True, "prices are missing") if name not in whole else (True, f"prices for {before} are missing") if before not in whole
                     else (True, "prices before 9:30 are missing"))
    return out


def lost_days(why):  # As rows for the list, where they stay for good
    return [{"day": day, "status": "lost", "why": reason} for day, (lost, reason) in why.items() if lost]


def without_late(trades, lost, unknown):  # The result without the days whose prices came later. lost: all days that were ever on the list
    late = [r["day"] for r in lost if r["day"] not in unknown]
    if not late:
        return []
    head = f"Prices that came later: {', '.join(late)}. "
    if not any(t.day in late for t in trades):
        return [head + "There was no trade on them, so the result is the same without them."]
    return [head + f"Without them: {score([t for t in trades if t.day not in late])}"]


def with_yesterday(views, names):  # Takes out the days whose day before has no prices at all. names: the days that have some
    return [v for v in views if v.name < START or day_before(v.name) in names]


def no_summary(rows, unknown, days):  # unknown: from why_unknown. days: the ones on the trade list
    out = [f"Days without a trade: {len(rows)}. " + ", ".join(f"{sum(r['no'] == why for r in rows)} times {why}" for why in dict.fromkeys(r["no"] for r in rows)) + "."
           if rows else "Days without a trade: 0."]
    done = [r for r in rows if "entry" in r]
    if done:
        out.append(f"If it had traded on them anyway: {score(open_trades(done))}")
        for why in dict.fromkeys(r["no"] for r in done):
            out.append(f"- {why}: {score(open_trades([r for r in done if r['no'] == why]))}")
    if unknown:
        lost = [day for day, (is_lost, _) in unknown.items() if is_lost]
        out.append(f"{len(unknown)} days can't be judged: {len(unknown) - len(lost)} normal (a short day, the day after one, or a new contract) and "
                   f"{len(lost)} lost to missing prices{': ' + ', '.join(lost) if lost else ''}.")
    both = sorted({r["day"] for r in rows} & set(days))
    if both:
        out.append(f"On both lists, because the prices changed later: {', '.join(both)}.")
    return out


def no_table(rows, unknown):
    table = [(r["day"], [r["day"], r["no"], *(["buy" if r["way"] == 1 else "sell", clock(r["start"]), clock(r["end"]), r["why"],
                                              f"{dollars(open_trades([r])[0]):+,.0f}"] if "entry" in r else ["-"] * 5)]) for r in rows]
    table += [(day, [day, f"{'lost' if lost else 'not judged'}: {why}", *["-"] * 5]) for day, (lost, why) in unknown.items()]
    return report.table(["Day", "Why no trade", "Would be", "In", "Out", "Why", "Dollars (1 MNQ)"], [row for _, row in sorted(table, reverse=True)])


def open_trades(rows):
    return [ideas.Trade(r["day"], r["way"], r["start"], r["entry"], r["end"], r["exit"], r["why"] == "stop", r["size"]) for r in rows]


def account(trades, views):  # The pretend Lucid account, as a line of text
    days, rows = {v.name: v for v in views}, []
    for t in trades:
        v, won = days.get(t.day), dollars(t)
        last = t.end if t.stopped else min(t.end + 1, ideas.MINUTES)  # In the minute of a stop, the stop is the deepest point
        dips = [(v.l[m] - t.entry if t.way == 1 else t.entry - v.h[m]) * S.POINT for m in range(t.start, last)] if v else []
        rows.append((won, min([won, *dips])))
    done, i, funded = {"failed": 0, "passed": 0, "lost": 0, "paid": 0}, 0, False
    while i < len(rows):
        state, after, _ = lucid.phase(rows, i, funded)
        if state == "open":
            break
        done[("paid" if funded else "passed") if state == "pass" else "lost" if funded else "failed"] += 1
        funded = state == "pass" and not funded
        i = after
    total = top = 0.0
    for won, _ in rows[i:]:
        total += won
        top = max(top, total)
    left = total - min(top - lucid.LIMIT, lucid.LOCK)
    return (f"Pretend Lucid 25K: {done['failed']} evaluations failed, {done['passed']} passed, {done['lost']} funded accounts lost, {done['paid']} payouts. "
            f"Now in {'a funded account' if funded else 'an evaluation'} at {total:+,.0f} dollars, {left:,.0f} dollars above the loss limit.")


def dollars(trade):
    return (trade.way * (trade.exit - trade.entry) - search.COST * trade.entry) * S.POINT


def verdict(trades, views, order, limits=WEAK_CLOSE):  # The rules under "When it ends"
    worst, to_give_up, to_prove = limits
    rows = search.results(trades)
    total = top = 0.0
    for number, (_, r) in enumerate(rows, 1):
        total += r
        top = max(top, total)
        if total < top - worst:
            return "Give up", f"It fell more than {worst} D below its best point."
        if number >= to_give_up and total < 0:
            return "Give up", f"It is below zero after {number} trades."
    middle, error = search.average(rows)
    if len(rows) >= to_prove and middle >= 1.65 * error and search.control(trades, views, order) > 90:
        return "It works", "It passed the limits from the final test on new prices."
    return "Not known yet", f"{len(rows)} of at least {to_prove} trades."


def get_views():  # The old years only give the history the first days need
    old = prices.load(S.LONG_PRICES, "2026-08-01", S.LOCKED[1])
    journal = {d.name: d for d in prices.load(S.JOURNAL_PRICES, START)}
    rolls = prices.find_rolls(old, S.LONG_PRICES)
    new = {d.name: d for d in prices.load(fetch.NEW_PRICES, START)} if any(fetch.NEW_PRICES.glob("20*.json")) else {}
    if new:  # Databento says itself when the contract changes
        rolls |= {day for day in prices.find_rolls(list(journal.values())) if day < min(new)} | prices.find_rolls(list(new.values()), fetch.NEW_PRICES)
    else:
        rolls |= prices.find_rolls(list(journal.values()))
    # The downloaded day is used if it is complete. The journal fills the rest
    chosen = {**journal, **{name: d for name, d in new.items() if name not in journal or ideas.cash(d)}}
    days = old + [chosen[name] for name in sorted(chosen)]
    return days, with_yesterday(ideas.views(days, rolls), {d.name for d in days}), rolls


def keep(path, found, now):  # Brings the list in this file up to date
    rows = update(json.loads(path.read_text("utf-8")) if path.exists() else [], found, now)
    path.parent.mkdir(exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(rows, indent=1), "utf-8")
    os.replace(temp, path)
    return rows


def run():
    days, views, rolls = get_views()
    order = {d.name: i for i, d in enumerate(days)}
    now = datetime.now().isoformat(" ", "minutes")
    whole = [d.name for d in days if ideas.cash(d)]
    full = whole[-1]
    last = days[-1].bars[-1]
    head = (f"Prices until {(prices.EPOCH + timedelta(seconds=last[0])).date()} {report.clock(last[0])} New York time. Last full day: {full}.")
    print(head)
    page = ""
    unknown = why_unknown(not_judged(views, full), set(whole), rolls)  # The same days for both strategies
    lost = keep(LOST_LIST, lost_days(unknown), now)
    for title, path, rule, no, limits, before in (
            ("Opening gap that stays open: trades from 9:36 to 10:29", GAP_LIST, gap_stays_open, gap_no, GAP,
             "+0.014 D a trade in 2016 to 2022, but a small loss in 2017, 2018 and 2019."),
            ("5-minute opening range: trades at 9:35", OPEN_LIST, ideas.orb5, open_no, OPENING, "+0.023 D a trade in 2016 to 2022. It did not pass there.")):
        listed = keep(path, follow_open(views, rule=rule), now)
        trades = open_trades(listed)
        text = open_summary(trades, verdict(trades, views, order, limits), account(trades, views)) + without_late(trades, lost, unknown)
        print("\n".join(["", title.upper(), *text]))
        page += open_page(title, listed, trades, text, before)
        quiet = keep(path.with_name(path.stem + "-no-trade.json"), no_trades(views, rule, no), now)
        text = no_summary(quiet, unknown, [t.day for t in trades])
        print("\n".join(text))
        page += ("<h3>Days without a trade</h3>" + note(text) + no_table(quiet, unknown)
                 + "<p class='soft'>Only information. It doesn't change the rules or the result above.</p>")
    if FOLLOW_WEAK_CLOSE:
        found = follow(views)
        skipped = [r for r in found if r["status"] == "skipped"]
        rows = keep(LIST, found, now)
        trades = as_trades(rows)
        weak = summary(rows, skipped, trades, verdict(trades, views, order), views[-1], full, last)
        print("\n".join(["", "WEAK CLOSE (buys at 15:59)", *weak]))
        page += weak_page(rows, skipped, trades, weak)
    save_page(head, page)
    print(f"\nPage: {S.RESULTS / 'paper.html'}")


def score(trades):
    money = [dollars(t) for t in trades]
    return (f"{len(trades)} finished trades, {sum(m > 0 for m in money)} winners, {sum(money):+,.0f} dollars after costs with 1 MNQ, "
            f"{sum(r for _, r in search.results(trades)):+.2f} D.")


def open_summary(trades, answer, lucid_line):
    out = []
    if trades:
        t = trades[-1]
        out = [f"Last trade: {'bought' if t.way == 1 else 'sold'} on {t.day} at {t.entry:,.2f}, out at {t.exit:,.2f}, {dollars(t):+,.0f} dollars.", score(trades), lucid_line]
    return out + [f"{answer[0]}. {answer[1]}"]


def summary(rows, skipped, trades, answer, view, full, last):
    out = []
    waiting = [r for r in rows if r["status"] == "open"]
    for r in waiting:
        one, two = next_days(r["day"])
        now = (last[4] - r["entry"]) * S.POINT
        out.append(f"OPEN: bought 1 MNQ on {r['day']} at {r['entry']:,.2f}. Now {now:+,.0f} dollars. "
                   f"Sell at 15:59 on {one} if NQ is in the upper half of that day, otherwise on {two}.")
    if not waiting:
        if full != view.name:
            out.append(f"No open trade. No buy was possible on {full}, because the day before was short, missing or on the old contract.")
        elif skipped and skipped[-1]["day"] == full:
            out.append(f"No open trade. {full} was weak enough, but {skipped[-1]['why']}.")
        else:
            out.append(f"No open trade. On {full} NQ closed at {100 * ideas.place_in_range(view):.0f}% of its range. A buy needs 20% or less.")
    if trades:
        out.append(score(trades))
    out.append(f"{answer[0]}. {answer[1]}")
    return out


def note(lines):
    return "<div class='note'>" + "".join(f"<p>{escape(line)}</p>" for line in lines) + "</div>"


def weak_page(rows, skipped, trades, text):
    done, table = {t.day: t for t in trades}, []
    for r in reversed(sorted(rows + skipped, key=lambda r: r["day"])):
        t = done.get(r["day"])
        table.append([r["day"], f"{r['entry']:,.2f}", r.get("exit_day", "-"), f"{r['exit']:,.2f}" if t else "-",
                      f"{dollars(t):+,.0f}" if t else "-", f"{search.results([t])[0][1]:+.2f}" if t else "-",
                      {"closed": "finished", "open": "open", "missing": "not counted: " + r["why"], "skipped": "no trade: " + r["why"]}[r["status"]],
                      "-" if r["status"] == "skipped" else "live" if r["live"] else "caught up"])
    return ("<h2>Weak close: buys at 15:59</h2>" + note(text)
            + report.table(["Bought", "Price", "Sold", "Price", "Dollars (1 MNQ)", "D", "State", "Added"], table)
            + "<p class='soft'>Live means the trade was on the list before its result was known. "
              "For comparison, the backtest: 2016 to 2022 70% winners and +0.23 D a trade, 2023 to 2026 66% and +0.18 D.</p>")


def clock(minute):  # Minutes after 9:30
    return f"{(570 + minute) // 60}:{(570 + minute) % 60:02}"


def open_page(title, listed, trades, text, before):
    table = [[t.day, "buy" if t.way == 1 else "sell", clock(t.start), f"{t.entry:,.2f}", clock(t.end), f"{t.exit:,.2f}", r["why"], f"{dollars(t):+,.0f}",
                 f"{search.results([t])[0][1]:+.2f}", r["added"][:10]] for r, t in reversed(list(zip(listed, trades)))]
    return (f"<h2>{escape(title)}</h2>" + note(text)
            + report.table(["Day", "Side", "In", "Price", "Out", "Price", "Why", "Dollars (1 MNQ)", "D", "Added"], table)
            + f"<p class='soft'>D is a normal day's range of NQ. For comparison, the backtest: {escape(before)}</p>")


def save_page(head, page):
    body = f"<h1>Paper trading</h1><p class='soft'>Nothing here is a real order. The rules are in paper-rules.md.</p><p>{escape(head)}</p>" + page
    (S.RESULTS / "paper.html").write_text(
        f"<!DOCTYPE html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
        f"<title>Paper trading</title><style>{report.STYLE}</style><main>{body}</main></html>", "utf-8")
