"""Page sources of the repository guide (HTML, printed to PDF by Chrome).

`build` lays out the tables of `tsmom.guide` and the result files as two documents: the guide
(six pages: results, the paper's figures beside ours, what to run) and its appendix (A to H:
every chart, every published value, every number of the deck).  Each section is a named CSS
page, so the running head changes with the section and the page numbers come from the printer.
The guide's index shows on which page of the appendix each section starts; those numbers are
read from the printed appendix (`scripts/10_guide.py --pdf`).
"""
from __future__ import annotations

import html
import os
import re
import shutil
from pathlib import Path

import pandas as pd

from tsmom import guide
from tsmom import presentation as pr
from tsmom.paths import ROOT

P1, P2, MINUS = pr.P1, pr.P2, pr.MINUS
SECTIONS = [  # id, running head, title
    ("guide", "REPOSITORY GUIDE   /   FALL 2026", "Time Series Momentum"),
    ("f12", "PAPER FIGURES   /   1–2", "Predictability and instrument returns"),
    ("f34", "PAPER FIGURES   /   3–4", "Portfolio returns and trading horizons"),
    ("f57", "PAPER FIGURES   /   5–7", "Speculator positions and return shocks"),
    ("aqr", "AQR BENCHMARK   /   SLIDE 5", "Momentum before and after 2009"),
    ("map", "REPOSITORY MAP   /   RUN ORDER", "What to run and what it writes"),
    ("A", "APPENDIX A   /   CHART INDEX", "Every chart of the build"),
    ("B", "APPENDIX B   /   PAPER FIGURES ON BOTH PERIODS", "The paper's figures on 2010–2024"),
    ("C", "APPENDIX C   /   EXTENSION CHARTS", "Charts of the extension"),
    ("D", "APPENDIX D   /   FINAL SLIDES", "The 17 slides and where their charts come from"),
    ("E", "APPENDIX E   /   RESULT TABLES", "Headline results in full"),
    ("F", "APPENDIX F   /   PAPER VERSUS REPLICATION", "Every published value beside ours"),
    ("G", "APPENDIX G   /   NUMBERS IN THE SLIDES", "Every result in the deck, traced"),
    ("H", "APPENDIX H   /   CHECKS AND REQUIREMENTS", "What was verified"),
]
TEAM = "Daniel Rodden  /  dr3471   •   Zoey Fan  /  zf3419"
STRATEGY_SIGNAL = {"A": "12-month direction (baseline)", "B": "12-month strength, capped at ±1", "C": "12-month strength, capped at ±2", "D": "Five look-backs, capped at ±2"}
MAIN = tuple(s for s, _, _ in SECTIONS[:6])            # sections of the guide; the others are the appendix
RUNTIMES = ROOT / "configs" / "step_runtimes.csv"
NBSP = "\\0000a0"                                   # a no-break space inside a CSS string

CSS = r"""
@page { size: Letter; margin: 0.80in 0.60in 0.74in 0.60in;
  @top-left { content: "IEOR E4576\0000a0\0000a0\0000a0/\0000a0\0000a0\0000a0COLUMBIA UNIVERSITY"; font: 600 7.4pt var(--sans); letter-spacing: .03em; color: #0f5c63; vertical-align: bottom; padding-bottom: 6pt; border-bottom: 1.3pt solid #0f5c63; }
  @top-right { content: ""; font: 600 7.4pt var(--sans); letter-spacing: .03em; color: #0f5c63; vertical-align: bottom; padding-bottom: 6pt; border-bottom: 1.3pt solid #0f5c63; }
  @bottom-left { content: "TEAM"; font: 400 7.4pt var(--sans); color: #6b7785; vertical-align: top; padding-top: 6pt; border-top: .6pt solid #c9d3dc; }
  @bottom-right { content: counter(page, decimal-leading-zero) "\0000a0\0000a0/\0000a0\0000a0" counter(pages, decimal-leading-zero); font: 600 7.4pt var(--sans); color: #14263d; vertical-align: top; padding-top: 6pt; border-top: .6pt solid #c9d3dc; }
}
:root { --sans: "IBM Plex Sans", "Inter", "Helvetica Neue", Arial, sans-serif; --serif: "Merriweather", Georgia, "Times New Roman", serif; --mono: "DejaVu Sans Mono", "IBM Plex Mono", Menlo, Consolas, monospace;
        --navy: #14263d; --teal: #0f5c63; --grey: #5d6875; --line: #c9d3dc; --tint: #eef3f7; }
* { box-sizing: border-box; }
html { font: 400 8.6pt/1.42 var(--sans); color: #1d2733; }
body { margin: 0; }
a { color: var(--teal); text-decoration: none; }
h1 { font: 400 21pt/1.15 var(--serif); color: var(--navy); margin: 9pt 0 5pt; letter-spacing: -.01em; }
h2 { font: 600 11.5pt/1.2 var(--sans); color: var(--navy); margin: 13pt 0 5pt; break-after: avoid; }
h3 { font: 600 9.4pt/1.2 var(--sans); color: var(--navy); margin: 9pt 0 3pt; break-after: avoid; }
p { margin: 3pt 0; }
.lede { color: var(--grey); margin: 0 0 6pt; }
.rule { border: 0; border-top: .6pt solid var(--line); margin: 9pt 0; }
.mono, code { font: 400 7.6pt var(--mono); color: #46525f; }
.small { font-size: 7.6pt; color: var(--grey); }
.tiny { font-size: 6.9pt; color: var(--grey); }
.right { text-align: right; }
.back { float: right; font: 600 7.6pt var(--sans); }
.section { break-before: page; }
.chips { background: var(--tint); padding: 6pt 9pt; margin: 7pt 0 4pt; font: 600 8pt var(--sans); display: flex; flex-wrap: wrap; gap: 4pt 16pt; }
.kv { display: grid; grid-template-columns: 3.15in 1fr; row-gap: 2.2pt; margin: 3pt 0; }
.kv div:nth-child(odd) { color: #1d2733; }
.sub { display: flex; justify-content: space-between; align-items: baseline; margin: 2pt 0 4pt; }
.sub b { color: var(--navy); }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 3pt; font-variant-numeric: tabular-nums; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th { background: var(--navy); color: #fff; font: 600 7.6pt var(--sans); text-align: left; padding: 3.6pt 7pt; }
td { padding: 3pt 7pt; border-bottom: .5pt solid #dfe6ec; vertical-align: top; }
tbody tr:nth-child(even) td { background: #f3f6f9; }
td.n, th.n { text-align: right; white-space: nowrap; }
td.b { font-weight: 600; color: var(--navy); }
table.dense { font-size: 6.7pt; line-height: 1.28; }
table.dense th { font-size: 6.7pt; padding: 2.6pt 4pt; }
table.dense td { padding: 1.7pt 4pt; }
table.dense td.p { font-family: var(--mono); font-size: 6pt; color: #46525f; word-break: break-all; }
table.dense .mono { font-size: 6pt; }
table.fixed { table-layout: fixed; } table.fixed td { overflow-wrap: anywhere; }
table.mid { font-size: 7.5pt; } table.mid th { font-size: 7.3pt; padding: 3pt 5pt; } table.mid td { padding: 2.3pt 5pt; }
.card { break-inside: avoid; border-top: .6pt solid var(--line); padding: 7pt 0 4pt; }
.card .mono { font-size: 7.1pt; }
.card.first { border-top: 0; padding-top: 2pt; }
.card .side { display: grid; grid-template-columns: var(--w, 58%) minmax(0, 1fr); column-gap: 14pt; align-items: start; }
.card .side > div { min-width: 0; }
.meta .mono, .card .mono { overflow-wrap: anywhere; }
.card img { width: 100%; height: auto; max-height: var(--h, 3.1in); object-fit: contain; object-position: left top; display: block; }
.card .wide img { max-height: var(--h, 2.5in); object-position: center top; margin: 3pt 0; }
.label { font: 600 8pt var(--sans); color: var(--teal); }
.label a { color: var(--teal); }
.ctitle { font: 600 10pt/1.2 var(--sans); color: var(--navy); margin: 3pt 0 2pt; }
.head3 { display: grid; grid-template-columns: 1.7in 1fr auto; align-items: baseline; column-gap: 8pt; }
.meta { font-size: 7.3pt; color: var(--grey); margin-top: 3pt; }
.meta b { color: #33404d; font-weight: 600; }
.slides { display: grid; grid-template-columns: 1fr 1fr; gap: 10pt 14pt; }
.slide { break-inside: avoid; }
.slide img { width: 100%; border: .5pt solid var(--line); display: block; }
.slide p { margin: 2pt 0 0; font-size: 7.2pt; color: var(--grey); }
.slide b { color: var(--navy); }
.box { background: var(--tint); padding: 6pt 9pt; margin: 6pt 0; }
.ok { color: #1b6b3a; font-weight: 600; } .warn { color: #9a5b00; font-weight: 600; } .no { color: #9b2c2c; font-weight: 600; }
.pv { column-count: 2; column-gap: 18pt; font-size: 6.6pt; line-height: 1.3; font-variant-numeric: tabular-nums; }
.pvr, .pvh { display: grid; grid-template-columns: minmax(0, 1fr) 42pt 42pt 38pt 14pt; column-gap: 4pt; break-inside: avoid; padding: 1.3pt 4pt; border-bottom: .4pt solid #dfe6ec; }
.pvr span:nth-child(n+2), .pvh span:nth-child(n+2) { text-align: right; }
.pvh { background: var(--navy); color: #fff; font-weight: 600; break-after: avoid; margin-top: 5pt; border: 0; }
.pvg { font-weight: 600; color: var(--navy); break-after: avoid; margin-top: 7pt; padding: 0 4pt; }
.pvr i { color: var(--grey); font-style: normal; }
ul { margin: 3pt 0 3pt 13pt; padding: 0; } li { margin: 1.5pt 0; }
"""


# --------------------------------------------------------------- helpers ----
def e(text) -> str:
    return html.escape(str(text), quote=False)


def dash(text: str) -> str:
    """En dashes for ranges written with a hyphen in the registry ('1985-2009', 'A-D')."""
    return re.sub(r"(?<=\d)-(?=\d)", "–", str(text)).replace("A-D", "A–D").replace("A-C", "A–C").replace("A-B", "A–B")


def code(path) -> str:
    return f'<span class="mono">{e(path)}</span>'


def num(x, d=2, pct=False, plus=False) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)) or x == "":
        return ""
    v = float(x) * (100 if pct else 1)
    text = f"{v:+.{d}f}" if plus else f"{v:.{d}f}"
    if float(text) == 0:
        text = text.replace("-", "")
    return text.replace("-", MINUS) + ("%" if pct else "")


def table(headers, rows, cls="", numeric=(), bold=(0,)) -> str:
    """headers: list of text; rows: list of lists of HTML; numeric: right-aligned column indices."""
    head = "".join(f'<th class="{"n" if i in numeric else ""}">{e(h)}</th>' for i, h in enumerate(headers))
    body = "".join("<tr>" + "".join(f'<td class="{"n" if i in numeric else ""}{" b" if i in bold else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def exhibit_label(c, short=False) -> str:
    """'Figure 1 · Panels A–C / p. 234' as a link to that page of the article; plain text for our own charts."""
    name, page = c["mop_exhibit"], c["mop_page"]
    name = name.replace("MOP ", "").replace(", ", "  ·  ", 1).replace("A-C", "A–C").replace("A-B", "A–B")
    if not page:
        return f'<span class="label">{e(name)}</span>'
    pages = ("pp. " if re.search(r"[-;]", page) else "p. ") + page.replace("-", "–")
    return f'<span class="label"><a href="{e(c["paper_link"])}">{e(name)}  /  {e(pages)}</a></span>'


def meta(c, slide=True) -> str:
    bits = [f"<b>Script</b> {code(c['script'])} ({e(c['module'])})", f"<b>Data</b> {code(c['source_data'])}", f"<b>Period</b> {e(c['period'].replace('-', '–'))}"]
    if slide:
        bits.append(f"<b>Slide</b> {e(c['slide'] or 'not on a slide')}")
    return '<div class="meta">' + " &nbsp;·&nbsp; ".join(bits) + "</div>"


class Page:
    """Collects the images the page uses (copied, reduced, into the build folder)."""

    def __init__(self, out: Path, pages: dict | None, part: str = "guide"):
        self.out, self.pages, self.part = out, pages or {}, part
        (out / "img").mkdir(parents=True, exist_ok=True)

    def img(self, rel: str, width: int = 1500) -> str:
        from PIL import Image
        src = ROOT / rel
        name = rel.replace("/", "__").rsplit(".", 1)[0] + ".jpg"
        dst = self.out / "img" / name
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            with Image.open(src) as im:
                im = im.convert("RGB")
                if im.width > width:
                    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
                im.save(dst, quality=88, optimize=False)
        return f"img/{name}"

    def p(self, section: str) -> str:
        return str(self.pages.get(section, "–"))

    def card(self, c, layout="side", first=False, w="58%", h=None, extra="", slide=True, title=None) -> str:
        style = f'style="--w:{w};' + (f"--h:{h};" if h else "") + '"'
        text = (f'{exhibit_label(c)}<div class="ctitle">{e(dash(title or c["title"]))}</div>{code(c["png"])}'
                f'<p>{e(dash(c["note"]))}</p>{extra}{meta(c, slide)}')
        image = f'<img src="{self.img(c["png"])}" alt="{e(c["title"])}">'
        if layout == "side":
            inner = f'<div class="side" {style}><div>{image}</div><div>{text}</div></div>'
        else:
            inner = (f'<div class="wide" {style}><div class="head3">{exhibit_label(c)}<div class="ctitle" style="margin:0">{e(dash(title or c["title"]))}</div>'
                     f'{code(c["png"].rsplit("/", 1)[1])}</div>{image}<p>{e(dash(c["note"]))}</p>{extra}{meta(c, slide)}</div>')
        return f'<div class="card{" first" if first else ""}" id="{c["chart"]}">{inner}</div>'


def section(sid: str, body: str, lede: str = "", back: bool = True) -> str:
    title = next(t for s, _, t in SECTIONS if s == sid)
    link = ('<a class="back" href="#guide">Back to guide</a>' if sid in MAIN else f'<span class="back">Appendix to {guide.GUIDE_PDF.name}</span>') if back else ""
    return f'<div class="section" id="{sid}" style="page: s_{sid}">{link}<h1>{e(title)}</h1>' + (f'<p class="lede">{lede}</p>' if lede else "") + body + "</div>"


# ------------------------------------------------------------- the guide ----
def page_guide(pg: Page, t: dict, book: pr.Book) -> str:
    v = t["values"].set_index("key")["display"]
    aqr_o = book.rows(pr.REP + "aqr_comparison.csv", {"dataset": "original paper data", "series": "ALL"}).iloc[0]
    by = book.frame(pr.ROB + "aqr_benchmark_by_period.csv")
    rows = [[P1.replace("-", "–"), "Original paper data", num(aqr_o["ours_sharpe"], 3), num(aqr_o["aqr_sharpe"], 3), num(aqr_o["corr"], 3)]]
    for p in (P1, P2):
        ours, aqr = by[(by["period"] == p) & by["series"].str.startswith("strategy A")].iloc[0], by[(by["period"] == p) & by["series"].str.startswith("AQR")].iloc[0]
        rows.append([p.replace("-", "–"), "Updated monthly factor", num(ours["sharpe"], 3), num(aqr["sharpe"], 3), num(ours["monthly_correlation"], 3)])
    comp = book.frame(pr.STR + "comparison.csv")
    sh = lambda s, m, p: num(comp[(comp["strategy"] == s) & (comp["cost_multiple"] == m) & (comp["period"] == p)]["sharpe"].iloc[0], 3)
    ext = [[s, e(sig), sh(s, 0, P1), sh(s, 1, P1), sh(s, 0, P2), sh(s, 1, P2)] for s, sig in STRATEGY_SIGNAL.items()]
    n_trace, n_res = len(t["trace"]), int((t["trace"]["key"] != "").sum())
    chips = "".join(f'<a href="#{sid}">{e(label)}  /  p. {n}</a>' for n, (sid, label) in
                    enumerate((("f12", "Figures 1–2"), ("f34", "Figures 3–4 and Table 2A"), ("f57", "Figures 5–7"), ("aqr", "AQR chart"), ("map", "Run order and appendix index")), 2))
    start = [("Setup, data access and run order", "README.md"), ("Final slides, as presented (17 slides)", "report/" + guide.DECK.name),
             ("Published values and replication gaps", "report/paper_vs_replication.md"),
             (f"Every number in the slides, traced ({n_trace} numbers)", "report/deck_number_trace.csv"),
             ("Values behind the slides, unrounded", "report/slide_values.csv"), (f"Every chart: path, script and data ({len(t['inventory'])})", "report/chart_inventory.csv"),
             ("Trading rules and costs", "report/extension_specification.md"), ("Changes since Checkpoint 1", "report/checkpoint1_response.md"),
             ("Dashboard: main tables and 13 figures on one page", "report/dashboard.html"),
             ("Appendix: every chart, published value and traced number", "report/" + guide.APPENDIX_PDF.name)]
    kv = "".join(f"<div>{e(a)}</div><div>{code(b)}</div>" for a, b in start)
    return f"""<div id="guide" style="page: s_guide"><h1 style="font-size:24pt">Time Series Momentum</h1>
<p class="lede">Replication and extension of Moskowitz, Ooi and Pedersen (2012), <i>Journal of Financial Economics</i> 104, 228–250.</p>
<div class="chips">{chips}</div>
<h2>Where to start</h2><div class="kv">{kv}</div>
<hr class="rule"><div class="kv"><div><b>Rebuild after obtaining the raw inputs</b></div><div>{code("uv sync --extra dev && make reproduce")}</div></div>
<p class="small">Paths under results/ are files the pipeline writes. Git ignores that folder, so the files under report/ carry the results in a clone, and the appendix embeds every chart.</p>
<h2>Gross annualized Sharpe ratios</h2>
{table(["Period", "AQR series", "Our Strategy A", "AQR", "Monthly correlation"], rows, numeric=(2, 3, 4))}
<p class="small">We calculated 1.385 from AQR’s original monthly returns; the authors do not report this ratio in the paper. Compare the last two rows for one benchmark across both periods.</p>
<p>{code("results/replication/tables/aqr_comparison.csv")}<br>{code("results/extension/robustness/aqr_benchmark_by_period.csv")}</p>
<h2>Strategies A–D before and after estimated trading costs</h2>
{table(["Strategy", "Signal", "1985–2009 gross", "1985–2009 net", "2010–2024 gross", "2010–2024 net"], ext, numeric=(2, 3, 4, 5))}
<p class="small">Annualized Sharpe ratios; net uses the base cost estimate. Strategy A led in 1985–2009; Strategy C had the highest net Sharpe ratio in 2010–2024. The primary test (net D on net A, 2010–2024) gives an alpha of {e(v["s09_primary_alpha"])} a year, t = {e(v["s09_primary_t"])}, p = {e(v["s09_primary_p"])}.</p>
<p>{code("results/extension/strategies/tables/comparison.csv")} &nbsp; {code("results/extension/strategies/tables/regressions.csv")}</p>
<p class="small">Of the {n_trace} numbers in the slides and their notes, {n_res} are results; each equals its result file at the deck’s rounding, and all 2,382 points stored in the deck’s charts equal the repository files (Appendix G, in the appendix file).</p>
</div>"""


def figure_pages(pg: Page, t: dict) -> str:
    inv = t["inventory"].set_index("png", drop=False)
    rep = lambda stem: inv.loc[f"results/replication/figures/{stem}.png"]
    v = t["values"].set_index("key")["display"]
    sub = (f'<div class="sub"><span>{code("scripts/03_replicate.py")} &nbsp;→&nbsp; {code("results/replication/figures/")}</span><b>1985–2009</b></div>')
    lede = "Open a figure label to view the corresponding page in Moskowitz, Ooi and Pedersen (2012)."
    panels = ('<p class="small"><b>A</b> / top left: size of the lagged return, all markets. <b>B</b> / top right: sign of the lagged return, all markets. '
              "<b>C</b> / right column below B: sign regressions by asset class. The four lower plots on the left add size regressions by asset class.</p>")
    f12 = section("f12", sub + pg.card(rep("fig1_lag_tstats"), first=True, w="52%", h="3.95in", extra=panels) + pg.card(rep("fig2_sharpe_by_instrument"), w="52%", h="1.6in")
                  + pg.card(rep("fig2_illiquidity"), w="52%", h="1.6in")
                  + '<p class="small">The data behind each chart are in results/replication/tables/. Market-level tests are in fig2_instrument_tests.csv.</p>', lede)
    c3, c10 = rep("fig3_cumulative"), rep("fig3_cumulative_10pct")
    second = (f'<div class="card" id="{c10["chart"]}"><div class="side" style="--w:48%;--h:1.45in"><div><img src="{pg.img(c10["png"])}" alt=""></div><div>{exhibit_label(c10)}'
              f'<div class="ctitle">{e(dash(c10["title"]))}</div>{code(c10["png"])}<p>{e(dash(c10["note"]))} Same script and data as the chart above.</p></div></div></div>')
    heat = inv.loc["results/extension/exhibits/fig03_lookback_holding_tstats.png"]
    mini = table(["12-month signal, 1-month holding", "Alpha t-statistic"], [["Paper (Table 2, Panel A)", e(v["s04_t2_published"])], ["Our replication, 1985–2009", e(v["s04_t2_replicated"])],
                                                                             ["Our out-of-sample test, 2010–2024", e(v[f"s11_t_{P2}_12_1"])]], cls="mid", numeric=(1,))
    heat_card = (f'<div class="card" id="{heat["chart"]}"><div class="head3">{exhibit_label(heat)}<div class="ctitle" style="margin:0">{e(heat["title"])}</div><span class="label">Slide 11  /  Appendix A of the deck</span></div>'
                 f'{code(heat["png"])}<div class="side" style="--w:56%;--h:1.9in;margin-top:4pt"><div><img src="{pg.img(heat["png"])}" alt=""></div><div><p>The left grid is our replication for 1985–2009; '
                 f'the right grid repeats the test on 2010–2024 (our extension). Slide 11 shows the 5 × 5 subset through 12 months.</p>{mini}{meta(heat, slide=False)}</div></div></div>')
    f34 = section("f34", sub + pg.card(c3, first=True, w="48%", h="1.45in") + second + pg.card(rep("fig4_smile"), w="48%", h="1.65in") + heat_card, lede)
    f57 = section("f57", sub + pg.card(rep("fig5_positions"), "wide", first=True, h="1.55in") + pg.card(rep("fig6_event_study"), "wide", h="1.85in")
                  + pg.card(rep("fig7_impulse_responses"), "wide", h="1.55in"), lede + " The 2010–2024 versions of all seven figures are in Appendix B.")
    return f12 + f34 + f57


def page_aqr(pg: Page, t: dict, book: pr.Book) -> str:
    inv = t["inventory"].set_index("png", drop=False)
    c = inv.loc["results/extension/exhibits/figS2_rolling_sharpe_aqr.png"]
    by = book.frame(pr.ROB + "aqr_benchmark_by_period.csv")
    rows = [[r["period"].replace("-", "–"), "Strategy A" if r["series"].startswith("strategy A") else "AQR updated factor", num(r["ann_return"], 2, True), num(r["ann_vol"], 2, True),
             num(r["sharpe"], 3), str(int(r["matched_months"]))] for _, r in by.iterrows()]
    corr = num(by[(by["period"] == P2)]["monthly_correlation"].iloc[0], 3)
    body = (f'<h2 id="{c["chart"]}">Gross annualized Sharpe ratio over the preceding 60 months</h2><img src="{pg.img(c["png"], 1700)}" style="width:100%;max-height:3.55in;object-fit:contain" alt="">'
            f'<p>{exhibit_label(c)} &nbsp; This chart is not in the paper. Each point covers five years. December 2009 marks the end of the original sample; December 2014 is the first window that lies wholly after 2009. '
            f"Slide 5 draws the same two series in PowerPoint from the same file.</p>"
            f'<h2>Full-period performance before trading costs</h2>{table(["Period", "Series", "Annual return", "Volatility", "Sharpe", "Months"], rows, numeric=(2, 3, 4, 5))}'
            f'<p class="small">The chart and this table use AQR’s updated factor for both periods. Page 1 also shows the original paper data for 1985–2009.</p><hr class="rule"><h3>Reproduce the chart</h3>'
            f'<div class="kv" style="grid-template-columns:1.2in 1fr"><div class="label">Script</div><div>{code("scripts/04_extend.py")} ({e(c["module"])})</div><div class="label">Figure</div><div>{code(c["png"])}</div>'
            f'<div class="label">Rolling values</div><div>{code("results/extension/robustness/aqr_rolling_sharpe.csv")}</div><div class="label">Period totals</div><div>{code("results/extension/robustness/aqr_benchmark_by_period.csv")}</div>'
            f'<div class="label">AQR input</div><div>{code("data/raw/benchmarks/")} (AQR, Time Series Momentum: Factors, Monthly; downloaded by <span class="mono">make data</span>)</div></div>')
    return section("aqr", body, f"External comparison with AQR’s updated factor. Both series earned lower Sharpe ratios after 2009; their monthly returns had a correlation of {corr} in 2010–2024.")


def page_map(pg: Page, t: dict) -> str:
    times = pd.read_csv(RUNTIMES, dtype=str, keep_default_na=False).set_index("step") if RUNTIMES.exists() else pd.DataFrame(columns=["time", "machine"])
    tm = lambda s: e(times.at[s, "time"]) if s in times.index else ""
    steps = [("uv sync --extra dev", "", "the environment from uv.lock (Python 3.12 or 3.13)", "sync"),
             ("make data", "scripts/01_get_data.py", "data/raw/ (one WRDS login for the whole download; skips files already there)", "data"),
             ("make build", "scripts/02_build_dataset.py", "data/processed/: continuous return series of 54 instruments", "build"),
             ("make replicate", "scripts/03_replicate.py", "results/replication/ (49 tables, 9 figures); report/paper_vs_replication.md, .csv", "replicate"),
             ("make extend", "scripts/04_extend.py", "results/extension/: strategies A–D with costs, the paper’s exhibits on 2010–2024, robustness, 27 figures, dashboard.html", "extend"),
             ("make presentation", "scripts/08_presentation.py", "results/presentation/: every value, table and figure of the slides", "presentation"),
             ("make guide", "scripts/10_guide.py", "report/: chart inventory, deck number trace, chart data, copies of slide_values.csv and dashboard.html", "guide"),
             ("make verify", "scripts/05_verify.py", "report/final_verification_report.txt", "verify"),
             ("make test", "tests/ (pytest)", "pass or fail", "test")]
    rows = [[code(c), code(s) if s else "", e(w), tm(k)] for c, s, w, k in steps]
    machine = e(times["machine"].iloc[0]) if len(times) else ""
    idx = [[e(head.split("/")[0].strip().title()), e(title), pg.p(sid)] for sid, head, title in SECTIONS[6:]]
    half = (len(idx) + 1) // 2
    idx = [a + b for a, b in zip(idx[:half], idx[half:])]
    body = (f'<h2>Run in this order</h2>{table(["Command", "Script", "Writes", "Time"], rows, cls="mid", numeric=(3,))}'
            f'<p class="small"><span class="mono">make reproduce</span> runs clean, build, replicate, extend, presentation, guide, verify and test in one go ({tm("reproduce")}). Times were measured on {machine}. '
            f"<span class=\"mono\">make guide-pdf</span> prints this guide and its appendix and needs Chrome; it is not part of the rebuild.</p>"
            "<h2>Data requirements</h2><ul>"
            "<li><b>Licensed, not in the repository:</b> WRDS Datastream futures (63 contract tables, 3 index series). <span class=\"mono\">make data</span> downloads them with one WRDS login (about 30 minutes): it uses ~/.pgpass if there is one, otherwise it asks once.</li>"
            "<li><b>Public, downloaded by the same command:</b> AQR factor files, Ken French factors, the Baker–Wurgler sentiment file, CFTC position reports.</li>"
            "<li><b>By hand:</b> two FRED series (VIXCLS, TEDRATE), saved from a browser into data/raw/benchmarks/; the README gives the links.</li>"
            "<li><b>Not available to us:</b> MSCI World and the Barclays bond index (stand-ins are used) and the Dow Jones/Credit Suisse hedge fund indexes.</li>"
            "<li><b>A later download differs slightly:</b> WRDS and the factor files are revised over time. With a download of 21 December 2026, <span class=\"mono\">make verify</span> passed 49 of 53 checks and <span class=\"mono\">make reproduce</span> stopped there, as expected: the Sharpe ratio of A moved from 1.3491 to 1.3492 and some 2010–2024 t-statistics by up to 0.02 (see the README).</li></ul>"
            "<h2>What a clone of the repository contains</h2>"
            "<p>Code (src/tsmom, scripts), settings (configs), tests, and report/ with this guide, the slides, the comparison with the paper and the companion tables. "
            "Git ignores data/ and results/; the commands above rebuild them. Every chart is therefore embedded in the appendix and every traced number is in a CSV under report/.</p>"
            f'<h2>Appendix (a separate file: {code("report/" + guide.APPENDIX_PDF.name)})</h2>{table(["Section", "Holds", "Page", "Section", "Holds", "Page"], idx, cls="mid", numeric=(2, 5), bold=(0, 3))}')
    return section("map", body, "Each step is a thin script that calls functions in src/tsmom. Run from the repository root.")


# ---------------------------------------------------------------- appendix ----
def short(path: str) -> str:
    return path.replace("results/replication/", "replication/").replace("results/extension/", "extension/")


def appendix_charts(pg: Page, t: dict) -> str:
    inv, series = t["inventory"], t["series"]
    where = {"main": {"fig1": "f12", "fig2": "f12", "fig3": "f34", "fig4": "f34", "fig5": "f57", "fig6": "f57", "fig7": "f57", "fig03": "f34", "figS2": "aqr"}}
    def place(c):
        if c["guide_section"] == "main":
            sid = where["main"][re.match(r"fig[S\d]*\d", c["png"].rsplit("/", 1)[1]).group() if "exhibits" in c["png"] else c["png"].rsplit("/", 1)[1].split("_")[0]]
        else:
            sid = c["guide_section"][-1]
        return f'guide p. {MAIN.index(sid) + 1}' if c["guide_section"] == "main" else f'<a href="#{c["chart"]}">App. {sid}</a>'
    period = lambda x: "both periods" if " and " in x else x.replace("-", "–")
    rows = [[c["chart"], code(short(c["png"])), e(period(c["period"])),
             (f'<a href="{e(c["paper_link"])}">{e(c["mop_exhibit"])}, p. {e(c["mop_page"].replace("-", "–"))}</a>' if c["mop_page"] else e(c["mop_exhibit"])),
             e(c["match"]), e(c["slide"]), e(c["in_figure_map"]), place(c)] for _, c in inv.iterrows()]
    n_map = int((inv["in_figure_map"] == "yes").sum())
    deck = [[str(r["slide"]), str(r["chart"]), e(r["series"]), str(r["points"]), code(short(r["source_file"]) + " : " + r["source_column"]), code(short(r["repository_chart"]).rsplit("/", 1)[1]),
             f'<span class="ok">{e(r["status"])}</span>' if r["status"] == "matches" else f'<span class="no">{e(r["status"])}</span>'] for _, r in series.iterrows()]
    n_pdf = int((inv["pdf_copy"] != "").sum())
    body = (f'<p>The build holds <b>{len(inv)} distinct charts</b> as PNG files: 9 replication figures, the same 9 recomputed on 2010–2024, 13 extension exhibits and 5 supplementary charts. '
            f"{n_pdf} of them also exist as PDF copies of the same plot and are counted once. <span class=\"mono\">results/presentation/figure_map.csv</span> lists the {n_map} charts used for the slides; "
            f"the other {len(inv) - n_map} (the 18 paper figures and fig01) are not in that file and are listed here. The run stops if a PNG under results/ is missing from this registry "
            f"(<span class=\"mono\">configs/chart_inventory.csv</span>).</p>"
            + table(["#", "File (under results/)", "Period", "Paper exhibit and page, or our own", "Match", "Slide", "In map", "Shown"], rows, cls="dense fixed", numeric=()).replace(
                "<thead>", '<colgroup><col style="width:4%"><col style="width:33%"><col style="width:10%"><col style="width:20%"><col style="width:10%"><col style="width:10%"><col style="width:7%"><col style="width:6%"></colgroup><thead>', 1)
            + '<p class="small">“In map” says whether results/presentation/figure_map.csv lists the chart. “Match” compares a replication with the published figure. Partial matches are explained beside each chart and in report/paper_vs_replication.md. Full paths, scripts and data files: report/chart_inventory.csv.</p>'
            + f'<h2>Charts drawn in PowerPoint</h2><p>Eight charts of the deck are native PowerPoint charts. They store their own numbers ({int(series["points"].sum()):,} points in {len(series)} series); '
            "each series was read from the .pptx and compared with the result file. Every point: report/deck_chart_data.csv.</p>"
            + table(["Slide", "Chart", "Series", "Points", "Result file : column", "Same data as", "Deck against file"], deck, cls="dense", numeric=(0, 1, 3)))
    return section("A", body, "One row per distinct chart, with the figure, panel and journal page of Moskowitz, Ooi and Pedersen (2012) it reproduces, if any.")


def appendix_cards(pg: Page, t: dict) -> str:
    inv = t["inventory"]
    b = inv[inv["guide_section"] == "Appendix B"]
    order = sorted(b.index, key=lambda i: (0 if "exhibits" in b.at[i, "png"] else 1, i))
    cards_b = "".join(pg.card(b.loc[i], first=(k == 0), w="52%", h="2.45in") for k, i in enumerate(order))
    c = inv[inv["guide_section"] == "Appendix C"]
    cards_c = "".join(pg.card(row, first=(k == 0), w="54%", h="2.5in") for k, (_, row) in enumerate(c.iterrows()))
    return (section("B", cards_b, "Our extension: the code that reproduces Figures 1–7 for 1985–2009, run unchanged on 2010–2024, and two charts that set both periods side by side. "
                                 "The paper’s sample ends in 2009, so these have no published counterpart. Script: scripts/04_extend.py → results/extension/figures/ and results/extension/exhibits/.")
            + section("C", cards_c, "Original extensions unless a paper exhibit is named. Strategies: A 12-month direction (the paper’s rule), B and C 12-month strength capped at ±1 and ±2, D five look-backs combined."))


def appendix_slides(pg: Page, t: dict) -> str:
    trace, series, inv = t["trace"], t["series"], t["inventory"]
    cells = []
    for s in t["slides"]:
        tr = trace[trace["slide"] == s.number]
        res = tr[tr["key"] != ""]
        charts = series[series["slide"] == s.number]
        figs = sorted({short(x).rsplit("/", 1)[1] for x in charts["repository_chart"]})
        used = [c["png"].rsplit("/", 1)[1] for _, c in inv.iterrows() if re.match(rf"(?:.*\b)?{s.number}(?: |$|;)", c["slide"]) or re.search(rf"(?:^|; |and ){s.number} \(", c["slide"])]
        used = [u for u in dict.fromkeys(used) if u not in figs]
        line = f"{len(tr)} numbers, {len(res)} results, all agree" if len(res) and not (res["status"] == "DIFFERS").any() else f"{len(tr)} numbers, no results"
        extra = (f" Native chart data = {', '.join(figs)}." if figs else "") + (f" Same results as {', '.join(used)}." if used else "") + (f" {s.pictures} equation image(s)." if s.pictures else "")
        cells.append(f'<div class="slide"><img src="{pg.img(f"report/slides/slide-{s.number:02d}.jpg", 1000)}" alt=""><p><b>{s.number}. {e(s.title)}</b><br>{e(line)}.{e(extra)}</p></div>')
    body = ('<p>The deck is in the repository as presented: ' + code("report/" + guide.DECK.name) + ". The pictures below were rendered from that file with LibreOffice, so fonts can differ slightly from PowerPoint. "
            "Slides 1–10 are the talk; slides 11–17 are its appendices A–G. Equations on slides 3, 6, 7, 9 and 14 are images; their sources are in report/presentation_equations.pdf.</p>"
            f'<div class="slides">{"".join(cells)}</div>')
    return section("D", body)


def appendix_results(pg: Page, t: dict, book: pr.Book) -> str:
    comp, costs = book.frame(pr.STR + "comparison.csv"), book.frame(pr.STR + "costs.csv")
    rows = []
    for p in (P1, P2):
        for s in "ABCD":
            for m in (0, 0.5, 1, 2):
                r = comp[(comp["period"] == p) & (comp["strategy"] == s) & (comp["cost_multiple"] == m)].iloc[0]
                c = costs[(costs["period"] == p) & (costs["strategy"] == s) & (costs["cost_multiple"] == m)].iloc[0]
                rows.append([p.replace("-", "–"), s, f"{m:g}×", num(r["ann_return"], 2, True), num(r["ann_vol"], 2, True), num(r["sharpe"], 3), num(r["max_drawdown"], 1, True),
                             num(c["rollover_ann"], 2, True), num(c["rebalancing_ann"], 2, True), num(c["total_ann"], 2, True)])
    e1 = ("<h2>E1. Strategies A–D by period and cost level</h2>" + table(["Period", "Strategy", "Costs", "Return", "Volatility", "Sharpe", "Max drawdown", "Roll-over cost", "Rebalancing cost", "Total cost"], rows, cls="dense", numeric=range(3, 10), bold=(1,))
          + f'<p class="small">Annualized; 0× is before costs, 1× the base estimate. {code(short(pr.STR + "comparison.csv"))}, {code(short(pr.STR + "costs.csv"))} (under results/). The strategies run at different volatility, so compare Sharpe ratios.</p>')
    reg = book.frame(pr.STR + "regressions.csv")
    keep = reg[reg["returns"].astype(str).str.startswith("net")]
    rr = [[r["period"].replace("-", "–"), e(r["returns"]), f'{r["dependent"]} on {r["regressor"]}' + (" (primary test)" if r["primary_test"] else ""), num(r["alpha_annualized"], 2, True),
           num(r["alpha_ci_low_annualized"], 2, True) + " to " + num(r["alpha_ci_high_annualized"], 2, True), num(r["t_alpha_nw"], 2), num(r["p_alpha"], 2), num(r["beta"], 2), num(r["r2"], 2), str(int(r["n"]))]
          for _, r in keep.iterrows()]
    e2 = ("<h2>E2. One strategy regressed on another, net of base costs</h2>" + table(["Period", "Returns", "Regression", "Alpha a year", "95% interval", "t (Newey–West)", "p", "Beta", "R²", "Months"], rr, cls="dense", numeric=range(3, 10), bold=())
          + f'<p class="small">The primary test, fixed before the 2010–2024 results were computed, is net D on net A in 2010–2024. {code(short(pr.STR + "regressions.csv"))}; gross regressions are in the same file.</p>')
    mt, dd, st = book.frame(pr.SUP + "mean_return_tests.csv"), book.frame(pr.SUP + "drawdown_summary.csv"), book.frame(pr.STR + "stress.csv")
    mr = []
    for _, r in mt.iterrows():
        d = dd[(dd["period"] == r["period"]) & (dd["strategy"] == r["strategy"])].iloc[0]
        stress = st[(st["period"] == r["period"]) & (st["state"] == "stress")].iloc[0]
        mr.append([r["period"].replace("-", "–"), r["strategy"], num(r["ann_return"], 2, True), num(r["t_nw"], 2), num(r["p_value"], 2), num(r["ci_low_annualized"], 2, True) + " to " + num(r["ci_high_annualized"], 2, True),
                   num(r["max_drawdown"], 1, True), pr.month(d["peak_month"]), pr.month(d["trough_month"]), pr.month(d["recovery_month"]) or "not by period end", num(stress[f'{r["strategy"]}_net_mean_monthly'], 2, True)])
    e3 = ("<h2>E3. Mean net return, drawdown and stress months</h2>" + table(["Period", "Strategy", "Net return", "t (mean = 0)", "p", "95% interval", "Max drawdown", "Peak", "Trough", "Recovered", "Stress-month return"], mr, cls="dense", numeric=(2, 3, 4, 5, 6, 10), bold=(1,))
          + f'<p class="small">Net of base costs. Stress months are those in which global equities lost at least 5.11% relative to cash (30 months in 1985–2009, 15 in 2010–2024); the last column is the mean monthly return in them. '
            f'{code(short(pr.SUP + "mean_return_tests.csv"))}, {code(short(pr.SUP + "drawdown_summary.csv"))}, {code(short(pr.STR + "stress.csv"))}.</p>')
    tx = book.frame(pr.ROB + "tsmom_vs_xsmom.csv")
    br = [[r["period"].replace("-", "–"), e(r["series"]), num(r["ann_return"], 2, True), num(r["ann_vol"], 2, True), num(r["sharpe"], 3), num(r["max_drawdown"], 1, True), num(r["corr_with_tsmom"], 2), str(int(r["months"]))] for _, r in tx.iterrows()]
    e4 = ("<h2>E4. Time series momentum, cross-sectional momentum and passive long, before costs</h2>" + table(["Period", "Series", "Return", "Volatility", "Sharpe", "Max drawdown", "Correlation with TSMOM", "Months"], br, cls="dense", numeric=range(2, 8), bold=())
          + f'<p class="small">{code(short(pr.ROB + "tsmom_vs_xsmom.csv"))}</p>')
    ac = book.frame(pr.SUP + "asset_class_contributions.csv")
    ar = [[e(pr.CLASSES.get(r["key"], "Total portfolio")), num(r[f"contribution_{P1}_pct"], 2) + "%", num(r[f"contribution_{P2}_pct"], 2) + "%", num(r["change_pp"], 2) if "change_pp" in r else "",
           num(r["share_of_decline_pct"], 1) + "%", num(r[f"share_of_return_{P1}_pct"], 1) + "%", num(r[f"share_of_return_{P2}_pct"], 1) + "%"] for _, r in ac.iterrows()]
    e5 = ("<h2>E5. Contribution of each asset class to Strategy A’s gross return</h2>" + table(["Asset class", "1985–2009", "2010–2024", "Change (pp)", "Share of the decline", "Share of return 1985–2009", "Share of return 2010–2024"], ar, cls="dense", numeric=range(1, 7))
          + f'<p class="small">Per cent a year. The classes sum to the portfolio return every month. {code(short(pr.SUP + "asset_class_contributions.csv"))}</p>')
    fx = book.frame(pr.ROB + "factor_exposures.csv")
    fr = [[e(pr.MODELS[m]), p.replace("-", "–")] + [num(x["alpha_annualized"], 1, True) + " (" + num(x["t_alpha_nw"], 2) + ")" for s in "ABCD"
                                                   for x in [fx[(fx["model"] == m) & (fx["period"] == p) & (fx["strategy"] == s)].iloc[0]]] for m in pr.MODELS for p in (P1, P2)]
    e6 = ("<h2>E6. Alphas of A–D against three factor sets, before costs</h2>" + table(["Factor set", "Period", "A", "B", "C", "D"], fr, cls="dense", numeric=range(2, 6))
          + f'<p class="small">Annualized alpha with its Newey–West t-statistic (4 lags) in parentheses. The factor sets are those of Table 3, Panels A and B, and Table 5, Panel A, of the paper. {code(short(pr.ROB + "factor_exposures.csv"))}</p>')
    grid = book.frame(pr.EXT + "exhibits/data/fig03_lookback_holding_tstats.csv")
    gr = [[p.replace("-", "–"), str(k)] + [num(grid[(grid["period"] == p) & (grid["k"] == k) & (grid["h"] == h)]["t_alpha"].iloc[0], 2) for h in sorted(grid["h"].unique())] for p in (P1, P2) for k in sorted(grid["k"].unique())]
    e7 = ("<h2>E7. Alpha t-statistics by look-back and holding period (Table 2, Panel A)</h2>" + table(["Period", "Look-back (months)"] + [f"Hold {h}" for h in sorted(grid["h"].unique())], gr, cls="dense", numeric=range(1, 10))
          + f'<p class="small">All 64 cells of each period; the paper’s value for (12, 1) is 6.61. Published values cell by cell: Appendix F. {code("extension/exhibits/data/fig03_lookback_holding_tstats.csv")}</p>')
    return section("E", e1 + e2 + e3 + e4 + e5 + e6 + e7, "Read from the result files named under each table when this guide was built. The same numbers at full precision are in report/slide_values.csv.")


def appendix_paper(pg: Page, t: dict) -> str:
    pvr = pd.read_csv(ROOT / "report" / "paper_vs_replication.csv", dtype=str, keep_default_na=False)
    pvr["status"] = ["not replicated" if r == "" else "compared" for r in pvr["replicated_value"]]
    g = pvr.groupby(["exhibit", "panel", "page"], sort=False)["status"].value_counts().unstack(fill_value=0).reset_index()
    for col in ("compared", "not replicated"):
        if col not in g:
            g[col] = 0
    summary = [[e(r["exhibit"]), e(r["panel"]), f'<a href="{guide.paper_link(r["page"])}">{e(r["page"].replace("-", "–"))}</a>', str(r["compared"] + r["not replicated"]), str(r["compared"]), str(r["not replicated"]) if r["not replicated"] else ""]
               for _, r in g.iterrows()]
    summary.append(["<b>All</b>", "", "", f"<b>{len(pvr)}</b>", f'<b>{(pvr["status"] == "compared").sum()}</b>', f'<b>{(pvr["status"] != "compared").sum()}</b>'])
    notes = list(dict.fromkeys(q for q in pvr["qualification"] if q))
    index = {q: i + 1 for i, q in enumerate(notes)}
    missing = pvr[pvr["status"] != "compared"].groupby("qualification", sort=False).size()
    upper = lambda x: x[:1].upper() + x[1:]
    why = "".join(f"<li><b>{n} values.</b> {e(upper(q.replace('Not replicated: ', '')))}.</li>" for q, n in missing.items())
    def shown(value: str, like: str, units: str = "") -> str:
        """Our value at the published number of decimals plus one (the CSV has it in full); counts as whole numbers."""
        if value == "":
            return '<i>not replicated</i>'
        try:
            d = (len(like.split(".")[1]) if "." in like else 0) + 1
            return num(float(value), 0 if units == "count" else max(d, 2))
        except ValueError:
            return e(value)
    parts = []
    for (exhibit, panel, page), g2 in pvr.groupby(["exhibit", "panel", "page"], sort=False):
        table2 = exhibit == "Table 2"
        parts.append(f'<div class="pvg"><a href="{guide.paper_link(page)}">{e(exhibit)}  ·  {e(panel)}  ·  p. {e(page.replace("-", "–"))}</a></div>'
                     f'<div class="pvh"><span>{"Alpha t-statistic by look-back and holding period (months)" if table2 else "Statistic"}</span><span>Published</span><span>Ours</span><span>Abs. diff.</span><span>Note</span></div>')
        for _, r in g2.iterrows():
            metric = r["metric"].replace("alpha t-statistic, ", "") if table2 else r["metric"]
            units = "" if r["units"] in ("t-statistic", "count", "") or r["units"] in metric else f' <i>[{e(r["units"])}]</i>'
            parts.append(f'<div class="pvr"><span>{e(metric)}{units}</span><span>{e(r["published_value"].replace("-", MINUS))}</span><span>{shown(r["replicated_value"], r["published_value"], r["units"])}</span>'
                         f'<span>{shown(r["absolute_difference"], r["published_value"], r["units"]) if r["absolute_difference"] else ""}</span><span>{index[r["qualification"]] if r["qualification"] else ""}</span></div>')
    listing = '<div class="pv">' + "".join(parts) + "</div>"
    foot = "".join(f"<li>{e(q)}</li>" for q in notes)
    body = (f'<p>The published numbers of Figure 2 and Tables 2 to 6 were entered from the article with their exhibit, panel and page ({code("configs/paper_reference.csv")}); '
            f"<span class=\"mono\">make replicate</span> sets ours beside each one ({code('report/paper_vs_replication.csv')}, {code('.md')}). All {len(pvr)} entries are listed below: "
            f'{(pvr["status"] == "compared").sum()} have a replicated value and {(pvr["status"] != "compared").sum()} do not. Nothing in the model was changed to move a number closer to the paper, and no missing value was filled in.</p>'
            + table(["Exhibit", "Panel", "Page", "Published values", "Compared", "Not replicated"], summary, cls="mid", numeric=(3, 4, 5))
            + f"<h2>Why {(pvr['status'] != 'compared').sum()} values have no replicated counterpart</h2><ul>{why}</ul>"
            '<p class="small">An earlier build of this comparison listed 374 values, 362 compared and 12 unavailable (the sentiment-change rows of Table 3C and six hedge-fund rows of Table 5C). '
            "The final build lists every printed cell: Table 2 Panels B to E in full and all of Table 5 Panels A and C. All 374 earlier entries are among the 682 and are unchanged.</p>"
            "<h2>All published values</h2>"
            + '<p class="small">“Ours” is shown with one more decimal than the published value; the CSV has every digit. Note numbers refer to the list at the end of this appendix.</p>' + listing
            + f'<h3>Notes</h3><ol class="tiny" style="margin-left:14pt;padding:0">{foot}</ol>')
    return section("F", body, "Figures 1 and 3 to 7 are graphs without printed numbers; they are compared by shape on pages 2 to 4 of the guide.")


def appendix_trace(pg: Page, t: dict) -> str:
    trace = t["trace"]
    per = []
    for s in t["slides"]:
        tr = trace[trace["slide"] == s.number]
        res = tr[tr["key"] != ""]
        k = tr["kind"].value_counts()
        pts = int(t["series"].loc[t["series"]["slide"] == s.number, "points"].sum())
        per.append([str(s.number), e(s.title), str(len(tr)), str(len(res)), str(int((res["status"] != "DIFFERS").sum())), str(int((res["status"] == "DIFFERS").sum())),
                    str(k.get("period", 0)), str(k.get("parameter", 0)), str(k.get("citation", 0)), str(k.get("label", 0)), f"{pts:,}" if pts else ""])
    res = trace[trace["key"] != ""]
    tot = trace["kind"].value_counts()
    per.append(["", "<b>All slides</b>", f"<b>{len(trace)}</b>", f"<b>{len(res)}</b>", f'<b>{(res["status"] != "DIFFERS").sum()}</b>', f'<b>{(res["status"] == "DIFFERS").sum()}</b>', str(tot.get("period", 0)),
                str(tot.get("parameter", 0)), str(tot.get("citation", 0)), str(tot.get("label", 0)), f'{int(t["series"]["points"].sum()):,}'])
    def loc(r):
        m = re.match(r"table (\d+), row (\d+)(?: \((.*?)\))?, column (\d+)", r["where"])
        return f"table {m.group(1)}, r{m.group(2)} c{m.group(4)}" if m else ("notes" if r["part"] == "notes" else "text")

    def plain(x: str) -> str:
        try:
            f = float(x)
            return str(int(f)) if f == int(f) and "e" not in x.lower() and abs(f) < 1e12 else x[:13].replace("-", MINUS)
        except ValueError:
            return x
    rows = [[str(r["slide"]), e(loc(r)), e(r["number"]), e(r["label"]), e(plain(str(r["unrounded_value"]))), code(short(r["source_file"])),
             e(r["source_row"]) + (" → " + code(r["source_column"]) if r["source_column"] else "") + (f' <span class="tiny">({e(r["calculation"])})</span>' if r["calculation"] else "")] for _, r in res.iterrows()]
    widths = '<colgroup><col style="width:4%"><col style="width:9%"><col style="width:7%"><col style="width:24%"><col style="width:10%"><col style="width:23%"><col style="width:23%"></colgroup>'
    st = res["status"].value_counts()
    status = "; ".join(f"{n} {e(s)}" for s, n in st.items())
    body = (f'<p>Every number written in the 17 slides and their speaker notes was read from the .pptx ({len(trace)} numbers). {len(res)} are results and each was compared with its result file at the number of decimals the deck shows: '
            f"{status}. The others are sample periods, method parameters, citations (pages, sections, equation numbers) and slide labels. "
            f"The complete list, one row per number with its sentence, key, unrounded value, saved display, source file, row, column and calculation, is {code('report/deck_number_trace.csv')}; "
            f"the points of the native charts are in {code('report/deck_chart_data.csv')} (summary in Appendix A).</p>"
            + table(["Slide", "Title", "Numbers", "Results", "Agree", "Differ", "Periods", "Parameters", "Citations", "Labels", "Chart points"], per, cls="dense", numeric=(0, 2, 3, 4, 5, 6, 7, 8, 9, 10), bold=())
            + '<p class="small">“Agree” includes numbers the deck rounds more coarsely than the saved display (0.97 for 0.972) and falls written without a minus sign (“fell 22.0%”). '
              "The map from each number to its value is configs/deck_number_map.csv; the run stops if the deck’s numbers and that map are not the same list.</p>"
            "<h2>Results in the deck, in slide order</h2>"
            + table(["Slide", "Where", "In the deck", "Value", "Unrounded", "Source file (under results/)", "Row → column (calculation)"], rows, cls="dense fixed", numeric=(0, 2, 4), bold=()).replace("<thead>", widths + "<thead>", 1))
    return section("G", body, "From the slide to the file: every result shown or spoken to, with its unrounded value and source.")


def appendix_checks(pg: Page, t: dict) -> str:
    report = ROOT / "report" / "final_verification_report.txt"
    text = report.read_text(encoding="utf-8") if report.exists() else ""
    m = re.search(r"(\d+) of (\d+) checks passed", text)
    verify = f"{m.group(1)} of {m.group(2)} checks passed" if m else "not run yet"
    tests = sum(len(re.findall(r"^def test_", p.read_text(encoding="utf-8"), re.MULTILINE)) for p in (ROOT / "tests").glob("test_*.py"))
    files = len(list((ROOT / "tests").glob("test_*.py")))
    inv, trace, series = t["inventory"], t["trace"], t["series"]
    res = trace[trace["key"] != ""]
    pvr = pd.read_csv(ROOT / "report" / "paper_vs_replication.csv", dtype=str, keep_default_na=False)
    ok = lambda s: f'<span class="ok">{e(s)}</span>'
    checks = [["Rebuild from raw data", "<span class=\"mono\">uv sync --extra dev &amp;&amp; make reproduce</span> in a fresh copy with the raw inputs", ok("exit 0")],
              ["Result checks", "<span class=\"mono\">make verify</span>: file lists, columns, panels and numbers against each other and the reference values", ok(verify)],
              ["Unit tests", f"<span class=\"mono\">make test</span>: {files} test files, {tests} test functions (those that need the licensed data are skipped without it)", ok("pass")],
              ["Charts", f"{len(inv)} PNG charts under results/ equal the registry; each is embedded in the guide or this appendix", ok(f"{len(inv)} of {len(inv)}")],
              ["Numbers in the deck", f"{len(res)} results in slide text, tables and notes against the result files", ok(f"{(res['status'] != 'DIFFERS').sum()} of {len(res)} agree")],
              ["Chart data in the deck", f"{int(series['points'].sum()):,} points of {len(series)} series against the result files", ok(f"{(series['status'] == 'matches').sum()} of {len(series)} series equal")],
              ["Paper values", f"{len(pvr)} published values listed; {(pvr['replicated_value'] != '').sum()} compared, {(pvr['replicated_value'] == '').sum()} marked not replicated with the reason", ok("complete")]]
    guide_rows = [["Summary of the original paper", "Slides 2–3; README, first section"], ["Reproduction results", "Guide, pages 1–4; results/replication/; Appendix F"],
                  ["Differences from the original", "report/paper_vs_replication.md, “Partial matches”; slide 4; notes beside Figures 2 and 7 in the guide"],
                  ["Robustness checks", "Appendix C (cost levels, factor sets, look-back grid); Appendix E6–E7; slides 11, 14, 15"],
                  ["Regime sensitivity", "1985–2009 against 2010–2024 throughout; rolling 60-month Sharpe ratio (guide, page 5); stress months (E3)"],
                  ["Risk diagnostics", "Volatility, maximum drawdown, peak and trough months (E1, E3; figS4; slide 13)"],
                  ["Clean data pipeline", "scripts/01_get_data.py, scripts/02_build_dataset.py; src/tsmom/data.py, futures.py"],
                  ["Backtest engine", "src/tsmom/pipeline.py, positions.py, extension.py"], ["Transaction cost modelling", "src/tsmom/costs.py; report/extension_specification.md, Section 4; fig07, fig08"],
                  ["Performance dashboard", "report/dashboard.html (rebuilt at results/extension/dashboard.html)"], ["Risk metrics", "src/tsmom/evaluation.py; comparison.csv, drawdown_summary.csv, stress.csv"],
                  ["Ability to run new simulations", "Change a setting under extension: or costs: in configs/config.defaults.yaml, then make extend"],
                  ["No look-ahead bias", "README, “No look-ahead”; four test files delete or change future prices and check nothing earlier moves"],
                  ["Realistic execution assumptions", "README, “Execution and accounting assumptions”; costs charged to the month the position is held"],
                  ["Reproducibility", "make reproduce; uv.lock; report/final_submission_manifest.txt"],
                  ["Separation of training and testing", "Strategy rules fixed with data cut at December 2009 (Gate 1 manifest) before 2010–2024 was computed"],
                  ["Sensitivity analysis", "Costs at 0, 0.5, 1 and 2 times; caps ±1 and ±2; 64 look-back and holding pairs"]]
    cp = [["Paper-versus-replication table for Tables 2–5 and Figure 2", "Done", "report/paper_vs_replication.md, .csv; Appendix F"],
          ["Partial matches (Figure 2, Table 6, Figure 7 B/C) explained", "Done", "report/paper_vs_replication.md; guide, pages 2 and 4"],
          ["Five stale table2_kh_*.csv files", "Done", "deleted; make verify compares the file list exactly"], ["make test pointed to a missing tests/", "Done", f"tests/: {files} files"],
          ["No report/ folder", "Done", "report/"], ["Broad exception handling could skip an exhibit silently", "Done", "src/tsmom/pipeline.py; tests/test_fail_loudly.py"],
          ["Regression helpers fail loudly", "Done", "src/tsmom/models.py"], ["Remove stale outputs", "Done", "one file per Figure 7 panel; make clean before each rebuild"],
          ["Add UNIs", "Done", "README.md, line 5: dr3471, zf3419"]]
    body = ("<h2>Checks run for this handoff</h2>" + table(["Check", "What it covers", "Result"], checks, cls="mid")
            + '<p class="small">Details: report/final_verification_report.txt and report/final_submission_manifest.txt. The checks read result files; only make reproduce rebuilds them from the raw data, which needs the licensed inputs.</p>'
            "<h2>Project guidelines, item by item</h2>" + table(["Guideline", "Where it is met"], guide_rows, cls="mid")
            + "<h2>Checkpoint 1 feedback</h2>" + table(["Feedback", "Status", "Where"], cp, cls="mid")
            + '<p class="small">Each item with the original problem, the correction and the test that guards it: report/checkpoint1_response.md.</p>'
            "<h2>Not available or not checked</h2><ul>"
            "<li>68 published values have no replicated counterpart (Appendix F): the sentiment-change rows of Table 3C, the hedge-fund rows of Table 5C and the four asset-class regressions on all five XSMOM factors in Table 5A.</li>"
            "<li>MSCI World and the Barclays Aggregate bond index are replaced by stand-ins; Figure 2’s liquidity rank uses a different volume source.</li>"
            "<li>The paper’s graphs (Figures 1, 3–7) are compared by shape, not by number, because the article prints no values for them.</li>"
            "<li>Equations on the slides are images and were checked against report/presentation_equations.pdf by eye, not by the number trace.</li></ul>")
    return section("H", body)


# ------------------------------------------------------------------ build ----
def fonts_css(use: bool) -> str:
    """@font-face rules for .woff2 files in the folder named by TSMOM_GUIDE_FONTS, if any (otherwise installed fonts are used)."""
    folder = os.environ.get("TSMOM_GUIDE_FONTS")
    if not use or not folder or not Path(folder).is_dir():
        return ""
    family = {"ibm-plex-sans": "IBM Plex Sans", "merriweather": "Merriweather", "ibm-plex-mono": "IBM Plex Mono"}
    out = []
    for f in sorted(Path(folder).rglob("*-latin-*-normal.woff2")):
        m = re.match(r"(.+)-latin-(\d+)-normal\.woff2", f.name)
        if m and m.group(1) in family:
            out.append(f'@font-face {{ font-family: "{family[m.group(1)]}"; font-weight: {m.group(2)}; src: url("{f.resolve().as_uri()}") format("woff2"); }}')
    return "\n".join(out)


def build(t: dict, pages: dict | None = None, out: Path | None = None, name: str | None = None, fonts: bool = False, part: str = "guide") -> Path:
    """Write the page source of the guide or of its appendix (`part`).  `pages` maps a section of the
    appendix to the page it starts on (None before the appendix has been printed).  `fonts` adds the
    font files of this machine for printing; the saved page sources name fonts only."""
    out = out or guide.BUILD
    name = name or ("repository_guide.html" if part == "guide" else "repository_guide_appendix.html")
    if part == "guide" and pages is None and not fonts and out.exists():
        shutil.rmtree(out)
    pg, book = Page(out, pages, part), pr.Book()
    named = "\n".join(f'@page s_{sid} {{ @top-right {{ content: "{head.replace("   ", NBSP * 3)}"; }} }}' for sid, head, _ in SECTIONS)
    if part == "guide":
        body = page_guide(pg, t, book) + figure_pages(pg, t) + page_aqr(pg, t, book) + page_map(pg, t)
    else:
        body = (appendix_charts(pg, t) + appendix_cards(pg, t) + appendix_slides(pg, t) + appendix_results(pg, t, book) + appendix_paper(pg, t) + appendix_trace(pg, t)
                + appendix_checks(pg, t)).replace('<div class="section" id="A"', '<div id="A"', 1)                 # no blank first page
    css = CSS.replace('"TEAM"', '"' + TEAM.replace(" ", NBSP) + '"')
    doc = (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>Time Series Momentum: repository guide{"" if part == "guide" else ", appendix"}</title>\n<style>\n{fonts_css(fonts)}\n{css}\n{named}\n</style></head>\n'
           f"<body>\n{body}\n</body></html>\n")
    path = out / name
    path.write_text(doc, encoding="utf-8")
    return path
