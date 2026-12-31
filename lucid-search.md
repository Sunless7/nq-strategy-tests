# A 9:30 strategy for the Lucid Flex 25K

Written on 2026-12-31, **before** any version below was tested. Results are added at the end.

Practice prices: 2016 to 2022. The locked years are used up (see [new-strategies.md](new-strategies.md)), so they are not opened here. Whatever passes is only a **candidate** and has to prove itself on new prices.

## The account

From [Lucid's help pages](https://support.lucidtrading.com/en/articles/12945790-lucidflex-evaluation-account), read on 2026-12-31:

- **Evaluation:** make $1,250. The loss limit starts $1,000 under the start and follows the best end-of-day balance. It locks at $100 above the start. The best day may be at most 40% of the profit, otherwise trading goes on.
- **First payout:** 5 days with at least $100 profit each, and a profit of at least $1,000, because only half of it can be requested and the minimum is $500.
- Being at the loss limit inside a trade counts as failed. Lucid's page is not clear about this, so this is the careful reading.

D (a normal day's range) is about 553 points now, or $1,106 with one MNQ. All old trades are made as big as they would be today.

## What is tested

16 entries, each with 10 kinds of exits = **160 versions**. One trade a day. Entries from 9:30 to 11:00 only. Everything is closed at 16:00.

### Entries (written for a buy, a sell is the mirror)

| # | Name | Rule |
|---|---|---|
| 1 | With the first 5 minutes | The first 5-minute candle goes up = buy at 9:35 |
| 2 | Against the first 5 minutes | It goes down = buy at 9:35 |
| 3 | 15-minute range | A 5-minute candle closes above the high of the first 15 minutes |
| 4 | 30-minute range | Strategy 6 |
| 5 | Gap goes on | Opens at least 0.1 D above yesterday's close = buy at 9:31 |
| 6 | Gap fill | Strategy 16 |
| 7 | Break of a level | Strategy 8 |
| 8 | Noise area | The first signal of strategy 1 |
| 9 | VWAP at 10:00 | Above VWAP at 10:00 = buy |
| 10 | London takes one side | Strategy 14 |
| 11 | Sweep, shift, gap | Strategy 11 |
| 12 | Silver Bullet | Strategy 12 |
| 13 | Simple sweep | Strategy 13 |
| 14 | First gap of the day | Strategy 15 |
| 15 | Opening gap stays open | Strategy 21 |
| 16 | Your inverse gap | A leg down since 9:30 leaves a bearish gap of at least 10% of the leg. A candle on the same chart closes above that gap = buy. 5-minute gaps first, then 3, then 1, and the biggest one on the chart. No 4-hour bias and no key level: with those it was tested before and lost |

The strategy numbers are from [new-strategies.md](new-strategies.md). Only their entries are used.

### Exits

- Stop: 0.08, 0.12 or 0.18 D (about $90, $130 and $200 with one MNQ today).
- Target: 1, 1.5 or 2 times the stop.
- Your own exits: stop 0.113 D ($125 with one MNQ), target 2 times the stop, and the stop moves to the entry once 60% of the target is reached.

Costs as in the first search: 1 point for every 10,000 points of price. If the stop and the target are inside the same minute, it counts as a loss.

## Rules to pass

All of these:

1. At least 300 days with a trade.
2. **At least 20 of 100 starts reach a first payout**, with 1, 2 or 3 MNQ. A start is made on every day. About 11 of 100 are needed just to get back the price of the evaluation ($97 at most on a comparison site, against $900 from a first payout of $1,000).
3. **Better than luck, counting that 160 versions were tried.** A coin decides the direction of every day, and the best of all 160 versions is picked. That is done 1,000 times. The real version must have a higher profit per margin of error than 95% of those winners.
4. A profit in 2016 to 2019 and in 2020 to 2022.
5. Still a profit with the fixed costs (1.25 points, 1.5 with a stop).
6. The versions with the next smaller and bigger stop and target also make a profit. For your own exits: the two versions closest to it, stop 0.12 D with target 1.5 and 2.

If more than one passes, the one with the most payouts is the candidate. Nothing is changed after seeing the results.

## Results on 2016 to 2022 (run on 2026-12-31, after everything above was written)

160 versions, 1 passed all 6 rules. 36 made a profit, 11 reached rule 2 and 7 reached rule 3. Pure luck stays below 1.76 times the margin of error in 95% of the searches. All versions are in `results/lucid.csv`.

**The candidate: number 15, "Opening gap stays open", stop 0.12 D, target 2 times the stop, 1 MNQ.**

| Rule | Result |
|---|---|
| 1. Days with a trade | 628, about 2 of every 5 days |
| 2. First payout | 32 of 100 starts. 46 of 100 pass the evaluation |
| 3. Better than luck | 2.04 times the margin of error, 98% |
| 4. Both halves | both a profit |
| 5. Fixed costs | a profit |
| 6. Next stops and targets | a profit |

"Your inverse gap" was best with stop 0.12 D and target 1: 14 of 100 reached a payout, but it lost money on average.

### Extra checks, made after the search. They are not rules, but they matter

- A second program, written separately, gives the same number of trades (628), the same average and the same payout rate.
- **Years:** 2016 +2.85 D, 2017 -0.34, 2018 -0.10, 2019 -1.07, 2020 +2.15, 2021 +1.17, 2022 +4.33. So it lost a little for three years in a row.
- **Only 2016 to 2019: 4 of 100 reach a payout. Only 2020 to 2022: 71 of 100.** The 32 is an average of very different times.
- With the history mixed at random, the 32 can be anything from 5 to 43.
- **Luck and payouts:** when a coin picks the directions, the best of all versions reaches 32 payouts or more in about 6% of the searches.
- One minute later: 20 payouts. Two minutes later: 14. Double costs: 18.
- Worst drop $3,459, longest losing row 13 trades (one MNQ, as big as today).
- An earlier search on the same years had already shown that entries 8 and 15 were among the better ones. So rule 3 looks a little better than it is.

**Conclusion: a candidate, not proven.** The next step is paper trading on new prices, not buying an account.
