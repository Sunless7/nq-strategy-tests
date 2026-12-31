# NQ strategy: rules and test plan

Status: **approved on 2026-12-31 and built.** See README.md for how to run it.
Date: 2026-12-31

Rules marked **(my call)** are numbers or details I chose because a program needs an exact answer. Change any of them.

## 1. Goal

Find out whether your way of trading NQ makes money after costs, before any real money is used.

- **In this step:** a program that replays years of past NQ prices and reports how these rules did.
- **Not in this step:** live trading, a broker connection, or other markets.
- **What would make it a failure:** a nice-looking result that only works on the past prices it was tuned on.

## 2. The rules

Written for a **buy**. A sell is the exact mirror. All times are New York time. Only finished candles are used, so the program never sees the future.

### What counts as a gap (FVG)

Three candles in a row where the first candle's high is below the third candle's low. The space between is a bullish gap. The mirror is a bearish gap.

- Very small gaps are ignored: a gap must be at least 10% of the average size of the last 14 candles on that chart. **(my call)**
- A gap is **held** when price enters it and the candle closes back out on the gap's own side.
- A gap is **broken** (reversed) when a candle closes beyond its far edge.

### Step 1: 4-hour bias

Look at the last 30 four-hour candles **(my call)** and find the most recent signal:

- Bullish gap held, or bearish gap broken = **bullish**
- Bearish gap held, or bullish gap broken = **bearish**
- No signal, or both on the same candle = **no trades today**

### Step 2: 1-hour check

Same reading on the last 24 one-hour candles **(my call)**. If it points against the 4-hour bias, no trades today. If it agrees or shows nothing, continue.

Steps 1 and 2 are decided at 9:30 and stay fixed for the day. **(my call)**

### Step 3: key level

At 9:30, mark the nearest bullish gap below price on the 1-hour chart (last 5 days) and on the 15-minute chart (last 2 days). A gap counts only if price has not touched it since it formed. **(my call)**

Bullish market = bullish gap as key level. Bearish market = bearish gap as key level. **(confirmed by you)**

### Step 4: entry, 9:30 to 11:00

**Entry A: the key level is hit**

1. Price touches a key level.
2. Take the move down since 9:30: from its highest price to its lowest.
3. Inside that move, find the bearish gap to watch (see "Which gap" below).
4. Buy when a candle on that same chart closes above the gap.
5. If a 5-minute candle closes below the key level first, that level is dead: stay out, even if price reverses later. **(confirmed by you)**

```
 high \
       \   [bearish gap]  <-- 4. candle closes above this = BUY
        \      /
         \    /
 ====key level====        <-- 1. price touches this
           \/  low        <-- stop goes just under here
```

**Entry B: the key level is not hit (the usual case)**

1. The bias is bullish and there is a key level below the price. After 9:30 the market makes a leg down towards it, but does not reach it.
2. The leg ends at the lowest price since 9:30. It starts at the highest price between 9:30 and that low. If price makes a new low, the leg grows.
3. Inside that leg, find the bearish gap to watch (see "Which gap" below).
4. Buy when a candle on that same chart closes above the gap. The gap is now a bullish inverse gap (IFVG).

```
 9:30 open
        \            /      <-- candle closes above the gap = BUY
         \          /
   [bearish gap]   /
           \      /
            \    /
             \  /
              \/ low        <-- stop goes just under here

 ====key level====          (never touched)
```

Entry B is only taken in the direction of the bias. **(confirmed by you)**

Once a key level is touched, only entry A is allowed for the rest of that day. **(my call)**

**Which gap (for both entries)**

- Only gaps made by the move after 9:30 count: the gap's middle candle started at 9:30 or later.
- **Small gaps don't count.** A gap must cover at least 10% of the whole move. In a move of 150 points that is 15 points. **(your rule; the 10% is my call, and you confirmed that a gap of about 15 points is big enough)**
- **The larger chart has priority:** 5-minute first, then 3-minute, then 1-minute. A small gap on a larger chart does not count, so it can't push away a big one on a smaller chart.
- If that chart has several, use the biggest one. **(my call)**

### Step 5: stop and target

- **Stop, entry A:** one tick under the lowest price since the touch.
- **Stop, entry B:** one tick beyond the end of the leg: above its high for a sell, under its low for a buy. **(my call)**
- **Target:** tested at 1x and at 2x the stop distance.

**Your exits (how you traded on your funded account, 2 MNQ):**

- Stop $250 = 62.5 points from the entry, wherever the swing is.
- Target $500 = 125 points.
- Once the profit reaches $300 = 75 points, the stop moves to the entry price. It works from the next minute on.
- A trade that is stopped at break-even counts as neither a win nor a loss for the daily limit. **(my call)**
- NQ was near 4,500 in 2016 and near 30,000 in 2026, so 62.5 points was a huge move back then. On the years before the trial these distances shrink with the price: they are 62.5, 125 and 75 points at 30,000, and half of that at 15,000. **(my call)**

**For all versions:**

- With a stop at the swing, **skip the trade** if the stop is wider than 0.5% of price (about 125 points when NQ is at 25,000) or tighter than 0.05%. **(my call)**
- The stop never moves, except for the break-even move in your exits.
- Anything still open at 15:55 is closed.

### Step 6: limits

- One trade open at a time.
- Finished for the day after **one win or two losses**. A trade closed at 15:55 counts as a win or a loss by its result after costs.
- A second trade needs a new signal: the same small gap can't trigger twice. **(my call)**
- Days when the market closes early are skipped. **(my call)**

## 3. Left out for now

Each of these can be added later and tested alone, to see whether it really helps:

- NQ/ES divergence
- The 9:30 opening price as a filter
- Change in state of delivery, and rejection blocks
- Gaps that were already used once
- Only trading when the next high or low is far enough away
- Avoiding news days

## 4. How it is tested

**Prices.** 1-minute NQ history, 2016 to 2026 if the cost is acceptable. When the futures contract switches to the next one, old gaps and levels are thrown away, because the price jump there is not real.

**Costs (my estimates, to be replaced with your broker's real ones).** Micro contract (MNQ): $1.50 in fees per contract for each completed trade, 1 tick lost on entry, 2 ticks lost when a stop is hit.

**Cautious fills.** Entry is at the next minute's opening price. If one minute touches both stop and target, it counts as a loss.

**Nine versions:** A only, B only, and A+B, each with your exits, a 1x target and a 2x target.

**Two groups of years:**

| Years | Used for |
|---|---|
| 2016 to 2022 | Comparing the nine versions and picking one |
| 2023 to 27 September 2026 | Locked. Used once, on the version that was picked |

**Trial.** The 3 months in your trading journal (28 September to 29 December 2026) are used to check that the program works on real prices. That is why the locked years stop before them.

**Compared with luck,** 1,000 random runs each:

- Same bias, stops and targets, but random entry times: shows whether the **entry** helps.
- Same entry times, but random direction: shows whether the **bias** helps.

**It passes only if, on the locked years, all of these are true (my call):**

1. It makes money on average per trade, after costs.
2. It beats at least 95% of the random runs, in both comparisons.
3. It has at least 100 trades.
4. It still makes money without its five best trades.

If it fails, the report says so. The rules are not adjusted and re-tested on the locked years.

## 5. What you will get

- **A report:** trades, win rate, average result, worst losing stretch, and results by year for each version.
- **A list of every trade** with the reason it was taken.
- **Charts of 20 sample trades,** so you can check that the program sees the same setups you would.

## 6. Ways considered

| Way | Good | Bad |
|---|---|---|
| **Python backtester (you picked this)** | Tests many years; can later grow into the bot | Needs price data; more to build |
| TradingView script | Trades appear on your chart quickly | Far too little 1-minute history |

## 7. Needed from you

Years of 1-minute NQ prices. README.md says what to select at Databento. You create the account yourself, and check the price it shows before ordering. You then put the downloaded file in this folder, so the program never needs your password or key.

## 8. After this

Only if it passes: practice trading with live prices and fake money, then a decision about real money. Live trading stays off unless you turn it on yourself.

## Result of the practice test (2016 to 2022, run on 2026-12-31)

All nine versions lost money after costs. A+B with your exits: 382 trades, -0.126 R per trade, -48.1 R in total. Without any costs it made -0.021 R per trade, which is the same as zero. The locked years have not been tested.
