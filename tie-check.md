# Are 1-minute candles to blame?

A 1-minute candle doesn't show what came first inside that minute. If the stop and the target are both in it, these tests count a loss. A reader suggested the check: run the failures again with those ties as **wins**. What still fails can't be blamed on the wrong order.

What is reported, whatever comes out, was written down on 2027-01-01 before it was run.

## Three ways to count

1. **Published:** stop and target in the same minute = a loss.
2. **Ties are wins:** the same minute = a win at the target. Not if the minute already opened past the stop, because then the order is known.
3. **All in our favour:** like 2, and also:
   - the target counts in the minute in which a waiting order is filled,
   - a breakout order isn't stopped in its first minute if that minute closes above the stop,
   - a stop in the minute that also reached the break-even point closes at the entry price instead of the full stop.

The limits for luck stay the same numbers as before. They were made with ties as losses, so this makes it easier to pass.

## What was tested

987 versions on 2016 to 2022: the 22 known strategies, 160 for the Lucid account, 228 confluences, 16 of the patty swing, 28 of ICT 2022 (the ones with at least 20 trades), 6 of the first candle, 504 of the open study, and 23 of the user's own strategy (9 versions and the 14 lines of [parts-test.md](parts-test.md)). Then the three final tests on 2023 to September 2026.

954 of them also ran on 2023 to September 2026, only for the record. Those years have been looked at before.

Not included: the two opening ranges from the video without a target, because they can't have a tie.

**Check:** with the published way of counting, the same program gives the published numbers.

## How often does the tie rule decide a trade?

Every version's trades are counted separately, so the same day is in it many times.

| | Trades | Ties | |
|---|---|---|---|
| All versions, 2016 to 2022 | 621,349 | 311 | 0.05% |
| All versions, 2023 to 2026 | 318,396 | 207 | 0.07% |
| Entries at 9:31 or 9:35 for the Lucid account, 2016 to 2022 | 55,090 | 48 | 0.09% |
| The same, only stop 0.08 D and target 1x | 5,509 | 27 | 0.49% |

Most ties on 2016 to 2022, with at least 100 trades: London takes one side with stop 0.08 D and target 1x, 19 of 1,156 trades (1.6%). It loses 0.0071 D a trade instead of 0.0097.

## Does anything pass now?

| 2016 to 2022 | Published | Ties are wins | All in our favour |
|---|---|---|---|
| Versions that pass their rules | 2 | 2 | 2 |
| Versions with a profit | 181 of 987 | 182 | 184 |

**No failure turns into a pass.** The two are the same as before, the weak close and the opening gap.

The three final tests on 2023 to 2026 (weak close, opening gap, 5-minute opening range) had no tie at all, so nothing changes there.

## What this doesn't show

- Real fills and slippage can still be different from the fixed costs here.
- Ideas that need seconds or order flow were never tested.
- Only the order of stop, target, entry and break-even inside a minute was changed. The signals themselves use finished candles.

Every version is in `results/ties.csv` and `results/recent/ties.csv`. Run it with `py run.py ties`. It takes a few minutes and about 7 GB of memory.
