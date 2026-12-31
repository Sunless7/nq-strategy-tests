# The user's own backtest, round 1

Traded by hand in the trading journal's replay on 2026-12-31. Prices from 5 October to 28 December 2026 (60 trading days). The user's own strategy: 4-hour bias, 1-hour check, key level, 9:30 open, inverse gap.

Plan: 2 MNQ, $250 stop, $500 target, stop to the entry price at $300 profit, one trade a day.

## Results

| | |
|---|---|
| Trades | 29, on 60 days |
| Winners / about zero / losers | 11 / 2 / 16 |
| Before costs | +$1,338 |
| **After costs** | **+$994, about $34 a trade** |
| Profit divided by the margin of error | 0.52 (1.65 is what the other tests needed) |
| Worst drop | -$1,628 |
| October / November / December | +$1,420 / +$676 / -$1,102 |

Costs are the same as in the other tests: 1 point for every 10,000 points of price.

**Not proven.** With a result like this and no real edge, luck gives as much quite often. Drawing 29 trades at random from these 29 ends at or below zero 31% of the time. With the same entry times and exits, but a coin for the direction, 38% of the tries did at least as well. At this average it would take about 300 trades to know.

## On a pretend Lucid Flex 25K

With the sizes as traded: evaluation passed on 22 October, funded account lost on 2 December before a payout, second evaluation at -$580 on 28 December. With 1 MNQ the whole time: evaluation passed on 11 November, then a funded account at -$812 that was still open.

If the future were exactly like these 29 trades: 39 of 100 starts reach a payout with 1 MNQ, 22 with 2 MNQ, 10 with 3 MNQ. If the strategy has no edge: 11, 9 and 5.

## What went differently from the plan

- The first two trades used 3 MNQ with a closer stop. The user then went back to 2 and didn't change it again. With the wider stop, 7 October would have reached the target.
- 8 October: the stop was moved to +$300 instead of the entry price.
- 1 and 4 December: price reached $300 profit, the stop was not moved, and both became full losses.
- 15 and 16 October, 4 November and 10 December: the stop was not moved either, but the target was hit. On 10 December the planned move would have closed the trade at zero.
- 16 October: entry at 11:05. The limit of 11:00 was only agreed after that.

With the written exits followed exactly on all 29 entries and 2 MNQ it would have been about +$1,920 after costs. That is still only 1.03 times the margin of error.

## Hints, not conclusions

These were looked at afterwards, so they are ideas for a next test and nothing more.

- On 7 of the 16 losing days price still reached the target distance later that day. But most of those needed a stop of more than 90 points. Wider stops with a smaller size did worse on these trades, not better.
- The program with the written rules traded 14 times on these days. On the 3 days where it traded the other way than the user, the user lost all 3. On the 4 days with the same direction, 3 reached the target.
- Entries until 10:00: 13 trades, -$127. Later ones: 16 trades, +$1,122.

## What to know

- The user had seen a few of these days before.
- The replay makes up the moves inside a one-minute candle and fills every stop at its exact price.

# Round 2

Written on 2026-12-31, **before** round 2 started. At the user's request the prices of January to March 2026 were copied into the journal (63 days, the same files as in `prices/NQ_1m`). The first strategy's program has never been run on these months.

- **Days:** 12 January to 31 March 2026, in order. The days before are only there to look back at. No trades on 19 January and 16 February (short days).
- **The strategy** is the same as in round 1. No entries after 11:00. One trade a day.
- **2 MNQ, stop $250 (62.5 points), target $500 (125 points).** At 75 points of profit the stop goes to the entry price. Every time.
- No trades are deleted or done again.

What the result will mean, after costs:

- **Loss in round 2:** round 1 was probably luck. No money goes into an account with this strategy.
- **Profit in round 2:** it goes on to demo trading with live prices.
- **Proven** only if all trades together make at least 1.65 times the margin of error. With about 60 trades in total that is unlikely, even if the strategy is good.

NQ moved less in these months: about 387 points between 9:30 and 16:00 on an average day, against 534 in round 1. So the same stop has more room, and the same target is harder to reach. That is known before the start and changes nothing in the rules.

### Check during round 2 (at 4 March, 18 trades)

- 27 January was held until 19:25, past the end of the day. It counts as closed at 15:55, the limit in [strategy-rules.md](strategy-rules.md). The journal shows the target (+$505) instead.
- 19 January and 16 February were traded, although the rules above say no trades on those two days. The final result is shown both with and without them. If 19 January is counted, it closes with the last price before the early close.
- The user asked for a look in the middle of the round, so they knew the result so far (about zero after costs) for the last 20 days.

## Results of round 2 (12 January to 31 March 2026)

After costs. 27 January is counted as closed at 15:55 and 19 January as closed at the early close.

| | Round 2 | Without the 2 short days | Both rounds |
|---|---|---|---|
| Trades | 23 | 21 | 52 |
| Winners / about zero / losers | 7 / 1 / 15 | 6 / 1 / 14 | 18 / 3 / 31 |
| **Result** | **-$978** | **-$1,036** | **+$16** |
| Per trade | -$42 | -$49 | $0 |
| Divided by the margin of error | -0.63 | -0.69 | 0.01 |
| Worst drop | -$2,897 | -$2,636 | -$3,677 |

January +$1,451 (5 trades), February -$864 (12), March -$1,565 (6). The longest losing streak was 9 trades.

**Round 2 lost money, so the rule from before the start applies: round 1 was probably luck, and no money goes into an account with this strategy.**

- Both rounds together came out at zero after costs.
- With a coin for the direction and the same entry times, 32% of the tries did at least as well as the user in both rounds. The exact opposite of every trade would have lost $2,652. So the direction was better than the opposite, but not clearly better than chance, and not enough to make money.
- On a pretend Lucid 25K with 2 MNQ, round 2 passed one evaluation, lost that funded account, and then failed two more evaluations. With 1 MNQ it failed one. There was no payout.
- If the future is like all 52 trades, 12 of 100 starts reach a payout with 1 MNQ and 11 with 2 MNQ. Without any edge I calculated 11 and 9.
- The user followed the plan almost exactly. The one slip was 9 March: price reached 75 points of profit and the stop wasn't moved (-$251). It doesn't change the answer. With the written exits on every trade round 2 is still at -$739.
- In round 1 the entries until 10:00 were the worse ones, in round 2 the later ones. A good example of why such hints from few trades can't be trusted.

This fits the program's test of the written rules: 382 trades from 2016 to 2022, also a loss after costs and about zero without them.
