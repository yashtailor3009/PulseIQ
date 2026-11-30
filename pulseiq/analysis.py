"""
pulseiq.analysis
================
Computes every headline fact used in the dashboard's "Insights" page, the PDF
report and the slide deck - ONCE, from the database - so the three deliverables
can never disagree with each other.

``build_facts()`` returns a plain, JSON-serialisable dict.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from pulseiq import config as cfg
from pulseiq import db, metrics

CR = cfg.CRORE


def _q(con, sql: str) -> pd.DataFrame:
    return db.read_sql(con, sql)


def build_facts(db_path=cfg.DB_PATH) -> dict:
    con = db.get_connection(db_path)
    try:
        return _build(con)
    finally:
        con.close()


def _build(con) -> dict:
    F: dict = {}
    nat_y = _q(con, "SELECT * FROM v_national_year ORDER BY year").set_index("year")
    nat_q = _q(con, "SELECT * FROM v_national_quarter ORDER BY period_id")
    nat_qa = _q(con, "SELECT * FROM v_national_quarter_adj ORDER BY period_id")
    sy = _q(con, "SELECT * FROM v_state_year")
    sq = _q(con, "SELECT * FROM v_state_quarter")
    sqa = _q(con, "SELECT * FROM v_state_quarter_adj")
    tt = _q(con, "SELECT * FROM v_trans_type_quarter")
    bb = _q(con, "SELECT * FROM v_brand_quarter")
    dq = _q(con, "SELECT * FROM v_district_quarter")

    # ---------------- national ----------------
    y18, y22 = nat_y.loc[2018], nat_y.loc[2022]
    F["national"] = dict(
        value_cr_2018=y18.txn_amount_cr, value_cr_2022=y22.txn_amount_cr,
        count_2018=int(y18.txn_count), count_2022=int(y22.txn_count),
        users_2018=int(y18.year_end_users), users_2022=int(y22.year_end_users),
        ticket_2018=y18.avg_ticket_inr, ticket_2022=y22.avg_ticket_inr,
        value_multiple=y22.txn_amount_cr / y18.txn_amount_cr,
        users_multiple=y22.year_end_users / y18.year_end_users,
        cagr_value=metrics.cagr(y18.txn_amount_cr, y22.txn_amount_cr, 4),
        cagr_count=metrics.cagr(y18.txn_count, y22.txn_count, 4),
        cagr_users=metrics.cagr(y18.year_end_users, y22.year_end_users, 4),
        cagr_ticket=metrics.cagr(y18.avg_ticket_inr, y22.avg_ticket_inr, 4),
        yoy_value={int(y): float(nat_y.txn_amount.pct_change().loc[y]) for y in range(2019, 2023)},
        yoy_count={int(y): float(nat_y.txn_count.pct_change().loc[y]) for y in range(2019, 2023)},
        yoy_ticket_2022=float(nat_y.avg_ticket_inr.pct_change().loc[2022]),
        txn_per_user_q_2018Q1=float(nat_q.txn_per_user.iloc[0]),
        txn_per_user_q_2022Q4=float(nat_q.txn_per_user.iloc[-1]),
        share_of_5yr_value_2022=float(y22.txn_amount / nat_y.txn_amount.sum()),
    )
    nq = nat_q.copy()
    nq["qoq_count"] = nq.txn_count.pct_change()
    nq["yoy_count"] = nq.txn_count.pct_change(4)
    nq["yoy_value"] = nq.txn_amount.pct_change(4)
    nq["qoq_value"] = nq.txn_amount.pct_change()
    F["quarterly"] = nq[["period_label", "txn_count", "txn_amount_cr", "registered_users", "txn_per_user",
                         "qoq_count", "qoq_value", "yoy_count", "yoy_value"]].replace({np.nan: None}).to_dict("records")
    neg = nq[nq.qoq_count < 0]
    F["covid"] = dict(period=neg.period_label.iloc[0], qoq=float(neg.qoq_count.iloc[0]),
                      rebound=float(nq.loc[neg.index[0] + 1, "qoq_count"]), n_negative=int(len(neg)))

    # ---------------- states / regions ----------------
    s22 = sy[sy.year == 2022].sort_values("txn_amount", ascending=False).reset_index(drop=True)
    tot22 = s22.txn_amount.sum()
    s22["share"] = s22.txn_amount / tot22
    F["top_states_2022"] = s22.head(10)[["state", "region", "txn_amount_cr", "share"]].to_dict("records")
    F["concentration"] = dict(
        top5=float(s22.share.head(5).sum()), top10=float(s22.share.head(10).sum()),
        hhi={int(y): metrics.hhi(100 * g.txn_amount / g.txn_amount.sum()) for y, g in sy.groupby("year")},
    )
    pt = metrics.pareto_table(s22, "state", "txn_amount")
    F["pareto"] = dict(a=pt[pt.abc == "A"].state.tolist(), b=pt[pt.abc == "B"].state.tolist(),
                       c_count=int((pt.abc == "C").sum()),
                       a_share=float(pt[pt.abc == "A"].share_pct.sum()), b_share=float(pt[pt.abc == "B"].share_pct.sum()),
                       c_share=float(pt[pt.abc == "C"].share_pct.sum()))
    reg = sy[sy.year.isin([2018, 2022])].pivot_table(index="region", columns="year", values="txn_amount", aggfunc="sum")
    reg["share18"] = reg[2018] / reg[2018].sum()
    reg["share22"] = reg[2022] / reg[2022].sum()
    reg["cagr"] = [metrics.cagr(a, b, 4) for a, b in zip(reg[2018], reg[2022])]
    reg["value22_cr"] = reg[2022] / CR
    F["regions"] = reg.reset_index()[["region", "share18", "share22", "cagr", "value22_cr"]].to_dict("records")

    piv = sy.pivot(index="state", columns="year", values="txn_amount")
    gr = pd.DataFrame({"cagr": [metrics.cagr(a, b, 4) for a, b in zip(piv[2018], piv[2022])]}, index=piv.index)
    gr["rank18"] = piv[2018].rank(ascending=False)
    gr["rank22"] = piv[2022].rank(ascending=False)
    gr["growth_contrib"] = (piv[2022] - piv[2018]) / (piv[2022].sum() - piv[2018].sum())
    F["growth_states"] = gr.reset_index().sort_values("growth_contrib", ascending=False).head(8).to_dict("records")

    # ---------------- engagement ----------------
    q4 = sq[sq.period_id == 20224].copy()
    q4a = sqa[sqa.period_id == 20224].copy()
    nat_tpu = q4.txn_count.sum() / q4.registered_users.sum()
    nat_tpu_adj = q4a.txn_count.sum() / q4a.registered_users.sum()
    F["engagement"] = dict(
        national=float(nat_tpu), national_adj=float(nat_tpu_adj),
        top=q4.sort_values("txn_per_user", ascending=False).head(5)[["state", "txn_per_user"]].to_dict("records"),
        bottom=q4.sort_values("txn_per_user").head(5)[["state", "txn_per_user"]].to_dict("records"),
        telangana_raw=float(q4[q4.state == "Telangana"].txn_per_user.iloc[0]),
        telangana_adj=float(q4a[q4a.state == "Telangana"].txn_per_user.iloc[0]),
        mp_raw=float(q4[q4.state == "Madhya Pradesh"].txn_per_user.iloc[0]),
        mp_adj=float(q4a[q4a.state == "Madhya Pradesh"].txn_per_user.iloc[0]),
    )
    # segmentation on the ADJUSTED data (so the two flagged districts don't distort medians)
    seg = q4a.copy()
    seg["user_half"] = np.where(seg.registered_users >= seg.registered_users.median(), "big", "small")
    seg["use_half"] = np.where(seg.txn_per_user >= seg.txn_per_user.median(), "engaged", "low")
    giants = seg[(seg.user_half == "big") & (seg.use_half == "low")].sort_values("registered_users", ascending=False)
    target = float(seg.txn_per_user.median())
    giants = giants.assign(uplift_txn=(target - giants.txn_per_user).clip(lower=0) * giants.registered_users)
    F["sleeping_giants"] = dict(
        states=giants.state.tolist(), median_tpu=target,
        uplift_txns_per_qtr=float(giants.uplift_txn.sum()),
        uplift_pct_of_national_q=float(giants.uplift_txn.sum() / q4a.txn_count.sum()),
        detail=giants[["state", "registered_users", "txn_per_user"]].to_dict("records"),
    )

    # ---------------- transaction types ----------------
    ty = tt.groupby(["year", "trans_type"], as_index=False)[["txn_count", "txn_amount"]].sum()
    ty["cshare"] = ty.txn_count / ty.groupby("year").txn_count.transform("sum")
    ty["vshare"] = ty.txn_amount / ty.groupby("year").txn_amount.transform("sum")
    ty["ticket"] = ty.txn_amount / ty.txn_count
    F["type_mix"] = ty.to_dict("records")
    t18 = ty[ty.year == 2018].set_index("trans_type")
    t22 = ty[ty.year == 2022].set_index("trans_type")
    F["type_cagr"] = {t: dict(count=metrics.cagr(t18.txn_count[t], t22.txn_count[t], 4),
                              value=metrics.cagr(t18.txn_amount[t], t22.txn_amount[t], 4)) for t in t22.index}
    # ticket-size decline decomposition 2021 -> 2022: mix vs within-type
    t21 = ty[ty.year == 2021].set_index("trans_type")
    tk21 = (t21.cshare * t21.ticket).sum()
    tk22 = (t22.cshare * t22.ticket).sum()
    tk_mix_held = (t21.cshare * t22.ticket.reindex(t21.index)).sum()    # 2021 mix at 2022 within-type tickets
    F["ticket_decomp"] = dict(ticket_2021=float(tk21), ticket_2022=float(tk22), at_2021_mix=float(tk_mix_held),
                              within_effect=float(tk_mix_held - tk21), mix_effect=float(tk22 - tk_mix_held),
                              mix_share_of_decline=float((tk22 - tk_mix_held) / (tk22 - tk21)))
    # merchant share by state (value) 2022
    m = tt[tt.year == 2022].groupby(["state", "trans_type"], as_index=False).txn_amount.sum()
    mv = m.pivot(index="state", columns="trans_type", values="txn_amount")
    msh = (mv["Merchant payments"] / mv.sum(axis=1)).sort_values(ascending=False)
    p2p = (mv["Peer-to-peer payments"] / mv.sum(axis=1)).sort_values(ascending=False)
    F["merchant_share_state"] = dict(top=msh.head(5).to_dict(), bottom=msh.tail(5).to_dict(),
                                     p2p_top=p2p.head(7).to_dict(), national=float(mv["Merchant payments"].sum() / mv.sum().sum()))
    lead = tt[tt.year == 2022].groupby(["trans_type", "state"], as_index=False).txn_amount.sum()
    F["type_leaders"] = {t: g.sort_values("txn_amount", ascending=False).iloc[0].state for t, g in lead.groupby("trans_type")}
    F["type_leaders_value_cr"] = {t: float(g.txn_amount.max() / CR) for t, g in lead.groupby("trans_type")}

    # ---------------- devices ----------------
    b = bb[bb.quarter == 1].groupby(["year", "brand"], as_index=False).user_count.sum()
    b["share"] = b.user_count / b.groupby("year").user_count.transform("sum")
    bp = b.pivot(index="brand", columns="year", values="share")
    F["brands"] = dict(
        share22=bp[2022].dropna().sort_values(ascending=False).head(8).to_dict(),
        change_pp={k: float(v) for k, v in ((bp[2022] - bp[2018]) * 100).dropna().sort_values().to_dict().items()},
        top5_share22=float(bp[2022].dropna().sort_values(ascending=False).head(5).sum()),
        apple22=float(bp.loc["Apple", 2022]), apple18=float(bp.loc["Apple", 2018]),
    )
    lead_b = bb[bb.period_id == 20221].sort_values("user_count", ascending=False).groupby("state").head(1)
    F["brand_leaders"] = lead_b.brand.value_counts().to_dict()

    # ---------------- districts ----------------
    d22 = dq[dq.year == 2022].groupby(["state", "district"], as_index=False).txn_amount.sum()
    d22["cr"] = d22.txn_amount / CR
    d22["india_share"] = d22.txn_amount / d22.txn_amount.sum()
    F["top_districts_2022"] = d22.sort_values("cr", ascending=False).head(10)[["district", "state", "cr", "india_share"]].to_dict("records")
    d22["state_share"] = d22.txn_amount / d22.groupby("state").txn_amount.transform("sum")
    big = d22.sort_values("state_share", ascending=False)
    F["district_dependence"] = {r.state: dict(district=r.district, share=float(r.state_share))
                                for r in big[big.state.isin(["Karnataka", "Telangana", "Maharashtra", "Rajasthan", "Madhya Pradesh"])]
                                .sort_values("txn_amount", ascending=False).drop_duplicates("state").itertuples()}
    # sleeping-giant districts (top-quartile users, bottom-quartile usage) 2022 Q4
    d4 = dq[dq.period_id == 20224].dropna(subset=["registered_users"]).copy()
    d4 = d4[d4.registered_users > 0]
    uq = d4.registered_users.quantile(0.75)
    lq = d4.txn_per_user.quantile(0.25)
    act = d4[(d4.registered_users >= uq) & (d4.txn_per_user <= lq)].sort_values("registered_users", ascending=False)
    F["activation_districts"] = dict(n=int(len(act)), by_state=act.state.value_counts().head(5).to_dict(),
                                     users=int(act.registered_users.sum()),
                                     avg_tpu=float(act.txn_count.sum() / act.registered_users.sum()),
                                     top=act.head(6)[["district", "state", "registered_users", "txn_per_user"]].to_dict("records"))

    # ---------------- data integrity ----------------
    g = dq.sort_values(["state", "district", "period_id"]).copy()
    for c in ("txn_count", "registered_users", "txn_amount_cr"):
        g["prev_" + c] = g.groupby(["state", "district"])[c].shift()
    g["tx"] = g.txn_count / g.prev_txn_count
    g["ux"] = g.registered_users / g.prev_registered_users
    g["added_cr"] = g.txn_amount_cr - g.prev_txn_amount_cr
    flags = g[(g.prev_txn_count >= 5e6) & (g.tx >= 1.8) & (g.ux < 1.25)].sort_values("added_cr", ascending=False).head(8)
    F["step_changes"] = flags[["state", "district", "period_label", "tx", "ux", "added_cr"]].to_dict("records")
    na = nat_q.set_index("period_label"); nb = nat_qa.set_index("period_label")
    inc = float(na.loc["2022 Q3", "txn_amount_cr"] - na.loc["2022 Q2", "txn_amount_cr"])
    fl = g[(g.period_label == "2022 Q3") & (g.district.isin(["Hyderabad", "Chhindwara"]))]
    F["integrity"] = dict(
        qoq_value_raw=float(na.loc["2022 Q3", "txn_amount_cr"] / na.loc["2022 Q2", "txn_amount_cr"] - 1),
        qoq_value_adj=float(nb.loc["2022 Q3", "txn_amount_cr"] / nb.loc["2022 Q2", "txn_amount_cr"] - 1),
        qoq_count_raw=float(na.loc["2022 Q3", "txn_count"] / na.loc["2022 Q2", "txn_count"] - 1),
        qoq_count_adj=float(nb.loc["2022 Q3", "txn_count"] / nb.loc["2022 Q2", "txn_count"] - 1),
        share_of_q3_increase=float(fl.added_cr.sum() / inc),
        value_2022_raw_cr=float(nat_y.loc[2022, "txn_amount_cr"]),
        value_2022_adj_cr=float(nat_qa[nat_qa.year == 2022].txn_amount.sum() / CR),
        cagr_raw=F["national"]["cagr_value"],
        cagr_adj=metrics.cagr(nat_qa[nat_qa.year == 2018].txn_amount.sum(), nat_qa[nat_qa.year == 2022].txn_amount.sum(), 4),
        hyd_q2=float(dq[(dq.district == "Hyderabad") & (dq.period_id == 20222)].txn_amount_cr.iloc[0]),
        hyd_q3=float(dq[(dq.district == "Hyderabad") & (dq.period_id == 20223)].txn_amount_cr.iloc[0]),
        chh_q2_count=int(dq[(dq.district == "Chhindwara") & (dq.period_id == 20222)].txn_count.iloc[0]),
        chh_q3_count=int(dq[(dq.district == "Chhindwara") & (dq.period_id == 20223)].txn_count.iloc[0]),
    )
    ra = sy[sy.year == 2022].set_index("state").txn_amount.rank(ascending=False)
    sa = sqa[sqa.year == 2022].groupby("state").txn_amount.sum()
    ranka = sa.rank(ascending=False)
    F["integrity"].update(telangana_rank_raw=int(ra["Telangana"]), telangana_rank_adj=int(ranka["Telangana"]),
                          adj_leader=sa.idxmax(), adj_leader_share=float(sa.max() / sa.sum()),
                          telangana_share_raw=float(s22.set_index("state").share["Telangana"]),
                          telangana_user_share=float(q4.set_index("state").registered_users["Telangana"] / q4.registered_users.sum()))

    # ---------------- seasonality (de-trended) & forecast ----------------
    ln = np.log(nat_q.txn_amount.values)
    ma = np.array([(0.5 * ln[i - 2] + ln[i - 1] + ln[i] + ln[i + 1] + 0.5 * ln[i + 2]) / 4 for i in range(2, len(ln) - 2)])
    ratio = np.exp(ln[2:-2] - ma)
    qs = nat_q.quarter.values[2:-2]
    idx = pd.Series(ratio).groupby(qs).mean()
    F["seasonality"] = {int(k): float(v / idx.mean() * 100) for k, v in idx.items()}
    last8 = nat_q.tail(8)
    b_, a_ = np.polyfit(last8.period_index, np.log(last8.txn_amount_cr), 1)
    g4 = float((nat_q.txn_amount_cr.pct_change().tail(4)).mean())
    lastv = float(nat_q.txn_amount_cr.iloc[-1])
    F["forecast"] = dict(
        momentum_qoq=g4, trend_qoq=float(np.exp(b_) - 1),
        scenarios=[dict(period=f"2023 Q{h}", momentum=lastv * (1 + g4) ** h, trend=float(np.exp(a_ + b_ * (20 + h)))) for h in range(1, 5)],
        q4_22=lastv,
    )
    return F
