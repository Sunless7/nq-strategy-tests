# Every number from strategy-rules.md in one place. Change the document first, then this file.
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
JOURNAL_PRICES = Path("D:/Trading Journal/prices/NQ_1m")  # The program only reads it
LONG_PRICES = HERE / "prices" / "NQ_1m"                   # Years of prices, once you have them
RESULTS = HERE / "results" / "recent" if "NQ_YEARS" in os.environ else HERE / "results"

# Times are seconds after midnight, New York time
OPEN = 9 * 3600 + 30 * 60
LAST_ENTRY = 11 * 3600
FLAT = 15 * 3600 + 55 * 60

MIN_GAP = 0.10          # A gap must be at least this part of the average candle
AVERAGE_CANDLES = 14
BIAS_CANDLES = {240: 30, 60: 24}  # Chart in minutes: how many finished candles to look back
LEVEL_DAYS = {60: 5, 15: 2}       # Chart in minutes: how many earlier days a key level may come from
ENTRY_CHARTS = (5, 3, 1)          # The first one that has a gap wins
PART_OF_LEG = 0.10                # A gap must cover at least this part of the whole move

# Switches for parts-test.md. The strategy itself uses them exactly like this
HOUR_CHECK = True                 # The 1-hour chart must not disagree
AGAINST_BIAS = False              # Trade the other way than the bias says
NEED_LEVEL = True                 # There must be a key level
FIRST_ENTRY = OPEN                # No entries before this time

MIN_STOP, MAX_STOP = 0.0005, 0.005  # Part of the price
MAX_LOSSES = 2                      # Losses in a day. One win also ends the day
EXITS = ("you", 1, 2)               # Your own exits, or a stop at the swing with a target of 1x or 2x
YOUR_STOP, YOUR_TARGET, YOUR_BREAK_EVEN = 62.5, 125, 75  # Points: $250, $500 and $300 with 2 MNQ
YOUR_PRICE = 30000                  # On older years the three distances shrink with the price, from here
KINDS = ("A", "B", "AB")

TICK = 0.25
SLIP_ENTRY, SLIP_STOP, SLIP_CLOSE = 1 * TICK, 2 * TICK, 1 * TICK
FEE = 0.75              # Points: $1.50 for one MNQ, bought and sold
POINT = 2               # Dollars per point for one MNQ
CONTRACTS = 2           # For the dollar amounts in the report

RANDOM_RUNS = 1000
# NQ_YEARS runs the same tests on other years, for part 2 of recent-years.md
PRACTICE = tuple(os.environ.get("NQ_YEARS", "2016-01-01 2022-12-31").split())
LOCKED = ("2023-01-01", "2026-09-27")  # Ends before the 3 months in the journal, because the trial has seen those
