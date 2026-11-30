"""
Static (matplotlib) charts for the PDF report and slide deck.
Run:  python scripts/report_charts.py     -> reports/figs/*.png
All numbers come from pulseiq.data / pulseiq.analysis (same source as the app).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch

from pulseiq import analysis, config as cfg, data, db, metrics

OUT = cfg.ROOT / "reports" / "figs"
OUT.mkdir(parents=True, exist_ok=True)
INK, MUTED, GRID = "#1B2447", "#6B7399", "#E3E7F5"
VIO, CYA, MIN, AMB, ROS = "#7B5CFF", "#0BB5D6", "#14B88A", "#E8A400", "#E0476B"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.titlesize": 12, "axes.titlelocation": "left"})
CMAP = LinearSegmentedColormap.from_list("pulse", ["#EEF0FF", "#B7A8FF", VIO, "#2A1D8F"])

ABBR = {"Andaman & Nicobar Islands": "AN", "Andhra Pradesh": "AP", "Arunachal Pradesh": "AR", "Assam": "AS", "Bihar": "BR",
        "Chandigarh": "CH", "Chhattisgarh": "CG", "Dadra & Nagar Haveli & Daman & Diu": "DN", "Delhi": "DL", "Goa": "GA",
        "Gujarat": "GJ", "Haryana": "HR", "Himachal Pradesh": "HP", "Jammu & Kashmir": "JK", "Jharkhand": "JH", "Karnataka": "KA",
        "Kerala": "KL", "Ladakh": "LA", "Lakshadweep": "LD", "Madhya Pradesh": "MP", "Maharashtra": "MH", "Manipur": "MN",
        "Meghalaya": "ML", "Mizoram": "MZ", "Nagaland": "NL", "Odisha": "OD", "Puducherry": "PY", "Punjab": "PB", "Rajasthan": "RJ",
        "Sikkim": "SK", "Tamil Nadu": "TN", "Telangana": "TG", "Tripura": "TR", "Uttar Pradesh": "UP", "Uttarakhand": "UK",
        "West Bengal": "WB"}


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def lakh(ax):  # y axis in lakh crore
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}")


def main():
    b = data.load_bundle(False)
    ba = data.load_bundle(True)
    F = analysis.build_facts()
    sel = data.Selection()
    nat = data.national_series(b, sel, None)
    nat_a = data.national_series(ba, sel, None)
    N, I = F["national"], F["integrity"]

    # 1 -- hero trend: value bars + YoY line + annotations
    fig, ax = plt.subplots(figsize=(9.2, 4.2))
    x = np.arange(len(nat)); v = nat.txn_amount_cr.values / 1e5
    ax.bar(x, v, color=VIO, width=.72)
    ax.set_xticks(x); ax.set_xticklabels(nat.period_label, rotation=60, ha="right", fontsize=8)
    ax.set_ylabel("₹ lakh crore per quarter")
    ax2 = ax.twinx(); ax2.spines["right"].set_visible(True); ax2.spines["right"].set_color(GRID)
    yoy = nat.txn_amount_cr.pct_change(4) * 100
    ax2.plot(x, yoy, color=CYA, marker="o", lw=2, ms=4); ax2.set_ylabel("YoY growth %", color=CYA); ax2.tick_params(colors=CYA)
    for lab, txt, dy in (("2020 Q2", "COVID-19 lockdown:\nonly QoQ decline", 4.4), ("2022 Q3", "Hyderabad/Chhindwara\nstep-change", 6.6)):
        i = list(nat.period_label).index(lab)
        ax.annotate(txt, (i, v[i]), xytext=(i - 3.2, v[i] + dy), fontsize=8, color=AMB,
                    arrowprops=dict(arrowstyle="->", color=AMB), bbox=dict(boxstyle="round,pad=.25", fc="white", ec=AMB))
    ax.set_title("India's PhonePe payment value grew 40× in five years - and growth is cooling")
    save(fig, "01_trend")

    # 2 -- usage vs users (index)
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    base = nat.iloc[0]
    for col, lab, c in (("txn_amount_cr", "Transaction value", VIO), ("txn_count", "Transactions", CYA), ("users", "Registered users", MIN), ("avg_ticket", "Avg ticket", AMB)):
        ax.plot(nat.period_label, nat[col] / base[col], label=lab, color=c, lw=2.2)
    ax.set_yscale("log"); ax.set_xticks(range(0, 20, 4)); ax.set_xticklabels(nat.period_label[::4])
    ax.set_ylabel("index (2018 Q1 = 1, log scale)"); ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_title("Usage exploded; ticket size barely moved")
    save(fig, "02_index")

    # 3 -- payment mix by year (count share)
    ty = pd.DataFrame(F["type_mix"])
    fig, axs = plt.subplots(1, 2, figsize=(9.2, 3.6), sharey=True)
    cols = dict(zip(cfg.TRANS_TYPES, [VIO, CYA, AMB, ROS, MUTED]))
    for ax, key, ttl in ((axs[0], "cshare", "Share of transactions"), (axs[1], "vshare", "Share of value")):
        bottom = np.zeros(5)
        for t in cfg.TRANS_TYPES:
            d = ty[ty.trans_type == t].sort_values("year")
            ax.bar(d.year.astype(str), d[key] * 100, bottom=bottom, color=cols[t], label=t, width=.7)
            for i, vv in enumerate(d[key] * 100):
                if vv > 6: ax.text(i, bottom[i] + vv / 2, f"{vv:.0f}%", ha="center", va="center", color="white", fontsize=8, fontweight="bold")
            bottom += d[key].values * 100
        ax.set_title(ttl)
    axs[0].set_ylabel("%"); axs[1].legend(frameon=False, fontsize=7.5, loc="center left", bbox_to_anchor=(1, .5))
    save(fig, "03_mix")

    # 4 -- ticket waterfall
    d = F["ticket_decomp"]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    labels = ["2021\navg ticket", "Within-type\neffect", "Mix shift\n(more small\nmerchant pmts)", "2022\navg ticket"]
    vals = [d["ticket_2021"], d["within_effect"], d["mix_effect"], d["ticket_2022"]]
    ax.bar(0, vals[0], color=VIO); ax.bar(1, vals[1], bottom=vals[0], color=ROS); ax.bar(2, vals[2], bottom=vals[0] + vals[1], color=ROS); ax.bar(3, vals[3], color=VIO)
    for i, (xx, yy, t) in enumerate(((0, vals[0], f"₹{vals[0]:,.0f}"), (1, vals[0], f"{vals[1]:+,.0f}"), (2, vals[0] + vals[1], f"{vals[2]:+,.0f}"), (3, vals[3], f"₹{vals[3]:,.0f}"))):
        ax.text(xx, yy + 12, t, ha="center", fontsize=9, fontweight="bold", color=INK)
    ax.set_ylim(1500, 1850); ax.set_xticks(range(4)); ax.set_xticklabels(labels, fontsize=8); ax.set_ylabel("₹ per transaction")
    ax.set_title(f"{d['mix_share_of_decline'] * 100:.0f}% of the 2022 ticket decline is mix, not price")
    save(fig, "04_ticket")

    # 5 -- tile maps raw vs adjusted
    def tile(ax, shares, title, hi=None):
        mx = max(shares.values())
        for st, (cx, cy) in cfg.TILE_GRID.items():
            sh = shares.get(st, 0)
            col = CMAP(min(1, sh / mx) ** .6)
            ax.add_patch(FancyBboxPatch((cx + .06, -cy + .06), .88, .88, boxstyle="round,pad=0,rounding_size=.12", fc=col, ec="white", lw=1.2))
            tc = "white" if sh / mx > .35 else INK
            ax.text(cx + .5, -cy + .56, ABBR[st], ha="center", va="center", fontsize=8.5, fontweight="bold", color=tc)
            ax.text(cx + .5, -cy + .28, f"{sh * 100:.1f}", ha="center", va="center", fontsize=6.5, color=tc)
        ax.set_xlim(1.6, 10.2); ax.set_ylim(-7.4, 1.2); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, loc="center")
        ax.set_title(title, loc="center", fontsize=11)
    s22 = b.sq[b.sq.year == 2022].groupby("state").txn_amount.sum(); s22a = ba.sq[ba.sq.year == 2022].groupby("state").txn_amount.sum()
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.6))
    tile(axs[0], (s22 / s22.sum()).to_dict(), "RAW: Telangana is #1 (14.5%)")
    tile(axs[1], (s22a / s22a.sum()).to_dict(), "ADJUSTED (excl. Hyderabad & Chhindwara): Maharashtra #1")
    fig.suptitle("Share of 2022 transaction value by state / UT (%) - tile map", fontsize=11, color=INK, fontweight="bold", y=1.02)
    save(fig, "05_tilemap")

    # 6 -- pareto
    pt = metrics.pareto_table(b.sq[b.sq.year == 2022].groupby("state", as_index=False).txn_amount.sum(), "state", "txn_amount").head(18)
    fig, ax = plt.subplots(figsize=(9.2, 3.8))
    ax.bar([ABBR[s] for s in pt.state], pt.share_pct, color=[{"A": VIO, "B": CYA, "C": MUTED}[c] for c in pt.abc])
    ax2 = ax.twinx(); ax2.plot(range(len(pt)), pt.cum_share_pct, color=AMB, marker="o", lw=2); ax2.axhline(80, ls=":", color=ROS); ax2.set_ylim(0, 105)
    ax2.text(len(pt) - 1, 82, "80%", color=ROS, ha="right", fontsize=8); ax2.spines["right"].set_visible(True); ax2.spines["right"].set_color(GRID)
    ax.set_ylabel("share of value %"); ax2.set_ylabel("cumulative %")
    ax.set_title("Pareto: 11 'A' states carry 84% of value")
    save(fig, "06_pareto")

    # 7 -- region share change
    rg = pd.DataFrame(F["regions"]).set_index("region").drop(index="Islands")
    rg = rg.sort_values("share22", ascending=False)
    fig, ax = plt.subplots(figsize=(6.2, 3.6)); xx = np.arange(len(rg)); w = .38
    ax.bar(xx - w / 2, rg.share18 * 100, w, color="#C9CFF0", label="2018"); ax.bar(xx + w / 2, rg.share22 * 100, w, color=VIO, label="2022")
    for i, (a, c) in enumerate(zip(rg.share18, rg.share22)):
        ax.text(i + w / 2, c * 100 + .6, f"{(c - a) * 100:+.1f}pp", ha="center", fontsize=8, color=MIN if c > a else ROS, fontweight="bold")
    ax.set_xticks(xx); ax.set_xticklabels(rg.index, fontsize=9); ax.set_ylabel("share of value %"); ax.legend(frameon=False)
    ax.set_title("The South gained share; East and North lost it")
    save(fig, "07_regions")

    # 8 -- engagement quadrants (adjusted)
    sf = data.state_frame(ba, data.Selection(year=2022, quarter=4))
    sf = sf[sf.users > 0]
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    mx_, my_ = sf.users.median(), sf.txn_per_user.median()
    sg = set(F["sleeping_giants"]["states"])
    ax.scatter(sf.users / 1e6, sf.txn_per_user, s=40 + 700 * sf.txn_amount / sf.txn_amount.max(), c=[ROS if s in sg else VIO for s in sf.state], alpha=.75, edgecolor="white")
    for r in sf.nlargest(14, "users").itertuples(): ax.annotate(ABBR[r.state], (r.users / 1e6, r.txn_per_user), fontsize=8, ha="center", va="center", color="white" if r.state not in sg else "white", fontweight="bold")
    for r in sf[~sf.state.isin(sf.nlargest(14, "users").state)].itertuples(): ax.annotate(ABBR[r.state], (r.users / 1e6, r.txn_per_user), fontsize=7, xytext=(3, 3), textcoords="offset points", color=MUTED)
    ax.axvline(mx_ / 1e6, ls=":", color=GRID); ax.axhline(my_, ls=":", color=GRID); ax.set_xscale("log")
    ax.set_xlabel("registered users, millions (log scale)"); ax.set_ylabel("transactions / user / quarter")
    ax.text(.99, .02, "SLEEPING GIANTS (red)", transform=ax.transAxes, ha="right", color=ROS, fontweight="bold", fontsize=9)
    ax.set_title("Big user bases, low usage: the activation opportunity (2022 Q4, adjusted)")
    save(fig, "08_engagement")

    # 9 -- brand change
    ch = pd.Series(F["brands"]["change_pp"]).drop(["Asus", "Gionee", "Micromax", "Huawei"], errors="ignore").sort_values()
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    ax.barh(ch.index, ch.values, color=[MIN if v > 0 else ROS for v in ch.values])
    for i, v in enumerate(ch.values): ax.text(v + (.15 if v > 0 else -.15), i, f"{v:+.1f}", va="center", ha="left" if v > 0 else "right", fontsize=8)
    ax.set_xlabel("change in share of users, pp (2018 Q1 → 2022 Q1)"); ax.set_xlim(-6.5, 10)
    ax.set_title("Vivo, Realme and Oppo took share")
    save(fig, "09_brands")

    # 10 -- integrity: QoQ raw vs adjusted
    q = pd.DataFrame({"p": nat.period_label, "raw": nat.txn_amount_cr.pct_change() * 100, "adj": nat_a.txn_amount_cr.pct_change() * 100}).iloc[12:]
    fig, ax = plt.subplots(figsize=(6.4, 3.6)); xx = np.arange(len(q)); w = .38
    ax.bar(xx - w / 2, q.raw, w, color=VIO, label="Raw"); ax.bar(xx + w / 2, q.adj, w, color=CYA, label="Adjusted")
    i = list(q.p).index("2022 Q3")
    ax.annotate(f"raw {q.raw.iloc[i]:+.1f}%\nadj {q.adj.iloc[i]:+.1f}%", (i, q.raw.iloc[i]), xytext=(i - 2.3, 24), fontsize=8, color=AMB, arrowprops=dict(arrowstyle="->", color=AMB))
    ax.set_xticks(xx); ax.set_xticklabels(q.p, rotation=45, ha="right", fontsize=8); ax.set_ylabel("QoQ value growth %"); ax.legend(frameon=False)
    ax.set_title("2022 Q3 growth is almost entirely two districts")
    save(fig, "10_integrity")

    # 11 -- Hyderabad & Chhindwara
    dq = b.dq
    fig, axs = plt.subplots(1, 2, figsize=(9.2, 3.2))
    for ax, dist, c, ttl in ((axs[0], "Hyderabad", VIO, "Hyderabad: value (₹ '000 cr / qtr)"), (axs[1], "Chhindwara", CYA, "Chhindwara: transactions (M / qtr)")):
        d = dq[dq.district == dist].sort_values("period_id")
        ax.plot(d.period_label, (d.txn_amount_cr / 1e3) if dist == "Hyderabad" else d.txn_count / 1e6, color=c, lw=2.5)
        ax2 = ax.twinx(); ax2.plot(d.period_label, d.users / 1e6, color=AMB, ls="--"); ax2.set_ylabel("users (M)", color=AMB, fontsize=8); ax2.spines["right"].set_visible(True)
        ax.set_xticks(range(0, 20, 4)); ax.set_xticklabels(d.period_label.iloc[::4], fontsize=8); ax.set_title(ttl, fontsize=10)
    fig.suptitle("Usage jumps in 2022 Q3 while registered users (dashed) keep their normal slope", fontsize=10, color=INK, fontweight="bold", y=1.04)
    save(fig, "11_districts")

    # 12 -- forecast
    fc = F["forecast"]["scenarios"]
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    ax.plot(range(20), nat.txn_amount_cr / 1e5, color=VIO, lw=2.5, label="Actual")
    xs = [19] + list(range(20, 24))
    ax.plot(xs, [nat.txn_amount_cr.iloc[-1] / 1e5] + [s["momentum"] / 1e5 for s in fc], "--", color=CYA, lw=2.2, label="Momentum case (base)")
    ax.plot(xs, [nat.txn_amount_cr.iloc[-1] / 1e5] + [s["trend"] / 1e5 for s in fc], ":", color=AMB, lw=2.5, label="Trend ceiling")
    labs = list(nat.period_label) + [s["period"] for s in fc]
    ax.set_xticks(range(0, 24, 4)); ax.set_xticklabels([labs[i] for i in range(0, 24, 4)], fontsize=8); ax.set_ylabel("₹ lakh crore / quarter"); ax.legend(frameon=False, fontsize=8)
    ax.set_title("Outlook: two scenarios for 2023")
    save(fig, "12_forecast")

    # 13 -- top districts
    d22 = pd.DataFrame(F["top_districts_2022"]).head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.barh(d22.district + " (" + d22.state.map(ABBR) + ")", d22.cr / 1e5, color=[AMB if x in ("Hyderabad",) else VIO for x in d22.district])
    for i, v in enumerate(d22.cr / 1e5): ax.text(v + .02, i, f"{v:.2f}", va="center", fontsize=8)
    ax.set_xlabel("₹ lakh crore, 2022"); ax.set_title("Top 10 districts (Hyderabad flagged in amber)")
    save(fig, "13_districts_top")

    # 14 -- seasonality
    s = F["seasonality"]
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    ax.bar([f"Q{k}" for k in s], [v - 100 for v in s.values()], bottom=0, color=[MIN if v > 100 else ROS for v in s.values()])
    for i, v in enumerate(s.values()): ax.text(i, v - 100 + (.2 if v > 100 else -.5), f"{v:.1f}", ha="center", fontsize=9)
    ax.axhline(0, color=MUTED, lw=.8); ax.set_ylim(-6, 6); ax.set_ylabel("index − 100")
    ax.set_title("De-trended seasonality is weak (±4%)")
    save(fig, "14_season")

    # 15 -- YoY heatmap
    sy = b.sq.groupby(["state", "year"], as_index=False).txn_amount.sum()
    piv = sy.pivot(index="state", columns="year", values="txn_amount")
    top = piv[2022].sort_values(ascending=False).head(15).index
    g = piv.loc[top].pct_change(axis=1).drop(columns=2018).clip(upper=5) * 100
    fig, ax = plt.subplots(figsize=(5.6, 5.2))
    im = ax.imshow(g.values, cmap=CMAP, aspect="auto")
    ax.set_xticks(range(4)); ax.set_xticklabels(g.columns); ax.set_yticks(range(len(g))); ax.set_yticklabels([ABBR[s] for s in g.index])
    for i in range(g.shape[0]):
        for j in range(g.shape[1]): ax.text(j, i, f"{g.values[i, j]:.0f}", ha="center", va="center", fontsize=7.5, color="white" if g.values[i, j] > 250 else INK)
    ax.set_title("YoY value growth %, top-15 states"); ax.spines[:].set_visible(False)
    save(fig, "15_heat")

    # 16 -- seasonality-free logo-ready KPI strip not needed; merchant share bar
    ms = F["merchant_share_state"]
    d = pd.Series({**ms["top"], **ms["bottom"]}).sort_values()
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    ax.barh([s if len(s) < 16 else ABBR[s] for s in d.index], d.values * 100, color=[AMB if s == "Andhra Pradesh" else (MIN if v > ms["national"] else ROS) for s, v in d.items()])
    ax.axvline(ms["national"] * 100, ls=":", color=INK); ax.text(ms["national"] * 100 + .3, 0.1, f"India {ms['national'] * 100:.1f}%", fontsize=8)
    ax.set_xlabel("merchant payments, % of state's value (2022)"); ax.set_title("Merchant adoption: leaders vs laggards")
    save(fig, "16_merchant")
    print("charts ->", OUT, len(list(OUT.glob('*.png'))))


if __name__ == "__main__":
    main()
