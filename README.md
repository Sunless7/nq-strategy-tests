# I tested more than 950 versions of day trading strategies on NQ. None held up.

I wanted a strategy for the 9:30 New York open that could pass a funded account. So I tested the popular ideas on almost 11 years of 1-minute Nasdaq futures (NQ) prices: fair value gaps, liquidity sweeps, order blocks, breakers, opening ranges, and setups from YouTube videos. I also traded my own strategy by hand for 52 trades.

**Short answer: nothing was good enough to put money on.** This is everything that was tested, including all the failures.

## What was tested

"Passed" means it met the rules that were written down before the test. All results are after costs.

| What | Versions | Passed | More |
|---|---|---|---|
| My strategy: 4-hour bias, key level, inverse gap | 9 | 0 | [strategy-rules.md](strategy-rules.md) |
| The same with one part changed at a time | 13 | 0 | [parts-test.md](parts-test.md) |
| Known strategies: noise area, opening range, VWAP, Silver Bullet and more | 22 | 1, then failed its final test | [new-strategies.md](new-strategies.md) |
| 9:30 entries for a Lucid Flex 25K account | 160 | 1, then not proven on newer years | [lucid-search.md](lucid-search.md) |
| Liquidity sweeps with order block, breaker, gap, structure shift, and the opening gap with confluences | 228 | 0 | [confluence-search.md](confluence-search.md) |
| "Patty swing" from a video with a 94% win rate | 16 | 0 | [patty-search.md](patty-search.md) |
| The ICT 2022 model from its video course, with stricter rules | 36 | 0 | [ict-2022.md](ict-2022.md) |
| Opening range from another video, with wider targets | 2 | only looked at, no rules | [confluence-search.md](confluence-search.md) |
| First candle after the open, 1:1 | 6 | 0 | [first-candle.md](first-candle.md) |
| "Manipulation, then distribution": when is it over? | 504 | 0 | [open-study.md](open-study.md) |
| My strategy by hand, in a replay | 52 trades | +$16 in total | [manual-backtest.md](manual-backtest.md) |

## The three most useful things I learned

**1. "Manipulation" at the open looks real, but random prices do it too.** On 77% of the days the high or low of the day came in the first hour. That sounds like a pattern. But when a coin decides the direction of every minute, it is still 75%. After the first move, price came back to the open about half of the time, every year.

**2. The best of many versions is mostly luck.** The best of 160 versions reached a payout in 32 of 100 simulated Lucid accounts on 2016 to 2022. On 2023 to 2026, with nothing changed, it was 9 of 100.

**3. A few good months mean little.** By hand I made +$994 in the first round and lost $978 in the second, with the same rules.

## Can pure luck pass these rules?

Rarely. I ran 972 versions on 48 sets of prices where a coin decides the direction of every minute, with the same rules. In 47 sets nothing passed, in one set two versions did. The real prices also gave two.

So those two were probably not only luck, but **neither passed its test on the newer years**. More in [coin-flips.md](coin-flips.md). Thanks to the commenter who suggested it.

Random nights in the real prices pass more often, because they keep the uptrend. For the weak close, which buys and holds overnight, up to 4% of 20,000 random picks of nights passed the first round. This is only for the weak close, not for the other strategies. More in [new-strategies.md](new-strategies.md).

## How the tests try to be fair

- The rules and the limits to pass were written down before each test.
- Ideas were tested on 2016 to 2022. The years 2023 to September 2026 were kept closed for final tests.
- The more versions are tried, the higher the limit, because the best of many looks good by luck.
- Costs are 1 point for every 10,000 points of price per trade. If stop and target are in the same minute, it counts as a stop. Counted as a win instead, still nothing new passes: [tie-check.md](tie-check.md).
- The program was checked on random prices, where it should find nothing, and for looking into the future.

## What to keep in mind

- **Not advice.** I am not a professional. This shows what failed in my tests, not what you should do.
- "Failed" means my exact version failed. A trader who sees more than these rules may do better. I can't test that.
- The table adds up to 996, but 4 versions of the opening gap are in it twice.
- Everything was done in one long day, on 31 December 2026. The same years were used for many ideas, which makes them less fresh each time.
- Only NQ, and only 1-minute candles. Ideas that need seconds, order flow or other markets were not tested.
- I had seen a few of the days before I traded them by hand.
- The Lucid rules were read on Lucid's help pages in December 2026 and can change.

## Everything on the newer years

Every version except the 36 of the ICT 2022 model, which were added later, also ran on 2023 to September 2026, only for the record. The full list, with the good and the bad, is in [results/recent/all.csv](results/recent/all.csv).

- 956 versions traded in both periods. 162 of them made a profit on 2016 to 2022, and only 59 of those still did on 2023 to 2026.
- The best sweep version of the newer years was one of the worst in the years before. That is what luck looks like.
- **What held up best were simple ideas**: buying after a weak close and holding overnight, the "noise area", and the opening range with a wide stop. They made a profit in both periods, but not enough to pass. They don't fit an account with a $1,000 loss limit either: the first one holds overnight, and the bad stretches of the others are too big. More in [recent-years.md](recent-years.md).

## Contract size: MNQ, not NQ

There are two kinds of failure here. Most ideas showed no edge. A few made money in both periods, but don't fit a small account.

A smaller contract doesn't solve the second kind, because **the account tests already use MNQ**, the smallest NQ contract. Most of them use 1 MNQ. Costs are about 3 points, or $6, per round trip at today's price.

Worst losing stretch with 1 MNQ, as big as it would be today (a normal day's range is about $1,106):

| | 2016 to 2022 | 2023 to 2026 |
|---|---|---|
| Weak close, overnight | $9,800 | $10,200 |
| Noise area | $10,000 | $7,300 |
| Noise area, buy only | $5,100 | $4,700 |
| 5-minute opening range | $8,000 | $8,300 |

The opening range with a wide stop (0.1 of a normal day's range, no target) reached a payout in about 6 of 100 simulated accounts on 2016 to 2022, and in 2 of 100 on 2023 to 2026, also with 1 MNQ.

This only answers the question of size. Whether these ideas have a real edge can only be shown on new prices.

## Run it yourself

Needs only Python 3, nothing to install. It can't place orders and never connects to a broker.

**Prices are not included**, because they belong to the company that sells them. I used Databento:

1. Dataset **GLBX.MDP3** (CME Globex), product **NQ** futures, all contracts, schema **OHLCV-1m**.
2. Dates **2016-01-01 to 2026-09-27**, as **CSV**, prices as **decimals**, times as **ISO 8601**, with the **symbol** added.
3. **Look at the price it shows before you order.**
4. `py run.py import FILE.csv`

| Command | What it does |
|---|---|
| `py run.py demo` | My strategy on made-up random prices. Works without buying prices |
| `py run.py practice` | The nine versions of my strategy on 2016 to 2022 |
| `py run.py parts` | One part changed at a time |
| `py run.py search` | The 22 known strategies |
| `py run.py lucid` | The 160 versions for a Lucid account |
| `py run.py confluence` | Liquidity sweeps with confluences |
| `py run.py ict` | The ICT 2022 model |
| `py run.py patty` | The patty swing |
| `py run.py first` | The first candle |
| `py run.py open` | The study of the 9:30 open |
| `py run.py coins` | How many versions pass on coin flip days. Takes about half an hour |
| `py run.py ties` | The same tests with unclear minutes counted in their favour |
| `py run.py recent` | The one test of two strategies on 2023 to 2026. Already done |
| `py run.py record` | Every version on 2023 to 2026, for the record |
| `py run.py search-final` | The one test of the weak close. Already done |
| `py run.py final` | The same for my own strategy. Never used, because it failed before |
| `py run.py paper` | Follows two strategies with fake money. See [paper-rules.md](paper-rules.md) |
| `py run.py trial` | My strategy on the prices in my [trading journal](https://github.com/Sunless7/Trading-Journal). Its folder is set in `nq/settings.py` |
| `py run.py key` and `update` | Download new prices with your own Databento key. The key stays on your computer. This was only tested without a real key |

Every number is in `nq/settings.py` and `nq/ideas.py`. Run the tests with `py -m unittest`.

## How it was built

The ideas and the trades by hand are mine. The code, the tests and the documents were made by AI (Claude). In the documents, "I" is Claude and "the user" is me.

## License

Free to use, change and share under the [MIT License](LICENSE).
