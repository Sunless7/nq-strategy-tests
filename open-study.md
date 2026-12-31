# How the market moves at the 9:30 open

Written on 2026-12-31, **before** anything below was run. The user's idea: the first move after the open is mostly manipulation. Price goes down first, turns, and then goes up (distribution), or the other way round. The hard part is to know when the manipulation is over.

D is a normal day's range over the last 14 days. "Down first" is described, "up first" is the mirror.

## Compared with what?

Prices that move at random also often go down first and up later. So every number is compared with **mixed days**: the same real days, but every minute is turned up or down by a coin. They move as much and at the same times as the real ones, only the direction means nothing. If a real number is not different from that, there is no pattern.

## Part 1: how the open moves (2016 to 2022)

1. How often is the high or the low of the day made in the first 5, 15, 30 or 60 minutes?
2. After a first move of 0.05, 0.1, 0.15 or 0.2 D: does price come back to the open before it goes the same distance further?
3. How often does the day then close on the other side of the open?
4. Once it is back at the open: does it go the same distance to the other side before it returns to the turning point?
5. On the days that really turned, when was the turning point?

## Part 2: when is the manipulation over?

The first move is the side that reaches x first: 0.08, 0.15 or 0.25 D from the open. Then one of these 8 signals, until 11:00:

1. **Right away**, no signal (stop x further)
2. **Back at the open**: a 1-minute close above the open
3. **Half back**: a 1-minute close above half of the move
4. **5-minute break**: a 5-minute close above the high of the 5-minute candle before
5. **VWAP**: a 1-minute close above the VWAP of the day
6. **10 minutes without a new low**, and a close above a quarter of the move
7. **20 minutes without a new low**
8. **Volume**: the low was made with at least 1.5 times the average volume of the day so far, then a close above the high of that minute

Entry at the next minute. Stop one tick under the low of the move, no trade if that is under 0.05 D or over 0.35 D. Three exits: target 1 time or 2 times the stop, or no target. Everything closes at 16:00. Costs: 1 point for every 10,000 points of price.

Each with no condition or one of these 6: with the 4-hour bias, the overnight low was taken, the day opened above yesterday's close, it opened below it, yesterday closed above its open, or a calm pre-market (see [patty-search.md](patty-search.md)).

8 x 3 x 3 x 7 = **504 versions**.

## Rules, so that luck can't win

1. **Learn on 2016 to 2019 only.** Take the 5 best versions with at least 150 trades (most times the margin of error), but only one exit for each combination.
2. **Check these 5 on 2020 to 2022.** One is a candidate if it makes at least 2.33 times the margin of error there. With 5 tries, luck gets past that about 1 time in 20.
3. **Only the best candidate** gets one test on 2023 to 27 September 2026, with the same three limits as in [recent-years.md](recent-years.md).
4. If there is no candidate, those years stay closed.

The years 2016 to 2022 have been used for more than 400 other versions already, so 2020 to 2022 is not completely fresh either. That is why rule 3 is there.

## Results on 2016 to 2022 (run on 2026-12-31, after everything above was written)

100 sets of mixed days were used. "Range" is where 95 of the 100 sets landed.

### Part 1: the open moves almost exactly like the mixed days

| | Real | Mixed days | Range |
|---|---|---|---|
| High or low of the day in the first 15 minutes | 48.9% | 46.4% | 43.3 to 48.6% |
| High or low of the day in the first 30 minutes | 61.4% | 59.6% | 57.0 to 62.2% |
| High or low of the day in the first 60 minutes | 77.4% | 75.4% | 73.2 to 78.1% |
| After a first move of 0.1 D: back at the open before 0.1 D more | 51.4% | 50.4% | 48.2 to 52.9% |
| After a first move of 0.2 D: back at the open before 0.2 D more | 47.8% | 49.9% | 47.7 to 52.8% |
| After a first move of 0.1 D: the day closes on the other side | 40.4% | 42.8% | 40.8 to 45.3% |
| Back at the open after 0.1 D: goes on to the other side | 50.3% | 50.6% | 48.1 to 53.1% |

- **The pattern the user sees is really there: on 77% of the days the high or low of the day is made in the first hour.** But on the mixed days, where the direction means nothing, it is 75%.
- **The first move turns about half of the time.** Back at the open or the same distance further is 51 to 49. No year was far from that (49% to 56%).
- After a first move of 0.1 D the day closed on the other side a little *less* often than on the mixed days. If anything, the first move is slightly more often the real one.
- Of the 16 numbers compared, two are just outside the range. With 16 numbers about one is expected.
- On the days that did turn after 0.1 D, the turning point was before minute 5 on 22% of them, minute 5 to 15 on 27%, 15 to 30 on 14%, 30 to 60 on 17%, and later on 20%. So there is no usual time either.

### Part 2: no signal shows that the manipulation is over

55 of the 504 versions made a profit on 2016 to 2019. The best one had 1.24 times the margin of error. On the mixed days the best one gets 1.72 in the middle, so the real days were worse than luck.

| Best 5 of 2016 to 2019 | 2016 to 2019 | 2020 to 2022 (2.33 needed) |
|---|---|---|
| 5-minute break, 0.15 D, target 2x, opened below yesterday's close | +1.24 | +0.50 |
| VWAP, 0.15 D, target 1x, opened below yesterday's close | +1.05 | +1.26 |
| 5-minute break, 0.15 D, target 2x, overnight low taken | +0.95 | +1.02 |
| 20 minutes without a new low, 0.15 D, target 2x, opened below yesterday's close | +0.92 | -0.72 |
| Right away, 0.15 D, target 2x, opened below yesterday's close | +0.89 | -0.75 |

(The table is written for a buy after a move down. The mirror counts as the same version.)

**No candidate, so 2023 to 2026 stays closed.** Without a condition, all 8 signals lost after costs, and all of them were inside what the mixed days give. VWAP came closest to zero (-0.0019 D).

### The user's own trades

The user lost trades because "I did not know when manipulation was over and it would still go up". In both rounds of [manual-backtest.md](manual-backtest.md) 31 trades were full losses. On 9 of them price still reached the target later that day. By chance alone it would be 11 or 12. So these trades weren't right but too early, they were ordinary losses.
