# The first candle, 1:1

Written on 2026-12-31, **before** this was tested. The user's idea: if the first candle after the 9:30 open is bearish, sell. If it is bullish, buy. Stop $250, target $250.

## Exact rules

- **First candle:** the first 1, 5 or 15 minutes after 9:30. The user didn't say which, so all three are tested. No trade if it closes where it opened.
- **Entry**, two ways:
  - **right away**, when the candle is finished
  - **break**: when price goes one tick past the candle's low (for a sell) or high (for a buy), until 11:00
- **Stop and target:** $250 each with 2 MNQ is 62.5 points, or 0.113 D in December 2026. D is a normal day's range. The test uses 0.113 D, because 62.5 points was more than a whole day's range in some of the older years.
- If the stop and the target are inside the same minute, it counts as a stop. Whatever is still open closes at 16:00.
- Costs: 1 point for every 10,000 points of price. One trade a day.

That makes **6 versions**. With costs, about 52.5% winners are needed to get to zero.

## Known before

The entry with the first 5 minutes and a 1:1 target was already part of the [Lucid search](lucid-search.md), with other stops. None of those passed.

## Rules to pass, on 2016 to 2022

1. At least 300 trades
2. At least 20 of 100 Lucid starts reach a payout, with the best of 1, 2 or 3 MNQ
3. Profit above 2.46 times the margin of error, the line for pure luck from the [last search](patty-search.md)
4. Profit in 2016 to 2019 and in 2020 to 2022
5. Still a profit with a stop and target 20% smaller and 20% bigger

Only a version that passes all five gets one test on 2023 to 2026. If none passes, those years stay closed for it until everything is run there for the record.

For the picture only: the same 6 versions in real dollars, 2 MNQ and 62.5 points, on the days from 28 September to 28 December 2026. That decides nothing.

## Results (run on 2026-12-31, after everything above was written)

**None of the 6 versions passed. All 6 lost money after costs on 2016 to 2022.**

| Version | Trades | Winners | Per trade in D | Times the margin of error | Lucid payouts | Since 28 Sept 2026, 2 MNQ |
|---|---|---|---|---|---|---|
| 1 minute, right away | 1635 | 49.9% | -0.0085 | -3.03 | 7 of 100 | 55 trades, -$1,377 |
| **5 minutes, right away** | 1638 | 53.1% | -0.0012 | -0.44 | 6 of 100 | 55 trades, +$123 |
| 15 minutes, right away | 1648 | 49.3% | -0.0099 | -3.57 | 5 of 100 | 55 trades, -$3,878 |
| 1 minute, break | 1530 | 49.0% | -0.0095 | -3.22 | 6 of 100 | 54 trades, -$2,031 |
| 5 minutes, break | 1474 | 46.9% | -0.0148 | -5.02 | 2 of 100 | 47 trades, +$714 |
| 15 minutes, break | 1297 | 47.5% | -0.0134 | -4.26 | 3 of 100 | 47 trades, -$4,288 |

- The 5-minute candle right away came closest: the direction was right a bit more than half of the time, but the costs took it.
- Waiting for the break didn't help. In 2016 to 2022 all three break versions had fewer winners than entering right away.
- The years 2023 to 2026 were not opened for this.

The program was checked on random prices first. The made-up prices from `nq/madeup.py` gave the break versions a small profit that isn't real, because they move in only 8 steps a minute and jump past the order. On a random walk with 60 steps a minute all 6 versions came out at zero before costs.
