# Liquidity and confluences

Written on 2026-12-31, **before** any version below was tested. Results are added at the end.

The idea is the user's: price goes to where the liquidity is. If it turns around there, other confluences must confirm it before the entry. A sweep alone is never a trade.

Practice prices: 2016 to 2022. The locked years stay closed. Whatever passes is only a candidate for paper trading. Words like D and the Lucid account rules are explained in [lucid-search.md](lucid-search.md).

## What the research said

- **Liquidity points:** old highs and lows, equal highs and lows, yesterday's high and low, last week's, and those of the Asia and London sessions ([ICT Draw on Liquidity](https://innercircletrader.net/tutorials/ict-draw-on-liquidity/), read as a summary only).
- **Order block:** the last candle against the move, before price breaks structure. **Breaker:** a failed order block after a liquidity sweep ([Equiti](https://www.equiti.com/sc-en/news/trading-ideas/order-block-vs-breaker-block-vs-mitigation-block-explained/)). Teachers don't agree on the details, so the exact rules below are my version.
- **Other people's tests on NQ were not good.** [16 years of ES and NQ](https://tradingedgejournal.com/blog/do-liquidity-sweeps-work/): sweep setups beat random entries but did not cover the costs. [2010 to 2019](https://ripbacktest.com/posts/liquidity-sweep-reversal-strategy-nq/): close to zero after costs. [Two recent years](https://getalphacharts.com/backtest/liquidity-sweep-strategy): a fair value gap was the only extra that helped, and only up to about zero.

## Part A: turning at liquidity

Written for a buy, a sell is the mirror. One trade a day, the earlier side wins.

**1. Liquidity.** Under the price at 9:30 and not yet taken: yesterday's low (9:30 to 16:00), the overnight low, the London low, and equal lows (two swing lows on the 5-minute chart since 6:00, not more than 0.02 D apart). Last week's low is left out, because contract changes would need extra work.

**2. Sweep.** After 9:30 price goes under one of them, but not more than 0.3 D. Deeper counts as a real break: no trade.

**3. Back inside.** A 1-minute candle closes above that level again.

**4. Confluences.** All on the 3-minute chart, except the inverse gap. They must come after the lowest price. A new low starts the search again.

| Letter | Confluence | Rule |
|---|---|---|
| S | Structure shift | A candle closes above the last swing high from before the low (2 lower candles on both sides) |
| I | Inverse gap | A bearish gap from the move down, at least 10% of that move, is closed above. 5-minute first, then 3, then 1: the user's own rule |
| G | Fair value gap | The move up leaves a bullish gap of at least 0.02 D that isn't filled |
| O | Order block | A candle closes above the high of the last down candle at or before the low |
| B | Breaker | A candle closes above the high of the last up candle at or before that swing high |

Tested: every single one, every pair and every group of three = **25 combinations**.

**5. Entry**, until 11:00, in two ways:
- **Now:** at the minute after everything is confirmed.
- **Pullback:** an order at the top of the zone. The zone is the gap if G is in the combination, otherwise the inverse gap, the breaker, the order block, or the broken swing high, in this order.

**6. Exits**, four kinds:
- Stop under the low of the sweep, target 2 times the stop.
- Stop under the low of the sweep, target the **nearest untaken liquidity on the other side** that is at least as far as the stop. None there = no trade.
- Stop 0.12 D, target 2 times the stop.
- The user's own exits: 0.113 D, 2 times, and break-even at 60%.

With the first two there is no trade if the stop is under 0.03 D or over 0.25 D. Everything closes at 16:00.

25 x 2 x 4 = **200 versions**.

For comparison only, and never a candidate: steps 1 to 3 without any confluence.

## Part B: the opening gap with confluences

The strategy that is already on paper, taken only when these are true at the entry:

- **G:** an unfilled 3-minute gap of at least 0.02 D since 9:30 in the direction of the trade.
- **O:** the entry is above an order block from after 9:30: a down candle, and later a candle that closed above its high, with no close under its low since.
- **L:** there is still untaken liquidity ahead, between 0.12 D and 1 D away: yesterday's high, the overnight high, the London high or equal highs.

Every one, every pair and all three = 7 combinations. Exits: stop and target 0.12 D and 2, 0.12 and 1.5, 0.08 and 2, 0.18 and 2. That makes **28 versions**.

## Rules to pass

All of these:

1. At least 150 days with a trade.
2. At least 20 of 100 starts reach a first payout, with 1, 2 or 3 MNQ.
3. Better than 95% of the luck searches. **All 388 versions count:** these 228 and the 160 from lucid-search.md, because they use the same years.
4. A profit in 2016 to 2019 and in 2020 to 2022.
5. Still a profit with the fixed costs.
6. **New, learned from the last search:** at least 11 of 100 starts reach a payout in 2016 to 2019 alone, and in 2020 to 2022 alone.
7. The same combination also makes a profit with at least 2 of its 3 other exits.

If more than one passes, the one with the most payouts is the candidate. Nothing is changed after seeing the results.

## Results on 2016 to 2022 (run on 2026-12-31, after everything above was written)

**No version passed.** Of the 200 sweep versions 4 made a profit, and none beat luck. Pure luck stays below 2.41 times the margin of error in 95% of the searches, now that 388 versions are counted. All versions are in `results/confluence.csv`.

Sweeps, entry now, stop 0.12 D and target 2 times:

| Confluence | Days | Winners | Per day in D |
|---|---|---|---|
| None | 1326 | 34% | -0.0078 |
| Structure shift | 715 | 32% | -0.0141 |
| Breaker | 739 | 32% | -0.0112 |
| Inverse gap | 630 | 33% | -0.0094 |
| Gap | 824 | 34% | -0.0051 |
| Order block | 1041 | 34% | -0.0047 |
| Inverse gap + gap | 482 | 35% | -0.0013 |

- The inverse gap together with a gap was the best mix with these exits. It took away most of the loss, but not all of it.
- Best payout rate of the sweeps: 13 of 100 (inverse gap + gap + order block, the user's own exits), with a loss on average.
- The opening gap did not get better with a confluence. With liquidity ahead +0.0119 D, with an order block +0.0026 D, without anything +0.0143 D.

**This also matters for the opening gap that is already on paper.** Counting all 388 versions, it beats only 86% of the luck searches instead of 98%. It would also fail the new rule 6 (4 of 100 payouts in 2016 to 2019).

### The video "I Hate That I Couldn't Break This Day Trading Strategy" (Algovibes)

[The video](https://www.youtube.com/watch?v=hrsyFccgOOE) tests the 5-minute opening range on QQQ from 2018 to 2026. The version he trusts most has a stop of 10% of the daily range and no target. The same on NQ, 2016 to 2022, 1 MNQ:

| Version | Winners | Times the margin of error | Worst drop today | Passes Lucid | Payout |
|---|---|---|---|---|---|
| On paper now: stop behind the candle, target 10 times | 24% | 2.15 | $7,953 | 16 of 100 | 5 of 100 |
| The video: stop 0.10 D, no target | 17% | 2.67 | $4,973 | 23 of 100 | 6 of 100 |
| Tiny stop: 0.05 D, no target | 10% | 3.04 | $5,021 | 27 of 100 | 10 of 100 |

The tiny stop is the one that dies from slippage in the video. These three were looked at after the search and are not candidates.
