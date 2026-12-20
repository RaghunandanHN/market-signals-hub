from datetime import datetime, timedelta
import html
import json
import math
import os
import re
import urllib.request
import warnings
import gspread
import pandas as pd
import streamlit as st

warnings.filterwarnings("ignore", category=FutureWarning)

st.set_page_config(
    page_title="Market Signals Hub \u00b7 Mobile",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      header[data-testid="stHeader"],
      div[data-testid="stToolbar"],
      section[data-testid="stSidebar"],
      button[data-testid="collapsedControl"] {
        display: none !important;
        height: 0 !important;
      }
      .stApp,
      [data-testid="stAppViewContainer"],
      [data-testid="stMain"],
      section.main {
        padding-top: 0 !important;
        margin-top: 0 !important;
      }
      .block-container,
      [data-testid="stMainBlockContainer"] {
        padding-top: 0rem !important;
        margin-top: -0.35rem !important;
        padding-bottom: 0.35rem !important;
        padding-left: 0.3rem !important;
        padding-right: 0.3rem !important;
        max-width: 100% !important;
      }
      /* Collapse wrapper containers for hidden style, bridge input, and 0-height JS iframe */
      div[data-testid="stElementContainer"]:has(style),
      div[data-testid="stElementContainer"]:has(iframe[height="0"]),
      div[data-testid="stElementContainer"]:has(input[aria-label="hnr_wl_bridge"]) {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
      }
      /* Ultra-slim institutional collapsible arrow bar (st.expander) */
      div[data-testid="stExpander"] {
        border: 1px solid #cbd5e1 !important;
        border-radius: 5px !important;
        background: #f8fafc !important;
        margin-top: 0 !important;
        margin-bottom: 0.14rem !important;
      }
      div[data-testid="stExpander"] details summary {
        padding: 0.14rem 0.42rem !important;
        min-height: 1.45rem !important;
        font-size: 0.72rem !important;
        font-weight: 700 !important;
        color: #334155 !important;
        line-height: 1.2 !important;
      }
      div[data-testid="stExpander"] details summary p {
        font-size: 0.72rem !important;
        margin: 0 !important;
      }
      div[data-testid="stExpander"] details[open] > div {
        padding: 0.22rem 0.35rem 0.28rem 0.35rem !important;
      }
      div[data-testid="stVerticalBlock"] > div {
        gap: 0.14rem !important;
      }
      div[data-testid="stSelectbox"] > div > div {
        min-height: 1.75rem !important;
        padding-top: 0 !important;
        padding-bottom: 0 !important;
        font-size: 0.78rem !important;
      }
      div[data-testid="stSelectbox"] {
        margin-bottom: 0 !important;
      }
      /* Institutional Mobile Dashboard Cards (Watchlist Grammar) */
      .inst-sec-hdr {
        display: flex;
        align-items: center;
        justify-content: space-between;
        font-size: 0.72rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #334155;
        padding: 0.18rem 0.1rem 0.08rem 0.1rem;
        border-bottom: 1.5px solid #cbd5e1;
        margin-top: 0.18rem;
        margin-bottom: 0.18rem;
      }
      .inst-sec-sub {
        font-size: 0.64rem;
        font-weight: 600;
        color: #64748b;
        text-transform: none;
        letter-spacing: 0;
      }
      .inst-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 3.5px solid #0284c7;
        border-radius: 6px;
        padding: 0.24rem 0.36rem;
        margin-bottom: 0.22rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
      }
      .inst-card-t1 { border-left-color: #16a34a; }
      .inst-card-t2 { border-left-color: #0284c7; }
      .inst-card-t3 { border-left-color: #d97706; }
      .inst-card-gold {
        border-color: #fde047;
        border-left: 3.5px solid #eab308;
        background: linear-gradient(180deg, #fefce8 0%, #ffffff 35%);
      }
      .inst-card-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.2rem;
        margin-bottom: 0.14rem;
      }
      .inst-card-title {
        display: inline-flex;
        align-items: center;
        gap: 0.24rem;
        font-size: 0.76rem;
        font-weight: 800;
        color: #0f172a;
      }
      .inst-card-meta {
        font-size: 0.66rem;
        font-weight: 600;
        color: #64748b;
        white-space: nowrap;
      }
      .inst-chip-wrap {
        display: flex;
        flex-wrap: wrap;
        gap: 0.16rem;
        align-items: center;
      }
      .hnr-kpi-bar-lean {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.24rem 0.42rem;
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
        color: #e2e8f0;
        border-radius: 6px;
        padding: 0.22rem 0.42rem;
        margin-bottom: 0.16rem;
        font-size: 0.68rem;
        line-height: 1.25;
        font-variant-numeric: tabular-nums;
      }
      .hnr-kpi-cat {
        display: inline-flex;
        align-items: center;
        gap: 0.14rem;
        white-space: nowrap;
      }
      .hnr-kpi-cat-lbl { color: #94a3b8; font-weight: 600; }
      .hnr-kpi-cat-val { color: #38bdf8; font-weight: 800; }
      .hnr-kpi-cat-val-zero { color: #475569; font-weight: 600; }
      iframe[height="0"] {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
      }
      div[data-testid="stTextInput"]:has(input[aria-label="hnr_wl_bridge"]) {
        position: fixed !important;
        left: -9999px !important;
        top: -9999px !important;
        width: 1px !important;
        height: 1px !important;
        opacity: 0 !important;
        pointer-events: none !important;
      }
      h2 {
        margin-top: 0 !important;
        margin-bottom: 0.12rem !important;
        padding-top: 0 !important;
        font-size: 1.18rem !important;
        line-height: 1.2 !important;
      }
      h3 {
        margin-top: 0.1rem !important;
        margin-bottom: 0.1rem !important;
        font-size: 0.92rem !important;
      }
      .stTabs [data-baseweb="tab-list"] {
        overflow-x: auto !important;
        flex-wrap: nowrap !important;
        gap: 0.32rem !important;
        margin-top: 0 !important;
        margin-bottom: 0.18rem !important;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
      }
      .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {
        display: none;
      }
      .stTabs [data-baseweb="tab"] {
        padding: 0.22rem 0.48rem !important;
        font-size: 0.78rem !important;
        white-space: nowrap !important;
      }
      button[data-testid="stBaseButton-primary"],
      .stButton > button[kind="primary"] {
        background-color: #0284c7 !important;
        border-color: #0369a1 !important;
        color: #ffffff !important;
      }
      button[data-testid="stBaseButton-primary"]:hover,
      .stButton > button[kind="primary"]:hover {
        background-color: #0369a1 !important;
        border-color: #075985 !important;
        color: #ffffff !important;
      }
      div[role="tabpanel"] button[data-testid="stBaseButton-secondary"],
      div[role="tabpanel"] button[data-testid="stBaseButton-primary"],
      div[role="tabpanel"] .stButton > button {
        min-height: 2.05rem !important;
        height: auto !important;
        padding: 0.18rem 0.48rem !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        line-height: 1.15 !important;
        border-radius: 6px !important;
      }
      div[role="tabpanel"] button[data-testid="stBaseButton-secondary"],
      div[role="tabpanel"] .stButton > button[kind="secondary"] {
        background-color: #f8fafc !important;
        color: #1e293b !important;
        border: 1px solid #cbd5e1 !important;
      }
      .sig-compact-row div[data-testid="stCheckbox"] {
        margin-bottom: 0 !important;
        padding-top: 0.2rem;
      }
      .sig-compact-row label p {
        font-size: 0.78rem !important;
        white-space: nowrap;
      }
      .notes-sym-link {
        color: #0369a1 !important;
        text-decoration: none;
        font-weight: 700;
        font-size: 1.05rem;
      }
      .kv-align-table {
        width: 100%;
        border-collapse: collapse;
        border: none !important;
        background: transparent !important;
      }
      .kv-align-table td {
        border: none !important;
        padding: 0.2rem 0.4rem 0.2rem 0 !important;
        vertical-align: top;
        font-size: 0.82rem;
        line-height: 1.3;
      }
      .kv-key-col {
        color: #0369a1 !important;
        font-weight: 600;
        white-space: nowrap;
        width: 34%;
      }
      .kv-val-col {
        color: #0f172a !important;
        word-break: break-word;
      }
      /* Mobile KPI Bar & Panels */
      .hnr-kpi-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.35rem;
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
        color: #f8fafc;
        border-radius: 7px;
        padding: 0.28rem 0.55rem;
        margin-bottom: 0.24rem;
        font-size: 0.76rem;
      }
      .hnr-kpi-group {
        display: flex;
        align-items: center;
        gap: 0.55rem;
        flex-wrap: wrap;
      }
      .hnr-kpi-item {
        display: inline-flex;
        align-items: center;
        gap: 0.2rem;
      }
      .hnr-kpi-num { font-weight: 800; color: #38bdf8; font-size: 0.84rem; }
      .hnr-kpi-gold { font-weight: 800; color: #facc15; font-size: 0.84rem; }
      .hnr-kpi-green { font-weight: 800; color: #4ade80; font-size: 0.84rem; }
      .hnr-kpi-red { font-weight: 800; color: #f87171; font-size: 0.84rem; }
      .hnr-panel-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 0.3rem 0.42rem;
        margin-bottom: 0.3rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
      }
      .hnr-panel-hdr {
        font-size: 0.84rem;
        font-weight: 700;
        color: #0f172a;
        padding-bottom: 0.16rem;
        margin-bottom: 0.18rem;
        border-bottom: 1.5px solid #e2e8f0;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.2rem;
      }
      .hnr-panel-sub {
        font-size: 0.68rem;
        font-weight: 600;
        color: #475569;
      }
      .hnr-x-scroll {
        width: 100%;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
      }
      .hnr-rank-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.78rem;
      }
      .hnr-rank-table th {
        text-align: left;
        font-size: 0.68rem;
        text-transform: uppercase;
        color: #475569;
        background: #f8fafc;
        padding: 0.16rem 0.26rem;
        border-bottom: 1px solid #cbd5e1;
        white-space: nowrap;
      }
      .hnr-rank-table td {
        padding: 0.18rem 0.26rem;
        border-bottom: 1px solid #f1f5f9;
        vertical-align: middle;
        line-height: 1.2;
      }
      .hnr-rank-table tr:last-child td { border-bottom: none; }
      .hnr-rank-badge {
        display: inline-block;
        font-weight: 800;
        font-size: 0.7rem;
        padding: 0.04rem 0.26rem;
        border-radius: 4px;
        white-space: nowrap;
      }
      .hnr-t1-badge { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
      .hnr-t2-badge { background: #e0f2fe; color: #075985; border: 1px solid #7dd3fc; }
      .hnr-t3-badge { background: #fef3c7; color: #92400e; border: 1px solid #fde68a; }
      .hnr-conf-pill {
        display: inline-block;
        font-weight: 700;
        font-size: 0.7rem;
        color: #0f172a;
        background: #f1f5f9;
        padding: 0.03rem 0.24rem;
        border-radius: 4px;
        white-space: nowrap;
      }
      .hnr-stock-chip {
        display: inline-flex;
        align-items: center;
        gap: 0.2rem;
        padding: 0.05rem 0.22rem 0.05rem 0.28rem;
        margin: 0.05rem 0.12rem 0.05rem 0;
        border-radius: 4px;
        background: #f0f9ff;
        border: 1px solid #bae6fd;
        color: #0369a1;
        font-weight: 700;
        font-size: 0.76rem;
        white-space: nowrap;
      }
      .hnr-stock-chip-link { color: inherit !important; text-decoration: none !important; }
      .hnr-stock-chip-conf {
        background: #fef9c3;
        border: 1.5px solid #eab308;
        color: #854d0e;
      }
      .hnr-stock-chip-wl { box-shadow: inset 0 0 0 1px #16a34a; }
      .hnr-wl-round-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 15px;
        height: 15px;
        border-radius: 9999px;
        border: 1.5px solid #0284c7;
        background: #ffffff;
        color: #0284c7 !important;
        text-decoration: none !important;
        font-size: 0.6rem;
        line-height: 1;
        cursor: pointer;
        flex-shrink: 0;
      }
      .hnr-wl-round-btn.is-checked {
        background: #16a34a;
        border-color: #15803d;
        color: #ffffff !important;
      }
      .hnr-mini-tag {
        display: inline-block;
        padding: 0.03rem 0.22rem;
        margin: 0.03rem 0.08rem 0.03rem 0;
        border-radius: 3px;
        font-size: 0.68rem;
        font-weight: 600;
        background: #f1f5f9;
        color: #334155;
        border: 1px solid #e2e8f0;
        white-space: nowrap;
      }
      .hnr-mini-tag-t1 { background: #dcfce7; color: #166534; border-color: #86efac; }
      .hnr-mini-tag-t2 { background: #e0f2fe; color: #075985; border-color: #7dd3fc; }
      .hnr-mini-tag-t3 { background: #fef3c7; color: #92400e; border-color: #fde68a; }
      .hnr-relay-flow { font-size: 0.72rem; font-weight: 600; color: #0f172a; }
      .hnr-relay-arrow { color: #0284c7; font-weight: 800; padding: 0 0.12rem; }
      /* Portrait Watchlist Command Cards */
      .wl-cmd-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 4px solid #0284c7;
        border-radius: 7px;
        padding: 0.32rem 0.42rem 0.28rem 0.42rem;
        margin-bottom: 0.3rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
      }
      .wl-cmd-card-gold {
        border-color: #fde047;
        border-left: 4px solid #eab308;
        background: linear-gradient(180deg, #fefce8 0%, #ffffff 30%);
        box-shadow: 0 1px 4px rgba(234, 179, 8, 0.18);
      }
      .wl-cmd-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.25rem;
        margin-bottom: 0.14rem;
      }
      .wl-sym-link {
        font-size: 0.94rem;
        font-weight: 800;
        color: #0369a1 !important;
        text-decoration: none !important;
      }
      .wl-gold-badge {
        display: inline-block;
        background: #fef08a;
        color: #854d0e;
        border: 1px solid #eab308;
        border-radius: 4px;
        padding: 0.02rem 0.26rem;
        font-size: 0.66rem;
        font-weight: 800;
        white-space: nowrap;
      }
      .wl-hdr-actions {
        display: inline-flex;
        align-items: center;
        gap: 0.24rem;
      }
      .wl-hdr-btn {
        display: inline-flex;
        align-items: center;
        gap: 0.14rem;
        padding: 0.06rem 0.36rem;
        border-radius: 4px;
        font-size: 0.7rem;
        font-weight: 700;
        text-decoration: none !important;
        white-space: nowrap;
        cursor: pointer;
      }
      .wl-hdr-btn-note { background: #f0f9ff; color: #0369a1 !important; border: 1px solid #bae6fd; }
      .wl-hdr-btn-note.is-active { background: #0284c7; color: #ffffff !important; border-color: #0369a1; }
      .wl-hdr-btn-del { background: #fff1f2; color: #be123c !important; border: 1px solid #fecdd3; }
      .wl-meta-row {
        font-size: 0.72rem;
        color: #475569;
        font-weight: 600;
        margin-bottom: 0.16rem;
      }
      .wl-price-strip {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.22rem;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 5px;
        padding: 0.16rem 0.34rem;
        margin-bottom: 0.18rem;
        font-size: 0.76rem;
        color: #0f172a;
        font-variant-numeric: tabular-nums;
      }
      .wl-delta-pill {
        display: inline-block;
        font-weight: 800;
        font-size: 0.72rem;
        padding: 0.02rem 0.3rem;
        border-radius: 9999px;
        white-space: nowrap;
      }
      .wl-delta-pos { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
      .wl-delta-neg { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
      .wl-delta-flat { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }
      .wl-sizing-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.74rem;
        font-variant-numeric: tabular-nums;
      }
      .wl-sizing-table th {
        text-align: right;
        font-size: 0.65rem;
        text-transform: uppercase;
        color: #475569;
        background: #f1f5f9;
        padding: 0.13rem 0.22rem;
        border-bottom: 1px solid #cbd5e1;
        white-space: nowrap;
      }
      .wl-sizing-table th:first-child,
      .wl-sizing-table td:first-child { text-align: left; }
      .wl-sizing-table td {
        text-align: right;
        padding: 0.13rem 0.22rem;
        border-bottom: 1px solid #f1f5f9;
        color: #0f172a;
        white-space: nowrap;
      }
      .wl-sizing-table tr:last-child td { border-bottom: none; }
      .wl-sl-txt { color: #b91c1c; font-weight: 700; }
      .wl-tgt-txt { color: #15803d; font-weight: 700; }
      .wl-qty-txt { color: #0369a1; font-weight: 800; }
      .wl-note-preview {
        margin-top: 0.14rem;
        font-size: 0.72rem;
        color: #334155;
        background: #f0f9ff;
        border-left: 2.5px solid #0284c7;
        padding: 0.08rem 0.3rem;
        border-radius: 0 4px 4px 0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

CSV_FILE = "signals_log.csv"
WATCHLIST_FILE = "watchlist_store.json"
WATCHLIST_META_FILE = "watchlist_meta_store.json"
NOTES_FILE = "notes_store.json"
FILTER_PREFS_FILE = "filter_prefs_store.json"

GOOGLE_SHEET_NAME = os.getenv("GOOGLE_SHEET_NAME", "Market_Signals")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE", "service_account.json")
TRADINGVIEW_LAYOUT_ID = os.getenv("TRADINGVIEW_LAYOUT_ID", "qQrGXVOL")

WATCHLIST_TAB_NAME = "Watchlist"
WATCHLIST_SHEET_HEADERS = [
    "Symbol",
    "Discovered_Price",
    "Discovered_Date",
    "Primary_Screener",
    "Latest_LTP",
    "Updated_At",
]
NOTES_TAB_NAME = "Notes"
SECTOR_QUANT_TAB_NAME = "Sector_Quant"

REMOVED_STRATEGIES = {
    "Liquidity Sweep",
    "VDU Absorption Coil",
    "VDU Pre-Breakout",
}

ALL_STRATEGIES = [
    "AVWAP Bounce",
    "EMA20 Pullback",
    "Swing Low",
    "VCP Contraction",
    "VDU 50-DMA Coil",
]

BASE_TABLE_COLUMNS = [
    "Date",
    "Symbol",
    "Strategy",
    "Action",
    "Hits",
    "Time",
    "LTP",
    "SL",
    "Risk_Pct",
    "Dist_Pct",
    "52W_Date",
    "R2",
    "RSI",
    "Turnover",
    "MCap",
    "Vol",
    "1W_Vol",
    "Chart",
]

SIGNALS_TABLE_COLUMNS = [c for c in BASE_TABLE_COLUMNS if c != "Chart"]

LIVE_STREAM_HIDDEN_COLUMNS = {
    "MACD",
    "Signal",
    "Hist",
    "Prev_Hist",
    "Cross_Below_0",
    "Green_Candle",
    "MACD_Hook_Up",
    "Hist_Inflection",
    "Verdict_Confidence",
    "Entry",
    "Exit",
    "Risk",
    "Target",
    "Qty",
    "Trade_Risk_Rs",
    "Target_Gain_Rs",
    "TradingView_URL",
    "TradingView_URL_2",
    "DMA_20",
    "DMA_200",
    "Pct_Below_20DMA",
    "Pct_Above_200DMA",
}


def _safe_float(val, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    if isinstance(val, (int, float)):
        return default if math.isnan(float(val)) else float(val)
    s = (
        str(val)
        .replace("\u20b9", "")
        .replace(",", "")
        .replace("%", "")
        .replace("Cr", "")
        .replace("x", "")
        .strip()
    )
    if not s or s.lower() in {"nan", "none", "null", "na", "n/a", "-", "--"}:
        return default
    try:
        num = float(s)
        return default if math.isnan(num) else num
    except Exception:
        return default


def load_json_store(filepath: str, default):
    if not os.path.exists(filepath):
        return default
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json_store(filepath: str, payload) -> None:
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def _get_gspread_client(sa_file: str):
    if os.path.exists(sa_file):
        return gspread.service_account(filename=sa_file)
    try:
        if "gcp_service_account" in st.secrets:
            return gspread.service_account_from_dict(
                dict(st.secrets["gcp_service_account"])
            )
        if "service_account" in st.secrets:
            return gspread.service_account_from_dict(
                dict(st.secrets["service_account"])
            )
    except Exception:
        pass
    return None


def _open_spreadsheet(gc):
    if gc is None:
        return None
    return (
        gc.open_by_key(GOOGLE_SHEET_ID.strip())
        if GOOGLE_SHEET_ID and GOOGLE_SHEET_ID.strip()
        else gc.open(GOOGLE_SHEET_NAME)
    )


def _get_or_create_worksheet(sh, tab_name: str, headers: list[str], rows: int = 500):
    try:
        ws = sh.worksheet(tab_name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=tab_name, rows=rows, cols=max(len(headers), 6))
        ws.update([headers], value_input_option="USER_ENTERED")
    return ws


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_watchlist_from_sheet(
    sheet_name: str, sheet_id: str, sa_file: str
) -> tuple[list[str], dict[str, dict]] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = (
        gc.open_by_key(sheet_id.strip())
        if sheet_id and sheet_id.strip()
        else gc.open(sheet_name)
    )
    ws = _get_or_create_worksheet(sh, WATCHLIST_TAB_NAME, WATCHLIST_SHEET_HEADERS)
    records = ws.get_all_records()
    symbols: list[str] = []
    meta_map: dict[str, dict] = {}
    for rec in records:
        sym = str(rec.get("Symbol", "")).strip().upper()
        if not sym:
            continue
        if sym not in symbols:
            symbols.append(sym)
        meta_map[sym] = {
            "Discovered_Price": round(_safe_float(rec.get("Discovered_Price", 0.0)), 2),
            "Discovered_Date": str(rec.get("Discovered_Date", "")).strip(),
            "Primary_Screener": str(rec.get("Primary_Screener", "")).strip(),
            "Latest_LTP": round(_safe_float(rec.get("Latest_LTP", 0.0)), 2),
            "Updated_At": str(rec.get("Updated_At", "")).strip(),
        }
    return symbols, meta_map


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_notes_from_sheet(
    sheet_name: str, sheet_id: str, sa_file: str
) -> dict[str, str] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = (
        gc.open_by_key(sheet_id.strip())
        if sheet_id and sheet_id.strip()
        else gc.open(sheet_name)
    )
    ws = _get_or_create_worksheet(
        sh, NOTES_TAB_NAME, ["Symbol", "Note", "Updated_At"]
    )
    records = ws.get_all_records()
    notes_map: dict[str, str] = {}
    for rec in records:
        sym = str(rec.get("Symbol", "")).strip().upper()
        note_val = str(rec.get("Note", "")).strip()
        if sym and note_val:
            notes_map[sym] = note_val
    return notes_map


def load_watchlist_synced() -> list[str]:
    local_wl = [
        str(s).strip().upper()
        for s in load_json_store(WATCHLIST_FILE, [])
        if str(s).strip()
    ]
    local_meta = load_json_store(WATCHLIST_META_FILE, {})
    if not isinstance(local_meta, dict):
        local_meta = {}
    try:
        sheet_res = _fetch_watchlist_from_sheet(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if sheet_res is not None:
            sheet_wl, sheet_meta = sheet_res
            merged_meta = dict(local_meta)
            for sym, s_meta in sheet_meta.items():
                existing = merged_meta.get(sym, {})
                merged_meta[sym] = {
                    "Discovered_Price": (
                        s_meta["Discovered_Price"]
                        if s_meta.get("Discovered_Price", 0.0) > 0
                        else _safe_float(existing.get("Discovered_Price", 0.0))
                    ),
                    "Discovered_Date": (
                        s_meta["Discovered_Date"]
                        or str(existing.get("Discovered_Date", "")).strip()
                    ),
                    "Primary_Screener": (
                        s_meta["Primary_Screener"]
                        or str(existing.get("Primary_Screener", "")).strip()
                    ),
                    "Latest_LTP": (
                        s_meta["Latest_LTP"]
                        if s_meta.get("Latest_LTP", 0.0) > 0
                        else _safe_float(existing.get("Latest_LTP", 0.0))
                    ),
                    "Updated_At": (
                        s_meta["Updated_At"]
                        or str(existing.get("Updated_At", "")).strip()
                    ),
                }
            save_json_store(WATCHLIST_META_FILE, merged_meta)
            st.session_state["watchlist_meta"] = merged_meta

            if not sheet_wl and local_wl:
                save_watchlist_synced(local_wl, merged_meta)
                return list(dict.fromkeys(local_wl))
            save_json_store(WATCHLIST_FILE, sheet_wl)
            return sheet_wl
    except Exception:
        pass
    st.session_state["watchlist_meta"] = local_meta
    return list(dict.fromkeys(local_wl))


def save_watchlist_synced(
    watchlist_items: list[str], meta_map: dict[str, dict] | None = None
) -> None:
    clean_items = list(
        dict.fromkeys(
            [str(s).strip().upper() for s in watchlist_items if str(s).strip()]
        )
    )
    save_json_store(WATCHLIST_FILE, clean_items)

    active_meta = (
        dict(meta_map)
        if meta_map is not None
        else dict(
            st.session_state.get(
                "watchlist_meta", load_json_store(WATCHLIST_META_FILE, {})
            )
        )
    )
    if not isinstance(active_meta, dict):
        active_meta = {}
    save_json_store(WATCHLIST_META_FILE, active_meta)
    st.session_state["watchlist_meta"] = active_meta

    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(
                sh, WATCHLIST_TAB_NAME, WATCHLIST_SHEET_HEADERS
            )
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            rows = [WATCHLIST_SHEET_HEADERS]
            for sym in clean_items:
                m = active_meta.get(sym, {})
                disc_px = _safe_float(m.get("Discovered_Price", 0.0))
                disc_dt = str(m.get("Discovered_Date", "")).strip()
                prim_scr = str(m.get("Primary_Screener", "")).strip()
                lat_ltp = _safe_float(m.get("Latest_LTP", 0.0))
                upd_at = str(m.get("Updated_At", "")).strip() or now_str
                rows.append([
                    sym,
                    round(disc_px, 2) if disc_px > 0 else "",
                    disc_dt,
                    prim_scr,
                    round(lat_ltp, 2) if lat_ltp > 0 else "",
                    upd_at,
                ])
            ws.clear()
            ws.update(rows, value_input_option="USER_ENTERED")
            _fetch_watchlist_from_sheet.clear()
    except Exception as exc:
        st.warning(f"Saved locally, but Google Sheets Watchlist sync failed: {exc}")


def toggle_watchlist_symbol(sym: str) -> None:
    clean_sym = str(sym or "").strip().upper()
    if not clean_sym:
        return
    current = [
        str(s).strip().upper()
        for s in st.session_state.watchlist
        if str(s).strip()
    ]
    if clean_sym in current:
        st.session_state.watchlist = [s for s in current if s != clean_sym]
    else:
        st.session_state.watchlist = list(dict.fromkeys(current + [clean_sym]))
    save_watchlist_synced(st.session_state.watchlist)


def _handle_wl_bridge_change() -> None:
    raw = str(st.session_state.get("hnr_wl_bridge_input", "")).strip()
    if not raw:
        return
    parts = raw.split("|")
    if len(parts) >= 2 and parts[0].strip().upper() in {"NOTE", "DEL", "TOGGLE"}:
        action = parts[0].strip().upper()
        sym = parts[1].strip().upper()
    else:
        action = "TOGGLE"
        sym = parts[0].strip().upper()

    if sym:
        if action == "NOTE":
            st.session_state.wl_editing_note_for = (
                None if st.session_state.wl_editing_note_for == sym else sym
            )
        elif action == "DEL":
            current = [
                str(s).strip().upper()
                for s in st.session_state.watchlist
                if str(s).strip()
            ]
            if sym in current:
                st.session_state.watchlist = [s for s in current if s != sym]
                save_watchlist_synced(st.session_state.watchlist)
            if st.session_state.wl_editing_note_for == sym:
                st.session_state.wl_editing_note_for = None
        else:
            toggle_watchlist_symbol(sym)
    st.session_state["hnr_wl_bridge_input"] = ""


def load_notes_synced() -> dict[str, str]:
    local_notes = load_json_store(NOTES_FILE, {})
    try:
        sheet_notes = _fetch_notes_from_sheet(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if sheet_notes is not None:
            if not sheet_notes and local_notes:
                save_notes_synced(local_notes)
                return dict(local_notes)
            save_json_store(NOTES_FILE, sheet_notes)
            return sheet_notes
    except Exception:
        pass
    return dict(local_notes)


def save_notes_synced(notes_map: dict[str, str]) -> None:
    clean_notes = {
        str(k).strip().upper(): str(v).strip()
        for k, v in notes_map.items()
        if str(k).strip() and str(v).strip()
    }
    save_json_store(NOTES_FILE, clean_notes)
    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(
                sh, NOTES_TAB_NAME, ["Symbol", "Note", "Updated_At"]
            )
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            rows = [["Symbol", "Note", "Updated_At"]] + [
                [sym, note_txt, now_str]
                for sym, note_txt in sorted(clean_notes.items())
            ]
            ws.clear()
            ws.update(rows, value_input_option="USER_ENTERED")
            _fetch_notes_from_sheet.clear()
    except Exception as exc:
        st.warning(f"Saved locally, but Google Sheets Notes sync failed: {exc}")


def _parse_csv_param(raw_val: str | None) -> set[str]:
    if not raw_val:
        return set()
    return {item.strip() for item in str(raw_val).split("||") if item.strip()}


def _encode_csv_param(items: list[str]) -> str:
    return "||".join(sorted(set(items)))


def load_unchecked_prefs(param_key: str, json_key: str) -> set[str]:
    if param_key in st.query_params:
        return _parse_csv_param(st.query_params.get(param_key))
    disk_prefs = load_json_store(FILTER_PREFS_FILE, {})
    return set(disk_prefs.get(json_key, []))


def _classify_signal_readiness(action_text: str) -> str:
    txt = str(action_text or "").strip().lower()
    if not txt:
        return "Wait"
    if "wait" in txt or "setup" in txt or "coil" in txt or "pullback" in txt:
        return "Wait"
    if "ready" in txt or "reclaim" in txt or "breakout" in txt or "retested" in txt or "buy" in txt:
        return "Ready"
    return "Wait"


def persist_checkbox_group(
    group_kind: str, all_options: list[str], widget_prefix: str
) -> list[str]:
    unchecked: list[str] = []
    selected: list[str] = []
    for opt in all_options:
        is_checked = bool(st.session_state.get(f"{widget_prefix}{opt}", True))
        if is_checked:
            selected.append(opt)
        else:
            unchecked.append(opt)

    if group_kind == "strat":
        param_key, json_key = "off_strats", "unchecked_strategies"
    else:
        param_key, json_key = "off_acts", "unchecked_actions"

    encoded = _encode_csv_param(unchecked)
    if encoded:
        st.query_params[param_key] = encoded
    elif param_key in st.query_params:
        del st.query_params[param_key]

    disk_prefs = load_json_store(FILTER_PREFS_FILE, {})
    disk_prefs[json_key] = sorted(set(unchecked))
    save_json_store(FILTER_PREFS_FILE, disk_prefs)
    return selected


def _clean_num(series: pd.Series, default: float = 0.0) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.replace("\u20b9", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(default)


def _parse_iso_date_str(val) -> str:
    s = str(val or "").strip()
    if not s:
        return ""
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s[:10], fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    dt = pd.to_datetime(s, errors="coerce")
    return dt.strftime("%Y-%m-%d") if pd.notna(dt) else ""


def _normalize_signals(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame(columns=BASE_TABLE_COLUMNS)

    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    rename_map = {
        "Alert Count": "Hits",
        "Alerts": "Hits",
        "Last Seen": "Time",
        "LTP (\u20b9)": "LTP",
        "Stop Loss (\u20b9)": "SL",
        "Stop_Loss": "SL",
        "Risk (%)": "Risk_Pct",
        "52W High (\u20b9)": "52WH",
        "52W High Date": "52W_Date",
        "52W_High_Date": "52W_Date",
        "Dist 52WH (%)": "Dist_Pct",
        "Dist_52WH_Pct": "Dist_Pct",
        "R\u00b2": "R2",
        "Smoothness": "R2",
        "Smoothness(R\u00b2)": "R2",
        "Daily RSI": "RSI",
        "Turnover (\u20b9Cr)": "Turnover",
        "Turnover_Cr": "Turnover",
        "Market Cap (\u20b9Cr)": "MCap",
        "Today's Volume": "Vol",
        "1W Avg Volume": "1W_Vol",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    for col in BASE_TABLE_COLUMNS:
        if col not in df.columns:
            df[col] = "" if col in {"Date", "Symbol", "Strategy", "Action", "Time", "52W_Date", "Chart"} else 0.0

    for txt_col in ["Date", "Symbol", "Strategy", "Action", "Time", "52W_Date"]:
        df[txt_col] = df[txt_col].astype(str).str.strip()

    df["Hits"] = _clean_num(df["Hits"], default=1).astype(int)
    df["Vol"] = _clean_num(df["Vol"], default=0).astype(int)
    df["1W_Vol"] = _clean_num(df["1W_Vol"], default=0).astype(int)

    for num_col in ["LTP", "SL", "Risk_Pct", "Dist_Pct", "R2", "RSI", "Turnover", "MCap"]:
        df[num_col] = _clean_num(df[num_col], default=0.0)

    if "52WH" in df.columns:
        w52 = _clean_num(df["52WH"], default=0.0)
        missing_dist = (df["Dist_Pct"] == 0.0) & (w52 > 0.0) & (df["LTP"] > 0.0)
        df.loc[missing_dist, "Dist_Pct"] = (
            (df.loc[missing_dist, "LTP"] - w52[missing_dist]) / w52[missing_dist]
        ) * 100.0

    df["Dist_Pct"] = df["Dist_Pct"].abs()
    df = df[df["Symbol"] != ""].copy()
    df["Chart"] = df["Symbol"].apply(
        lambda sym: f"https://www.tradingview.com/chart/{TRADINGVIEW_LAYOUT_ID}/?symbol=NSE:{sym}&interval=D"
    )
    return df


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_sheet_df(
    sheet_name: str, sheet_id: str, sa_file: str
) -> pd.DataFrame | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = (
        gc.open_by_key(sheet_id.strip())
        if sheet_id and sheet_id.strip()
        else gc.open(sheet_name)
    )
    records = sh.sheet1.get_all_records()
    if not records:
        return pd.DataFrame(columns=BASE_TABLE_COLUMNS)
    return _normalize_signals(pd.DataFrame(records))


def load_signals() -> pd.DataFrame:
    try:
        sheet_df = _fetch_sheet_df(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if sheet_df is not None:
            return sheet_df
    except Exception as exc:
        st.warning(f"Sheet read fallback: {exc}")

    if os.path.exists(CSV_FILE):
        return _normalize_signals(pd.read_csv(CSV_FILE))
    return pd.DataFrame(columns=BASE_TABLE_COLUMNS)


def _parse_indian_cr_value(val) -> float:
    s = str(val).replace("\u20b9", "").replace(",", "").replace("Cr", "").strip()
    if not s or s.lower() in {"nan", "none", "-"}:
        return 0.0
    mult = 1.0
    if s.endswith(("L", "l")):
        mult = 100000.0
        s = s[:-1].strip()
    try:
        return float(s) * mult
    except Exception:
        return 0.0


def _build_tv_link(sym: str, raw_url: str = "") -> str:
    clean_sym = str(sym or "").strip().upper()
    clean_url = str(raw_url or "").strip()
    if clean_url.startswith(("http://", "https://")):
        if "symbol=" in clean_url:
            return clean_url
        sep = "&" if "?" in clean_url else "?"
        return f"{clean_url}{sep}symbol=NSE:{clean_sym}"
    sanitized = clean_sym.replace("-", "_").replace("&", "_")
    return f"https://www.tradingview.com/chart/{TRADINGVIEW_LAYOUT_ID}/?symbol=NSE:{sanitized}&interval=D"


def _extract_symbol_from_link(val: str) -> str:
    s = str(val or "").strip()
    if "symbol=" in s:
        tail = s.split("symbol=", 1)[1].split("&", 1)[0]
        for prefix in ["NSE%3A", "NSE:", "NSE%3a", "nse:"]:
            if tail.startswith(prefix):
                tail = tail[len(prefix) :]
        return tail.strip().upper()
    return s.upper()


def _format_indian_number_str(num_str: str) -> str:
    raw = num_str.replace(",", "").strip()
    sign = ""
    if raw.startswith(("+", "-")):
        sign = "-" if raw.startswith("-") else ""
        raw = raw[1:]
    if "." in raw:
        int_part, dec_part = raw.split(".", 1)
        dec_suffix = f".{dec_part}"
    else:
        int_part, dec_suffix = raw, ""

    if not int_part.isdigit():
        return num_str

    if len(int_part) <= 3:
        formatted_int = int_part
    else:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        grouped_rest = re.sub(r"(?=(?:..)*$)", ",", rest).strip(",")
        formatted_int = f"{grouped_rest},{last3}"

    return f"{sign}{formatted_int}{dec_suffix}"


def _format_note_value_indian(val_str: str) -> str:
    trimmed = val_str.strip()
    if not trimmed:
        return ""
    if re.fullmatch(r"[+-]?\d+(?:\.\d+)?(?:\s*:\s*[+-]?\d+(?:\.\d+)?)+", trimmed):
        return trimmed
    m = re.fullmatch(r"(\u20b9\s*)?([+-]?\d[\d,]*(?:\.\d+)?)", trimmed)
    if m:
        prefix = m.group(1) or ""
        return f"{prefix}{_format_indian_number_str(m.group(2))}"
    return trimmed


def _parse_note_kv_rows(note_text: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for raw_line in str(note_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ":" in line:
            k_part, v_part = line.split(":", 1)
            rows.append((k_part.strip(), _format_note_value_indian(v_part)))
        else:
            rows.append(("NOTE", _format_note_value_indian(line)))
    return rows


def _normalize_live_stream(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all")
    if df.empty:
        return pd.DataFrame()

    if "Date" not in df.columns:
        for alt in ["Signal Date", "Alert Date", "Timestamp", "Time"]:
            if alt in df.columns:
                df["Date"] = df[alt].astype(str).str.strip().str.split().str[0]
                break
    df["Date"] = df["Date"].astype(str).str.strip() if "Date" in df.columns else ""

    if "Category" not in df.columns:
        for alt in ["Strategy", "Setup", "Signal Type", "Type"]:
            if alt in df.columns:
                df["Category"] = df[alt].astype(str).str.strip()
                break
    df["Category"] = (
        df["Category"].astype(str).str.strip().replace("", "Uncategorized")
        if "Category" in df.columns
        else "Uncategorized"
    )

    sym_col = next((c for c in ["Symbol", "Ticker", "Stock"] if c in df.columns), None)
    url_col = next(
        (c for c in ["TradingView_URL", "TradingView", "Chart_URL", "Chart", "Link"] if c in df.columns),
        None,
    )
    if sym_col:
        df["Symbol"] = df[sym_col].astype(str).str.strip()
        if sym_col != "Symbol":
            df = df.drop(columns=[sym_col])
        df = df[df["Symbol"] != ""].copy()
        url_series = (
            df[url_col].astype(str).str.strip()
            if url_col
            else pd.Series([""] * len(df), index=df.index)
        )
        df["Symbol"] = [_build_tv_link(s, u) for s, u in zip(df["Symbol"], url_series)]

    if "Symbol" in df.columns and not df.empty:
        raw_sym_key = df["Symbol"].apply(_extract_symbol_from_link)
        df["Day_Hits"] = (
            df.assign(_sym=raw_sym_key)
            .groupby(["Date", "Category", "_sym"])["_sym"]
            .transform("count")
            .astype(int)
        )
        df["Total_Hits"] = (
            df.assign(_sym=raw_sym_key)
            .groupby(["Category", "_sym"])["_sym"]
            .transform("count")
            .astype(int)
        )
        time_cols = [c for c in ["Date", "Time", "Timestamp"] if c in df.columns]
        if time_cols:
            df = df.sort_values(by=time_cols, ascending=[True] * len(time_cols))
        df = (
            df.assign(_sym=raw_sym_key)
            .drop_duplicates(subset=["Date", "Category", "_sym"], keep="last")
            .drop(columns=["_sym"])
        )

    drop_cols = [
        c
        for c in df.columns
        if c in LIVE_STREAM_HIDDEN_COLUMNS
        or c.lower() in {x.lower() for x in LIVE_STREAM_HIDDEN_COLUMNS}
        or c.lower().startswith("tradingview")
    ]
    if drop_cols:
        df = df.drop(columns=drop_cols)

    skip_numeric = {
        "Date", "Time", "Timestamp", "Last Seen", "Symbol", "Ticker", "Stock",
        "Category", "Strategy", "Action", "Notes", "Remarks", "52W_Date",
        "52W High Date", "High_52W_Date", "Sector", "Industry",
    }
    for col in df.columns:
        if col in skip_numeric:
            continue
        if "mcap" in col.lower() or "market cap" in col.lower():
            df[col] = df[col].apply(_parse_indian_cr_value)
            continue
        cleaned = (
            df[col]
            .astype(str)
            .str.replace("\u20b9", "", regex=False)
            .str.replace(",", "", regex=False)
            .str.replace("%", "", regex=False)
            .str.replace("Cr", "", regex=False)
            .str.replace("x", "", regex=False)
            .str.strip()
        )
        numeric_vals = pd.to_numeric(cleaned, errors="coerce")
        non_empty = (df[col].astype(str).str.strip() != "").sum()
        if non_empty > 0 and numeric_vals.notna().sum() >= 0.7 * non_empty:
            df[col] = numeric_vals.fillna(0.0)

    return df


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_live_stream_df(
    sheet_name: str, sheet_id: str, sa_file: str
) -> pd.DataFrame | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = (
        gc.open_by_key(sheet_id.strip())
        if sheet_id and sheet_id.strip()
        else gc.open(sheet_name)
    )
    ws = sh.worksheet("Signals")
    all_vals = ws.get_all_values()
    if not all_vals or len(all_vals) < 2:
        return pd.DataFrame()

    raw_headers = [str(h or "").strip() for h in all_vals[0]]
    seen_counts: dict[str, int] = {}
    unique_headers: list[str] = []
    for idx, h in enumerate(raw_headers):
        base = h if h else f"Unnamed_{idx + 1}"
        cnt = seen_counts.get(base, 0) + 1
        seen_counts[base] = cnt
        unique_headers.append(base if cnt == 1 else f"{base}_{cnt}")

    max_cols = len(unique_headers)
    padded_rows = [(r + [""] * max(0, max_cols - len(r)))[:max_cols] for r in all_vals[1:]]
    return _normalize_live_stream(pd.DataFrame(padded_rows, columns=unique_headers))


def load_live_stream() -> tuple[pd.DataFrame, str | None]:
    try:
        live_df = _fetch_live_stream_df(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if live_df is not None:
            return live_df, None
        return pd.DataFrame(), "Google Sheets credentials not configured."
    except Exception as exc:
        return pd.DataFrame(), f"Unable to read 'Signals' tab: {exc}"


def _normalize_sector_quant(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all")
    if df.empty:
        return pd.DataFrame()

    sym_col = next((c for c in ["Ticker", "Symbol", "Stock"] if c in df.columns), None)
    if not sym_col:
        return pd.DataFrame()

    url_col = next(
        (c for c in ["TradingView_URL", "TradingView", "Chart_URL", "Chart", "Link"] if c in df.columns),
        None,
    )

    clean_syms = df[sym_col].astype(str).str.strip().str.upper()
    valid_mask = clean_syms != ""
    df = df[valid_mask].copy()
    clean_syms = clean_syms[valid_mask]

    url_series = (
        df[url_col].astype(str).str.strip()
        if url_col
        else pd.Series([""] * len(df), index=df.index)
    )
    df["Symbol"] = [_build_tv_link(s, u) for s, u in zip(clean_syms, url_series)]
    df["_Clean_Symbol"] = clean_syms.values
    if sym_col != "Symbol" and sym_col in df.columns:
        df = df.drop(columns=[sym_col])

    date_source_col = next(
        (
            c
            for c in [
                "Date", "Run_Date", "Signal_Date", "Snapshot_Date",
                "Run_Timestamp", "Timestamp", "Updated_At", "High_52W_Date",
            ]
            if c in df.columns
        ),
        None,
    )
    today_iso = datetime.now().strftime("%Y-%m-%d")
    if date_source_col:
        df["Date"] = df[date_source_col].apply(_parse_iso_date_str)
        df.loc[df["Date"] == "", "Date"] = today_iso
    else:
        df["Date"] = today_iso

    drop_urls = [
        c
        for c in df.columns
        if c not in {"Symbol", "_Clean_Symbol", "Date"} and c.lower().startswith("tradingview")
    ]
    if drop_urls:
        df = df.drop(columns=drop_urls)

    skip_numeric = {
        "Date", "Symbol", "_Clean_Symbol", "Tier", "High_52W_Date", "52W_Date",
        "DayPos/Wick", "1D/1H", "Today's Hourly Trajectory", "Legends Action Plan",
        "Action", "ER/Pole/TB%", "Vol(15D|1H)", "EPS/Rev%", "Qtr BT",
        "Sector", "Industry", "Timestamp", "Run_Timestamp",
    }
    for col in df.columns:
        if col in skip_numeric:
            continue
        if "mcap" in col.lower() or "market cap" in col.lower():
            df[col] = df[col].apply(_parse_indian_cr_value)
            continue
        cleaned = (
            df[col]
            .astype(str)
            .str.replace("\u20b9", "", regex=False)
            .str.replace(",", "", regex=False)
            .str.replace("%", "", regex=False)
            .str.replace("Cr", "", regex=False)
            .str.replace("x", "", regex=False)
            .str.strip()
        )
        numeric_vals = pd.to_numeric(cleaned, errors="coerce")
        non_empty = (df[col].astype(str).str.strip() != "").sum()
        if non_empty > 0 and numeric_vals.notna().sum() >= 0.7 * non_empty:
            df[col] = numeric_vals.fillna(0.0)

    return df.reset_index(drop=True)


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_sector_quant_df(
    sheet_name: str, sheet_id: str, sa_file: str
) -> pd.DataFrame | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = (
        gc.open_by_key(sheet_id.strip())
        if sheet_id and sheet_id.strip()
        else gc.open(sheet_name)
    )
    ws = sh.worksheet(SECTOR_QUANT_TAB_NAME)
    all_vals = ws.get_all_values()
    if not all_vals or len(all_vals) < 2:
        return pd.DataFrame()

    raw_headers = [str(h or "").strip() for h in all_vals[0]]
    seen_counts: dict[str, int] = {}
    unique_headers: list[str] = []
    for idx, h in enumerate(raw_headers):
        base = h if h else f"Unnamed_{idx + 1}"
        cnt = seen_counts.get(base, 0) + 1
        seen_counts[base] = cnt
        unique_headers.append(base if cnt == 1 else f"{base}_{cnt}")

    max_cols = len(unique_headers)
    padded_rows = [(r + [""] * max(0, max_cols - len(r)))[:max_cols] for r in all_vals[1:]]
    return _normalize_sector_quant(pd.DataFrame(padded_rows, columns=unique_headers))


def load_sector_quant() -> tuple[pd.DataFrame, str | None]:
    try:
        sq_df = _fetch_sector_quant_df(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if sq_df is not None:
            return sq_df, None
        return pd.DataFrame(), "Google Sheets credentials not configured."
    except Exception as exc:
        return pd.DataFrame(), f"Unable to read '{SECTOR_QUANT_TAB_NAME}' tab: {exc}"


def style_signal_columns(df: pd.DataFrame):
    def _style_row(row):
        styles = pd.Series("", index=row.index)
        if "Turnover" in styles.index and _safe_float(row.get("Turnover", 0.0)) >= 400.0:
            styles["Turnover"] = "background-color: #e0f2fe; color: #0f172a;"
        if "MCap" in styles.index:
            mcap_val = _safe_float(row.get("MCap", 0.0))
            styles["MCap"] = (
                "background-color: #e0e7ff; color: #1e293b;"
                if mcap_val >= 100000.0
                else "background-color: #dcfce7; color: #15803d;"
            )
        vol_val = _safe_float(row.get("Vol", 0.0))
        w1_vol_val = _safe_float(row.get("1W_Vol", 0.0))
        if "Vol" in styles.index and vol_val >= 5000000.0:
            styles["Vol"] = "background-color: #eff6ff; color: #0f172a;"
        if "1W_Vol" in styles.index and (
            w1_vol_val >= 5000000.0 or (w1_vol_val > 0 and vol_val >= 1.5 * w1_vol_val)
        ):
            styles["1W_Vol"] = "background-color: #dbeafe; color: #0f172a;"
        return styles

    return df.style.apply(_style_row, axis=1)


DEFINITIVE_POWER_RANKING = [
    {"rank": 1, "tier": "Tier 1", "tier_cls": "hnr-t1-badge", "tag_cls": "hnr-mini-tag-t1", "confidence": 94, "name": "Sub-Zero MACD Velocity", "compact_label": "#1 MACD", "stage": 2, "stage_name": "S2: Momentum"},
    {"rank": 2, "tier": "Tier 1", "tier_cls": "hnr-t1-badge", "tag_cls": "hnr-mini-tag-t1", "confidence": 93, "name": "Institutional Swing (1D+1H)", "compact_label": "#2 Inst Swing", "stage": 2, "stage_name": "S2: MTF EMA"},
    {"rank": 3, "tier": "Tier 1", "tier_cls": "hnr-t1-badge", "tag_cls": "hnr-mini-tag-t1", "confidence": 92, "name": "VCP Contraction", "compact_label": "#3 VCP", "stage": 3, "stage_name": "S3: Coil"},
    {"rank": 4, "tier": "Tier 1", "tier_cls": "hnr-t1-badge", "tag_cls": "hnr-mini-tag-t1", "confidence": 90, "name": "EMA20 Pullback Reversal", "compact_label": "#4 EMA20", "stage": 2, "stage_name": "S2: 20-EMA"},
    {"rank": 5, "tier": "Tier 2", "tier_cls": "hnr-t2-badge", "tag_cls": "hnr-mini-tag-t2", "confidence": 88, "name": "VDU 50-DMA Coil", "compact_label": "#5 VDU Coil", "stage": 3, "stage_name": "S3: Dry-Up"},
    {"rank": 6, "tier": "Tier 2", "tier_cls": "hnr-t2-badge", "tag_cls": "hnr-mini-tag-t2", "confidence": 86, "name": "AVWAP / Liquidity Sweep", "compact_label": "#6 AVWAP", "stage": 1, "stage_name": "S1: AVWAP"},
    {"rank": 7, "tier": "Tier 2", "tier_cls": "hnr-t2-badge", "tag_cls": "hnr-mini-tag-t2", "confidence": 84, "name": "20D Pivot Vol Breakout", "compact_label": "#7 20DMA BO", "stage": 4, "stage_name": "S4: Breakout"},
    {"rank": 8, "tier": "Tier 3", "tier_cls": "hnr-t3-badge", "tag_cls": "hnr-mini-tag-t3", "confidence": 82, "name": "MTF RSI Low Hook-Up", "compact_label": "#8 RSI Low", "stage": 1, "stage_name": "S1: Oversold"},
    {"rank": 9, "tier": "Tier 3", "tier_cls": "hnr-t3-badge", "tag_cls": "hnr-mini-tag-t3", "confidence": 79, "name": "Structural Swing Low", "compact_label": "#9 Swing Low", "stage": 1, "stage_name": "S1: Pivot"},
]

RANK_META_BY_NUM = {item["rank"]: item for item in DEFINITIVE_POWER_RANKING}


def _map_signal_to_power_rank(source: str, category: str) -> int | None:
    src = str(source or "").strip().lower()
    cat = str(category or "").strip().lower()
    if "institutional" in src or "sector_quant" in src or cat.startswith("institutional"):
        return None if "(t6)" in cat else 2
    if "macd" in cat:
        return 1
    if "vcp" in cat:
        return 3
    if "ema20" in cat or "ema 20" in cat:
        return 4
    if "vdu" in cat or "dryup" in cat or "dry-up" in cat or "50-dma" in cat:
        return 5
    if "avwap" in cat or "vwap" in cat or "liquidity" in cat or "sweep" in cat:
        return 6
    if "20dma" in cat or "20-dma" in cat or "20d" in cat or "pivot" in cat or "increasing trend" in cat:
        return 7
    if "rsi" in cat:
        return 8
    if "swing low" in cat or "swing_low" in cat:
        return 9
    return None


@st.cache_data(ttl=60, show_spinner=False)
def _fetch_live_tv_quotes(symbols: tuple[str, ...]) -> dict[str, dict]:
    clean_syms = [str(s).strip().upper() for s in symbols if str(s).strip()]
    if not clean_syms:
        return {}

    tv_to_orig: dict[str, str] = {}
    tickers: list[str] = []
    for sym in clean_syms:
        sanitized = sym.replace("-", "_").replace("&", "_")
        tv_ticker = f"NSE:{sanitized}"
        tv_to_orig[tv_ticker] = sym
        tickers.append(tv_ticker)

    payload = {
        "symbols": {"tickers": tickers, "query": {"types": []}},
        "columns": ["close", "change", "RSI", "price_52_week_high", "EMA20", "ATR", "SMA20"],
    }

    quotes: dict[str, dict] = {}
    try:
        req = urllib.request.Request(
            "https://scanner.tradingview.com/india/scan",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (compatible; MarketSignalsHubMobile/1.0)",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))

        for row in body.get("data", []):
            tv_sym = str(row.get("s", "")).strip().upper()
            orig_sym = tv_to_orig.get(tv_sym, tv_sym.replace("NSE:", ""))
            vals = list(row.get("d", []) or [])
            if len(vals) < 7:
                vals += [None] * (7 - len(vals))
            quotes[orig_sym] = {
                "ltp": round(_safe_float(vals[0], 0.0), 2),
                "change_pct": round(_safe_float(vals[1], 0.0), 2),
                "rsi": round(_safe_float(vals[2], 0.0), 1),
                "high_52w": round(_safe_float(vals[3], 0.0), 2),
                "ema20": round(_safe_float(vals[4], 0.0), 2),
                "atr": round(_safe_float(vals[5], 0.0), 2),
                "sma20": round(_safe_float(vals[6], 0.0), 2),
            }
    except Exception:
        pass
    return quotes


def _ensure_watchlist_discovery_meta(
    symbols: list[str],
    unified_df: pd.DataFrame,
    live_quotes: dict[str, dict],
    force_sheet_sync: bool = False,
) -> dict[str, dict]:
    disk_meta = load_json_store(WATCHLIST_META_FILE, {})
    if not isinstance(disk_meta, dict):
        disk_meta = {}
    session_meta = st.session_state.get("watchlist_meta", {})
    if not isinstance(session_meta, dict):
        session_meta = {}

    meta_map: dict[str, dict] = {**disk_meta, **session_meta}
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    today_iso = datetime.now().strftime("%Y-%m-%d")
    meta_changed = False

    for sym in symbols:
        existing = dict(meta_map.get(sym, {}))
        disc_px = _safe_float(existing.get("Discovered_Price", 0.0))
        disc_dt = str(existing.get("Discovered_Date", "")).strip()
        prim_scr = str(existing.get("Primary_Screener", "")).strip()
        prev_ltp = _safe_float(existing.get("Latest_LTP", 0.0))

        sym_events = (
            unified_df[unified_df["Symbol"] == sym].copy()
            if unified_df is not None and not unified_df.empty
            else pd.DataFrame()
        )
        live_ltp = _safe_float(live_quotes.get(sym, {}).get("ltp", 0.0))

        if not prim_scr:
            if not sym_events.empty:
                valid_ranks = sorted({int(r) for r in sym_events["Rank"].dropna().tolist()})
                prim_scr = (
                    RANK_META_BY_NUM[valid_ranks[0]]["compact_label"]
                    if valid_ranks
                    else (str(sym_events.iloc[0].get("Category", "")).strip() or "Manual")
                )
            else:
                prim_scr = "Manual"
            meta_changed = True

        if not disc_dt:
            if not sym_events.empty:
                valid_dates = sorted(d for d in sym_events["Date"].dropna().unique().tolist() if str(d).strip())
                disc_dt = valid_dates[0] if valid_dates else today_iso
            else:
                disc_dt = today_iso
            meta_changed = True

        if disc_px <= 0:
            if not sym_events.empty:
                sorted_ev = sym_events.sort_values(by=["Date"], ascending=[True])
                px_candidates = [_safe_float(v, 0.0) for v in sorted_ev["LTP"].tolist() if _safe_float(v, 0.0) > 0]
                if px_candidates:
                    disc_px = round(px_candidates[0], 2)
            if disc_px <= 0 and live_ltp > 0:
                disc_px = round(live_ltp, 2)
            if disc_px > 0:
                meta_changed = True

        resolved_ltp = live_ltp
        if resolved_ltp <= 0 and not sym_events.empty:
            sorted_latest = sym_events.sort_values(by=["Date"], ascending=[False])
            px_latest = [_safe_float(v, 0.0) for v in sorted_latest["LTP"].tolist() if _safe_float(v, 0.0) > 0]
            if px_latest:
                resolved_ltp = round(px_latest[0], 2)
        if resolved_ltp <= 0:
            resolved_ltp = prev_ltp if prev_ltp > 0 else disc_px

        if abs(resolved_ltp - prev_ltp) >= 0.01 and resolved_ltp > 0:
            meta_changed = True

        meta_map[sym] = {
            "Discovered_Price": round(disc_px, 2),
            "Discovered_Date": disc_dt,
            "Primary_Screener": prim_scr,
            "Latest_LTP": round(resolved_ltp, 2),
            "Updated_At": now_str if (meta_changed or force_sheet_sync) else str(existing.get("Updated_At", now_str)),
        }

    st.session_state["watchlist_meta"] = meta_map
    save_json_store(WATCHLIST_META_FILE, meta_map)
    if force_sheet_sync or meta_changed:
        save_watchlist_synced(symbols, meta_map)
    return meta_map


def _compute_screener_mandate_plan(
    rank: int | None,
    screener_label: str,
    entry_price: float,
    sheet_sl: float = 0.0,
    atr_14: float = 0.0,
    sma_20: float = 0.0,
    ema_20: float = 0.0,
) -> dict:
    entry = float(entry_price or 0.0)
    if entry <= 0:
        return {
            "screener": screener_label, "entry": 0.0, "sl": 0.0, "risk_pct": 0.0,
            "target": 0.0, "shares": 0, "cap_req": 0.0, "max_loss": 0.0, "gain_2r": 0.0,
        }

    net_risk_budget = 450.0
    buffer_rs = 50.0

    if sheet_sl > 0 and sheet_sl < entry:
        raw_sl = sheet_sl
    elif atr_14 > 0:
        raw_sl = entry - ((1.0 if rank == 2 else 1.25) * atr_14)
    else:
        raw_sl = entry * (1.0 - (0.0125 if rank == 2 else 0.0200))

    raw_risk_pct = (entry - raw_sl) / entry

    if rank == 2:
        clamped_pct = min(max(raw_risk_pct, 0.0100), 0.0150)
        sl = round(entry * (1.0 - clamped_pct), 2)
        target = round(entry * 1.0240, 2)
    elif rank == 8:
        clamped_pct = min(max(raw_risk_pct, 0.0070), 0.0450)
        sl = round(entry * (1.0 - clamped_pct), 2)
        rps = max(entry - sl, 0.01)
        magnet_20dma = sma_20 if sma_20 > entry else (ema_20 if ema_20 > entry else 0.0)
        target = round(max(entry + (2.0 * rps), magnet_20dma), 2)
    else:
        clamped_pct = min(max(raw_risk_pct, 0.0070), 0.0450)
        sl = round(entry * (1.0 - clamped_pct), 2)
        rps = max(entry - sl, 0.01)
        target = round(max(entry + (2.0 * rps), entry * 1.0240), 2)

    risk_per_share = max(entry - sl, 0.01)
    shares = int(math.floor(net_risk_budget / risk_per_share))
    return {
        "screener": screener_label,
        "entry": round(entry, 2),
        "sl": sl,
        "risk_pct": round(((entry - sl) / entry) * 100.0, 2),
        "target": target,
        "shares": shares,
        "cap_req": round(shares * entry, 2),
        "max_loss": round((shares * risk_per_share + buffer_rs) if shares > 0 else 0.0, 2),
        "gain_2r": round(shares * max(target - entry, 0.0), 2),
    }


def _render_tv_stock_chip(
    sym: str,
    is_confluence: bool = False,
    is_watchlist: bool = False,
    badge_suffix: str = "",
    tooltip: str = "",
) -> str:
    clean_sym = str(sym or "").strip().upper()
    sanitized_tv = clean_sym.replace("-", "_").replace("&", "_")
    tv_url = f"https://www.tradingview.com/chart/{TRADINGVIEW_LAYOUT_ID}/?symbol=NSE:{sanitized_tv}&interval=D"
    cls_list = ["hnr-stock-chip"]
    if is_confluence:
        cls_list.append("hnr-stock-chip-conf")
    if is_watchlist:
        cls_list.append("hnr-stock-chip-wl")
    title_attr = f' title="{html.escape(tooltip, quote=True)}"' if tooltip else ""
    suffix_html = (
        f" <span style='font-size:0.66rem;opacity:0.88;'>{html.escape(badge_suffix)}</span>"
        if badge_suffix
        else ""
    )
    chk_cls = "hnr-wl-round-btn is-checked" if is_watchlist else "hnr-wl-round-btn"
    chk_glyph = "\u25cf" if is_watchlist else "\u25cb"
    chk_title = "Remove from Watchlist" if is_watchlist else "Add to Watchlist"
    wl_hash = f"#wl:{html.escape(clean_sym, quote=True)}"

    return (
        f'<span class="{" ".join(cls_list)}"{title_attr}>'
        f'<a class="hnr-stock-chip-link" href="{html.escape(tv_url, quote=True)}" '
        f'target="_blank" rel="noopener noreferrer">{html.escape(clean_sym)}{suffix_html}</a>'
        f'<a class="{chk_cls}" href="{wl_hash}" title="{chk_title}">{chk_glyph}</a>'
        f"</span>"
    )


def _build_unified_events(
    sig_df: pd.DataFrame, live_df: pd.DataFrame, inst_df: pd.DataFrame
) -> pd.DataFrame:
    rows: list[dict] = []

    if sig_df is not None and not sig_df.empty:
        for _, r in sig_df.iterrows():
            sym = str(r.get("Symbol", "")).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            cat = str(r.get("Strategy", "")).strip() or "Uncategorized"
            if sym and dt:
                rows.append({
                    "Date": dt, "Symbol": sym, "Source": "Signals", "Category": cat,
                    "Action": str(r.get("Action", "")).strip(),
                    "LTP": _safe_float(r.get("LTP", 0.0)),
                    "SL": _safe_float(r.get("SL", 0.0)),
                    "Rank": _map_signal_to_power_rank("Signals", cat),
                })

    if live_df is not None and not live_df.empty and "Symbol" in live_df.columns:
        for _, r in live_df.iterrows():
            sym = _extract_symbol_from_link(r.get("Symbol", "")).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            cat = str(r.get("Category", "")).strip() or "Live"
            if sym and dt:
                rows.append({
                    "Date": dt, "Symbol": sym, "Source": "Live Stream", "Category": f"Live: {cat}",
                    "Action": str(r.get("Action", cat)).strip(),
                    "LTP": _safe_float(r.get("Close", r.get("LTP", r.get("Price", 0.0))), 0.0),
                    "SL": _safe_float(r.get("SL", r.get("Stop Loss", r.get("Stop_Loss", 0.0))), 0.0),
                    "Rank": _map_signal_to_power_rank("Live Stream", cat),
                })

    if inst_df is not None and not inst_df.empty:
        for _, r in inst_df.iterrows():
            sym = str(r.get("_Clean_Symbol", _extract_symbol_from_link(r.get("Symbol", "")))).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            tier = str(r.get("Tier", "")).strip()
            if tier.upper() == "T6":
                continue
            cat = f"Institutional ({tier})" if tier else "Institutional Swing"
            if sym and dt:
                rows.append({
                    "Date": dt, "Symbol": sym, "Source": "Institutional Swing", "Category": cat,
                    "Action": str(r.get("Legends Action Plan", r.get("Action", ""))).strip(),
                    "LTP": _safe_float(r.get("LTP", 0.0)),
                    "SL": _safe_float(r.get("SL", r.get("Stop Loss", r.get("Stop_Loss", 0.0))), 0.0),
                    "Rank": _map_signal_to_power_rank("Institutional Swing", cat),
                })

    if not rows:
        return pd.DataFrame(columns=["Date", "Symbol", "Source", "Category", "Action", "LTP", "SL", "Rank"])
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------
# Session State & Data Load
# ------------------------------------------------------------------------------
if "watchlist_meta" not in st.session_state:
    st.session_state.watchlist_meta = load_json_store(WATCHLIST_META_FILE, {})
if "watchlist" not in st.session_state:
    st.session_state.watchlist = load_watchlist_synced()
if "notes" not in st.session_state:
    st.session_state.notes = load_notes_synced()
if "editing_note_for" not in st.session_state:
    st.session_state.editing_note_for = None
if "wl_editing_note_for" not in st.session_state:
    st.session_state.wl_editing_note_for = None
if "selected_note_viewer_sym" not in st.session_state:
    st.session_state.selected_note_viewer_sym = None
if "wl_force_sync_flag" not in st.session_state:
    st.session_state.wl_force_sync_flag = False

df_all = load_signals()
df_live_all, live_stream_err = load_live_stream()
df_inst_all, inst_sheet_err = load_sector_quant()
unified_df = _build_unified_events(df_all, df_live_all, df_inst_all)


st.text_input(
    "hnr_wl_bridge",
    value="",
    key="hnr_wl_bridge_input",
    label_visibility="collapsed",
    on_change=_handle_wl_bridge_change,
)

st.components.v1.html(
    """
    <script>
    (function() {
      const parentWin = window.parent;
      const parentDoc = parentWin.document;
      if (!parentDoc) return;

      function pushBridgePayload(payload) {
        const inp = parentDoc.querySelector('input[aria-label="hnr_wl_bridge"]');
        if (!inp) return;
        const setter = Object.getOwnPropertyDescriptor(parentWin.HTMLInputElement.prototype, "value").set;
        setter.call(inp, payload);
        inp.dispatchEvent(new Event("input", { bubbles: true }));
        inp.dispatchEvent(new KeyboardEvent("keydown", {
          key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true
        }));
      }

      if (!parentWin.__hnrWlBridgeInstalled) {
        parentWin.__hnrWlBridgeInstalled = true;
        parentDoc.addEventListener("click", function(e) {
          const link = e.target && e.target.closest ? e.target.closest('a.hnr-wl-round-btn[href^="#wl:"]') : null;
          if (!link) return;
          e.preventDefault();
          e.stopPropagation();
          const sym = (link.getAttribute("href") || "").slice(4).trim().toUpperCase();
          if (!sym) return;
          const willCheck = !link.classList.contains("is-checked");
          parentDoc.querySelectorAll('a.hnr-wl-round-btn[href="#wl:' + sym + '"]').forEach(function(el) {
            el.classList.toggle("is-checked", willCheck);
            el.textContent = willCheck ? "\u25cf" : "\u25cb";
            const chip = el.closest(".hnr-stock-chip");
            if (chip) chip.classList.toggle("hnr-stock-chip-wl", willCheck);
          });
          pushBridgePayload("TOGGLE|" + sym + "|" + Date.now());
        }, true);
      }

      if (!parentWin.__hnrWlCardActionsInstalled) {
        parentWin.__hnrWlCardActionsInstalled = true;
        parentDoc.addEventListener("click", function(e) {
          const btn = e.target && e.target.closest ? e.target.closest('a.wl-hdr-btn[href^="#wlnote:"], a.wl-hdr-btn[href^="#wldel:"]') : null;
          if (!btn) return;
          e.preventDefault();
          e.stopPropagation();
          const href = btn.getAttribute("href") || "";
          if (href.startsWith("#wlnote:")) {
            const sym = href.slice(8).trim().toUpperCase();
            if (sym) pushBridgePayload("NOTE|" + sym + "|" + Date.now());
          } else if (href.startsWith("#wldel:")) {
            const sym = href.slice(7).trim().toUpperCase();
            if (sym) pushBridgePayload("DEL|" + sym + "|" + Date.now());
          }
        }, true);
      }

      function bindTabs() {
        const tabs = parentDoc.querySelectorAll('button[role="tab"]');
        if (!tabs || !tabs.length) return;
        tabs.forEach((btn, idx) => {
          if (!btn.__hnrTabBound) {
            btn.__hnrTabBound = true;
            btn.addEventListener("click", () => {
              try { parentWin.sessionStorage.setItem("hnr_active_tab_idx_mob", String(idx)); } catch (e) {}
            }, { passive: true });
          }
        });
        let savedIdx = null;
        try { savedIdx = parentWin.sessionStorage.getItem("hnr_active_tab_idx_mob"); } catch (e) {}
        if (savedIdx !== null) {
          const targetIdx = parseInt(savedIdx, 10);
          if (!isNaN(targetIdx) && targetIdx >= 0 && targetIdx < tabs.length) {
            const targetBtn = tabs[targetIdx];
            if (targetBtn && targetBtn.getAttribute("aria-selected") !== "true") targetBtn.click();
          }
        }
      }
      bindTabs();
      setTimeout(bindTabs, 120);
      setTimeout(bindTabs, 400);
    })();
    </script>
    """,
    height=0,
)

today_iso_str = datetime.now().strftime("%Y-%m-%d")
today_date_obj = datetime.now().date()

(
    tab_dashboard,
    tab_live_stream,
    tab_signals,
    tab_institutional,
    tab_watchlist,
    tab_notes,
) = st.tabs([
    "Dashboard",
    f"Live ({len(df_live_all)})",
    f"Signals ({len(df_all)})",
    f"Inst ({len(df_inst_all)})",
    f"Watchlist ({len(st.session_state.watchlist)})",
    f"Notes ({len(st.session_state.notes)})",
])

# ==============================================================================
# TAB 1: DASHBOARD (INSTITUTIONAL MOBILE COMMAND VIEW)
# ==============================================================================
with tab_dashboard:
    available_summary_dates = sorted(
        {d for d in unified_df["Date"].dropna().unique().tolist() if str(d).strip()} | {today_iso_str},
        reverse=True,
    )
    default_sum_idx = available_summary_dates.index(today_iso_str) if today_iso_str in available_summary_dates else 0

    _cur_dt = st.session_state.get("mob_summary_date_combo", available_summary_dates[default_sum_idx])
    _cur_rl = st.session_state.get("mob_summary_relay_lookback", 10)
    with st.expander(f"Date: {_cur_dt}  |  Relay: {_cur_rl}D", expanded=False):
        d_col1, d_col2 = st.columns([1.6, 1.0], gap="small")
        with d_col1:
            selected_summary_date = st.selectbox(
                "Session Date", options=available_summary_dates, index=default_sum_idx,
                label_visibility="collapsed", key="mob_summary_date_combo",
            )
        with d_col2:
            relay_lookback_days = st.selectbox(
                "Relay Lookback", options=[5, 10, 15, 20, 30], index=1,
                format_func=lambda x: f"Relay: {x}D", label_visibility="collapsed", key="mob_summary_relay_lookback",
            )

    day_unified = (
        unified_df[unified_df["Date"] == selected_summary_date].copy()
        if not unified_df.empty
        else pd.DataFrame(columns=unified_df.columns)
    )
    all_prior_dates = sorted(
        unified_df.loc[unified_df["Date"] < selected_summary_date, "Date"].dropna().unique().tolist(),
        reverse=True,
    ) if not unified_df.empty else []
    active_prior_dates = set(all_prior_dates[: int(relay_lookback_days)])
    prior_unified = (
        unified_df[unified_df["Date"].isin(active_prior_dates)].copy()
        if not unified_df.empty and active_prior_dates
        else pd.DataFrame(columns=unified_df.columns)
    )

    wl_set_upper = {str(s).strip().upper() for s in st.session_state.watchlist}
    sym_today_ranks: dict[str, list[int]] = {}
    sym_today_cats: dict[str, list[str]] = {}
    for sym, grp in day_unified.groupby("Symbol"):
        rks = sorted({int(r) for r in grp["Rank"].dropna().tolist()})
        if rks:
            sym_today_ranks[sym] = rks
        sym_today_cats[sym] = sorted(grp["Category"].unique().tolist())

    multi_screener_syms = {s for s, rks in sym_today_ranks.items() if len(rks) >= 2}

    confluence_records: list[dict] = []
    for sym, rks in sym_today_ranks.items():
        if len(rks) < 2:
            continue
        confs = sorted([RANK_META_BY_NUM[r]["confidence"] for r in rks], reverse=True)
        confluence_records.append({
            "sym": sym, "ranks": rks, "count": len(rks),
            "combined_edge": min(99, confs[0] + 2 * (len(confs) - 1)), "best_rank": min(rks),
        })
    confluence_records.sort(key=lambda x: (x["combined_edge"], x["count"], -x["best_rank"], x["sym"]), reverse=True)

    relay_records: list[dict] = []
    for sym, today_rks in sym_today_ranks.items():
        p_grp = prior_unified[prior_unified["Symbol"] == sym]
        if p_grp.empty:
            continue
        p_grp_valid = p_grp.dropna(subset=["Rank"]).copy()
        if p_grp_valid.empty:
            continue
        p_grp_valid["Stage"] = p_grp_valid["Rank"].apply(lambda r: RANK_META_BY_NUM[int(r)]["stage"])
        p_grp_valid = p_grp_valid.sort_values(by=["Stage", "Date"], ascending=[True, False])
        best_prior_row = p_grp_valid.iloc[0]
        prior_rank = int(best_prior_row["Rank"])
        prior_date = str(best_prior_row["Date"])
        prior_stage = int(best_prior_row["Stage"])
        best_today_rank = min(today_rks)
        today_stage = RANK_META_BY_NUM[best_today_rank]["stage"]
        try:
            d_gap = (datetime.strptime(selected_summary_date, "%Y-%m-%d").date() - datetime.strptime(prior_date, "%Y-%m-%d").date()).days
        except Exception:
            d_gap = 1
        if today_stage > prior_stage:
            relay_type, priority_key = f"S{prior_stage}\u2192S{today_stage}", 3
        elif best_today_rank < prior_rank:
            relay_type, priority_key = f"#{prior_rank}\u2192#{best_today_rank}", 2
        else:
            relay_type, priority_key = "HOLD", 1
        relay_records.append({
            "sym": sym, "prior_rank": prior_rank, "prior_date": prior_date,
            "today_rank": best_today_rank, "days_gap": max(1, d_gap),
            "relay_type": relay_type, "priority": priority_key,
            "today_conf": RANK_META_BY_NUM[best_today_rank]["confidence"],
        })
    relay_records.sort(key=lambda x: (x["priority"], x["today_conf"], -x["days_gap"], x["sym"]), reverse=True)

    # Pre-compute per-category active stocks & counts for lean KPI bar and cards
    rank_to_syms: dict[int, list[tuple[str, str]]] = {}
    kpi_cat_items: list[str] = []
    for item in DEFINITIVE_POWER_RANKING:
        rk = item["rank"]
        matching_syms: list[tuple[str, str]] = []
        if rk == 2 and not df_inst_all.empty:
            inst_day = df_inst_all[df_inst_all["Date"] == selected_summary_date].copy()
            for _, ir in inst_day.iterrows():
                s_clean = str(ir.get("_Clean_Symbol", "")).strip().upper()
                t_lbl = str(ir.get("Tier", "")).strip().upper()
                if s_clean and t_lbl != "T6":
                    matching_syms.append((s_clean, t_lbl))
        else:
            for s_clean in sorted(day_unified[day_unified["Rank"] == rk]["Symbol"].unique().tolist()):
                matching_syms.append((s_clean, ""))

        seen_s = set()
        dedup_syms = []
        for s_clean, suffix in matching_syms:
            if s_clean not in seen_s:
                seen_s.add(s_clean)
                dedup_syms.append((s_clean, suffix))
        dedup_syms.sort(key=lambda pair: (0 if pair[0] in multi_screener_syms else 1, pair[1] or "ZZ", pair[0]))
        rank_to_syms[rk] = dedup_syms

        short_cat = item["compact_label"].split(" ", 1)[-1]
        cnt = len(dedup_syms)
        val_cls = "hnr-kpi-cat-val" if cnt > 0 else "hnr-kpi-cat-val-zero"
        kpi_cat_items.append(
            f"<span class='hnr-kpi-cat'><span class='hnr-kpi-cat-lbl'>{html.escape(short_cat)}:</span>"
            f"<span class='{val_cls}'>{cnt}</span></span>"
        )

    # Lean Dark Institutional Category Count Bar
    st.markdown(
        f"""
        <div class="hnr-kpi-bar-lean">
          <span class="hnr-kpi-cat"><span class="hnr-kpi-cat-lbl">TOTAL:</span><span class="hnr-kpi-green">{len(sym_today_ranks)}</span></span>
          <span class="hnr-kpi-cat"><span class="hnr-kpi-cat-lbl">CONF:</span><span class="hnr-kpi-gold">{len(confluence_records)}</span></span>
          <span class="hnr-kpi-cat"><span class="hnr-kpi-cat-lbl">RELAYS:</span><span class="hnr-kpi-num">{len(relay_records)}</span></span>
          <span style="color:#475569;">|</span>
          {''.join(kpi_cat_items)}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # SECTION 1: SAME-DAY CONFLUENCE (Institutional Gold Cards)
    st.markdown(
        f"<div class='inst-sec-hdr'><span>Same-Day Confluence ({len(confluence_records)})</span>"
        f"<span class='inst-sec-sub'>2+ Screeners | Tap \u25cb/\u25cf for WL</span></div>",
        unsafe_allow_html=True,
    )
    if confluence_records:
        conf_cards_html = []
        for rec in confluence_records:
            chip = _render_tv_stock_chip(rec["sym"], is_confluence=True, is_watchlist=(rec["sym"] in wl_set_upper))
            tags_html = "".join(
                f"<span class='hnr-mini-tag {RANK_META_BY_NUM[r]['tag_cls']}'>{html.escape(RANK_META_BY_NUM[r]['compact_label'])}</span>"
                for r in rec["ranks"]
            )
            conf_cards_html.append(
                f"<div class='inst-card inst-card-gold'>"
                f"<div class='inst-card-top'>"
                f"<div>{chip}</div>"
                f"<span class='hnr-rank-badge hnr-t1-badge'>{rec['combined_edge']}% ({rec['count']}x)</span>"
                f"</div>"
                f"<div class='inst-chip-wrap'>{tags_html}</div>"
                f"</div>"
            )
        st.markdown("".join(conf_cards_html), unsafe_allow_html=True)
    else:
        st.markdown("<div style='padding:0.2rem 0.1rem;color:#64748b;font-size:0.74rem;'>No stock triggered in 2+ distinct screeners on this date.</div>", unsafe_allow_html=True)

    # SECTION 2: 9 INSTITUTIONAL SCREENERS (Watchlist-style Portrait Cards)
    st.markdown(
        f"<div class='inst-sec-hdr'><span>9 Institutional Screeners</span>"
        f"<span class='inst-sec-sub'>Gold = 2+ | Tap Symbol for TV</span></div>",
        unsafe_allow_html=True,
    )
    rank_cards_html = []
    for item in DEFINITIVE_POWER_RANKING:
        rk = item["rank"]
        dedup_syms = rank_to_syms.get(rk, [])
        tier_card_cls = "inst-card-t1" if rk <= 4 else ("inst-card-t2" if rk <= 7 else "inst-card-t3")
        short_name = item["compact_label"].split(" ", 1)[-1]
        chips_html = (
            "".join(
                _render_tv_stock_chip(
                    s_clean, is_confluence=(s_clean in multi_screener_syms),
                    is_watchlist=(s_clean in wl_set_upper), badge_suffix=suffix,
                )
                for s_clean, suffix in dedup_syms
            )
            if dedup_syms
            else "<span style='color:#94a3b8;font-size:0.7rem;font-style:italic;'>No active signals</span>"
        )
        rank_cards_html.append(
            f"<div class='inst-card {tier_card_cls}'>"
            f"<div class='inst-card-top'>"
            f"<div class='inst-card-title'>"
            f"<span class='hnr-rank-badge {item['tier_cls']}'>#{rk}</span>"
            f"<span>{html.escape(short_name)}</span>"
            f"<span class='hnr-conf-pill'>{item['confidence']}%</span>"
            f"</div>"
            f"<div class='inst-card-meta'>{html.escape(item['stage_name'])} ({len(dedup_syms)})</div>"
            f"</div>"
            f"<div class='inst-chip-wrap'>{chips_html}</div>"
            f"</div>"
        )
    st.markdown("".join(rank_cards_html), unsafe_allow_html=True)

    # SECTION 3: MULTI-DAY RELAYS (Compact Institutional Cards)
    st.markdown(
        f"<div class='inst-sec-hdr'><span>Multi-Day Relays ({len(relay_records)})</span>"
        f"<span class='inst-sec-sub'>Prior {relay_lookback_days}D Window</span></div>",
        unsafe_allow_html=True,
    )
    if relay_records:
        relay_cards_html = []
        for r_item in relay_records:
            p_meta = RANK_META_BY_NUM[r_item["prior_rank"]]
            t_meta = RANK_META_BY_NUM[r_item["today_rank"]]
            chip = _render_tv_stock_chip(
                r_item["sym"], is_confluence=(r_item["sym"] in multi_screener_syms),
                is_watchlist=(r_item["sym"] in wl_set_upper),
            )
            badge_cls = "hnr-t1-badge" if r_item["priority"] >= 2 else "hnr-t2-badge"
            flow_html = (
                f"<span class='hnr-mini-tag {p_meta['tag_cls']}'>{html.escape(p_meta['compact_label'])}</span>"
                f"<span style='color:#64748b;font-size:0.65rem;'>({r_item['prior_date'][5:]})</span>"
                f"<span class='hnr-relay-arrow'>\u2192</span>"
                f"<span class='hnr-mini-tag {t_meta['tag_cls']}'>{html.escape(t_meta['compact_label'])}</span>"
            )
            relay_cards_html.append(
                f"<div class='inst-card inst-card-t2'>"
                f"<div class='inst-card-top'>"
                f"<div>{chip}</div>"
                f"<span class='hnr-rank-badge {badge_cls}'>{html.escape(r_item['relay_type'])}</span>"
                f"</div>"
                f"<div class='hnr-relay-flow'>{flow_html}</div>"
                f"</div>"
            )
        st.markdown("".join(relay_cards_html), unsafe_allow_html=True)
    else:
        st.markdown(f"<div style='padding:0.2rem 0.1rem;color:#64748b;font-size:0.74rem;'>No multi-day stage relays in prior {relay_lookback_days} sessions.</div>", unsafe_allow_html=True)

# ==============================================================================
# TAB 2: LIVE STREAM
# ==============================================================================
with tab_live_stream:
    if live_stream_err:
        st.warning(live_stream_err)
    elif df_live_all.empty:
        st.info("No records found in the 'Signals' worksheet.")
    else:
        live_dates = sorted(df_live_all["Date"].replace("", pd.NA).dropna().unique(), reverse=True)
        live_categories = sorted(df_live_all["Category"].replace("", pd.NA).dropna().unique())
        date_options = (live_dates + ["All Dates"]) if today_iso_str in live_dates else ([today_iso_str] + live_dates + ["All Dates"])
        default_live_date_idx = date_options.index(today_iso_str) if today_iso_str in date_options else 0
        default_macd_cats = [c for c in live_categories if str(c).strip().upper() == "MACD"] or [c for c in live_categories if "macd" in str(c).lower()]

        _cur_live_dt = st.session_state.get("mob_live_stream_date_filter", date_options[default_live_date_idx])
        _cur_live_cats = st.session_state.get("mob_live_stream_category_filter", default_macd_cats)
        with st.expander(f"Filters  |  Date: {_cur_live_dt}  |  Cats: {len(_cur_live_cats)}", expanded=False):
            lf1, lf2 = st.columns([1.8, 1.0], gap="small")
            with lf1:
                selected_live_date = st.selectbox(
                    "Date", options=date_options, index=default_live_date_idx,
                    label_visibility="collapsed", key="mob_live_stream_date_filter",
                )
            with lf2:
                if st.button("Sync", use_container_width=True, key="mob_btn_refresh_live_stream"):
                    st.cache_data.clear()
                    st.session_state.watchlist = load_watchlist_synced()
                    st.session_state.notes = load_notes_synced()
                    st.rerun()

            selected_live_categories = st.multiselect(
                "Category", options=live_categories, default=default_macd_cats,
                label_visibility="collapsed", placeholder="Select Categories...", key="mob_live_stream_category_filter",
            )

        df_live_view = df_live_all.copy()
        if selected_live_date != "All Dates":
            df_live_view = df_live_view[df_live_view["Date"] == selected_live_date]
        df_live_view = df_live_view[df_live_view["Category"].isin(selected_live_categories)] if selected_live_categories else df_live_view.iloc[0:0]

        sort_cols = [c for c in ["Date", "Time", "Timestamp"] if c in df_live_view.columns]
        if sort_cols and not df_live_view.empty:
            df_live_view = df_live_view.sort_values(by=sort_cols, ascending=[False] * len(sort_cols))

        live_sym_names = df_live_view["Symbol"].apply(_extract_symbol_from_link) if "Symbol" in df_live_view.columns and not df_live_view.empty else pd.Series([], dtype=str)

        if df_live_view.empty:
            st.info(f"No live stream signals match Date **{selected_live_date}** and selected categories.")
        else:
            preferred = ["Category", "Day_Hits", "Total_Hits", "Time", "Timestamp", "Action", "LTP", "Close", "Price", "Pivot", "Breakout", "SL", "Stop Loss", "Risk_Pct", "Vol", "Volume", "Vol_Ratio", "Vol_Ratio_20D", "RVOL", "RSI", "RSI_14", "Turnover", "MCap"]
            lead_cols = [c for c in ["Symbol", "Date"] if c in df_live_view.columns]
            mid_cols = [c for c in preferred if c in df_live_view.columns and c not in lead_cols]
            tail_cols = [c for c in df_live_view.columns if c not in lead_cols and c not in mid_cols]
            display_live_df = df_live_view[lead_cols + mid_cols + tail_cols].copy()
            display_live_df["Watchlist"] = live_sym_names.isin({str(s).strip().upper() for s in st.session_state.watchlist}).values
            display_live_df["Note"] = live_sym_names.apply(lambda s: bool(str(st.session_state.notes.get(s, "")).strip())).values

            live_col_config = {
                "Symbol": st.column_config.LinkColumn("Symbol", display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*"),
                "Day_Hits": st.column_config.NumberColumn("Day", format="%d"),
                "Total_Hits": st.column_config.NumberColumn("Tot", format="%d"),
                "Watchlist": st.column_config.CheckboxColumn("WL"),
                "Note": st.column_config.CheckboxColumn("Note"),
            }
            for col in display_live_df.columns:
                cl = col.lower()
                if col in {"Symbol", "Day_Hits", "Total_Hits", "Watchlist", "Note"}:
                    continue
                elif any(k in cl for k in ["ltp", "price", "close", "pivot", "breakout", "sl", "stop"]) and "pct" not in cl and "%" not in cl:
                    live_col_config[col] = st.column_config.NumberColumn(col, format="\u20b9%.2f")
                elif "turnover" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(col, format="\u20b9%.1f Cr")
                elif "mcap" in cl or "market cap" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(col, format="\u20b9%,.0f Cr")
                elif any(k in cl for k in ["pct", "%", "change", "dist"]):
                    live_col_config[col] = st.column_config.NumberColumn(col, format="%.2f%%")
                elif any(k in cl for k in ["rvol", "ratio", "mult"]):
                    live_col_config[col] = st.column_config.NumberColumn(col, format="%.2fx")
                elif "rsi" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(col, format="%.1f")
                elif "vol" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(col, format="%,.0f")

            edited_live_df = st.data_editor(
                display_live_df, column_config=live_col_config,
                disabled=[c for c in display_live_df.columns if c not in {"Watchlist", "Note"}],
                hide_index=True, use_container_width=True, height=440, key="mob_live_stream_data_editor",
            )

            updated_live_wl = [str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]
            live_wl_changed = False
            for _, erow in edited_live_df.iterrows():
                sym = _extract_symbol_from_link(erow.get("Symbol", ""))
                if not sym:
                    continue
                if bool(erow.get("Watchlist", False)) and sym not in updated_live_wl:
                    updated_live_wl.append(sym)
                    live_wl_changed = True
                elif not bool(erow.get("Watchlist", False)) and sym in updated_live_wl:
                    updated_live_wl = [s for s in updated_live_wl if s != sym]
                    live_wl_changed = True
            if live_wl_changed:
                st.session_state.watchlist = list(dict.fromkeys(updated_live_wl))
                save_watchlist_synced(st.session_state.watchlist)
                st.rerun()

# ==============================================================================
# TAB 3: SIGNALS
# ==============================================================================
with tab_signals:
    if not df_all.empty:
        unique_dates = sorted(df_all["Date"].replace("", pd.NA).dropna().unique(), reverse=True)
        available_strats = [s for s in dict.fromkeys(ALL_STRATEGIES + sorted(df_all["Strategy"].unique())) if s not in REMOVED_STRATEGIES]
        saved_unchecked_strats = load_unchecked_prefs("off_strats", "unchecked_strategies")
        for strat in available_strats:
            if f"mob_chk_strat_{strat}" not in st.session_state:
                st.session_state[f"mob_chk_strat_{strat}"] = strat not in saved_unchecked_strats

        readiness_options = ["Ready", "Wait"]
        saved_unchecked_acts = load_unchecked_prefs("off_acts", "unchecked_actions")
        for r_opt in readiness_options:
            if f"mob_chk_readiness_{r_opt}" not in st.session_state:
                st.session_state[f"mob_chk_readiness_{r_opt}"] = r_opt not in saved_unchecked_acts

        _cur_sig_period = st.session_state.get("mob_sig_date_period", "Latest Session")
        _cur_sig_strats_cnt = sum(1 for s in available_strats if st.session_state.get(f"mob_chk_strat_{s}", True))
        _cur_sig_r2 = float(st.session_state.get("mob_sig_min_r2", 0.0))
        with st.expander(f"Filters  |  {_cur_sig_period}  |  Strats: {_cur_sig_strats_cnt}/{len(available_strats)}  |  R\u00b2 >= {_cur_sig_r2:.2f}", expanded=False):
            st.markdown('<div class="sig-compact-row">', unsafe_allow_html=True)
            sr1, sr2, sr3 = st.columns([1.3, 1.3, 0.85], gap="small")
            with sr1:
                date_period = st.selectbox("Date Period", options=["Latest Session", "All Dates", "Custom Date"], index=0, label_visibility="collapsed", key="mob_sig_date_period")
            selected_strategies = [s for s in available_strats if st.session_state.get(f"mob_chk_strat_{s}", True)]
            with sr2:
                with st.popover(f"Strats ({len(selected_strategies)}/{len(available_strats)})", use_container_width=True):
                    for strat in available_strats:
                        st.checkbox(strat, key=f"mob_chk_strat_{strat}", on_change=persist_checkbox_group, args=("strat", available_strats, "mob_chk_strat_"))
            selected_strategies = [s for s in available_strats if st.session_state.get(f"mob_chk_strat_{s}", True)]
            with sr3:
                if st.button("Sync", use_container_width=True, key="mob_btn_sig_refresh"):
                    st.cache_data.clear()
                    st.session_state.watchlist = load_watchlist_synced()
                    st.session_state.notes = load_notes_synced()
                    st.rerun()

            sr4, sr5, sr6, sr7 = st.columns([0.85, 0.85, 1.15, 1.45], gap="small")
            with sr4:
                st.checkbox("Ready", key="mob_chk_readiness_Ready", on_change=persist_checkbox_group, args=("act", readiness_options, "mob_chk_readiness_"))
            with sr5:
                st.checkbox("Wait", key="mob_chk_readiness_Wait", on_change=persist_checkbox_group, args=("act", readiness_options, "mob_chk_readiness_"))
            selected_readiness = [r_opt for r_opt in readiness_options if st.session_state.get(f"mob_chk_readiness_{r_opt}", True)]
            with sr6:
                watchlist_only = st.checkbox(f"WL ({len(st.session_state.watchlist)})", value=False, key="mob_sig_wl_only")
            with sr7:
                min_r2 = st.slider("Min R\u00b2", 0.0, 1.0, 0.0, 0.05, label_visibility="collapsed", key="mob_sig_min_r2")
            st.markdown("</div>", unsafe_allow_html=True)

        active_date_label = unique_dates[0] if unique_dates else ""
        if date_period == "Latest Session" and unique_dates:
            selected_dates = [unique_dates[0]]
        elif date_period == "Custom Date" and unique_dates:
            parsed_valid_dates = sorted({pd.to_datetime(d, errors="coerce").date() for d in unique_dates if pd.notna(pd.to_datetime(d, errors="coerce"))})
            min_d = parsed_valid_dates[0] if parsed_valid_dates else today_date_obj
            max_d = parsed_valid_dates[-1] if parsed_valid_dates else today_date_obj
            d1, d2 = st.columns(2, gap="small")
            from_dt = d1.date_input("From", value=max(min_d, max_d - timedelta(days=7)), min_value=min_d, max_value=max_d, key="mob_sig_custom_from")
            to_dt = d2.date_input("To", value=max_d, min_value=min_d, max_value=max_d, key="mob_sig_custom_to")
            start_b, end_b = (to_dt, from_dt) if from_dt > to_dt else (from_dt, to_dt)
            selected_dates = [d for d in unique_dates if pd.notna(pd.to_datetime(d, errors="coerce")) and start_b <= pd.to_datetime(d, errors="coerce").date() <= end_b]
            active_date_label = f"{start_b.strftime('%Y-%m-%d')} \u2192 {end_b.strftime('%Y-%m-%d')}"
        else:
            selected_dates = list(unique_dates)
            active_date_label = "All Dates" if date_period == "All Dates" else active_date_label
        st.caption(f"R\u00b2 \u2265 {min_r2:.2f} \u00b7 Active: {active_date_label}")
    else:
        st.info("No signals available.")
        selected_dates, selected_strategies, selected_readiness, watchlist_only, min_r2 = [], [], [], False, 0.0

    df_view = df_all.copy()
    wl_upper_set = {str(s).strip().upper() for s in st.session_state.watchlist}
    if not df_view.empty:
        if selected_dates:
            df_view = df_view[df_view["Date"].isin(selected_dates)]
        df_view = df_view[df_view["Strategy"].isin(selected_strategies)] if selected_strategies else df_view.iloc[0:0]
        if selected_readiness:
            df_view["_rb"] = df_view["Action"].apply(_classify_signal_readiness)
            df_view = df_view[df_view["_rb"].isin(selected_readiness)].drop(columns=["_rb"])
        else:
            df_view = df_view.iloc[0:0]
        df_view = df_view[df_view["R2"] >= min_r2]
        if watchlist_only:
            df_view = df_view[df_view["Symbol"].str.upper().isin(wl_upper_set)]

    if df_view.empty:
        st.info("No signals match the active filters.")
    else:
        table_df = df_view[SIGNALS_TABLE_COLUMNS].sort_values(by=["Date", "Hits", "R2"], ascending=[False, False, False]).copy()
        raw_symbols_order = [str(s).strip().upper() for s in table_df["Symbol"].tolist()]
        table_df["Symbol"] = [_build_tv_link(s) for s in raw_symbols_order]
        table_df["Watchlist"] = [s in wl_upper_set for s in raw_symbols_order]
        table_df["Note"] = [bool(str(st.session_state.notes.get(s, "")).strip()) for s in raw_symbols_order]

        mob_sig_cols = ["Symbol", "Watchlist", "Strategy", "Action", "LTP", "SL", "Risk_Pct", "R2", "RSI", "Date", "Hits", "Dist_Pct", "Turnover", "MCap", "Vol", "1W_Vol", "Note"]
        table_df = table_df[[c for c in mob_sig_cols if c in table_df.columns]]
        styled_table = style_signal_columns(table_df).format({
            "Vol": lambda v: _format_indian_number_str(str(int(round(_safe_float(v, 0.0))))),
            "1W_Vol": lambda v: _format_indian_number_str(str(int(round(_safe_float(v, 0.0))))),
        })

        edited_df = st.data_editor(
            styled_table,
            column_config={
                "Symbol": st.column_config.LinkColumn("Symbol", display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*"),
                "Watchlist": st.column_config.CheckboxColumn("WL"),
                "Hits": st.column_config.NumberColumn("Hits", format="%d"),
                "LTP": st.column_config.NumberColumn("LTP", format="\u20b9%.2f"),
                "SL": st.column_config.NumberColumn("SL", format="\u20b9%.2f"),
                "Risk_Pct": st.column_config.NumberColumn("Risk%", format="%.1f%%"),
                "Dist_Pct": st.column_config.NumberColumn("52WH%", format="%.1f%%"),
                "R2": st.column_config.NumberColumn("R\u00b2", format="%.2f"),
                "RSI": st.column_config.NumberColumn("RSI", format="%.0f"),
                "Turnover": st.column_config.NumberColumn("Turn", format="\u20b9%.1f Cr"),
                "MCap": st.column_config.NumberColumn("MCap", format="\u20b9%,.0f Cr"),
                "Vol": st.column_config.TextColumn("Vol"),
                "1W_Vol": st.column_config.TextColumn("1W Vol"),
                "Note": st.column_config.CheckboxColumn("Note"),
            },
            disabled=[c for c in table_df.columns if c not in {"Watchlist", "Note"}],
            hide_index=True, use_container_width=True, height=420, key="mob_signals_data_editor",
        )

        updated_wl = [str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]
        wl_changed = False
        for _, erow in edited_df.iterrows():
            sym = _extract_symbol_from_link(erow["Symbol"])
            if bool(erow["Watchlist"]) and sym not in updated_wl:
                updated_wl.append(sym)
                wl_changed = True
            elif not bool(erow["Watchlist"]) and sym in updated_wl:
                updated_wl = [s for s in updated_wl if s != sym]
                wl_changed = True
        if wl_changed:
            st.session_state.watchlist = list(dict.fromkeys(updated_wl))
            save_watchlist_synced(st.session_state.watchlist)
            st.rerun()

        view_syms = sorted({s for s in raw_symbols_order if s})
        default_sym = st.session_state.editing_note_for if st.session_state.editing_note_for in view_syms else (view_syms[0] if view_syms else "")
        c_combo, c_btn = st.columns([2.2, 1.0], gap="small")
        chosen_note_sym = c_combo.selectbox(
            "Note Symbol", options=view_syms,
            index=view_syms.index(default_sym) if default_sym in view_syms else 0,
            label_visibility="collapsed", key="mob_quick_note_sym",
        )
        if c_btn.button("Note", use_container_width=True, key="mob_btn_edit_note"):
            st.session_state.editing_note_for = chosen_note_sym

        if chosen_note_sym and (st.session_state.editing_note_for == chosen_note_sym or st.session_state.notes.get(chosen_note_sym)):
            with st.container(border=True):
                st.markdown(f"**Trade Note \u2014 {chosen_note_sym}**")
                draft_note = st.text_area(
                    f"Trade plan note for {chosen_note_sym}", value=st.session_state.notes.get(chosen_note_sym, ""),
                    height=180, label_visibility="collapsed", key=f"mob_inline_note_{chosen_note_sym}",
                )
                b_save, b_clear, b_close = st.columns(3, gap="small")
                if b_save.button("Save", type="primary", use_container_width=True, key=f"mob_save_note_{chosen_note_sym}"):
                    if draft_note.strip():
                        st.session_state.notes[chosen_note_sym] = draft_note.strip()
                    else:
                        st.session_state.notes.pop(chosen_note_sym, None)
                    save_notes_synced(st.session_state.notes)
                    st.rerun()
                if b_clear.button("Clear", use_container_width=True, key=f"mob_clear_note_{chosen_note_sym}"):
                    st.session_state.notes.pop(chosen_note_sym, None)
                    save_notes_synced(st.session_state.notes)
                    st.session_state.editing_note_for = None
                    st.rerun()
                if b_close.button("Close", use_container_width=True, key=f"mob_close_note_{chosen_note_sym}"):
                    st.session_state.editing_note_for = None
                    st.rerun()

# ==============================================================================
# TAB 4: INSTITUTIONAL SWING
# ==============================================================================
with tab_institutional:
    if inst_sheet_err:
        st.warning(inst_sheet_err)
    elif df_inst_all.empty:
        st.info(f"No records found in '{SECTOR_QUANT_TAB_NAME}'.")
    else:
        _cur_i_from = st.session_state.get("mob_inst_from", today_date_obj)
        _cur_i_to = st.session_state.get("mob_inst_to", today_date_obj)
        with st.expander(f"Filters  |  {_cur_i_from} to {_cur_i_to}", expanded=False):
            ic1, ic2 = st.columns(2, gap="small")
            inst_from_dt = ic1.date_input("From", value=today_date_obj, key="mob_inst_from")
            inst_to_dt = ic2.date_input("To", value=today_date_obj, key="mob_inst_to")

            ic3, ic4 = st.columns([2.2, 1.0], gap="small")
            with ic3:
                if "Tier" in df_inst_all.columns:
                    inst_tiers = sorted(df_inst_all["Tier"].astype(str).replace("", pd.NA).dropna().unique().tolist())
                    selected_inst_tiers = st.multiselect("Tier", options=inst_tiers, default=inst_tiers, label_visibility="collapsed", key="mob_inst_tier_filter")
                else:
                    selected_inst_tiers = []
            with ic4:
                if st.button("Sync", use_container_width=True, key="mob_btn_inst_sync"):
                    _fetch_sector_quant_df.clear()
                    st.rerun()

        start_i, end_i = (inst_to_dt, inst_from_dt) if inst_from_dt > inst_to_dt else (inst_from_dt, inst_to_dt)
        df_inst_view = df_inst_all.copy()
        df_inst_view["_dt_obj"] = pd.to_datetime(df_inst_view["Date"], errors="coerce").dt.date
        df_inst_view = df_inst_view[
            df_inst_view["_dt_obj"].isna() | ((df_inst_view["_dt_obj"] >= start_i) & (df_inst_view["_dt_obj"] <= end_i))
        ].drop(columns=["_dt_obj"])
        if "Tier" in df_inst_view.columns and selected_inst_tiers:
            df_inst_view = df_inst_view[df_inst_view["Tier"].astype(str).isin(selected_inst_tiers)]

        if df_inst_view.empty:
            st.info(f"No Institutional Swing rows between **{start_i.strftime('%Y-%m-%d')}** and **{end_i.strftime('%Y-%m-%d')}**.")
        else:
            lead_inst = [c for c in ["Symbol", "Tier", "Date"] if c in df_inst_view.columns]
            tail_inst = [c for c in df_inst_view.columns if c not in lead_inst and c != "_Clean_Symbol"]
            display_inst_df = df_inst_view[lead_inst + tail_inst].copy()
            clean_inst_syms = [str(s).strip().upper() for s in df_inst_view["_Clean_Symbol"].tolist()]
            wl_upper_set = {str(s).strip().upper() for s in st.session_state.watchlist}

            display_inst_df.insert(1, "Watchlist", [s in wl_upper_set for s in clean_inst_syms])
            display_inst_df["Note"] = [bool(str(st.session_state.notes.get(s, "")).strip()) for s in clean_inst_syms]

            inst_col_config = {
                "Symbol": st.column_config.LinkColumn("Symbol", display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*"),
                "Watchlist": st.column_config.CheckboxColumn("WL"),
                "Note": st.column_config.CheckboxColumn("Note"),
            }
            for col in display_inst_df.columns:
                cl = col.lower()
                if col in {"Symbol", "Watchlist", "Note", "Date", "Tier"}:
                    continue
                elif "mcap" in cl or "market cap" in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(col, format="\u20b9%,.0f Cr")
                elif any(k in cl for k in ["ltp", "sl", "tgt", "target", "entry", "price", "close"]) and "pct" not in cl and "%" not in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(col, format="\u20b9%.2f")
                elif "pct" in cl or "dist" in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(col, format="%.2f%%")
                elif "rsi" in cl or "score" in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(col, format="%.1f")
                elif "qty" in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(col, format="%d")

            edited_inst_df = st.data_editor(
                display_inst_df, column_config=inst_col_config,
                disabled=[c for c in display_inst_df.columns if c not in {"Watchlist", "Note"}],
                hide_index=True, use_container_width=True, height=440, key="mob_inst_swing_data_editor",
            )

            updated_inst_wl = [str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]
            inst_wl_changed = False
            for _, irow in edited_inst_df.iterrows():
                sym = _extract_symbol_from_link(irow.get("Symbol", ""))
                if not sym:
                    continue
                if bool(irow.get("Watchlist", False)) and sym not in updated_inst_wl:
                    updated_inst_wl.append(sym)
                    inst_wl_changed = True
                elif not bool(irow.get("Watchlist", False)) and sym in updated_inst_wl:
                    updated_inst_wl = [s for s in updated_inst_wl if s != sym]
                    inst_wl_changed = True
            if inst_wl_changed:
                st.session_state.watchlist = list(dict.fromkeys(updated_inst_wl))
                save_watchlist_synced(st.session_state.watchlist)
                st.rerun()

# ==============================================================================
# TAB 5: WATCHLIST (PORTRAIT COMMAND CARDS + LIVE TV LTP + \u20b9500 MANDATE)
# ==============================================================================
with tab_watchlist:
    if not st.session_state.watchlist:
        st.info("Your watchlist is empty. Tap \u25cb on Dashboard chips or check WL in Signals, Live, or Inst Swing.")
    else:
        unique_wl_syms = list(dict.fromkeys([str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]))
        live_tv_quotes = _fetch_live_tv_quotes(tuple(sorted(unique_wl_syms)))
        force_sync_now = bool(st.session_state.pop("wl_force_sync_flag", False))
        wl_meta_map = _ensure_watchlist_discovery_meta(unique_wl_syms, unified_df, live_tv_quotes, force_sheet_sync=force_sync_now)

        card_records: list[dict] = []
        in_profit_count = 0
        move_pcts: list[float] = []

        for sym in unique_wl_syms:
            m_info = wl_meta_map.get(sym, {})
            tv_q = live_tv_quotes.get(sym, {})
            disc_px = _safe_float(m_info.get("Discovered_Price", 0.0))
            disc_dt = str(m_info.get("Discovered_Date", "")).strip()
            latest_ltp = _safe_float(tv_q.get("ltp", 0.0), _safe_float(m_info.get("Latest_LTP", 0.0))) or disc_px

            delta_rs = (latest_ltp - disc_px) if (disc_px > 0 and latest_ltp > 0) else 0.0
            delta_pct = ((delta_rs / disc_px) * 100.0) if (disc_px > 0 and latest_ltp > 0) else 0.0
            if disc_px > 0 and latest_ltp > 0:
                move_pcts.append(delta_pct)
                if delta_rs > 0:
                    in_profit_count += 1

            sym_ev = unified_df[unified_df["Symbol"] == sym].copy() if not unified_df.empty else pd.DataFrame()
            rank_to_sl: dict[int, float] = {}
            if not sym_ev.empty:
                for _, er in sym_ev.sort_values(by=["Date"], ascending=[False]).iterrows():
                    rk_val = er.get("Rank")
                    if pd.isna(rk_val):
                        continue
                    rk_int = int(rk_val)
                    sl_v = _safe_float(er.get("SL", 0.0))
                    if rk_int not in rank_to_sl or (rank_to_sl[rk_int] <= 0 and sl_v > 0):
                        rank_to_sl[rk_int] = sl_v

            triggered_ranks = sorted(rank_to_sl.keys())
            atr_14 = _safe_float(tv_q.get("atr", 0.0))
            ema_20 = _safe_float(tv_q.get("ema20", 0.0))
            sma_20 = _safe_float(tv_q.get("sma20", 0.0))

            plans = (
                [
                    _compute_screener_mandate_plan(
                        rank=rk, screener_label=RANK_META_BY_NUM[rk]["compact_label"],
                        entry_price=latest_ltp, sheet_sl=rank_to_sl.get(rk, 0.0),
                        atr_14=atr_14, sma_20=sma_20, ema_20=ema_20,
                    )
                    for rk in triggered_ranks
                ]
                if triggered_ranks
                else [
                    _compute_screener_mandate_plan(
                        rank=None, screener_label=str(m_info.get("Primary_Screener", "")).strip() or "Manual",
                        entry_price=latest_ltp, sheet_sl=0.0, atr_14=atr_14, sma_20=sma_20, ema_20=ema_20,
                    )
                ]
            )

            card_records.append({
                "sym": sym, "is_gold": len(triggered_ranks) >= 2,
                "screener_count": len(triggered_ranks), "best_rank": triggered_ranks[0] if triggered_ranks else 99,
                "disc_px": disc_px, "disc_dt": disc_dt, "latest_ltp": latest_ltp,
                "delta_rs": delta_rs, "delta_pct": delta_pct, "tv_q": tv_q, "plans": plans,
            })

        card_records.sort(key=lambda x: (0 if x["is_gold"] else 1, -x["screener_count"], x["best_rank"], x["sym"]))
        gold_count = sum(1 for c in card_records if c["is_gold"])
        avg_move_pct = (sum(move_pcts) / len(move_pcts)) if move_pcts else 0.0
        avg_move_cls = "hnr-kpi-green" if avg_move_pct >= 0 else "hnr-kpi-red"
        avg_move_sign = "+" if avg_move_pct > 0 else ""

        if st.button("Refresh Live LTP & Recompute Sizing", type="primary", use_container_width=True, key="mob_btn_wl_refresh"):
            _fetch_live_tv_quotes.clear()
            st.session_state["wl_force_sync_flag"] = True
            st.rerun()

        st.markdown(
            f"""
            <div class="hnr-kpi-bar">
              <div class="hnr-kpi-group">
                <span class="hnr-kpi-item">WL: <span class="hnr-kpi-num">{len(card_records)}</span></span>
                <span class="hnr-kpi-item">Gold: <span class="hnr-kpi-gold">{gold_count}</span></span>
                <span class="hnr-kpi-item">Profit: <span class="hnr-kpi-green">{in_profit_count}/{len(card_records)}</span></span>
                <span class="hnr-kpi-item">Avg: <span class="{avg_move_cls}">{avg_move_sign}{avg_move_pct:.2f}%</span></span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for rec_idx, rec in enumerate(card_records):
            sym = rec["sym"]
            tv_q = rec["tv_q"]
            tv_url = _build_tv_link(sym)
            has_existing_note = bool(str(st.session_state.notes.get(sym, "")).strip())
            is_editing_this = st.session_state.wl_editing_note_for == sym

            card_cls = "wl-cmd-card wl-cmd-card-gold" if rec["is_gold"] else "wl-cmd-card"
            gold_badge_html = f"<span class='wl-gold-badge'>{rec['screener_count']}x</span>" if rec["is_gold"] else ""
            note_lbl = "Edit" if has_existing_note else "Note"
            note_active_cls = " is-active" if is_editing_this else ""
            hdr_actions_html = (
                f"<div class='wl-hdr-actions'>"
                f"<a class='wl-hdr-btn wl-hdr-btn-note{note_active_cls}' href='#wlnote:{html.escape(sym, quote=True)}'>{note_lbl}</a>"
                f"<a class='wl-hdr-btn wl-hdr-btn-del' href='#wldel:{html.escape(sym, quote=True)}'>Del</a>"
                f"</div>"
            )

            tech_bits = []
            if tv_q:
                day_chg = _safe_float(tv_q.get("change_pct", 0.0))
                day_clr = "#15803d" if day_chg >= 0 else "#b91c1c"
                tech_bits.append(f"<span style='color:{day_clr};'>1D {'+' if day_chg > 0 else ''}{day_chg:.1f}%</span>")
                if _safe_float(tv_q.get("rsi", 0.0)) > 0:
                    tech_bits.append(f"RSI {_safe_float(tv_q.get('rsi', 0.0)):.0f}")
                h52 = _safe_float(tv_q.get("high_52w", 0.0))
                if h52 > 0 and rec["latest_ltp"] > 0:
                    tech_bits.append(f"52WH -{abs(((rec['latest_ltp'] - h52) / h52) * 100.0):.1f}%")
                if _safe_float(tv_q.get("atr", 0.0)) > 0:
                    tech_bits.append(f"ATR {_safe_float(tv_q.get('atr', 0.0)):.1f}")
            tech_row_html = f"<div class='wl-meta-row'>{' | '.join(tech_bits)}</div>" if tech_bits else ""

            disc_mmdd = rec["disc_dt"][5:10] if len(rec["disc_dt"]) >= 10 else (rec["disc_dt"] or "--")
            disc_px_str = f"\u20b9{rec['disc_px']:,.2f}" if rec["disc_px"] > 0 else "\u2014"
            ltp_str = f"\u20b9{rec['latest_ltp']:,.2f}" if rec["latest_ltp"] > 0 else "\u2014"
            if rec["delta_rs"] > 0.005:
                delta_cls, delta_txt = "wl-delta-pill wl-delta-pos", f"\u0394 +{rec['delta_rs']:,.2f} (+{rec['delta_pct']:.2f}%)"
            elif rec["delta_rs"] < -0.005:
                delta_cls, delta_txt = "wl-delta-pill wl-delta-neg", f"\u0394 {rec['delta_rs']:,.2f} ({rec['delta_pct']:.2f}%)"
            else:
                delta_cls, delta_txt = "wl-delta-pill wl-delta-flat", "\u0394 0.00 (0.00%)"

            sizing_rows_html = []
            for pl in rec["plans"]:
                cap_str = f"\u20b9{_format_indian_number_str(str(int(round(pl['cap_req']))))}" if pl["cap_req"] > 0 else "\u2014"
                sizing_rows_html.append(
                    f"<tr>"
                    f"<td style='font-weight:700;'>{html.escape(pl['screener'])}</td>"
                    f"<td>\u20b9{pl['entry']:,.2f}</td>"
                    f"<td class='wl-sl-txt'>\u20b9{pl['sl']:,.2f} ({pl['risk_pct']:.1f}%)</td>"
                    f"<td class='wl-tgt-txt'>\u20b9{pl['target']:,.2f}</td>"
                    f"<td class='wl-qty-txt'>{pl['shares']}</td>"
                    f"<td>{cap_str}</td>"
                    f"<td class='wl-sl-txt'>\u20b9{pl['max_loss']:,.0f}</td>"
                    f"<td class='wl-tgt-txt'>\u20b9{pl['gain_2r']:,.0f}</td>"
                    f"</tr>"
                )

            note_preview_html = (
                f"<div class='wl-note-preview'>{html.escape(str(st.session_state.notes.get(sym, '')).splitlines()[0][:80])}</div>"
                if has_existing_note and not is_editing_this
                else ""
            )

            st.markdown(
                f"""
                <div class="{card_cls}">
                  <div class="wl-cmd-top">
                    <div style="display:flex;align-items:center;gap:0.28rem;">
                      <a class="wl-sym-link" href="{html.escape(tv_url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(sym)} \u2197</a>
                      {gold_badge_html}
                    </div>
                    {hdr_actions_html}
                  </div>
                  {tech_row_html}
                  <div class="wl-price-strip">
                    <span>{html.escape(disc_mmdd)}: <b>{disc_px_str}</b> \u2192 <b>{ltp_str}</b></span>
                    <span class="{delta_cls}">{html.escape(delta_txt)}</span>
                  </div>
                  <div class="hnr-x-scroll">
                    <table class="wl-sizing-table">
                      <thead>
                        <tr><th>Screener</th><th>Entry</th><th>SL (Risk%)</th><th>2R Tgt</th><th>Qty</th><th>Cap</th><th>Loss</th><th>2R Gain</th></tr>
                      </thead>
                      <tbody>{''.join(sizing_rows_html)}</tbody>
                    </table>
                  </div>
                  {note_preview_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

            if is_editing_this:
                wl_note_draft = st.text_area(
                    f"Note for {sym}", value=st.session_state.notes.get(sym, ""),
                    height=120, placeholder="Enter trade plan, entry trigger, SL, target...",
                    label_visibility="collapsed", key=f"mob_wl_note_area_{rec_idx}_{sym}",
                )
                n_save, n_clear, n_cancel = st.columns(3, gap="small")
                if n_save.button("Save", type="primary", use_container_width=True, key=f"mob_wl_save_{rec_idx}_{sym}"):
                    if wl_note_draft.strip():
                        st.session_state.notes[sym] = wl_note_draft.strip()
                    else:
                        st.session_state.notes.pop(sym, None)
                    save_notes_synced(st.session_state.notes)
                    st.session_state.wl_editing_note_for = None
                    st.rerun()
                if n_clear.button("Clear", use_container_width=True, key=f"mob_wl_clear_{rec_idx}_{sym}"):
                    st.session_state.notes.pop(sym, None)
                    save_notes_synced(st.session_state.notes)
                    st.session_state.wl_editing_note_for = None
                    st.rerun()
                if n_cancel.button("Close", use_container_width=True, key=f"mob_wl_close_{rec_idx}_{sym}"):
                    st.session_state.wl_editing_note_for = None
                    st.rerun()

# ==============================================================================
# TAB 6: NOTES
# ==============================================================================
with tab_notes:
    noted_items = {
        str(sym).strip().upper(): str(txt).strip()
        for sym, txt in st.session_state.notes.items()
        if str(sym).strip() and str(txt).strip()
    }
    if not noted_items:
        st.info("No signals currently have saved notes.")
    else:
        noted_syms = list(noted_items.keys())
        if st.session_state.selected_note_viewer_sym not in noted_items:
            st.session_state.selected_note_viewer_sym = noted_syms[0]

        nc1, nc2 = st.columns([2.2, 1.0], gap="small")
        active_note_sym = nc1.selectbox(
            "Noted Symbol", options=noted_syms,
            index=noted_syms.index(st.session_state.selected_note_viewer_sym),
            label_visibility="collapsed", key="mob_notes_sym_select",
        )
        st.session_state.selected_note_viewer_sym = active_note_sym
        if nc2.button("Delete", key=f"mob_delete_note_{active_note_sym}", use_container_width=True):
            st.session_state.notes.pop(active_note_sym, None)
            if st.session_state.editing_note_for == active_note_sym:
                st.session_state.editing_note_for = None
            remaining = [s for s in noted_syms if s != active_note_sym]
            st.session_state.selected_note_viewer_sym = remaining[0] if remaining else None
            save_notes_synced(st.session_state.notes)
            st.rerun()

        with st.container(border=True):
            tv_href = _build_tv_link(active_note_sym)
            st.markdown(
                f'<a class="notes-sym-link" href="{tv_href}" target="_blank" rel="noopener noreferrer">{active_note_sym} \u2197</a>',
                unsafe_allow_html=True,
            )
            matched_tags = []
            if not df_all.empty and "Symbol" in df_all.columns:
                for _, r in df_all[df_all["Symbol"].str.upper() == active_note_sym].iterrows():
                    matched_tags.append(f"{r.get('Strategy', '')} ({r.get('Action', '')})".strip())
            if not df_live_all.empty and "Symbol" in df_live_all.columns:
                m_live = df_live_all[df_live_all["Symbol"].apply(_extract_symbol_from_link) == active_note_sym]
                for _, r in m_live.iterrows():
                    matched_tags.append(f"Live: {r.get('Category', '')} [{r.get('Date', '')}]".strip())
            if matched_tags:
                st.caption(" | ".join(dict.fromkeys(t for t in matched_tags if t)))

            rows_html = [
                f"<tr><td class='kv-key-col'>{html.escape(k)}</td><td class='kv-val-col'>{html.escape(v)}</td></tr>"
                for k, v in _parse_note_kv_rows(noted_items[active_note_sym])
            ]
            st.markdown(
                "<div style='background:#f8fafc; border-radius:6px; padding:0.4rem 0.55rem;'>"
                "<table class='kv-align-table'><tbody>" + "".join(rows_html) + "</tbody></table></div>",
                unsafe_allow_html=True,
            )
