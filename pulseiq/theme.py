"""
pulseiq.theme
=============
Visual identity: global CSS (dark glass-morphism look), inline SVG logo and the
Plotly layout defaults.  Kept separate so restyling never touches page logic.
"""
from __future__ import annotations

from pulseiq import config as cfg

P = cfg.PALETTE


def logo_svg(size: int = 44) -> str:
    """Inline SVG of the PulseIQ mark (no image file needed at runtime)."""
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="{size}" height="{size}">
  <defs><linearGradient id="pg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#7B5CFF"/><stop offset="1" stop-color="#22D3EE"/></linearGradient></defs>
  <rect x="24" y="24" width="464" height="464" rx="112" fill="url(#pg)"/>
  <polyline points="92,300 170,300 214,200 270,372 322,232 356,300 420,300" fill="none" stroke="#fff"
            stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="420" cy="300" r="26" fill="#0B0F1E"/><circle cx="420" cy="300" r="14" fill="#2DD4A8"/>
</svg>"""


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Inter', 'Segoe UI', sans-serif; }}
.stApp {{
  background: radial-gradient(1200px 600px at 85% -10%, rgba(123,92,255,.22), transparent 60%),
              radial-gradient(900px 500px at -10% 10%, rgba(34,211,238,.14), transparent 55%),
              {P['bg']};
  color: {P['text']};
}}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1500px; }}
section[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, #0E1430 0%, #0B0F1E 100%);
  border-right: 1px solid {P['border']};
}}
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p {{ color: {P['muted']}; }}
h1, h2, h3, h4 {{ color: {P['text']}; letter-spacing: -0.01em; }}

/* ---------- brand header ---------- */
.brand {{ display:flex; align-items:center; gap:12px; padding: 4px 0 14px 0; }}
.brand .name {{ font-size: 1.55rem; font-weight: 800; color: {P['text']}; line-height: 1; }}
.brand .name span {{ color: {P['cyan']}; }}
.brand .tag {{ font-size: .72rem; color: {P['muted']}; margin-top: 3px; }}

/* ---------- hero ---------- */
.hero {{
  border: 1px solid {P['border']}; border-radius: 20px; padding: 22px 28px; margin-bottom: 18px;
  background: linear-gradient(120deg, rgba(123,92,255,.30), rgba(34,211,238,.10) 55%, rgba(19,26,51,.6));
}}
.hero h1 {{ margin: 0; font-size: 1.9rem; font-weight: 800; }}
.hero p {{ margin: 6px 0 0 0; color: {P['muted']}; font-size: .95rem; }}
.pill {{ display:inline-block; padding: 3px 10px; border-radius: 999px; font-size: .72rem; font-weight: 600;
        border: 1px solid {P['border']}; color: {P['muted']}; margin-right: 6px; background: rgba(255,255,255,.03); }}
.pill.warn {{ color: {P['amber']}; border-color: rgba(251,191,36,.5); }}
.pill.ok {{ color: {P['mint']}; border-color: rgba(45,212,168,.5); }}

/* ---------- KPI cards ---------- */
.kpi {{
  background: linear-gradient(160deg, {P['panel_2']}, {P['panel']});
  border: 1px solid {P['border']}; border-radius: 16px; padding: 14px 16px 10px 16px; height: 100%;
  transition: transform .15s ease, border-color .15s ease;
}}
.kpi:hover {{ transform: translateY(-2px); border-color: {P['violet']}; }}
.kpi .lbl {{ font-size: .72rem; text-transform: uppercase; letter-spacing: .06em; color: {P['muted']}; font-weight: 600; }}
.kpi .val {{ font-size: 1.65rem; font-weight: 800; color: {P['text']}; margin: 4px 0 2px 0; line-height: 1.1; }}
.kpi .dlt {{ font-size: .8rem; font-weight: 600; }}
.kpi .dlt.up {{ color: {P['mint']}; }} .kpi .dlt.down {{ color: {P['rose']}; }} .kpi .dlt.flat {{ color: {P['muted']}; }}
.kpi .sub {{ font-size: .7rem; color: {P['muted']}; margin-top: 2px; }}

/* ---------- insight cards ---------- */
.card {{
  background: {P['panel']}; border: 1px solid {P['border']}; border-radius: 16px; padding: 16px 18px; margin-bottom: 12px;
}}
.card h4 {{ margin: 0 0 6px 0; font-size: 1.02rem; }}
.card .tagline {{ font-size: .68rem; text-transform: uppercase; letter-spacing: .08em; color: {P['cyan']}; font-weight: 700; }}
.card .why {{ color: {P['muted']}; font-size: .88rem; }}
.card .sowhat {{ margin-top: 8px; padding: 8px 12px; border-radius: 10px; background: rgba(123,92,255,.14);
                 border: 1px solid rgba(123,92,255,.35); font-size: .86rem; }}
.badge {{ display:inline-block; font-size:.66rem; padding:2px 8px; border-radius:999px; margin-right:6px; font-weight:700; }}
.badge.data {{ background: rgba(45,212,168,.15); color: {P['mint']}; }}
.badge.ctx {{ background: rgba(251,191,36,.15); color: {P['amber']}; }}
.badge.hyp {{ background: rgba(251,113,133,.15); color: {P['rose']}; }}
.callout {{
  border-left: 3px solid {P['amber']}; background: rgba(251,191,36,.08); padding: 10px 14px; border-radius: 8px;
  font-size: .86rem; color: {P['text']}; margin: 6px 0 12px 0;
}}
.section-title {{ font-size: 1.15rem; font-weight: 700; margin: 18px 0 2px 0; }}
.section-sub {{ color: {P['muted']}; font-size: .85rem; margin-bottom: 8px; }}

/* ---------- widgets ---------- */
div[data-baseweb="select"] > div {{ background: {P['panel']}; border-color: {P['border']}; }}
.stTabs [data-baseweb="tab"] {{ color: {P['muted']}; }}
.stTabs [aria-selected="true"] {{ color: {P['text']}; }}
div[data-testid="stDataFrame"] {{ border: 1px solid {P['border']}; border-radius: 12px; }}
textarea {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace !important; font-size: .86rem !important; }}
.stButton > button, .stDownloadButton > button {{
  background: linear-gradient(120deg, {P['violet']}, #5B8CFF); color: white; border: 0; border-radius: 10px; font-weight: 600;
}}
.stButton > button:hover {{ filter: brightness(1.1); }}
footer {{ visibility: hidden; }}
</style>
"""


def plotly_layout(height: int = 420, legend: bool = True) -> dict:
    """Common Plotly layout kwargs (transparent bg, soft grid, brand fonts)."""
    return dict(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", color=P["text"], size=12),
        margin=dict(l=10, r=10, t=48, b=10),
        colorway=cfg.COLORWAY,
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                    bgcolor="rgba(0,0,0,0)", font=dict(color=P["muted"])),
        hoverlabel=dict(bgcolor=P["panel_2"], bordercolor=P["border"], font=dict(color=P["text"])),
        title=dict(font=dict(size=15, color=P["text"]), x=0.0, xanchor="left"),
    )


AXIS = dict(gridcolor="rgba(154,164,214,.14)", zeroline=False, linecolor=P["border"],
            tickfont=dict(color=P["muted"]), title_font=dict(color=P["muted"]))
