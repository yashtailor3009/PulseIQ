"""Export the numbers the slide deck needs (same source as app & PDF) -> reports/deck_data.json"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pandas as pd
from pulseiq import analysis, config as cfg, data, insights

b, ba = data.load_bundle(False), data.load_bundle(True)
F = analysis.build_facts()
sel = data.Selection()
nat, nata = data.national_series(b, sel, None), data.national_series(ba, sel, None)
ty = pd.DataFrame(F["type_mix"])
D = dict(F=F,
         quarters=nat.period_label.tolist(), value_lcr=(nat.txn_amount_cr / 1e5).round(3).tolist(),
         txn_b=(nat.txn_count / 1e9).round(3).tolist(), users_m=(nat.users / 1e6).round(2).tolist(), ticket=nat.avg_ticket.round(1).tolist(),
         qoq_count=(nat.txn_count.pct_change() * 100).round(1).fillna(0).tolist(),
         qoq_value_raw=(nat.txn_amount_cr.pct_change() * 100).round(1).fillna(0).tolist(),
         qoq_value_adj=(nata.txn_amount_cr.pct_change() * 100).round(1).fillna(0).tolist(),
         mix_count={t: [round(float(x) * 100, 1) for x in ty[ty.trans_type == t].sort_values("year").cshare] for t in cfg.TRANS_TYPES},
         ticket_by_type_2022={t: round(float(ty[(ty.trans_type == t) & (ty.year == 2022)].ticket.iloc[0])) for t in cfg.TRANS_TYPES},
         cards=insights.curated(F), recs=insights.recommendations(F))
out = cfg.ROOT / "reports" / "deck_data.json"
out.write_text(json.dumps(D, default=float))
print("wrote", out, out.stat().st_size // 1024, "KB")
