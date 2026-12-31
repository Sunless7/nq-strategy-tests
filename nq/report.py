# Turns the results into numbers, a CSV file with every trade, and a page you can open in your browser.
import csv
from datetime import timedelta
from html import escape

from . import settings as S
from .candles import build
from .prices import EPOCH

NAMES = {"A": "A: level hit", "B": "B: level not hit", "AB": "A + B"}


def clock(seconds):
    return f"{EPOCH + timedelta(seconds=seconds):%H:%M}"


def version_name(version):
    return f"{NAMES[version[0]]}, " + ("your exits" if version[1] == "you" else f"target {version[1]}x")


def numbers(trades):
    if not trades:
        return {"trades": 0, "win": 0, "even": 0, "mean": 0, "total": 0, "worst": 0, "streak": 0, "dollars": 0, "without_best": 0}
    total = peak = worst = streak = longest = 0
    for t in trades:
        total += t.r
        peak = max(peak, total)
        worst = min(worst, total - peak)
        streak = 0 if t.points > 0 else streak + (t.reason != "Break-even")
        longest = max(longest, streak)
    return {"trades": len(trades), "win": 100 * sum(t.points > 0 for t in trades) / len(trades),
            "even": sum(t.reason == "Break-even" for t in trades), "mean": total / len(trades), "total": total, "worst": worst, "streak": longest,
            "dollars": sum(t.points for t in trades) * S.POINT * S.CONTRACTS, "without_best": sum(sorted(t.r for t in trades)[:-5])}


def checks(stats, luck):  # The four conditions from strategy-rules.md
    return [("Makes money per trade, after costs", stats["mean"] > 0, f"{stats['mean']:+.3f} R per trade"),
            ("Beats 95% of random entry times", bool(luck) and luck["entry"] >= 95, f"beats {luck['entry']:.0f}%" if luck else "no trades"),
            ("Beats 95% of random directions", bool(luck) and luck["way"] >= 95, f"beats {luck['way']:.0f}%" if luck else "no trades"),
            ("At least 100 trades", stats["trades"] >= 100, f"{stats['trades']} trades"),
            ("Still makes money without its 5 best trades", stats["without_best"] > 0, f"{stats['without_best']:+.1f} R")]


def save_trades(path, results):
    with open(path, "w", encoding="utf-8", newline="") as file:
        rows = csv.writer(file)
        rows.writerow(["version", "date", "side", "entry type", "gap chart (min)", "gap low", "gap high", "key level low",
                       "key level high", "leg start", "leg end", "signal", "entry time", "entry", "stop", "target",
                       "exit time", "exit", "why closed", "points after fees", "R"])
        for version, trades in results.items():
            for t in trades:
                rows.writerow([version_name(version), t.date, "Buy" if t.way == 1 else "Sell", t.kind, t.chart, *t.gap[:2],
                               *t.level, clock(t.leg[0]), clock(t.leg[2]), clock(t.signal), clock(t.opened), t.entry, t.stop,
                               t.target, clock(t.closed), t.exit, t.reason, round(t.points, 2), round(t.r, 3)])


def chart(trade, day):  # One trade as candles, on the chart its gap was found on
    minutes = trade.chart
    first = min(trade.leg[0], trade.gap[2]) - 8 * minutes * 60
    last = min(max(trade.closed, trade.signal) + 6 * minutes * 60, first + 200 * minutes * 60)
    candles = [c for c in build(day.bars, minutes) if first <= c[0] <= last]
    marks = [trade.entry, trade.stop, trade.target, *trade.gap[:2]]
    top, bottom = max([c[2] for c in candles] + marks), min([c[3] for c in candles] + marks)
    room = (top - bottom) * .04
    top, bottom = top + room, bottom - room
    W, H, right = 640, 300, 110
    step = (W - right) / len(candles)

    def x(t):
        return max(0, min(W - right, (t - candles[0][0]) / (minutes * 60) * step))

    def y(price):
        return 10 + (top - price) / (top - bottom) * (H - 34)

    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Candles of the trade on {trade.date}">']
    a, b = trade.gap[1], trade.gap[0]
    out.append(f'<rect class="gap" x="{x(trade.gap[2] - minutes * 60):.1f}" y="{y(a):.1f}" '
               f'width="{x(trade.signal) - x(trade.gap[2] - minutes * 60):.1f}" height="{max(2, y(b) - y(a)):.1f}"/>')
    if bottom <= trade.level[1] and trade.level[0] <= top:
        a, b = min(top, trade.level[1]), max(bottom, trade.level[0])
        out.append(f'<rect class="level" x="0" y="{y(a):.1f}" width="{W - right}" height="{max(2, y(b) - y(a)):.1f}"/>')
    if candles[0][0] <= day.open <= candles[-1][0]:
        out.append(f'<line class="open" x1="{x(day.open):.1f}" x2="{x(day.open):.1f}" y1="10" y2="{H - 24}"/>'
                   f'<text x="{x(day.open) + 3:.1f}" y="{H - 28}">9:30</text>')
    for t, o, h, l, c in candles:
        middle, wide = x(t) + step / 2, max(1, step - 2)
        out.append(f'<g class="{"up" if c >= o else "down"}"><title>{clock(t)}  open {o:.2f}  high {h:.2f}  low {l:.2f}  close {c:.2f}</title>'
                   f'<line x1="{middle:.1f}" x2="{middle:.1f}" y1="{y(h):.1f}" y2="{y(l):.1f}"/>'
                   f'<rect x="{middle - wide / 2:.1f}" y="{y(max(o, c)):.1f}" width="{wide:.1f}" height="{max(1, y(min(o, c)) - y(max(o, c))):.1f}"/></g>')
    labels = sorted([("target", trade.target), ("entry", trade.entry), ("stop", trade.stop)], key=lambda m: -m[1])
    place = 0
    for name, price in labels:
        place = max(place + 13, y(price) + 4)
        out.append(f'<line class="{name}" x1="{x(trade.opened):.1f}" x2="{W - right}" y1="{y(price):.1f}" y2="{y(price):.1f}"/>'
                   f'<text x="{W - right + 5}" y="{place:.1f}">{name.capitalize()} {price:,.2f}</text>')
    if trade.closed <= candles[-1][0]:
        out.append(f'<circle class="exit" cx="{x(trade.closed) + step / 2:.1f}" cy="{y(trade.exit):.1f}" r="4"/>')
    out.append(f'<text x="0" y="{H - 6}">{clock(candles[0][0])}</text>'
               f'<text x="{W - right}" y="{H - 6}" text-anchor="end">{clock(candles[-1][0])}</text></svg>')
    side = "Buy" if trade.way == 1 else "Sell"
    return (f'<figure><figcaption><b>{trade.date}: {side}, entry {trade.kind}</b> on the {minutes}-minute chart. '
            f'In at {clock(trade.opened)}, out at {clock(trade.closed)} ({trade.reason.lower()}): <b>{trade.r:+.2f} R</b>. Gap of {trade.gap[1] - trade.gap[0]:g} points, '
            f'{100 * (trade.gap[1] - trade.gap[0]) / abs(trade.leg[1] - trade.leg[3]):.0f}% of the move'
            f'</figcaption>{"".join(out)}</figure>')


STYLE = """
:root{color-scheme:light;--page:#f9f9f9;--card:#fff;--ink:#191919;--soft:#666;--line:#dedede;--gap:#257de0;--level:#f47230;--good:#0aac23;--bad:#dc3c3d}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--page:#0b0b0b;--card:#191919;--ink:#efefef;--soft:#9c9c9c;--line:#383838;--gap:#338ced;--level:#e76624}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1360px;margin:auto;padding:28px 20px 60px}h1{font-size:26px;margin:0 0 4px}h2{font-size:18px;margin:34px 0 8px}
p{max-width:80ch;margin:6px 0}.soft{color:var(--soft)}.note{border-left:4px solid var(--level);background:var(--card);padding:10px 14px;margin:16px 0}
.scroll{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{padding:8px 10px;text-align:right;border-bottom:1px solid var(--line)}
tr:last-child td{border-bottom:0}th{font-weight:600;color:var(--soft)}th:first-child,td:first-child{text-align:left;white-space:nowrap}
.charts{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,560px),1fr));gap:14px}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px}figcaption{margin-bottom:6px}svg{width:100%;display:block}
svg text{font-size:11px;fill:var(--soft)}g line{stroke:var(--ink);stroke-width:1}g rect{stroke:var(--ink);stroke-width:1}
.up rect{fill:var(--card)}.down rect{fill:var(--ink)}.gap{fill:var(--gap);opacity:.35}.level{fill:var(--level);opacity:.3}
.entry,.stop,.target,.open{stroke-width:1.5;stroke:var(--ink);stroke-dasharray:6 4}.open{stroke:var(--line);stroke-width:1}
.stop{stroke:var(--bad)}.target{stroke:var(--good)}.exit{fill:var(--card);stroke:var(--ink);stroke-width:2}
.key{display:flex;flex-wrap:wrap;gap:6px 20px;margin:8px 0 12px}.key i{display:inline-block;width:18px;height:11px;margin-right:6px;vertical-align:-1px;border:1px solid var(--ink)}
.key .g{background:var(--gap);opacity:.5;border:0}.key .l{background:var(--level);opacity:.5;border:0}.key .d{background:var(--ink)}
"""


def table(head, rows):
    return ('<div class="scroll"><table><tr>' + "".join(f"<th>{escape(str(c))}</th>" for c in head) + "</tr>"
            + "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in row) + "</tr>" for row in rows) + "</table></div>")


def save_page(path, title, note, days, results, luck, skipped, group, verdict=None):
    rows = []
    for version, trades in results.items():
        n, l = numbers(trades), luck.get(version)
        rows.append([version_name(version), n["trades"], f"{n['win']:.0f}%", n["even"], f"{n['mean']:+.3f}", f"{n['total']:+.1f}",
                     f"{n['worst']:.1f}", n["streak"], f"{n['dollars']:+,.0f}",
                     f"{l['entry']:.0f}%" if l else "-", f"{l['way']:.0f}%" if l else "-"])
    parts = [f"<h1>{escape(title)}</h1><p class='soft'>{days[0].name} to {days[-1].name}, {len(days)} days with prices</p>",
             f"<p class='note'>{escape(note)}</p>"]
    if verdict:
        passed = all(ok for _, ok, _ in verdict)
        parts.append(f"<h2>Verdict: {'passed' if passed else 'did not pass'}</h2>"
                     + table(["Condition", "Result", ""], [[name, "✓ yes" if ok else "✗ no", value] for name, ok, value in verdict]))
    parts.append("<h2>Results after costs</h2><p>1 R is what you risk on one trade: the distance to the stop. "
                 "+0.10 R per trade means you make a tenth of your risk on average.</p>"
                 + table(["Version", "Trades", "Win rate", "Break-even", "R per trade", "Total R", "Worst drop (R)", "Losses in a row",
                          f"$ with {S.CONTRACTS} MNQ", "Beats random times", "Beats random direction"], rows)
                 + "<p class='soft'>The last two columns: how many of the 1,000 random runs did worse. Around 50% is luck, 95% or more is the goal. "
                 f"R and dollars can disagree: R counts every trade the same, but with always {S.CONTRACTS} MNQ a trade with a wide stop weighs more.</p>")
    groups = sorted({t.date[:group] for trades in results.values() for t in trades})
    parts.append(f"<h2>R by {'year' if group == 4 else 'month'}</h2>" + table(["Version", *groups], [
        [version_name(v)] + [f"{sum(t.r for t in trades if t.date[:group] == g):+.1f} ({sum(t.date[:group] == g for t in trades)})"
                             for g in groups] for v, trades in results.items()]) + "<p class='soft'>Number of trades in brackets.</p>")
    parts.append("<h2>What happened on each day</h2>" + table(["", "Days"], [[k, v] for k, v in skipped.most_common()]))
    main = results.get(("AB", "you")) or max(results.values(), key=len)
    if main:
        by_name = {d.name: d for d in days}
        step = max(1, len(main) / 40)
        sample = [main[int(i * step)] for i in range(min(40, len(main)))]
        parts.append("<h2>Sample trades</h2><p>Check these against your own eye: is this the gap and the entry you would have taken? "
                     "Point at a candle to see its prices.</p><div class='key'><span><i class='g'></i>Gap that got reversed</span>"
                     "<span><i class='l'></i>Key level</span><span><i></i>Candle up</span><span><i class='d'></i>Candle down</span>"
                     "<span>○ Exit</span></div><div class='charts'>" + "".join(chart(t, by_name[t.date]) for t in sample) + "</div>")
    path.write_text(f"<!DOCTYPE html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
                    f"<title>{escape(title)}</title><style>{STYLE}</style><main>{''.join(parts)}</main></html>", "utf-8")
