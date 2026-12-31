# The recent years: 2023 to 27 September 2026

Written on 2026-12-31, **before** anything below was run on these years. Results are added at the end.

Until now only the weak close was tested on them (see [new-strategies.md](new-strategies.md)). There I wrote that the years are "used up" and that a new idea can only be proven on new prices. That was too strict: the opening gap and the opening range have never been run on them, and their rules were fixed before. The user asked for this test on 2026-12-31, and wants to publish everything at the end without leaving anything out.

## Part 1: the test, once

Only two strategies, exactly as they are in [paper-rules.md](paper-rules.md), with nothing changed:

1. **Opening gap that stays open**: stop 0.12 D, target 2 times
2. **5-minute opening range**

Each one passes if all three are true. These are the same limits as for the weak close and in paper-rules.md:

- profit after costs of at least 1.65 times the margin of error
- profit in at least 3 of the 4 years (2026 ends on 27 September)
- better than 90% of 1,000 random versions

If it makes a profit but doesn't pass, the answer is "not proven". If it loses money, the answer is "failed". No rule is changed afterwards.

**Lucid is a separate question.** With 1 MNQ and trades as big as today, it fits the account if at least 20 of 100 starts reach a payout, the same limit as in [lucid-search.md](lucid-search.md).

### What to know before looking

- **These years are short.** If the strategies are exactly as good as in 2016 to 2022, I expect about 1.5 times the margin of error. So even a real edge would pass the first limit only a bit less than half of the time.
- With two tries, the chance that at least one gets past the first limit by luck is about 1 in 10.
- The opening gap was the best of 160 versions, so its old result is probably too good. After a later search it beat only 86% of the luck searches.
- The opening range is not completely fresh. Someone else published that nearly the same rule made money from 2020 to early 2025 and lost from April 2025 to September 2026. I read that before writing this.
- I also know that NQ rose from about 11,000 to 31,000 in these years.

## Part 2: everything else, for the record

Added on 2026-12-31, before part 1 was run: this waits until the user has finished the manual backtest and we are done. Until then these years stay clean for a new idea.

Then all other versions run on the same years: the user's first strategy (9 versions), the 13 changes to it, the 22 strategies, the 160 Lucid versions, the 228 versions with confluences, the 16 patty swings, and the two wider opening ranges from the video.

Added on 2026-12-31 after the manual backtest, still before part 2 was run: also the 6 versions of [first-candle.md](first-candle.md) and the 504 versions of [open-study.md](open-study.md). The user has finished the manual backtest and wants to publish, so the wait is over.

- **This is not a search.** Nothing from part 2 can become a candidate, however good it looks. With this many versions some will look good by luck.
- What it can show: do versions that did well in 2016 to 2022 still do well later?
- After part 2 these years are used up for good.
- The first 14 trading days of 2023 only fill the history here. Part 1 uses December 2022 for that.
- All numbers go into `results/recent/all.csv`, also the bad ones.

## Results of part 1 (run once, on 2026-12-31, after everything above was written)

| | Opening gap | Opening range |
|---|---|---|
| Trades | 356 | 877 |
| Winners | 36% | 25% |
| Per trade in D, after costs | +0.0019 (2016 to 2022: +0.0143) | +0.0100 (2016 to 2022: +0.0228) |
| Times the margin of error (1.65 needed) | 0.21, **no** | 0.77, **no** |
| Years with a profit (3 of 4 needed) | 2 of 4, **no** | 3 of 4, yes |
| Better than random versions (90% needed) | 82%, **no** | 91%, yes |
| Worst drop | 3.7 D | 7.5 D |
| **Answer** | **Not proven** | **Not proven** |
| Passes a Lucid evaluation, 1 MNQ | 23 of 100 | 15 of 100 |
| Reaches a payout (20 needed) | 9 of 100 (was 32) | 2 of 100 (was 5) |

By year in D: opening gap -0.5, -1.3, +2.2, +0.2. Opening range +0.5, +6.1, +4.1, -1.9 (2023, 2024, 2025, 2026 until 27 September).

- **The opening gap made almost nothing.** Most of its old result was probably luck, as a winner picked from 160 versions often is.
- The opening range kept a bit less than half of its old profit. It may still have a small edge, but this test can't show it.
- **Neither one fits Lucid.**
- Both worst drops were bigger than the limits in paper-rules.md (3.1 D and 7.2 D). Those limits only count for the paper lists, but it shows that they are easily reached.

All trades are in `results/recent.json`.

## Results of part 2 (run on 2026-12-31, after part 1 and after the manual backtest)

The program was first run on 2016 to 2022 again for four of the tests. It gave exactly the same files as before.

The full list is [results/recent/all.csv](results/recent/all.csv): 961 lines. That is the 960 versions plus the unchanged strategy from [parts-test.md](parts-test.md). 4 versions of the opening gap are in it twice, once from each search. 5 versions had too few trades in one of the periods, so 956 can be compared.

| Test | Versions | Profit 2016 to 2022 | Profit 2023 to 2026 | Profit in both |
|---|---|---|---|---|
| First strategy | 9 | 0 | 4 | 0 |
| Its parts | 14 | 2 | 2 | 0 |
| 22 strategies | 22 | 17 | 12 | 10 |
| Lucid | 160 | 34 | 25 | 15 |
| Confluences | 224 | 17 | 43 | 4 |
| Patty swing | 15 | 6 | 6 | 1 |
| Opening range from the video | 2 | 2 | 2 | 2 |
| First candle | 6 | 0 | 0 | 0 |
| Study of the open | 504 | 84 | 75 | 27 |
| **All** | **956** | **162** | **169** | **59** |

- **Did versions that did well before still do well later? A little.** Of the 162 with a profit before, 36% made one again. Of the others it was 14%. So there is something, but most of the good results did not come back.
- Of the 23 best ones (at least 1.5 times the margin of error before, and at least 20 days later), 17 still made a profit, but only one of them reached 1.65 times: the noise area, buy only (+2.18 before, +1.98 now). NQ rose a lot in these years, which helps a strategy that only buys.
- The weak close went from +3.37 to +1.55, the noise area from +2.31 to +1.65, and the opening range with a 0.1 D stop and no target from +2.67 to +1.52.
- **The best version of the newer years is a warning.** A liquidity sweep with a structure shift, entered on the pullback, made +2.72 times the margin of error on 2023 to 2026. On 2016 to 2022 exactly the same version was one of the worst, at -2.90.
- 7 versions reached +1.65 on the newer years, and 215 were at -1.65 or lower. Costs are the main reason why there are so many bad ones.

As written before the run: **nothing here is a candidate.** These years are now used up.
