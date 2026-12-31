# Looking for a new strategy

Written on 2026-12-31, **before** any of these strategies was tested on real prices. Results are added at the end.

Practice prices: 2016 to 2022. The locked years (2023 to 27 September 2026) stay closed until one strategy has earned its single test.

## Words used here

- **D** = how far NQ normally moves in a day: the average high minus low from 9:30 to 16:00 over the last 14 days, as a part of the price. Stops and results are measured in D, so 2016 and 2022 can be compared.
- **Levels** = yesterday's high and low (9:30 to 16:00), the overnight high and low (18:00 to 9:30) and the London high and low (2:00 to 5:00). A level that price already passed before 9:30 does not count.
- **VWAP** = the average price since 9:30, weighted by volume.
- **R** = the distance to the stop.

Every rule is written for a buy. A sell is the exact mirror, unless it says "buy only". Decisions use finished candles only, and the entry is at the next minute. Everything is closed at 16:00 unless it says otherwise. Not more than one trade a day, except 1, 2 and 7.

## The 22 strategies

### Following the move

| # | Name | Rules |
|---|---|---|
| 1 | Noise area | For each half hour, take the average move away from the open at that time over the last 14 days. Add it to the higher one of today's open and yesterday's close. Every 30 minutes from 10:00 to 15:30: above that line = buy. Close when a check is below the line or below VWAP, whichever is higher. No fixed stop |
| 2 | Noise area, buy only | Same, without the sells |
| 3 | Last half hour, from the morning | Up from yesterday's close to 10:00 = buy at 15:30, close at 16:00 |
| 4 | Last half hour, from the whole day | Up from yesterday's close to 15:30 = buy at 15:30, close at 16:00 |
| 5 | 5-minute opening range | First 5-minute candle goes up = buy at 9:35. Stop under that candle, target 10 R |
| 6 | 30-minute opening range (from the video) | First 30 minutes go up, and then a 5-minute candle closes above their high = buy. Stop at their low, close at 12:00 |
| 7 | VWAP trend | Every 15 minutes: above VWAP = be in a buy, below = be in a sell |
| 8 | Break of a level | A 15-minute candle closes above both yesterday's high and the overnight high, before 14:00 = buy. Stop 0.25 D |
| 9 | Quiet day, then a break | Yesterday had the smallest range of 7 days. Buy when price passes yesterday's high before 14:00. Stop 0.5 D |
| 10 | Big gap keeps going | Opens more than 0.5 D above yesterday's close = buy at 9:31. Stop 0.5 D |

### ICT

| # | Name | Rules |
|---|---|---|
| 11 | Sweep, shift, gap ("2022 model") | 5-minute chart, 9:30 to 11:00. Price goes under a level, then a candle closes above the last swing high from before the sweep, and there is a bullish gap made after the low. Buy at the top of the gap, until 12:00. Stop under the low, target 2 R |
| 12 | Silver Bullet | The same on the 1-minute chart. The gap must form from 10:00 to 11:00 and the entry must be before 11:00. The 9:30 to 10:00 high and low also count as levels. Close at 12:00 |
| 13 | Simple sweep | A 15-minute candle opens above yesterday's low or the overnight low, goes under it and closes above it, before 12:00 = buy. Stop under the candle, target 2 R |
| 14 | London takes one side of Asia | Between midnight and 9:30 price went under the Asia low (18:00 to midnight) but not over the Asia high = buy at 9:30. Stop 0.5 D |
| 15 | First gap of the day | The first 5-minute gap made after 9:30 and before 11:00. Buy when price comes back to its top, until 12:00. Stop under the first candle of the gap, target 2 R |

Gaps in 11, 12 and 15 must be at least 0.02 D (about 8 points today). A swing high has 2 lower candles on both sides.

From the ICT video "The Most Important Smart Money Concept Lecture", added before any test was run. The rules are my exact version of what he explains there. He says to be out by 10:30.

| # | Name | Rules |
|---|---|---|
| 20 | Against the last quarter | The last calendar quarter went down, and today opens in the lower half of that quarter's range = buy at 9:30. Stop 0.25 D, close at 10:30 |
| 21 | Opening gap stays open | Opens at least 0.1 D above yesterday's close. Price never comes back to the middle of that gap, and after 9:35 a 1-minute candle closes above the high of the first 5 minutes = buy. Stop at the low since 9:30, close at 10:30 |
| 22 | 20 and 21 together | 21, but only in the direction that 20 allows |

### Going back to normal

| # | Name | Rules |
|---|---|---|
| 16 | Gap fill | Opens 0.1 to 0.5 D under yesterday's close = buy at 9:31. Target yesterday's close, stop just as far away |
| 17 | Stretched from VWAP | Checked every 15 minutes from 10:30 to 14:30: price is 0.5 D under VWAP = buy. Target VWAP, stop 0.25 D |
| 18 | Weak close, day trade (from the video) | Yesterday closed in the lowest fifth of its range = buy at 9:30, stop 1 D. Buy only |
| 19 | Weak close, overnight (from the video) | Today is closing in the lowest fifth of its range = buy just before 16:00. Close the next day before 16:00 if it closes in its upper half, otherwise one day later. Buy only, no stop. Most funded accounts don't allow this one |

### Left out, and why

- The winner of the video trades the yen and the euro, and we have no prices for those.
- The video's second place (hold the Nasdaq while it is above its averages) is investing, not trading.
- SMT (comparing NQ with ES, also a big part of the ICT video) needs ES prices. Order blocks, breaker blocks and OTE have no agreed exact rule, so I would be making one up.

## Costs

1 point for every 10,000 points of price, for buying and selling together. Today that is about 3 points, or $6 for one MNQ. This is about double the real cost, to be careful. Older years cost less, because the moves were smaller too.

As a second check: the fixed costs from the first test (1.25 points, 1.5 with a stop) in every year. That is very strict for the early years.

If the stop and the target are inside the same minute, it counts as a loss. An entry at a price only counts when price goes at least one tick past it.

## Rules to pass

All of these, on 2016 to 2022:

1. At least 100 days with a trade.
2. A profit per day of at least 2.5 times the margin of error.
3. A profit in 2016 to 2019 and in 2020 to 2022.
4. Still a profit with the fixed costs.
5. Better than 95% of 1,000 random versions: the same trades at the same times, but on random other days.
6. Still a profit without its 10 best days.
7. Still a profit when each number in its rules is made 20% smaller or bigger, one at a time.

If more than one passes, only the one with the best rule 2 goes on. Nothing may be combined or changed after seeing the results.

**The final test, once, on the locked years.** It passes with a profit after costs of at least 1.65 times the margin of error, a profit in at least 3 of the 4 years, and better than 90% of the random versions.

## What to keep in mind

- With 22 tries, about 1 in 8 searches would find something with rule 2 alone, by pure luck. That is why the final test exists.
- Other people already published results for 1 and 2 on NQ for 2020 to 2026. I read them before writing this list. So for those two the locked years are not completely fresh.

## Results on 2016 to 2022 (run on 2026-12-31, after everything above was written)

Average result per trading day in D, after costs. "Times" is the profit divided by the margin of error (rule 2 asks for 2.5).

| Strategy | Days | Per day | Times | 2016-19 | 2020-22 | Beats random | Rules passed |
|---|---|---|---|---|---|---|---|
| 1  Noise area | 982 | +0.035 | +2.31 | +0.036 | +0.034 | 100% | 5 of 7 |
| 2  Noise area, buy only | 527 | +0.035 | +2.18 | +0.027 | +0.044 | 99% | 5 of 7 |
| 3  Last half hour, morning | 1656 | -0.013 | -2.58 | -0.008 | -0.020 | 17% | 1 of 7 |
| 4  Last half hour, whole day | 1659 | +0.001 | +0.16 | -0.003 | +0.006 | 97% | 2 of 7 |
| 5  5-minute opening range | 1638 | +0.023 | +2.15 | +0.024 | +0.021 | 100% | 5 of 7 |
| 6  30-minute opening range | 1109 | +0.002 | +0.22 | +0.004 | -0.000 | 86% | 1 of 7 |
| 7  VWAP trend | 1659 | +0.022 | +1.35 | -0.004 | +0.056 | 100% | 3 of 7 |
| 8  Break of a level | 970 | +0.021 | +1.63 | +0.018 | +0.025 | 97% | 5 of 7 |
| 9  Quiet day, then a break | 251 | +0.004 | +0.14 | -0.010 | +0.023 | 58% | 1 of 7 |
| 10 Big gap keeps going | 421 | +0.007 | +0.21 | +0.011 | +0.001 | 68% | 2 of 7 |
| 11 Sweep, shift, gap | 288 | +0.005 | +0.21 | -0.025 | +0.040 | 71% | 1 of 7 |
| 12 Silver Bullet | 505 | +0.004 | +0.33 | +0.014 | -0.007 | 84% | 1 of 7 |
| 13 Simple sweep | 992 | +0.010 | +1.10 | +0.012 | +0.008 | 98% | 4 of 7 |
| 14 London takes one side | 1156 | -0.005 | -0.27 | -0.024 | +0.021 | 63% | 1 of 7 |
| 15 First gap of the day | 1205 | +0.001 | +0.11 | +0.001 | +0.001 | 81% | 2 of 7 |
| 16 Gap fill | 902 | -0.006 | -0.64 | -0.002 | -0.012 | 60% | 1 of 7 |
| 17 Stretched from VWAP | 412 | -0.030 | -1.85 | -0.041 | -0.017 | 6% | 1 of 7 |
| 18 Weak close, day trade | 287 | +0.062 | +1.43 | +0.099 | +0.030 | 92% | 3 of 7 |
| 19 Weak close, overnight | 247 | +0.230 | +3.37 | +0.288 | +0.175 | 100% | 7 of 7 |
| 20 Against the last quarter | 1168 | +0.003 | +0.30 | +0.016 | -0.011 | 94% | 1 of 7 |
| 21 Opening gap stays open | 628 | +0.021 | +1.88 | +0.022 | +0.019 | 100% | 5 of 7 |
| 22 20 and 21 together | 153 | -0.007 | -0.27 | +0.013 | -0.033 | 55% | 1 of 7 |

Rule 7 was only calculated for a strategy that passed rules 1 to 6.

**Only number 19 (weak close, overnight) passes all seven rules.** A second program, written separately, gives exactly the same result. So number 19 gets the one final test, with the rules exactly as written above. This was written before the locked years were opened.

## Final test on the locked years (run once, on 2026-12-31)

Strategy 19 on 2023 to 27 September 2026: 122 trades, +0.184 D per trade after costs.

| Rule | Result | Passed |
|---|---|---|
| Profit of at least 1.65 times the margin of error | 1.74 | yes |
| Profit in at least 3 of the 4 years | 2023, 2025 and 2026 up, 2024 slightly down | yes |
| Better than 90% of the random versions | 80% | **no** |

**It did not pass.** It made money, but NQ went from about 11,000 to 31,000 in these years, so buying on random days made money too. The test can't show that the weak close adds enough to that.

How much of the profit was just the market going up? This was calculated later, on 2027-01-01, after a reader asked. It changes no result. The random nights buy at the same time and hold just as long, but on any day. Average per trade in D, after costs:

| | 2016 to 2022 | 2023 to September 2026 |
|---|---|---|
| Weak close | +0.23 | +0.18 |
| Random nights | +0.06 | +0.10 |
| Difference | +0.17 | +0.08 |
| Difference divided by the margin of error | 2.5 | 0.8 |
| Better than random versions | 99.5% | 80% |

So in the newer years more than half of the profit came from the market going up, and the rest is small enough to be luck.

Can the drift alone pass the rules? The prices in [coin-flips.md](coin-flips.md) don't go up over time, so they can't answer that. The same reader suggested picking real nights at random instead. This was also done on 2027-01-01, 20,000 times for each period, with the same number of trades and the same holding times:

| | Random real nights that pass |
|---|---|
| First round, 2016 to 2022 | 4.2% |
| Final test, 2023 to September 2026 | 9.8% |

So the drift alone gets through the first round about 1 time in 24. Rule 7 is left out, because random nights have no numbers to change, so the real share can only be lower. This is only for the weak close, not for the other strategies.

With one MNQ, after costs: 66% winners, +$14,394 in total, worst trade -$2,286, worst drop -$4,776 between closed trades. In the worst case a trade was $4,480 down before it recovered.

The locked years are used up now. A new idea can only be proven on prices that don't exist yet.

Corrected later on 2026-12-31: this was too strict. They are used up for this strategy. See [recent-years.md](recent-years.md).
