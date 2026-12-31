# Reads the price files. Every time is New York time, saved as seconds since 1970 as if New York were UTC,
# the same way the trading journal does it.
import csv
import json
import os
import re
from datetime import date, datetime, timedelta, timezone

from .candles import build
from .settings import FLAT, OPEN

EPOCH = datetime(1970, 1, 1)


class PriceProblem(Exception):
    pass


class Day:  # One futures day: from 18:00 the evening before until 17:00
    def __init__(self, name, bars, volumes=None):
        self.name = name
        self.bars = bars
        self.volumes = volumes or [1] * len(bars)
        self.midnight = int((datetime.fromisoformat(name) - EPOCH).total_seconds())
        self.open, self.flat = self.midnight + OPEN, self.midnight + FLAT
        self.saved = {}

    def candles(self, minutes):
        if minutes not in self.saved:
            self.saved[minutes] = build(self.bars, minutes)
        return self.saved[minutes]

    def problem(self):  # Why this day can't be tested, or "" if it is fine
        during = [bar[0] for bar in self.bars if self.open <= bar[0] < self.flat]
        if not during or during[-1] < self.flat - 5 * 60:
            return "closed early or prices stop too soon"
        if during[0] != self.open or len(during) < 370:  # Out of 385 minutes
            return "minutes are missing"
        return ""


def load(folder, first="", last="9999"):
    paths = [p for p in sorted(folder.glob("????-??-??.json")) if first <= p.stem <= last] if folder.is_dir() else []
    if not paths:
        raise PriceProblem(f"There are no prices in {folder} for these dates.")
    days = []
    for path in paths:
        rows = json.loads(path.read_text("utf-8"))
        days.append(Day(path.stem, [tuple(row[:5]) for row in rows], [row[5] if len(row) > 5 else 1 for row in rows]))
    return days


# ---------- Contract changes ----------

def roll_monday(year, month):  # The Monday before the third Friday
    first = date(year, month, 1)
    return first + timedelta(days=(4 - first.weekday()) % 7 + 14 - 4)


def find_rolls(days, folder=None):  # The names of the days that start with a new contract
    if folder and (folder / "rolls.json").exists():  # Written by the importer when the file says it exactly
        return set(json.loads((folder / "rolls.json").read_text("utf-8")))
    rolls = set()
    if not days:
        return rolls
    for year in range(int(days[0].name[:4]), int(days[-1].name[:4]) + 1):
        for month in (3, 6, 9, 12):
            monday = roll_monday(year, month)
            start, end = ((monday + timedelta(days=n)).isoformat() for n in (-5, 5))
            near = [d for d in days if start <= d.name <= end]
            best, biggest = None, 0.004  # A clear jump up between two days gives the change away
            for before, after in zip(near, near[1:]):
                jump = after.bars[0][1] / before.bars[-1][4] - 1
                if jump > biggest:
                    best, biggest = after.name, jump
            best = best or next((d.name for d in near if d.name >= monday.isoformat()), None)
            if best:
                rolls.add(best)
    return rolls


# ---------- Adding years of prices from a CSV file ----------

def new_york(moment):  # UTC to New York, with the summer time rules used since 2007
    def sunday(month, number):
        first = datetime(moment.year, month, 1)
        return first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (number - 1))
    summer = sunday(3, 2) + timedelta(hours=7) <= moment < sunday(11, 1) + timedelta(hours=6)
    return moment - timedelta(hours=4 if summer else 5)


def read_time(text):
    text = text.strip()
    if "." in text:  # Databento writes 9 digits after the dot
        text = text.split(".")[0] + ("Z" if text.endswith("Z") else "")
    moment = datetime.fromisoformat(text)
    if moment.tzinfo:
        moment = new_york(moment.astimezone(timezone.utc).replace(tzinfo=None))
    return int((moment - EPOCH).total_seconds()) // 60 * 60


CONTRACT = re.compile(r"NQ[HMUZ]\d{1,2}")  # NQZ6, but not a spread like NQZ6-NQH7


def import_csv(path, folder):  # Returns how many candles and days were saved, and how many lines were bad
    # The file may hold one price series, or every NQ contract at once. Then each day uses the contract
    # that traded the most on the day before, and never goes back to one it already left
    saved, bad, rolls = {}, 0, []
    volumes, current, left = {}, None, {}  # left: contract -> the day we left it

    def save(name, contracts):  # One finished day: {contract: {time: candle}}
        nonlocal volumes, current
        if name in saved:
            raise PriceProblem(f"The prices are not in order of time: {name} comes back later in the file.")
        today = {c: sum(bar[5] for bar in bars.values()) for c, bars in contracts.items()}
        this_day = date.fromisoformat(name)  # Names come back after 10 years: NQH6 is 2016 and 2026
        possible = [c for c in contracts if c not in left or (this_day - left[c]).days > 700]
        if possible:
            best = max(possible, key=lambda c: (volumes.get(c, 0), today[c]))
            if current is not None and best != current:
                left[current] = this_day
                rolls.append(name)
            current = best
            bars = contracts[best]
            temp = folder / f"{name}.tmp"
            temp.write_text(json.dumps([bars[t] for t in sorted(bars)], separators=(",", ":")), "utf-8")
            os.replace(temp, folder / f"{name}.json")
            saved[name] = len(bars)
        volumes = today

    with open(path, encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file)
        names = {name.strip().lower(): name for name in rows.fieldnames or []}
        when = next((names[n] for n in ("ts_event", "datetime", "timestamp", "time", "date") if n in names), None)
        if when is None or not {"open", "high", "low", "close"} <= names.keys():
            raise PriceProblem("The file needs columns for time, open, high, low and close.")
        symbol, number = names.get("symbol"), names.get("instrument_id")
        folder.mkdir(parents=True, exist_ok=True)
        day, contracts, numbers = None, {}, set()
        for row in rows:
            contract = row[symbol] if symbol else ""
            if "-" in contract:  # A spread between two contracts, not a price of NQ
                continue
            if number and not CONTRACT.fullmatch(contract):
                numbers.add(row[number])
                contract = row[number]
                if len(numbers) > 1 and not symbol:
                    raise PriceProblem("The file holds more than one contract, but not their names. "
                                       "Download again and turn on the option that adds the symbol.")
            try:
                t = read_time(row[when])
                o, h, l, c = (float(row[names[n]]) for n in ("open", "high", "low", "close"))
                volume = int(float(row[names["volume"]])) if "volume" in names else 0
            except (ValueError, TypeError):
                bad += 1
                continue
            if h > 1_000_000:
                raise PriceProblem("The prices are not in points. Download again with decimal prices.")
            if not (0 < l <= min(o, c) and max(o, c) <= h):
                bad += 1
                continue
            name = (EPOCH + timedelta(seconds=t + 6 * 3600)).date().isoformat()
            if name != day:
                if contracts:
                    save(day, contracts)
                day, contracts = name, {}
            if t in contracts.setdefault(contract, {}):
                raise PriceProblem(f"Two candles for the same minute on {name}, and no way to tell the contracts apart.")
            contracts[contract][t] = [t, o, h, l, c, volume]
        if contracts:
            save(day, contracts)
    if not saved:
        raise PriceProblem("There are no prices in this file.")
    if number or left:  # Without contract names, find_rolls looks for the jump itself
        known = folder / "rolls.json"
        old = json.loads(known.read_text("utf-8")) if known.exists() else []
        known.write_text(json.dumps(sorted(set(rolls) | {day for day in old if day not in saved})), "utf-8")
    return sum(saved.values()), len(saved), bad
