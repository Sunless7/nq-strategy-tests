# How many versions pass on coin flip days?

The idea came from a comment on this project: run every version on prices where a coin decides the direction, and count how many pass. If fake prices give as many winners as the real ones, the winners mean nothing.

The searches before this only asked how good the **best** version gets by luck, not how many pass **all** the rules.

What is counted, and that it is reported whatever comes out, was written down on 2026-12-31 before the 48 sets were run.

## Coin flip days

The real minutes of 2016 to 2022, but a coin turns every minute up or down. The moves are as big and at the same times as the real ones, with the same volume. Only the direction means nothing. Gaps between days are turned too.

This was done 48 times, with new coins each time.

## What was tested

972 versions, each with the rules of its own search: the 22 known strategies, 160 for the Lucid account, 228 confluences, 16 of the patty swing, 36 of ICT 2022, 6 of the first candle and 504 of the open study. In the open study, a pass means that one of the 5 best of 2016 to 2019 also reached the limit on 2020 to 2022.

Not included: the versions of the user's own strategy, because they had no rules to pass on these years.

The limits for luck are the same numbers as on the real prices (1.76, 2.41 and 2.46 times the margin of error).

**Check:** without turning anything, the same program finds the 2 passes that were already published.

## Results

| Prices | Versions that passed |
|---|---|
| Real | **2**: the weak close and the opening gap |
| Coin flips, 47 of 48 sets | 0 |
| Coin flips, 1 of 48 sets | 2, both from the search for the Lucid account |

All sets are in `results/coins.csv`.

- **Pure luck rarely gets through these rules:** in 1 of 48 sets. With only 48 sets the true number could be anything up to about 1 in 9.
- **So the two real passes are probably not only coin flip luck. That does not make them good.** Neither passed its test on 2023 to 2026, see [new-strategies.md](new-strategies.md) and [recent-years.md](recent-years.md).
- **Coin flip days have no uptrend.** NQ went up a lot in these years, and one of the two only buys. That may be part of the difference. It was not tested.
- Coin flips also remove everything else that is real about the direction, for example that a move sometimes goes on. So this shows that the real prices are not a coin, not that a strategy can live from it.
- The years 2023 to 2026 have been looked at, so they can't prove anything new. Only new prices can.

Run it with `py run.py coins`. It takes about half an hour and 8 GB of memory.
