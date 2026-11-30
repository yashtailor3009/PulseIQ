"""
Build reports/PulseIQ_Insights_Report.pdf  (ReportLab).
Run:  python scripts/report_charts.py && python scripts/build_pdf.py
Text is generated from pulseiq.insights (same facts as the dashboard).
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

from pulseiq import analysis, config as cfg, db, insights, metrics

FIG = cfg.ROOT / "reports" / "figs"
OUT = cfg.ROOT / "reports" / "PulseIQ_Insights_Report.pdf"
FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", FD + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DV-B", FD + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DV-I", FD + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-B")

INK, MUTED = colors.HexColor("#1B2447"), colors.HexColor("#6B7399")
VIO, CYA, MINT, AMB, ROSE = (colors.HexColor(c) for c in ("#7B5CFF", "#0BB5D6", "#14B88A", "#E8A400", "#E0476B"))
SOFT = colors.HexColor("#F1F3FF")
W, H = A4
M = 18 * mm

S = dict(
    h1=ParagraphStyle("h1", fontName="DV-B", fontSize=19, leading=23, textColor=INK, spaceAfter=3),
    h2=ParagraphStyle("h2", fontName="DV-B", fontSize=12.5, leading=16, textColor=VIO, spaceBefore=8, spaceAfter=3),
    lead=ParagraphStyle("lead", fontName="DV", fontSize=9.6, leading=14, textColor=MUTED, spaceAfter=8),
    body=ParagraphStyle("body", fontName="DV", fontSize=9, leading=13.2, textColor=INK, alignment=TA_LEFT),
    small=ParagraphStyle("small", fontName="DV", fontSize=7.8, leading=10.5, textColor=MUTED),
    cell=ParagraphStyle("cell", fontName="DV", fontSize=7.8, leading=10.2, textColor=INK),
    cellb=ParagraphStyle("cellb", fontName="DV-B", fontSize=7.8, leading=10.2, textColor=colors.white),
    tag=ParagraphStyle("tag", fontName="DV-B", fontSize=7.2, leading=9, textColor=CYA),
    ct=ParagraphStyle("ct", fontName="DV-B", fontSize=10.5, leading=13.5, textColor=INK, spaceAfter=3),
)


def rl(s: str) -> str:
    """Make HTML-ish insight text safe for ReportLab Paragraph (escape bare &)."""
    s = re.sub(r"&(?!amp;|lt;|gt;|#)", "&amp;", s)
    return s.replace("<br>", "<br/>")


def P(t, st="body"):
    return Paragraph(rl(t), S[st])


def img(name, width):
    from PIL import Image as PI
    w, h = PI.open(FIG / f"{name}.png").size
    return Image(str(FIG / f"{name}.png"), width=width, height=width * h / w)


def card(c: dict):
    badge = {"data": ("Data-backed", MINT), "ctx": ("External context", AMB), "hyp": ("Hypothesis", ROSE)}
    badges = "  ".join(f'<font color="{badge[k][1].hexval().replace("0x", "#")}"><b>● {badge[k][0]}</b></font>' for _, k in c["badges"])
    rows = [[P(c["tag"].upper(), "tag")], [P(c["title"], "ct")], [P("<b>Evidence.</b> " + c["evidence"])],
            [P("<b>Why.</b> " + c["why"])], [P("<b>So what →</b> " + c["sowhat"])], [P(badges, "small")]]
    t = Table(rows, colWidths=[W - 2 * M - 8])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SOFT), ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5), ("LINEBEFORE", (0, 0), (0, -1), 3, VIO),
                           ("BACKGROUND", (0, 4), (-1, 4), colors.HexColor("#E7E2FF"))]))
    return KeepTogether([t, Spacer(1, 7)])


def table(data, widths, head=True, zebra=True, fs=None):
    rows = [[P(str(x), "cellb" if (head and i == 0) else "cell") for x in r] for i, r in enumerate(data)]
    t = Table(rows, colWidths=widths, repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#DDE1F3"))]
    if head:
        st.append(("BACKGROUND", (0, 0), (-1, 0), INK))
    if zebra:
        st += [("BACKGROUND", (0, i), (-1, i), SOFT) for i in range(2, len(rows), 2)]
    t.setStyle(TableStyle(st))
    return t


def kpi_tiles(items):
    cells = [[Paragraph(f'<font size="7" color="#6B7399">{rl(l)}</font><br/><font name="DV-B" size="15" color="#1B2447">{rl(v)}</font><br/><font size="7" color="#14B88A">{rl(s)}</font>',
                        ParagraphStyle("k", fontName="DV", leading=16)) for l, v, s in items]]
    t = Table(cells, colWidths=[(W - 2 * M) / len(items)] * len(items))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SOFT), ("BOX", (0, 0), (-1, -1), .5, colors.HexColor("#DDE1F3")),
                           ("INNERGRID", (0, 0), (-1, -1), 2, colors.white), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    return t


def on_page(c, doc):
    c.saveState()
    if doc.page > 1:
        c.setFillColor(INK); c.rect(0, H - 11 * mm, W, 11 * mm, stroke=0, fill=1)
        c.drawImage(str(cfg.ASSETS_DIR / "logo_icon.png"), M, H - 9.2 * mm, 6.5 * mm, 6.5 * mm, mask="auto")
        c.setFillColor(colors.white); c.setFont("DV-B", 8.5); c.drawString(M + 9 * mm, H - 7.4 * mm, "PulseIQ")
        c.setFont("DV", 7.5); c.setFillColor(colors.HexColor("#9AA4D6")); c.drawRightString(W - M, H - 7.4 * mm, "India's Digital Payments Intelligence · PhonePe Pulse 2018-2022")
        c.setFillColor(MUTED); c.setFont("DV", 7.5); c.drawString(M, 9 * mm, f"Insights report · generated {date.today():%d %b %Y}")
        c.drawRightString(W - M, 9 * mm, f"Page {doc.page}")
    c.restoreState()


def cover(c, doc):
    c.saveState()
    c.setFillColor(colors.HexColor("#0B0F1E")); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#7B5CFF")); c.setFillAlpha(.28); c.circle(W * .85, H * .86, 150, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#22D3EE")); c.setFillAlpha(.14); c.circle(W * .05, H * .22, 120, stroke=0, fill=1)
    c.setFillAlpha(1)
    c.drawImage(str(cfg.ASSETS_DIR / "logo_full_dark.png"), M, H - 62 * mm, 105 * mm, 31.5 * mm, mask="auto")
    c.setFillColor(colors.white); c.setFont("DV-B", 31); c.drawString(M, H * .52, "India's Digital Payments")
    c.drawString(M, H * .52 - 38, "Intelligence Report")
    c.setFont("DV", 12.5); c.setFillColor(colors.HexColor("#9AA4D6"))
    for i, ln in enumerate(["What 5 years of PhonePe Pulse data (2018-2022) say about growth,", "geography, behaviour - and why. Built with SQL, Power BI and Streamlit."]):
        c.drawString(M, H * .52 - 70 - i * 17, ln)
    c.setFont("DV-B", 9.5); c.setFillColor(colors.HexColor("#22D3EE"))
    c.drawString(M, 38 * mm, "36 states & UTs · 700+ districts · 20 quarters · 38 SQL queries · 13 insights")
    c.setFont("DV", 8.5); c.setFillColor(colors.HexColor("#9AA4D6")); c.drawString(M, 30 * mm, f"Business Analytics & Data Management project · {date.today():%B %Y}")
    c.restoreState()


def build():
    F = analysis.build_facts()
    N, I = F["national"], F["integrity"]
    cards = {c["tag"]: c for c in insights.curated(F)}
    con = db.get_connection()
    lib = db.load_query_library()
    con.close()
    CW = W - 2 * M
    st = []

    # ---------------- Executive summary ----------------
    st += [PageBreak(), P("Executive summary", "h1"),
           P("PhonePe's transaction data show one of the fastest digital-adoption curves in the world - but also a few things the headline numbers hide. "
             "This report explains <b>what happened, why, and what to do</b>.", "lead"),
           kpi_tiles([("Value 2022", f"₹{N['value_cr_2022'] / 1e5:.1f} L Cr", f"{N['value_multiple']:.0f}× since 2018"),
                      ("Transactions 2022", f"{N['count_2022'] / 1e9:.1f} B", f"CAGR {N['cagr_count'] * 100:.0f}%"),
                      ("Registered users", f"{N['users_2022'] / 1e6:.0f} M", f"CAGR {N['cagr_users'] * 100:.0f}%"),
                      ("Txns/user/qtr", f"{N['txn_per_user_q_2022Q4']:.1f}", f"{N['txn_per_user_q_2022Q4'] / N['txn_per_user_q_2018Q1']:.1f}× vs 2018")]),
           Spacer(1, 10), P("Five things to know", "h2")]
    pts = [
        f"<b>Growth is usage-led.</b> Value grew {N['value_multiple']:.0f}× while users grew {N['users_multiple']:.1f}×; average ticket barely moved ({N['cagr_ticket'] * 100:.1f}% CAGR). People pay <i>more often</i>, not more per payment.",
        f"<b>COVID-19 was a pause, not a break.</b> Only one quarter (2020 Q2, {F['covid']['qoq'] * 100:.1f}%) declined in five years; merchant payments' share of volume then rose from 28% to 53%.",
        f"<b>The mix has flipped.</b> Merchant payments are now 53% of transactions (10% in 2018); recharges fell from 37% to 9%. P2P still carries 78% of <i>value</i>.",
        f"<b>Growth is decelerating</b> - YoY value growth fell from {N['yoy_value'][2019] * 100:.0f}% (2019) to {N['yoy_value'][2022] * 100:.0f}% (2022) - and value is concentrated: the top 5 states hold {F['concentration']['top5'] * 100:.0f}%.",
        f"<b>Data caution.</b> Two districts (Hyderabad, Chhindwara) drive <b>{I['share_of_q3_increase'] * 100:.0f}%</b> of the 2022 Q3 value increase while their users grew 5%. Telangana's #1 rank becomes #{I['telangana_rank_adj']} once they are excluded - validate before acting on 2022 H2 state rankings."]
    for p in pts:
        st.append(P("• " + p)); st.append(Spacer(1, 3))
    st += [Spacer(1, 6), P("Top recommendations", "h2")]
    for r in insights.recommendations(F)[:4]:
        st.append(P(f"<b>{r['priority']}. {r['action']}</b> - {r['detail']}")); st.append(Spacer(1, 2))
    st.append(img("05_tilemap", CW))

    # ---------------- Scope & method ----------------
    chk = []
    for ln in (cfg.PROCESSED_DIR / "data_quality_report.md").read_text().splitlines()[4:]:
        parts = [p.strip().replace("**", "") for p in ln.strip("|").split("|")]
        if len(parts) == 4:
            chk.append(parts[1:])
    st += [PageBreak(), P("1. Scope, data and method", "h1"),
           P("Six pre-processed PhonePe Pulse extracts were merged into a star schema in SQLite and analysed with 38 SQL queries, a Streamlit dashboard and a Power BI model.", "lead"),
           table([["File", "Grain", "Rows", "Used for"],
                  ["aggregated_transaction", "state × quarter × payment type", "3,594", "volume, value, mix, ticket size"],
                  ["aggregated_user", "state × quarter × handset brand", "6,732", "device analysis (ends 2022 Q1)"],
                  ["map_transaction", "state × quarter × district", "14,636", "district analytics, reconciliation"],
                  ["map_user", "state × quarter × district", "14,640", "registered users, engagement"],
                  ["top_transaction / top_user", "state × quarter × top-10 districts", "5,920 each", "PhonePe leaderboards"]],
                 [CW * .26, CW * .32, CW * .12, CW * .30]),
           Spacer(1, 8), P("Pre-processing steps", "h2"),
           P("① dropped the stray index column · ② converted URL-style state slugs to proper names · ③ stripped the ' district' suffix so map_ and top_ files join · "
             "④ created surrogate keys (state_id, period_id) · ⑤ loaded into 2 dimensions + 6 facts with primary/foreign keys and indexes · ⑥ built 9 analytical views · ⑦ ran 18 automated validation checks · ⑧ exported tidy CSVs for Power BI."),
           Spacer(1, 6), P("Validation results", "h2"), table([["Check", "Status", "Detail"]] + chk, [CW * .42, CW * .09, CW * .49]),
           Spacer(1, 6), P("Definitions that matter", "h2"),
           P("• <b>Registered users</b> are a cumulative snapshot - never summed across quarters (year-end = Q4). • <b>Engagement</b> = transactions ÷ registered users per quarter. "
             "• <b>Avg ticket</b> = value ÷ transactions. • <b>CAGR</b> = (2022 ÷ 2018)<super>1/4</super> − 1. • <b>Regions</b> follow India's Zonal Councils (islands separate). "
             "• <b>Adjusted view</b> excludes the two flagged districts in all periods so growth stays like-for-like.")]

    def section(title, lead, figs, tags):
        out = [PageBreak(), P(title, "h1"), P(lead, "lead")]
        out += figs
        out.append(Spacer(1, 6))
        out += [card(cards[t]) for t in tags]
        return out

    st += section("2. National performance", "How big did it get, how fast, and what drove it?",
                  [img("01_trend", CW), Spacer(1, 4), table([["Metric", "2018", "2022", "CAGR"],
                       ["Transaction value", f"₹{N['value_cr_2018'] / 1e5:.2f} L Cr", f"₹{N['value_cr_2022'] / 1e5:.2f} L Cr", f"{N['cagr_value'] * 100:.1f}%"],
                       ["Transactions", f"{N['count_2018'] / 1e9:.2f} B", f"{N['count_2022'] / 1e9:.2f} B", f"{N['cagr_count'] * 100:.1f}%"],
                       ["Registered users (year-end)", f"{N['users_2018'] / 1e6:.0f} M", f"{N['users_2022'] / 1e6:.0f} M", f"{N['cagr_users'] * 100:.1f}%"],
                       ["Avg ticket size", f"₹{N['ticket_2018']:,.0f}", f"₹{N['ticket_2022']:,.0f}", f"{N['cagr_ticket'] * 100:.1f}%"]],
                       [CW * .4, CW * .2, CW * .2, CW * .2])], ["Growth engine", "Resilience"])
    st += section("3. Momentum, seasonality and outlook", "Is growth still accelerating - and where is it heading?",
                  [Table([[img("02_index", CW * .5), img("14_season", CW * .4)]], colWidths=[CW * .55, CW * .45])],
                  ["Momentum", "Seasonality"])
    st.append(KeepTogether([img("12_forecast", CW * .62), Spacer(1, 4), card(cards["Outlook"])]))
    st += section("4. Payment mix and ticket size", "What are people paying for, and how big is each payment?",
                  [img("03_mix", CW), Table([[img("04_ticket", CW * .5), img("16_merchant", CW * .46)]], colWidths=[CW * .52, CW * .48])],
                  ["Payment mix", "Ticket size", "Merchant adoption"])
    st += section("5. Geography", "Where is the value - and who is gaining share?",
                  [img("06_pareto", CW), Table([[img("07_regions", CW * .48), img("15_heat", CW * .4)]], colWidths=[CW * .52, CW * .48])],
                  ["Geography", "Hubs"])
    st += [PageBreak(), P("6. Engagement, devices and districts", "h1"), P("Beyond scale: who uses the app most, on what handsets, and where is the upside?", "lead"),
           img("08_engagement", CW * .78), Spacer(1, 4), card(cards["Engagement"]),
           Table([[img("09_brands", CW * .47), img("13_districts_top", CW * .5)]], colWidths=[CW * .5, CW * .5]), Spacer(1, 4), card(cards["Devices"])]
    st += section("7. Data integrity deep-dive", "The most important caveat in this report - found by SQL (queries Q36-Q38).",
                  [img("10_integrity", CW * .6), img("11_districts", CW * .9)], ["Data integrity"])
    sc = [["District", "Quarter", "Txn ×", "User ×", "Value added ₹ Cr"]] + [[r["district"] + f" ({r['state']})", r["period_label"], f"{r['tx']:.2f}", f"{r['ux']:.2f}", f"{r['added_cr']:,.0f}"] for r in F["step_changes"][:6]]
    st += [P("Detected step-changes (query Q36)", "h2"), table(sc, [CW * .38, CW * .14, CW * .12, CW * .12, CW * .24]),
           Spacer(1, 4), P("<b>Detection rule:</b> transactions ≥1.8× in one quarter while registered users grow &lt;25% (base ≥5M transactions). "
                           "<b>What we do not claim:</b> that the numbers are wrong - only that they are inconsistent with the user base and need confirmation from the data owner. "
                           "Chengalpattu, Mumbai, Varanasi, Durg and Purba Bardhaman show the same signature at smaller scale in the same quarter, which points to a systemic re-attribution rather than organic growth.")]

    # ---------------- Recommendations ----------------
    rec = [["#", "Action", "Why / detail", "KPI to track"]] + [[r["priority"], r["action"], r["detail"], r["kpi"]] for r in insights.recommendations(F)]
    st += [PageBreak(), P("8. Recommendations", "h1"), P("Prioritised by impact and confidence.", "lead"), table(rec, [CW * .05, CW * .22, CW * .45, CW * .28]),
           Spacer(1, 10), P("Limitations and next steps", "h2"),
           P("• PhonePe-only data: low engagement in a state does not mean low digital-payment adoption overall. • Brand data ends 2022 Q1. • No population, income or merchant counts - adding census/RBI data would let us compute true penetration. "
             "• Forecasts are scenarios, not predictions; validate against later Pulse releases. • 'Why' statements marked <i>External context</i> or <i>Hypothesis</i> are plausible drivers that this dataset alone cannot prove.")]

    # ---------------- Deliverables & traceability ----------------
    reqs = [["Requirement from the brief", "Delivered"],
            ["Live geo-visualisation dashboard (Tableau / Power BI)", "Streamlit app (Geo Explorer: bubble map, treemap, district drill-down) + Power BI pack (theme, 40+ DAX measures, Power Query, build guide)"],
            ["≥ 10 dropdowns", "13 sidebar dropdowns (year, quarter, state, district, region, type, metric, brand, top-N, growth basis, granularity, map style, data view)"],
            ["Merge preprocessed files; import data", "ETL → SQLite star schema (2 dims + 6 facts + 9 views); tidy CSVs for Power BI"],
            ["Geo map with layers", "Switchable metric layers (value, count, users, ticket, engagement); size + colour encoding"],
            ["Growth rate & KPIs (CAGR / YoY)", "CAGR cards, YoY/QoQ switch, YoY heat-map, rank movement; SQL Q05-Q07"],
            ["Top user / top transaction plots", "Top Performers page incl. PhonePe top-user vs top-transaction leaderboards"],
            ["Trends, patterns, changes over time", "Annotated trends, de-trended seasonality, forecast scenarios"],
            ["Data accuracy", "18 validation checks, reconciliation, integrity detector, adjusted view"],
            ["Interact, filter, drill down", "Global filters; state → district drill-down; state comparison"],
            ["Insights from the dashboards", "13 insights with evidence → why → so-what; this report; slide deck"],
            ["Secure, efficient", "Read-only SQL sandbox (SELECT only, row cap, timeout), caching, indexed schema"],
            ["SQL analysis file · SQL playground", "sql/ (38 queries) · Streamlit SQL Playground with query library, schema browser, charts"],
            ["Modular, commented code", "pulseiq/ package + views/ + etl/ + tests/ (23 unit tests + offline smoke test)"]]
    st += [PageBreak(), P("9. Deliverables and requirement coverage", "h1"), table(reqs, [CW * .36, CW * .64])]

    # ---------------- Appendix: SQL index ----------------
    q = [["ID", "Query", "Category", "Key insight"]] + [[x.qid, x.title, x.category, x.insight[:150] + ("…" if len(x.insight) > 150 else "")] for x in lib]
    st += [PageBreak(), P("Appendix A. SQL query index (sql/02_analysis_queries.sql)", "h1"),
           P("Techniques: CTEs, window functions (LAG/LEAD/RANK/NTILE/ROW_NUMBER), conditional aggregation, anti-joins, CAGR via POW, least-squares regression and z-scores in pure SQL.", "lead"),
           table(q, [CW * .06, CW * .26, CW * .16, CW * .52])]

    doc = BaseDocTemplate(str(OUT), pagesize=A4, leftMargin=M, rightMargin=M, topMargin=17 * mm, bottomMargin=16 * mm,
                          title="PulseIQ - India's Digital Payments Intelligence Report", author="PulseIQ")
    doc.addPageTemplates([PageTemplate("cover", [Frame(0, 0, W, H, id="c")], onPage=cover, autoNextPageTemplate="body"),
                          PageTemplate("body", [Frame(M, 16 * mm, W - 2 * M, H - 33 * mm, id="b", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], onPage=on_page)])
    doc.build([Spacer(1, 1)] + st)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
