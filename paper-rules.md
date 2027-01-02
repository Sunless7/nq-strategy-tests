# Paper trading

Two strategies are followed: the **5-minute opening range** and the **opening gap that stays open** (both at the end of this page). Each one also gets a pretend Lucid Flex 25K account.

The weak close was followed for one day and stopped on 2026-12-31. The reason is not its result: it holds overnight, and the funded account doesn't allow that.

# The weak close (stopped)

Written on 2026-12-31, **before** the paper version was run for the first time. It is strategy 19 from [new-strategies.md](new-strategies.md), with nothing changed. No orders are sent anywhere.

## The trade

- One MNQ, buys only.
- **Buy** at 15:59 New York time, when NQ is in the lowest fifth of its range since 9:30.
- **Sell** at 15:59 the next day if NQ is in the upper half of that day's range. If not, sell at 15:59 one day later.
- No stop. One trade at a time. A new one may start on the day the old one ends.
- "The next day" means the next day on which NQ trades. Weekends, New Year's Day, Christmas and most Good Fridays don't count.
- **No trade** when one of the next two days closes early, or is the Monday, Tuesday or Wednesday on which NQ moves to a new contract. Those days are in the program's calendar, so nobody needs to look ahead.
- **No buy** on the day after a short day, or on the first day of a new contract. The backtest did the same.
- Costs: 1 point for every 10,000 points of price, about $6 a trade today.

The backtest took the contract day from the prices themselves. The paper version uses the calendar, because it has to know it before the trade. So a few trades around contract changes can differ.

## Prices

They come from the trading journal, which is only read, and from Databento with the free credit (`py run.py update`). A complete day from Databento is used first. The journal's price site doesn't allow programs, so there a person has to press the button.

If prices for a needed day are missing, the trade is listed but not counted.

## What counts

Every signal from 28 September 2026 on. The strategy has never been tested on those days, and its rules were fixed before looking. Each trade is marked:

- **live**: it was on the list before its result was known,
- **caught up**: it was added later, from older prices.

A trade on the list is never changed afterwards. Only its result is added.

## When it ends

D is a normal day's range over the last 14 days. It changes a lot: about 270 points ($540 with one MNQ) in August 2026, but about 550 points ($1,100) in December 2026.

- **Give up** if it falls more than 9.2 D below its best point (about $10,000 with one MNQ in December 2026). That was the worst drop in 2016 to 2026.
- **Give up** if it is below zero after 60 trades (about 2 years).
- **It works** if after at least 100 trades (about 3 years) the profit is 1.65 times the margin of error and better than 90% of random versions. These are the same limits as in the final test.
- Until then the answer is "not known yet", also after a good month.

# The 5-minute opening range

Written on 2026-12-31, **before** the paper version was run on it. It is strategy 5 from [new-strategies.md](new-strategies.md), with nothing changed. It was added because it trades right after the 9:30 open.

## The trade

- One MNQ, every day.
- The first 5-minute candle (9:30 to 9:35) goes up = **buy** at 9:35. It goes down = **sell** at 9:35. No change = no trade.
- **Stop** on the other side of that candle. **Target** 10 times that distance. Otherwise it closes at 16:00.
- If the stop and the target are inside the same minute, it counts as a stop.
- No trade on short days, on the day after one, on the first day of a new contract, and when prices are missing. The backtest did the same.
- Costs as above.

## What to know before looking at the result

- On 2016 to 2022 it made +0.023 D a day over 1,638 days. That was 2.15 times the margin of error, and 2.5 was needed. **So it did not pass.**
- Someone else tested [nearly the same rule on NQ](https://ripbacktest.com/posts/opening-range-breakout-nq-futures/). It made money from 2020 to early 2025, but **lost about $15,750 with one NQ (10 MNQ) from April 2025 to September 2026**.
- Every signal from 28 September 2026 on counts. Its result is known at the end of the same day, so "live" and "caught up" say nothing here. The list shows when each trade was added instead.

## When it ends

- **Give up** if it falls more than 7.2 D below its best point, the worst drop in 2016 to 2022.
- **Give up** if it is below zero after 500 trades (about 2 years).
- **It works** if after at least 500 trades the profit is 1.65 times the margin of error and better than 90% of random versions.
- Until then the answer is "not known yet".

## On a Lucid Flex 25K

Checked on 2026-12-31 with the trades from 2016 to 2022, made as big as they would be today, and the rules from [Lucid's help pages](https://support.lucidtrading.com/en/articles/12945790-lucidflex-evaluation-account): +$1,250 target, $1,000 loss limit that follows the best end-of-day balance, largest day at most 40% of the profit.

- With 1 MNQ, 16 of 100 starts passed the evaluation. 5 of 100 reached a first payout.
- With 2 MNQ, 9 of 100 passed and 1 of 100 reached a payout.
- With the strategy's profit taken out, so only luck was left, 10 of 100 passed with 1 MNQ.
- So this strategy, as it is, **does not fit this account**. Its normal bad stretch (7.2 D, about $8,000 with 1 MNQ today) is 8 times the loss limit.

# The opening gap that stays open

Written on 2026-12-31, **before** the paper version was run on it. It is number 15 from [lucid-search.md](lucid-search.md) with stop 0.12 D and target 2, nothing changed.

## The trade

- One MNQ. Written for a buy, a sell is the mirror.
- NQ opens at least 0.1 D above yesterday's 16:00 close.
- Price never comes back to the middle of that gap.
- After 9:35 a 1-minute candle closes above the high of the first 5 minutes = **buy** at the next minute, before 10:30.
- **Stop** 0.12 D under the entry, **target** 0.24 D above it. Otherwise it closes at 16:00.
- Costs, short days, missing prices and new contracts as in the opening range.

## When it ends

- **Give up** if it falls more than 3.1 D below its best point, the worst drop in 2016 to 2022.
- **Give up** if it is below zero after 100 trades (about a year).
- **It works** if after at least 200 trades (about 2 years) the profit is 1.65 times the margin of error and better than 90% of random versions.

Note, added on 2026-12-31: a later search with 228 more versions makes this strategy look weaker. It now beats 86% of the luck searches instead of 98%. See [confluence-search.md](confluence-search.md). The rules above stay the same.

# Both strategies on 2023 to 2026

Added on 2026-12-31: tested once on these years, both came out as "not proven", and neither fits Lucid. The opening gap made almost nothing. See [recent-years.md](recent-years.md). The rules above stay the same.

# Days without a trade

Written on 2027-01-01, **before** the log was run for the first time. The idea came from a reader. The log is only information. It doesn't change the rules above, and it doesn't count for "it works" or "give up".

Every day on which a strategy could trade but didn't is saved with the first reason that applies:

- **Opening gap:** the gap is under 0.1 D, or price came back to the middle of the gap, or there was no breakout before 10:30.
- **Opening range:** the first candle ended where it started, or price was already past the stop at 9:35.

A saved day is never changed afterwards. Days the program can't judge (short days, missing prices, a new contract, or the day after one of them) are counted, but not saved, because missing prices can still come later.

**What if it had traded anyway?** Only for the opening gap, with one rule for all days:

- Same direction as the gap: buy if NQ opened above yesterday's close, sell if below. No gap at all = nothing to calculate.
- It enters when the "no" is certain, but never before 9:36, the first minute in which the strategy may trade. So: 9:36 if the gap is too small, the next minute if price came back, 10:30 if there was no breakout. Entering earlier would use something that nobody knew yet.
- Same stop (0.12 D), target (0.24 D), close at 16:00 and costs.

The skipped days of the opening range have no direction or no valid stop, so there is nothing to calculate.

# Days lost to missing prices

Written on 2027-01-02, **before** the program could list these days. The idea came from a reader: a trade that is missing from the record should not be missing without a word. It doesn't change the rules above.

- **The program isn't live.** It works out the trades afterwards, from saved 1-minute prices. So a computer that was off can't lose a trade, but missing prices can.
- **Every day is on one list:** a trade, no trade with the reason, or "can't be judged". The days that can't be judged are split in two:
  - **Normal:** a short day, the day after one, or the first day of a new contract. The backtest didn't trade on them either.
  - **Lost:** every other one. Its own prices are missing, or those of the day before, which both strategies need.
- **The list of lost days is kept.** A day stays on it, also when its prices come later.
- **If the prices come later,** the day is judged with the same rules and counts like every other day. The result is then also shown without these days, so everybody can see if they make a difference.
- **If they never come,** nobody knows what the trade would have been. It isn't guessed.
- **When is a day complete?** The 9:30 minute must be there, prices must go on until at least 15:55, and at most 15 of the 385 minutes before 15:55 may be missing. A missing minute repeats the last price. This was already so.

Only days up to the last complete day are checked. Later ones are still waiting for their prices.

Note, added on 2027-01-02 after the program was ready: four days are lost so far, 28 and 29 September and 5 and 6 November 2026. To test the program, the hole on 5 November was filled with made-up prices. With them, 5 and 6 November together made money for both strategies. That is not a result and it is not counted. But it is a reason for one more rule: **if old holes are filled, then all of them at the same time**, never only the days that look good.

# The pretend Lucid Flex 25K accounts

- One account for each strategy, started on 28 September 2026 with 1 MNQ and real dollar amounts. The account rules are in [lucid-search.md](lucid-search.md).
- After a failed evaluation, a failed funded account or a first payout, a new evaluation starts with the next trade.
- This only shows what would have happened. It doesn't decide whether a strategy works.
