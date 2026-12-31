# The patty swing

Written on 2026-12-31, **before** any version below was tested. Results are added at the end.

From the video ["How I Achieved A 94% Win Rate"](https://www.youtube.com/watch?v=4ft3bah5B4A) (PB Trading), which the user sent. It is close to the user's own strategy. Practice prices: 2016 to 2022. The locked years stay closed. D and the Lucid account rules are explained in [lucid-search.md](lucid-search.md).

## About the 94%

- It comes from two months he picked (May and June). He says July went badly and he was down about $10,000.
- Results between -$550 and +$550 count as break-even, so not as losses. He says his other statistics page shows 75%.
- He sells mentoring and has a partner link for Lucid accounts.
- That doesn't prove the idea wrong. It means the number can't be used, and the idea has to be tested.

## My exact version (written for a buy, a sell is the mirror)

1. **Key level** under the price at 9:30: the nearest untouched bullish gap on the 1-hour, the 15-minute or the 5-minute chart, or untaken liquidity (the points from [confluence-search.md](confluence-search.md)).
2. **Manipulation:** after 9:30 price goes down into a key level, but not more than 0.3 D under it.
3. **Inversion:** on the 1-minute chart, a candle closes above the biggest bearish gap of that move down. The gap must be at least 10% of the move. A new low starts the search again.
4. **Entry** at the next minute, until 9:50.
5. **Stop** under the low of the move. No trade if that is under 0.03 D or over 0.25 D. Everything closes at 16:00.

Tested with and without each of these:

- **Bias:** only in the direction of the 4-hour chart, read as in [strategy-rules.md](strategy-rules.md).
- **Calm pre-market:** the range from 9:00 to 9:30 is smaller than its average over the last 14 days.
- **Strong candle:** the candle that closes above the gap has a body of at least 1.5 times the average of the last 14 one-minute candles. If the first one is weaker, a later one until 9:50 counts too.

And with two targets: the same distance as the stop, or the next liquidity or bearish gap that is at least that far away.

That makes 2 x 2 x 2 x 2 = **16 versions**.

**Not in the test:** 30-second and 15-second charts (we only have 1-minute prices), ES prices, moving the stop to break-even at 5-minute highs, and his own eye for "clean" structure.

## Rules to pass

The same 7 as in [confluence-search.md](confluence-search.md), with two changes:

- Rule 3 now counts all **404** versions that were tried on these years.
- Rule 7: the same version with the other target also makes a profit.

## Results on 2016 to 2022 (run on 2026-12-31, after everything above was written)

**None of the 16 versions passed.** 7 made a small profit. Pure luck stays below 2.46 times the margin of error in 95% of the searches, now that 404 versions are counted. The best version here had 1.36. All versions are in `results/patty.csv`.

| Version | Target | Days in 7 years | Winners | Per day in D | Times the margin of error |
|---|---|---|---|---|---|
| Nothing extra | 1x | 290 | 51% | -0.0054 | -0.55 |
| Strong candle | 1x | 217 | 49% | -0.0081 | -0.69 |
| Calm pre-market | 1x | 199 | 51% | -0.0058 | -0.51 |
| Bias | 1x | 147 | 56% | +0.0077 | +0.55 |
| Bias | next level | 130 | 45% | +0.0209 | +1.01 |
| Bias + calm pre-market | next level | 80 | 50% | +0.0343 | +1.36 |
| All three | 1x | 68 | 54% | +0.0078 | +0.38 |

- **The highest share of winners was 56%, not 94%.**
- **The 4-hour bias made the result better in all 8 comparisons.** They overlap a lot, so this is a hint and not proof. In the first test the user's full strategy, which also uses this bias, still lost.
- The strong candle and the calm pre-market didn't help clearly.
- The best version trades about 11 times a year. Its result is no better than what luck often gives when 404 versions are tried, and at that speed new prices would need many years to prove it.

**Conclusion: not a candidate.** 404 versions have been tried on the same seven years. Every further try makes a lucky winner more likely, so more searching on these years can't prove anything. Only new prices can.
