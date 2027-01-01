# Start here. README.md explains every command.
import json
import os
import sys
from collections import Counter
from pathlib import Path

from nq import coins, confluence, fetch, first, ict, lucid, luck, open_study, paper, parts, patty, prices, recent, report, search, settings as S, strategy, ties
from nq.madeup import random_days

VERSIONS = [(kind, exits) for exits in S.EXITS for kind in S.KINDS]
CHOICE, FINAL = S.RESULTS / "choice.json", S.RESULTS / "final.json"


def test(days, rolls, versions, scale):
    setups, skipped, results = {}, Counter(), {v: [] for v in versions}
    for i in range(len(days)):
        setup, why = strategy.prepare(days, i, rolls, scale)
        if setup is None:
            skipped[why[0].upper() + why[1:]] += 1
            continue
        setups[setup.day.name] = setup
        found = False
        for version in versions:
            trades = strategy.trade_day(setup, *version)
            results[version] += trades
            found = found or bool(trades)
        skipped["Traded" if found else "Bias and key level, but no entry"] += 1
    return results, {v: luck.compare(t, setups) for v, t in results.items()}, skipped


def show(name, title, note, days, rolls, versions, group, judge=False, scale=False):
    print(f"Testing {len(days)} days, {days[0].name} to {days[-1].name}...")
    results, lucky, skipped = test(days, rolls, versions, scale)
    S.RESULTS.mkdir(exist_ok=True)
    verdict = report.checks(report.numbers(results[versions[0]]), lucky[versions[0]]) if judge else None
    report.save_page(S.RESULTS / f"{name}.html", title, note, days, results, lucky, skipped, group, verdict)
    report.save_trades(S.RESULTS / f"{name}-trades.csv", results)
    print(f"\n{'Version':<34}{'Trades':>7}{'Win':>6}{'Even':>6}{'R/trade':>9}{'Total R':>9}{'Worst':>8}{'Dollars':>9}{'>times':>8}{'>way':>6}")
    for v, trades in results.items():
        n, l = report.numbers(trades), lucky[v] or {"entry": 0, "way": 0}
        print(f"{report.version_name(v):<34}{n['trades']:>7}{n['win']:>5.0f}%{n['even']:>6}{n['mean']:>+9.3f}{n['total']:>+9.1f}"
              f"{n['worst']:>8.1f}{n['dollars']:>+9,.0f}{l['entry']:>7.0f}%{l['way']:>5.0f}%")
    print("\nDays:", ", ".join(f"{k.lower()} {v}" for k, v in skipped.most_common()))
    print(f"\nReport: {S.RESULTS / (name + '.html')}")
    return results, verdict


def long_prices(period):
    everything = prices.load(S.LONG_PRICES, last=period[1])
    days = [d for d in everything if d.name >= period[0]]
    if len(days) < 200:
        raise prices.PriceProblem(f"There are only {len(days)} days of prices from {period[0]} to {period[1]}.")
    return days, prices.find_rolls(days, S.LONG_PRICES)


def main(arguments):
    command = arguments[0] if arguments else ""
    if command == "trial":
        days = prices.load(S.JOURNAL_PRICES, paper.START)  # The journal also has January to March 2026, for the backtest by hand
        show("trial", "Trial on 3 months of real NQ prices",
             "This is far too little to judge the strategy. It checks that the program works on real prices and sees the setups you see.",
             days, prices.find_rolls(days), VERSIONS, 7)
    elif command == "demo":
        show("demo", "Made-up random prices", "These prices are random, so there is nothing to find. Any profit or loss here is luck and costs.",
             random_days(400), set(), VERSIONS, 4)
    elif command == "import" and len(arguments) == 2:
        count, days, bad = prices.import_csv(Path(arguments[1]), S.LONG_PRICES)
        print(f"Saved {count:,} candles on {days:,} days. {bad:,} lines could not be used.")
    elif command == "practice":
        if FINAL.exists():
            raise prices.PriceProblem("The final test is already done, so the choice can't change anymore.")
        days, rolls = long_prices(S.PRACTICE)
        results, _ = show("practice", "Practice years", "Used to compare the nine versions and pick one. The locked years were not looked at.",
                          days, rolls, VERSIONS, 4, scale=True)
        enough = [v for v in VERSIONS if len(results[v]) >= 100]
        if enough:
            best = max(enough, key=lambda v: report.numbers(results[v])["mean"])
            CHOICE.write_text(json.dumps(best), "utf-8")
            print(f"Picked for the final test (most R per trade): {report.version_name(best)}")
        else:
            CHOICE.unlink(missing_ok=True)
            print("No version has 100 trades, so nothing was picked.")
    elif command == "parts":
        long_prices(S.PRACTICE)  # Stops here if the prices are missing
        parts.show(parts.run(), S.RESULTS / "parts.csv")
    elif command == "paper":
        paper.run()
    elif command == "key":
        fetch.save_key()
    elif command == "update":
        try:
            for line in fetch.download_all():
                print(line)
            print("There are no more new full days.")
        except prices.PriceProblem as problem:  # The list is still brought up to date with the prices that are there
            print(problem)
        paper.run()
    elif command == "search":
        long_prices(S.PRACTICE)
        search.show(search.run(), S.RESULTS / "search.csv")
    elif command == "lucid":
        long_prices(S.PRACTICE)
        lucid.show(*lucid.run(), S.RESULTS / "lucid.csv")
    elif command == "confluence":
        long_prices(S.PRACTICE)
        confluence.show(*confluence.run(), S.RESULTS / "confluence.csv")
    elif command == "ict":
        long_prices(S.PRACTICE)
        ict.show(ict.run(), S.RESULTS / "ict.csv")
    elif command == "patty":
        long_prices(S.PRACTICE)
        patty.show(*patty.run(), S.RESULTS / "patty.csv")
    elif command == "first":
        long_prices(S.PRACTICE)
        first.show(*first.run(), S.RESULTS / "first.csv")
    elif command == "open":
        long_prices(S.PRACTICE)
        found = open_study.run()
        open_study.show_facts(*found)
        open_study.show_versions(*found, S.RESULTS / "open-study.csv")
    elif command == "coins":
        long_prices(S.PRACTICE)
        coins.show(coins.run(), S.RESULTS / "coins.csv")
    elif command == "ties":
        long_prices(S.PRACTICE)
        ties.show(ties.run(), S.RESULTS / "ties.csv")
        if "NQ_YEARS" not in os.environ:  # The same on 2023 to 2026, into results/recent
            recent.one_test("ties")
    elif command == "record":
        long_prices(S.LOCKED)
        recent.record()
    elif command == "recent":
        done = S.RESULTS / "recent.json"
        if done.exists():
            raise prices.PriceProblem("This test can only be done once, and it is already done. See recent-years.md and results/recent.json.")
        if arguments[1:] != ["yes"]:
            print("This tests the opening gap and the opening range on the recent years. You can do it only once.\nTo go on: py run.py recent yes")
            return
        found = recent.official(*S.LOCKED, "2022-12-01")
        done.write_text(json.dumps([{"strategy": name, **n, "list": [t.__dict__ for t in trades]} for name, trades, n in found], indent=1), "utf-8")
        for name, _, n in found:
            print(f"\n{name}: {n['answer'].upper()}")
            for key in ("trades", "winners", "mean", "times", "control", "worst", "years", "passes_evaluation", "reaches_payout", "passed"):
                print(f"  {key}: {n[key]}")
    elif command == "search-final":
        done = S.RESULTS / "search-final.json"
        if done.exists():
            raise prices.PriceProblem("The final test can only be done once, and it is already done. See results/search-final.json.")
        if arguments[1:] != ["yes"]:
            print("This tests strategy 19 on the locked years. You can do it only once.\nTo go on: py run.py search-final yes")
            return
        trades, n = search.final(18)
        done.write_text(json.dumps({"strategy": 19, **n, "list": [t.__dict__ for t in trades]}, indent=1), "utf-8")
        print({k: v for k, v in n.items() if k not in ("rules", "early", "late")})
    elif command == "final":
        if FINAL.exists():
            raise prices.PriceProblem("The final test can only be done once, and it is already done. See results/final.html.")
        if not CHOICE.exists():
            raise prices.PriceProblem("Run the practice years first: py run.py practice")
        days, rolls = long_prices(S.LOCKED)
        version = tuple(json.loads(CHOICE.read_text("utf-8")))
        if arguments[1:] != ["yes"]:
            print(f"This tests {report.version_name(version)} on the locked years. You can do it only once.\nTo go on: py run.py final yes")
            return
        _, verdict = show("final", "Final test on the locked years", "The version was picked on the practice years only. This test is done once.",
                          days, rolls, [version], 4, judge=True, scale=True)
        FINAL.write_text(json.dumps({"version": version, "passed": all(ok for _, ok, _ in verdict)}), "utf-8")
        for name, ok, value in verdict:
            print(f"{'yes' if ok else 'NO':>4}  {name}: {value}")
    else:
        print("py run.py update             download new prices with the free Databento credit, then paper trading\n"
              "py run.py key                save your Databento key\n"
              "py run.py paper              paper trading of two 9:30 strategies, see paper-rules.md\n"
              "py run.py trial              3 months of real prices from your trading journal\n"
              "py run.py demo               made-up random prices\n"
              "py run.py import FILE.csv    add years of NQ prices\n"
              "py run.py practice           compare the nine versions on 2016 to 2022\n"
              "py run.py parts              change one part at a time on 2016 to 2022, see parts-test.md\n"
              "py run.py search             test the 22 strategies of new-strategies.md on 2016 to 2022\n"
              "py run.py lucid              look for a 9:30 strategy that fits a Lucid Flex 25K, see lucid-search.md\n"
              "py run.py confluence         test liquidity sweeps with confluences, see confluence-search.md\n"
              "py run.py ict                test the ICT 2022 model, see ict-2022.md\n"
              "py run.py patty              test the patty swing, see patty-search.md\n"
              "py run.py first              the first candle with 1:1, see first-candle.md\n"
              "py run.py open               how the market moves at 9:30, see open-study.md\n"
              "py run.py coins              how many versions pass on coin flip days, see coin-flips.md\n"
              "py run.py ties               the failures again with unclear minutes in their favour, see tie-check.md\n"
              "py run.py recent             the one test of both paper strategies on 2023 to 2026, see recent-years.md\n"
              "py run.py record             every version on 2023 to 2026, for the record, see recent-years.md\n"
              "py run.py final              test the picked version on the locked years, once")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (prices.PriceProblem, FileNotFoundError) as problem:
        print(problem)
        sys.exit(1)
