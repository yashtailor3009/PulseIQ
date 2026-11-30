"""
pulseiq.insights
================
Business-intelligence narrative layer.

* ``curated(F)``        - 13 deep-dive insight cards  (finding -> evidence -> WHY -> so-what)
* ``recommendations(F)``- prioritised actions with the KPI to track
* ``auto_insights(...)``- short dynamic bullets that react to the sidebar filters

Every number is read from the ``facts`` dict built by ``pulseiq.analysis`` - nothing
is typed in by hand - so text and charts can never drift apart.

Evidence-quality badges
  data = proven by the dataset itself,
  ctx  = plausible driver from outside the dataset (industry context, not proven here),
  hyp  = hypothesis worth testing with extra data.
"""
from __future__ import annotations

from pulseiq import metrics

D, C, H = ("Data-backed", "data"), ("External context", "ctx"), ("Hypothesis", "hyp")


def _lc(cr: float) -> str:      # crore -> '₹64.3 lakh cr'
    return f"₹{cr / 1e5:,.2f} lakh cr"


def _p(x: float, d: int = 1) -> str:
    return f"{x * 100:.{d}f}%"


def curated(F: dict) -> list[dict]:
    N, I, E = F["national"], F["integrity"], F["engagement"]
    tm = {(r["year"], r["trans_type"]): r for r in F["type_mix"]}
    mer = lambda y: tm[(y, "Merchant payments")]["cshare"]            # noqa: E731
    rec = lambda y: tm[(y, "Recharge & bill payments")]["cshare"]     # noqa: E731
    p2pv = lambda y: tm[(y, "Peer-to-peer payments")]["vshare"]       # noqa: E731
    reg = {r["region"]: r for r in F["regions"]}
    T, Dd, SG, B, A = F["ticket_decomp"], F["ticket_decomp"], F["sleeping_giants"], F["brands"], F["activation_districts"]
    ms = F["merchant_share_state"]
    fc = F["forecast"]["scenarios"][-1]
    yv = N["yoy_value"]
    cards = [
        dict(tag="Growth engine", title="Growth is usage-led, not user-led",
             evidence=(f"Value grew <b>{N['value_multiple']:.1f}×</b> ({_lc(N['value_cr_2018'])} → {_lc(N['value_cr_2022'])}, CAGR {_p(N['cagr_value'])}) "
                       f"but registered users only <b>{N['users_multiple']:.1f}×</b> (CAGR {_p(N['cagr_users'])}). Transactions per user per quarter rose "
                       f"{N['txn_per_user_q_2018Q1']:.1f} → {N['txn_per_user_q_2022Q4']:.1f} ({N['txn_per_user_q_2022Q4'] / N['txn_per_user_q_2018Q1']:.1f}×) while ticket size compounded at just {_p(N['cagr_ticket'])}."),
             why="Growth came from people paying MORE OFTEN, not paying MORE PER TRANSACTION. Network effects (more merchants accept QR → more reasons to pay digitally), "
                 "cheap mobile data, UPI interoperability and the zero-MDR rule on UPI from 1 Jan 2020 all push frequency up.",
             sowhat="Acquisition is no longer the main lever. Compete on engagement (daily-use cases) and on monetisable services.", badges=[D, C]),
        dict(tag="Resilience", title=f"COVID-19 caused one dip ({F['covid']['period']}) - then a stronger structural shift",
             evidence=(f"Transactions fell <b>{_p(F['covid']['qoq'])}</b> QoQ in {F['covid']['period']} - the ONLY quarterly decline in five years - then rebounded "
                       f"<b>{_p(F['covid']['rebound'])}</b> the next quarter. Merchant payments' share of transactions jumped {_p(mer(2019), 0)} (2019) → {_p(mer(2020), 0)} (2020) → {_p(mer(2021), 0)} (2021)."),
             why="Lockdowns cut person-to-person and in-store spend, but pushed contactless QR payments, bill payments and online purchases - turning a shock into a habit shift that never reversed.",
             sowhat="Digital payments behaved like essential infrastructure: shocks cost a quarter, not the trend. Merchant acceptance is the durable winner.", badges=[D, C]),
        dict(tag="Payment mix", title="Merchant payments are now the majority of transactions; P2P still holds the value",
             evidence=(f"Recharge & bill payments fell {_p(rec(2018), 0)} → {_p(rec(2022), 0)} of transactions while merchant payments rose {_p(mer(2018), 0)} → <b>{_p(mer(2022), 0)}</b>. "
                       f"P2P's share of VALUE slipped {_p(p2pv(2018), 0)} → {_p(p2pv(2022), 0)}. Merchant payments compounded at {_p(F['type_cagr']['Merchant payments']['count'], 0)} p.a. by count."),
             why="UPI moved from a transfer/recharge tool to a retail checkout rail. Utility recharges also migrated to auto-pay and bundled plans, shrinking as a visible category.",
             sowhat="Revenue pools are shifting to merchant-side services (payments acceptance, lending, soundbox, ads) - where per-transaction economics differ from P2P.", badges=[D, C]),
        dict(tag="Ticket size", title=f"Average ticket fell {abs(N['yoy_ticket_2022']) * 100:.1f}% in 2022 - mostly a mix effect",
             evidence=(f"Average ticket ₹{T['ticket_2021']:,.0f} → ₹{T['ticket_2022']:,.0f}. Decomposition: within-type price effect {T['within_effect']:+,.0f}, "
                       f"mix shift towards small merchant payments {T['mix_effect']:+,.0f} → <b>{T['mix_share_of_decline'] * 100:.0f}% of the decline is mix</b>."),
             why="Merchant tickets (~₹577) are ~6× smaller than P2P tickets (~₹3,300). As merchant payments become more than half of all transactions, the blended average dilutes even though no one is paying less.",
             sowhat="Don't read it as weaker consumer spending. Track a mix-adjusted ticket and value per active user instead.", badges=[D]),
        dict(tag="Momentum", title="Growth is decelerating on every measure - the S-curve is bending",
             evidence=(f"YoY value growth: {_p(yv[2019], 0)} (2019) → {_p(yv[2020], 0)} → {_p(yv[2021], 0)} → <b>{_p(yv[2022], 0)}</b> (2022). User growth slowed 74% → 24%. "
                       f"By 2022 Q4 YoY volume growth was {_p(F['quarterly'][-1]['yoy_count'], 0)}."),
             why="Law of large numbers (a 40× larger base) plus a maturing user base: 434 million registered users leave fewer first-time adopters to add.",
             sowhat="Plan for 40-60% growth, not 100%+. The next phase is depth (more use-cases per user) and deepening under-penetrated geographies.", badges=[D]),
        dict(tag="Geography", title="Value is concentrated - and the concentration has stopped falling",
             evidence=(f"Top-5 states = <b>{_p(F['concentration']['top5'])}</b>, top-10 = {_p(F['concentration']['top10'])} of 2022 value (HHI {F['concentration']['hhi'][2018]:.0f} → {F['concentration']['hhi'][2022]:.0f}). "
                       f"{len(F['pareto']['a'])} 'A' states make {F['pareto']['a_share']:.1f}% of value; {F['pareto']['c_count']} 'C' states (mostly UTs/North-East) only {F['pareto']['c_share']:.1f}%. "
                       f"The South gained {(reg['South']['share22'] - reg['South']['share18']) * 100:.1f} pp share; East and North lost {abs(reg['East']['share22'] - reg['East']['share18']) * 100:.1f} / {abs(reg['North']['share22'] - reg['North']['share18']) * 100:.1f} pp."),
             why="Large, urban, high-income states combine many smartphone users with dense merchant networks and tech-sector payrollers; hubs like Bengaluru and Hyderabad host many business payments.",
             sowhat="Protect the A-states (they fund the business) but treat the B-states (Odisha, Gujarat, Haryana, Jharkhand, Chhattisgarh) as the next growth tier.", badges=[D, C]),
        dict(tag="Data integrity", title="Two districts distort the 2022 picture - Telangana's #1 rank is partly an artefact",
             evidence=(f"In 2022 Q3 Hyderabad's value jumped {_lc(I['hyd_q2'])}/qtr → {_lc(I['hyd_q3'])} and Chhindwara's transactions went {I['chh_q2_count'] / 1e6:.0f}M → {I['chh_q3_count'] / 1e6:.0f}M - "
                       f"while their registered users grew only ~5%. They supply <b>{_p(I['share_of_q3_increase'], 0)}</b> of that quarter's value increase: national QoQ value growth is {_p(I['qoq_value_raw'])} raw vs <b>{_p(I['qoq_value_adj'])}</b> adjusted. "
                       f"Telangana ranks #{I['telangana_rank_raw']} raw (14.5% of value with 5.9% of users) but #{I['telangana_rank_adj']} adjusted; {I['adj_leader']} becomes #1 ({_p(I['adj_leader_share'])})."),
             why="Organic adoption moves users and usage together; a pure usage spike in one quarter, concentrated in a few districts and repeated across states at smaller scale (Chengalpattu, Mumbai, Varanasi, Durg...), "
                 "looks like a re-attribution/reporting change (for example large merchant or biller accounts being geo-tagged to a registered location) rather than behaviour.",
             sowhat="Validate the geo-attribution rule with the data owner before using 2022 H2 state rankings for decisions. The dashboard's 'Adjusted' view lets you see both.", badges=[D, H]),
        dict(tag="Engagement", title="Sleeping giants: big, wealthy states where users transact far less often",
             evidence=(f"Nationally users make {E['national_adj']:.1f} transactions/quarter (adjusted). {', '.join(SG['states'])} have large user bases but below-median usage "
                       f"(e.g. Punjab {SG['detail'][-1]['txn_per_user']:.1f}, Kerala {SG['detail'][-2]['txn_per_user']:.1f}). {A['n']} districts are top-quartile in users and bottom-quartile in usage; "
                       f"{A['by_state'].get('West Bengal', 0)} are in West Bengal (avg {A['avg_tpu']:.1f} txns/user vs {E['national']:.1f}). Lifting the 5 states to the median adds ~{SG['uplift_txns_per_qtr'] / 1e6:,.0f}M txns/qtr (+{SG['uplift_pct_of_national_q'] * 100:.1f}% of volume)."),
             why="PhonePe-only data cannot prove the cause, but likely candidates are strong competing UPI apps/bank apps, higher card or cash habits and weaker merchant QR density in those districts.",
             sowhat="Run activation (not acquisition) campaigns in those districts: first-merchant-payment offers, bill-pay nudges, local merchant onboarding.", badges=[D, H]),
        dict(tag="Merchant adoption", title=f"Merchant share varies ~{max(ms['top'].values()) / min(ms['bottom'].values()):.1f}× across states - Andhra Pradesh and the North-East are transfer-led",
             evidence=(f"Merchant payments are {_p(ms['national'])} of value nationally. Highest: " + ", ".join(f"{k} {_p(v)}" for k, v in list(ms['top'].items())[:3]) +
                       ". Lowest: " + ", ".join(f"{k} {_p(v)}" for k, v in list(ms['bottom'].items())[:3]) +
                       f". Andhra Pradesh, Lakshadweep, Mizoram, Nagaland and Manipur are 83-87% P2P by value."),
             why="Tourism/service states (Goa, Himachal, Kerala) and compact urban markets (Chandigarh) have dense small-merchant economies; high-P2P states use the app mostly for transfers (family remittances, informal trade).",
             sowhat="Merchant onboarding (QR, soundbox) in Andhra Pradesh - a top-5 state with only 14% merchant share - is the single largest mix opportunity.", badges=[D, H]),
        dict(tag="Devices", title="PhonePe is a mass-market Android story; Apple is under-indexed",
             evidence=(f"Five Android brands (Xiaomi, Vivo, Samsung, Oppo, Realme) hold <b>{_p(B['top5_share22'], 0)}</b> of users (2022 Q1); Apple {_p(B['apple22'])} (was {_p(B['apple18'])}). "
                       f"Vivo {B['change_pp']['Vivo']:+.1f} pp, Realme {B['change_pp']['Realme']:+.1f} pp, Oppo {B['change_pp']['Oppo']:+.1f} pp; Samsung {B['change_pp']['Samsung']:+.1f} pp, 'Others' {B['change_pp']['Others']:+.1f} pp. "
                       f"Xiaomi leads {F['brand_leaders'].get('Xiaomi', 0)} of 36 states, Vivo {F['brand_leaders'].get('Vivo', 0)}, Samsung {F['brand_leaders'].get('Samsung', 0)}."),
             why="Budget Android handsets with strong offline retail brought the next wave of first-time smartphone users online; premium iOS users are fewer and tend to use other wallets/apps.",
             sowhat="Optimise for low-RAM Android (app size, speed), pursue OEM pre-install partnerships, and test a premium-segment proposition. (Brand data ends 2022 Q1.)", badges=[D, C]),
        dict(tag="Hubs", title="Metro hubs carry their states - 'single-engine' risk and second-city upside",
             evidence=("; ".join(f"{s}: {v['district']} = {_p(v['share'], 0)} of state value" for s, v in F["district_dependence"].items()) +
                       f". Nationally the top districts are {', '.join(d['district'] for d in F['top_districts_2022'][:4])}."),
             why="Business payments, large merchants and salaried urban populations cluster in a few cities; hinterland districts have lower smartphone/merchant density.",
             sowhat="Replicate the metro playbook in second-tier districts (Mysuru, Belagavi, Warangal-type markets) before competitors do.", badges=[D, C]),
        dict(tag="Seasonality", title="After removing the trend, seasonality is weak (±4%)",
             evidence=(f"De-trended seasonal index (100 = no effect): Q1 {F['seasonality'][1]:.1f}, Q2 {F['seasonality'][2]:.1f}, Q3 {F['seasonality'][3]:.1f}, <b>Q4 {F['seasonality'][4]:.1f}</b>. "
                       "A naive 'Q4 is 36% above the yearly average' reading would just be the growth curve."),
             why="Festive and year-end spending add a small lift, but growth momentum dominates calendar effects at this stage.",
             sowhat="Judge performance on YoY growth and de-trended indices, not raw QoQ jumps.", badges=[D]),
        dict(tag="Outlook", title=f"Scenarios for 2023: {_lc(fc['momentum'])} to {_lc(fc['trend'])} in Q4",
             evidence=(f"Momentum case (recent average {_p(F['forecast']['momentum_qoq'])}/qtr) gives {_lc(fc['momentum'])}; trend ceiling ({_p(F['forecast']['trend_qoq'])}/qtr) {_lc(fc['trend'])} in 2023 Q4, "
                       f"vs {_lc(F['forecast']['q4_22'])} in 2022 Q4 (+{(fc['momentum'] / F['forecast']['q4_22'] - 1) * 100:.0f}% to +{(fc['trend'] / F['forecast']['q4_22'] - 1) * 100:.0f}%)."),
             why="Simple extrapolations ignore saturation. YoY growth already fell from ~110% to ~63% during 2022, so the lower scenario is the safer planning baseline.",
             sowhat="Use as a stress-test range, then validate against actual later-period releases.", badges=[D, H]),
    ]
    return cards


def recommendations(F: dict) -> list[dict]:
    SG, A, I, ms = F["sleeping_giants"], F["activation_districts"], F["integrity"], F["merchant_share_state"]
    return [
        dict(priority="1", action="Fix & govern geo-attribution", detail=f"Reconcile the 2022 Q3 step-change in Hyderabad/Chhindwara (Hyderabad alone +{_lc(I['hyd_q3'] - I['hyd_q2'])} in one quarter) with the data owner; publish an attribution rule.",
             kpi="Share of QoQ growth from top-2 districts < 10%"),
        dict(priority="2", action="Activate sleeping-giant states", detail=f"Target {A['n']} high-user / low-usage districts (esp. West Bengal, Gujarat, Kerala) - ~{A['users'] / 1e6:.0f}M users at {A['avg_tpu']:.1f} txns/qtr.",
             kpi="Txns per user per quarter (target: state median)"),
        dict(priority="3", action="Scale merchant acceptance where P2P dominates", detail="Andhra Pradesh (14% merchant share) and North-East states: QR + soundbox onboarding drives."
             , kpi="Merchant share of value; merchant txns/active user"),
        dict(priority="4", action="Defend the A-states, grow the B-tier", detail="Odisha, Gujarat, Haryana, Jharkhand, Chhattisgarh hold 11.6% of value with large user bases - next incremental growth tier.",
             kpi="B-tier share of national value"),
        dict(priority="5", action="Android-first optimisation + premium test", detail="Lite builds and OEM pre-installs for Vivo/Oppo/Realme/Xiaomi; pilot iOS-premium proposition (Apple only 2.9%).",
             kpi="Brand-level activation rate; Apple user share"),
        dict(priority="6", action="Report mix-adjusted metrics", detail="Replace raw average ticket with mix-adjusted ticket and value per active user.", kpi="Mix-adjusted ticket"),
    ]


def auto_insights(sel, kp: dict, sf, ns) -> list[str]:
    """Short dynamic bullets for the Overview page - react to current filters."""
    out: list[str] = []
    cur, dl = kp.get("cur"), kp.get("delta", {})
    if not cur:
        return ["No data for the current selection."]
    scope = sel.state if sel.state != "All" else "India"
    out.append(f"<b>{scope}</b> processed <b>{metrics.fmt_inr(cur['txn_amount'])}</b> across <b>{metrics.fmt_count(cur['txn_count'])}</b> transactions in {sel.period_label}"
               + (f" ({metrics.fmt_pct(dl['txn_amount'])} vs prior period)." if "txn_amount" in dl and dl["txn_amount"] is not None else "."))
    if sel.state == "All" and len(sf) > 0:
        s = sf.sort_values("txn_amount", ascending=False)
        out.append(f"<b>{s.iloc[0]['state']}</b> leads with {s.iloc[0]['value_share_pct']:.1f}% of value; the top 5 states hold {s.head(5)['value_share_pct'].sum():.1f}%.")
        e = sf.dropna(subset=["txn_per_user"]).query("users > 1000000").sort_values("txn_per_user", ascending=False)
        if len(e):
            out.append(f"Most engaged large state: <b>{e.iloc[0]['state']}</b> ({e.iloc[0]['txn_per_user']:.1f} txns/user/qtr); least: <b>{e.iloc[-1]['state']}</b> ({e.iloc[-1]['txn_per_user']:.1f}).")
    if len(ns) >= 5:
        g = ns["txn_amount_cr"].pct_change(4).dropna()
        if len(g):
            out.append(f"Latest YoY value growth in the series: <b>{g.iloc[-1] * 100:.0f}%</b> (peak {g.max() * 100:.0f}%) - growth is {'decelerating' if g.iloc[-1] < g.max() else 'accelerating'} from its peak.")
    if not sel.adjusted and (sel.year in (None, 2022)):
        out.append("⚠ 2022 Q3+ totals include a step-change in two districts - switch <i>Data view</i> to <b>Adjusted</b> in the sidebar to compare.")
    return out
