# Which parts of the strategy help?

Written on 2026-12-31, **before** any of these tests was run. Only 2016 to 2022 is used. The locked years (2023 to 27 September 2026) stay closed.

The starting point is A + B with your exits, exactly as in `strategy-rules.md`. Each test changes **one** thing and keeps the rest.

| # | Test | Question |
|---|---|---|
| 1 | Without the 1-hour check | Does the 1-hour chart help? |
| 2 | Against the bias (sell when it says buy) | Does the 4-hour bias know the direction? If it does, this must be clearly worse |
| 3 | Without key levels | Do key levels help? No level is needed, and none can be hit or broken |
| 4 | Gaps of any size | Does your "no small gaps" rule help? |
| 5 | Only gaps of 20% of the move or more | Are bigger gaps better? |
| 6 | Only the 5-minute chart | Is the larger chart better? |
| 7 | Only the 1-minute chart | Is the smaller chart better? |
| 8 | No gap: buy with the bias at 10:00 | Does the inverse gap add anything to simply following the bias? |
| 9 | Never move the stop to break-even | Does the break-even move help? |
| 10 | No target: hold until 15:55 | Does the $500 target cut winners too early? |
| 11 | Stop, target and break-even twice as far | Is the stop too tight for the noise and the costs? |
| 12 | Entries only until 10:00 | Is the first half hour better? |
| 13 | Entries only after 10:00 | Is the later part better? |

## How they are judged

A change is only a **candidate** if all of these are true, after costs:

1. At least 100 trades.
2. It makes money per trade, by at least 2 times the margin of error.
3. It makes money in both halves: 2016 to 2019, and 2020 to 2022.

With 13 tests, the best one looks better than it is, because luck helps the winner. So a candidate is not proof. It only earns the one test on the locked years.

If there is no candidate, the locked years stay closed. Combining the parts that happened to look best is not allowed as a way around this: that would be fitting the rules to the past.

## Result (run on 2026-12-31, after the list above was written)

R per trade after costs. Your strategy itself: -0.126 over 382 trades.

| # | Test | Trades | R per trade | Margin of error | Without costs | Candidate |
|---|---|---|---|---|---|---|
| 1 | Without the 1-hour check | 598 | -0.109 | 0.051 | -0.018 | no |
| 2 | Against the bias | 186 | -0.295 | 0.084 | -0.216 | no |
| 3 | Without key levels | 544 | -0.071 | 0.054 | +0.028 | no |
| 4 | Gaps of any size | 489 | -0.068 | 0.058 | +0.029 | no |
| 5 | Only gaps of 20% or more | 186 | -0.034 | 0.094 | +0.062 | no |
| 6 | Only the 5-minute chart | 110 | -0.120 | 0.120 | -0.024 | no |
| 7 | Only the 1-minute chart | 490 | +0.004 | 0.058 | +0.097 | no |
| 8 | No gap, enter at 10:00 | 953 | -0.045 | 0.041 | +0.037 | no |
| 9 | No break-even move | 381 | -0.141 | 0.070 | -0.057 | no |
| 10 | No target, hold to 15:55 | 385 | -0.075 | 0.099 | +0.073 | no |
| 11 | All distances twice as far | 354 | +0.027 | 0.064 | +0.079 | no |
| 12 | Entries until 10:00 | 255 | -0.115 | 0.078 | -0.004 | no |
| 13 | Entries after 10:00 | 144 | -0.073 | 0.107 | +0.016 | no |

**There is no candidate, so the locked years stay closed.** The same 13 tests on made-up random prices came out at about zero without costs, so the program does not invent profits.
