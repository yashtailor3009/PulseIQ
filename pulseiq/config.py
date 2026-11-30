"""
pulseiq.config
==============
Single source of truth for paths, brand palette, geography lookups and
UI constants.  Nothing in here talks to a database or to Streamlit, so it
can be imported safely from the ETL, the Streamlit app, and the report
generators alike.
"""
from __future__ import annotations

from pathlib import Path

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DB_PATH = PROCESSED_DIR / "pulseiq.db"
SQL_DIR = ROOT / "sql"
SCHEMA_SQL = SQL_DIR / "01_schema_and_views.sql"
ANALYSIS_SQL = SQL_DIR / "02_analysis_queries.sql"
ASSETS_DIR = ROOT / "assets"
POWERBI_DATA_DIR = ROOT / "powerbi" / "data"

# --------------------------------------------------------------------------
# Brand identity
# --------------------------------------------------------------------------
APP_NAME = "PulseIQ"
APP_TAGLINE = "India's Digital Payments Intelligence"

PALETTE = {
    "bg": "#0B0F1E",          # app background (deep midnight)
    "panel": "#131A33",       # cards
    "panel_2": "#1B2447",     # raised cards / hover
    "border": "#2A3563",
    "text": "#E8ECFF",
    "muted": "#9AA4D6",
    "violet": "#7B5CFF",      # primary brand colour
    "cyan": "#22D3EE",        # secondary
    "mint": "#2DD4A8",        # positive
    "amber": "#FBBF24",       # highlight
    "rose": "#FB7185",        # negative
    "pink": "#F472B6",
}

# Ordered colour sequence used by every categorical chart.
COLORWAY = [
    PALETTE["violet"], PALETTE["cyan"], PALETTE["mint"], PALETTE["amber"],
    PALETTE["pink"], "#60A5FA", "#A78BFA", "#F97316", "#34D399", "#F43F5E",
]

# --------------------------------------------------------------------------
# Domain constants
# --------------------------------------------------------------------------
CRORE = 1e7           # 1 crore  = 10 million
LAKH_CRORE = 1e12     # 1 lakh crore = 1 trillion

YEARS = [2018, 2019, 2020, 2021, 2022]
QUARTERS = [1, 2, 3, 4]

# Analyst-defined regions, based on India's official Zonal Councils (the two
# island territories are kept apart because they behave very differently).
REGION_BY_STATE = {
    "Delhi": "North", "Haryana": "North", "Punjab": "North",
    "Himachal Pradesh": "North", "Jammu & Kashmir": "North", "Ladakh": "North",
    "Chandigarh": "North", "Rajasthan": "North",
    "Uttar Pradesh": "Central", "Uttarakhand": "Central",
    "Madhya Pradesh": "Central", "Chhattisgarh": "Central",
    "Bihar": "East", "Jharkhand": "East", "Odisha": "East", "West Bengal": "East",
    "Gujarat": "West", "Maharashtra": "West", "Goa": "West",
    "Dadra & Nagar Haveli & Daman & Diu": "West",
    "Andhra Pradesh": "South", "Karnataka": "South", "Kerala": "South",
    "Tamil Nadu": "South", "Telangana": "South", "Puducherry": "South",
    "Assam": "North-East", "Arunachal Pradesh": "North-East",
    "Manipur": "North-East", "Meghalaya": "North-East", "Mizoram": "North-East",
    "Nagaland": "North-East", "Sikkim": "North-East", "Tripura": "North-East",
    "Andaman & Nicobar Islands": "Islands", "Lakshadweep": "Islands",
}

UNION_TERRITORIES = {
    "Andaman & Nicobar Islands", "Chandigarh", "Delhi", "Jammu & Kashmir",
    "Ladakh", "Lakshadweep", "Puducherry", "Dadra & Nagar Haveli & Daman & Diu",
}

# Approximate state / UT centroids (lat, lon) used for the bubble map.
STATE_CENTROIDS = {
    "Andaman & Nicobar Islands": (11.7, 92.7), "Andhra Pradesh": (15.9, 79.7),
    "Arunachal Pradesh": (28.2, 94.7), "Assam": (26.2, 92.9),
    "Bihar": (25.1, 85.3), "Chandigarh": (30.73, 76.78),
    "Chhattisgarh": (21.3, 81.9),
    "Dadra & Nagar Haveli & Daman & Diu": (20.3, 72.95),
    "Delhi": (28.6, 77.2), "Goa": (15.3, 74.0), "Gujarat": (22.3, 71.7),
    "Haryana": (29.1, 76.1), "Himachal Pradesh": (31.9, 77.2),
    "Jammu & Kashmir": (33.9, 75.0), "Jharkhand": (23.6, 85.3),
    "Karnataka": (14.8, 75.7), "Kerala": (10.5, 76.3), "Ladakh": (34.2, 77.6),
    "Lakshadweep": (10.57, 72.64), "Madhya Pradesh": (23.5, 78.3),
    "Maharashtra": (19.7, 75.7), "Manipur": (24.7, 93.9),
    "Meghalaya": (25.5, 91.4), "Mizoram": (23.2, 92.8), "Nagaland": (26.1, 94.5),
    "Odisha": (20.5, 84.4), "Puducherry": (11.9, 79.8), "Punjab": (31.0, 75.3),
    "Rajasthan": (26.6, 73.8), "Sikkim": (27.6, 88.5), "Tamil Nadu": (11.1, 78.4),
    "Telangana": (17.9, 79.1), "Tripura": (23.8, 91.7),
    "Uttar Pradesh": (26.8, 80.9), "Uttarakhand": (30.1, 79.2),
    "West Bengal": (23.0, 87.9),
}

# (column, row) positions for the tile-grid "cartogram" used in the PDF
# report and slides.  Row 0 is the north.  Purely schematic, but every state
# sits next to its real neighbours.
TILE_GRID = {
    "Ladakh": (4, 0), "Jammu & Kashmir": (3, 1), "Himachal Pradesh": (4, 1),
    "Punjab": (3, 2), "Chandigarh": (4, 2), "Uttarakhand": (5, 2),
    "Rajasthan": (2, 3), "Haryana": (3, 3), "Delhi": (4, 3),
    "Uttar Pradesh": (5, 3), "Bihar": (6, 3), "Sikkim": (7, 3),
    "Arunachal Pradesh": (9, 3), "Gujarat": (2, 4), "Madhya Pradesh": (3, 4),
    "Chhattisgarh": (4, 4), "Jharkhand": (5, 4), "West Bengal": (6, 4),
    "Assam": (8, 4), "Nagaland": (9, 4), "Meghalaya": (8, 5), "Manipur": (9, 5),
    "Tripura": (8, 6), "Mizoram": (9, 6),
    "Dadra & Nagar Haveli & Daman & Diu": (2, 5), "Maharashtra": (3, 5),
    "Telangana": (4, 5), "Odisha": (5, 5), "Goa": (2, 6), "Karnataka": (3, 6),
    "Andhra Pradesh": (4, 6), "Kerala": (3, 7), "Tamil Nadu": (4, 7),
    "Puducherry": (5, 7), "Lakshadweep": (2, 7), "Andaman & Nicobar Islands": (7, 7),
}

# Transaction-type display order (largest -> smallest by value in 2022)
TRANS_TYPES = [
    "Peer-to-peer payments", "Merchant payments", "Recharge & bill payments",
    "Financial Services", "Others",
]
