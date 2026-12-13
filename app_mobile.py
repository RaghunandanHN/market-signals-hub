from datetime import datetime, timedelta
import json
import math
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import warnings
import gspread
import pandas as pd
import streamlit as st

# Optional ML/market dependencies for the Velocity Model view
_VELOCITY_MISSING_DEPS: list[str] = []
try:
    import numpy as np
except ImportError:
    np = None
    _VELOCITY_MISSING_DEPS.append("numpy")
try:
    import yfinance as yf
except ImportError:
    yf = None
    _VELOCITY_MISSING_DEPS.append("yfinance")
try:
    from scipy.signal import find_peaks
    from scipy.stats import linregress
except ImportError:
    find_peaks = None
    linregress = None
    _VELOCITY_MISSING_DEPS.append("scipy")
try:
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import brier_score_loss, roc_auc_score
    from sklearn.preprocessing import StandardScaler
except ImportError:
    LogisticRegression = None
    brier_score_loss = None
    roc_auc_score = None
    StandardScaler = None
    _VELOCITY_MISSING_DEPS.append("scikit-learn")
try:
    import lightgbm as lgb
except ImportError:
    lgb = None
    _VELOCITY_MISSING_DEPS.append("lightgbm")
try:
    import joblib
except ImportError:
    joblib = None

VELOCITY_DEPS_OK = len(_VELOCITY_MISSING_DEPS) == 0
warnings.filterwarnings("ignore", category=FutureWarning)

st.set_page_config(
    page_title="Market Signals Mobile",
    page_icon="📱",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Forced Light Mode + Mobile-First CSS (overrides OS/browser Dark Mode)
st.markdown(
    """
    <style>
      :root, html, body {
        color-scheme: light !important;
        background-color: #ffffff !important;
        color: #0f172a !important;
      }
      .stApp,
      [data-testid="stAppViewContainer"],
      [data-testid="stHeader"],
      [data-testid="stToolbar"],
      [data-testid="stMain"],
      [data-testid="stSidebar"] {
        background-color: #ffffff !important;
        color: #0f172a !important;
      }
      .block-container {
        padding-top: 1.25rem !important;
        padding-bottom: 2.0rem !important;
        padding-left: 0.75rem !important;
        padding-right: 0.75rem !important;
        max-width: 100% !important;
        background-color: #ffffff !important;
        color: #0f172a !important;
      }
      /* Force readable dark text across markdown, headings, labels, captions */
      .stApp p,
      .stApp span,
      .stApp label,
      .stApp h1,
      .stApp h2,
      .stApp h3,
      .stApp h4,
      .stApp li,
      [data-testid="stMarkdownContainer"] * {
        color: #0f172a !important;
      }
      [data-testid="stCaptionContainer"],
      [data-testid="stCaptionContainer"] * {
        color: #475569 !important;
      }
      /* Inline code badges */
      .stApp code {
        background-color: #f1f5f9 !important;
        color: #0369a1 !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 5px !important;
        padding: 0.08rem 0.3rem !important;
      }
      div[data-testid="stVerticalBlock"] > div {
        gap: 0.45rem !important;
      }
      /* Bordered containers / cards */
      [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 12px !important;
      }
      /* Prevent iOS Safari zoom on input focus + force light inputs */
      input, textarea, select,
      div[data-baseweb="select"] > div,
      div[data-baseweb="input"] > div,
      div[data-baseweb="base-input"] {
        font-size: 16px !important;
        background-color: #f8fafc !important;
        color: #0f172a !important;
        border-color: #cbd5e1 !important;
      }
      div[data-baseweb="select"] *,
      ul[role="listbox"],
      ul[role="listbox"] li {
        background-color: #ffffff !important;
        color: #0f172a !important;
      }
      /* Expanders */
      [data-testid="stExpander"] {
        background-color: #f8fafc !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 10px !important;
      }
      [data-testid="stExpander"] summary,
      [data-testid="stExpander"] summary * {
        color: #0f172a !important;
      }
      /* Comfortable 44px touch targets */
      button[data-testid="stBaseButton-primary"],
      button[data-testid="stBaseButton-secondary"],
      .stButton > button {
        min-height: 2.75rem !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 0.92rem !important;
      }
      button[data-testid="stBaseButton-primary"],
      button[data-testid="stBaseButton-primary"] *,
      .stButton > button[kind="primary"],
      .stButton > button[kind="primary"] * {
        background-color: #0284c7 !important;
        border-color: #0369a1 !important;
        color: #ffffff !important;
      }
      button[data-testid="stBaseButton-secondary"],
      button[data-testid="stBaseButton-secondary"] *,
      .stButton > button[kind="secondary"],
      .stButton > button[kind="secondary"] * {
        background-color: #f8fafc !important;
        color: #0f172a !important;
        border-color: #cbd5e1 !important;
      }
      /* KPI Metric Cards */
      div[data-testid="stMetric"] {
        background-color: #f8fafc !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 10px !important;
        padding: 0.55rem 0.7rem !important;
      }
      div[data-testid="stMetricValue"],
      div[data-testid="stMetricValue"] * {
        font-size: 1.4rem !important;
        line-height: 1.15 !important;
        color: #0f172a !important;
        font-weight: 700 !important;
      }
      div[data-testid="stMetricLabel"],
      div[data-testid="stMetricLabel"] * {
        font-size: 0.8rem !important;
        color: #475569 !important;
        font-weight: 600 !important;
      }
      /* Symbol links & pills */
      .sym-link {
        color: #0369a1 !important;
        text-decoration: none !important;
        font-weight: 700 !important;
        font-size: 1.08rem !important;
      }
      .sym-link:hover {
        text-decoration: underline !important;
      }
      .pill-badge {
        display: inline-block;
        padding: 0.14rem 0.5rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        background-color: #e0f2fe !important;
        color: #0369a1 !important;
        margin-right: 0.25rem;
      }
      .pill-green {
        background-color: #dcfce7 !important;
        color: #15803d !important;
      }
      .pill-amber {
        background-color: #fef3c7 !important;
        color: #b45309 !important;
      }
      .pill-red {
        background-color: #fee2e2 !important;
        color: #b91c1c !important;
      }
      .kv-align-table {
        width: 100%;
        border-collapse: collapse;
        border: none !important;
        background: transparent !important;
      }
      .kv-align-table td {
        border: none !important;
        padding: 0.25rem 0.4rem 0.25rem 0 !important;
        vertical-align: top;
        font-size: 0.88rem;
        line-height: 1.35;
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
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# CONFIGURATION (SHARED WITH DESKTOP app.py)
# -----------------------------------------------------------------------------
CSV_FILE = "signals_log.csv"
WATCHLIST_FILE = "watchlist_store.json"
NOTES_FILE = "notes_store.json"
AI_SNAPSHOTS_FILE = "ai_snapshots_store.json"
VELOCITY_SNAPSHOTS_FILE = "velocity_snapshots_store.json"
PROHIBITED_SECTORS_FILE = "prohibited_sectors.txt"
VELOCITY_BUNDLE_PATH = "velocity_lgbm_bundle.pkl"

GOOGLE_SHEET_NAME = os.getenv("GOOGLE_SHEET_NAME", "Market_Signals")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE", "service_account.json")
TRADINGVIEW_LAYOUT_ID = os.getenv("TRADINGVIEW_LAYOUT_ID", "qQrGXVOL")

WATCHLIST_TAB_NAME = "Watchlist"
NOTES_TAB_NAME = "Notes"
AI_SNAPSHOTS_TAB_NAME = "AI_Snapshots"
VELOCITY_SNAPSHOTS_TAB_NAME = "Velocity_Snapshots"
CONFIG_TAB_NAME = "Config"
CONFIG_HEADERS = ["Key_Name", "Key_Value", "Updated_At"]

VELOCITY_SNAPSHOT_HEADERS = [
    "Snapshot_Date",
    "Saved_At",
    "Lookback_Days",
    "Model_AUC",
    "Model_Brier",
    "Base_Rate_Pct",
    "Nifty_Regime",
    "Symbol",
    "Vel_ZScore",
    "P_Fast_Move_Pct",
    "EV_R",
    "Hurst_60",
    "RS_20D_Pct",
    "RS_Accel",
    "Vol_Z",
    "BB_Squeeze_Pct",
    "ATR_Pct",
    "ADX_14",
    "RSI_14",
    "Ext_EMA20_ATR",
    "Dist_52WH_Pct",
    "Corr_Nifty",
    "Beta_60D",
    "Cat_Count",
    "LTP",
    "Stop_Loss",
    "Risk_Pct",
    "Target_1_5R",
    "Qty_500Risk",
    "Categories",
    "TradingView_URL",
    "W_RSI",
    "UpDn_Vol",
    "Pocket_Pivot",
]

VELOCITY_MAX_RISK_INR = 500.0
VELOCITY_DEFAULT_RR = 1.5
VELOCITY_YF_BATCH_SIZE = 50
VELOCITY_REQUIRED_OHLCV = ["Open", "High", "Low", "Close", "Volume"]
VELOCITY_FWD_HORIZON_DAYS = 10
VELOCITY_TOP_PCT = 0.30
VELOCITY_PURGE_DAYS = 10
VELOCITY_AUTO_AUC_THRESHOLD = 0.55

VELOCITY_MODEL_FEATURES = [
    "RS_20D",
    "RS_60D",
    "RS_Accel",
    "ADX_14",
    "DI_Spread",
    "RSI_14",
    "Ext_EMA20_ATR",
    "Dist_EMA100_Pct",
    "Dist_52WH_Pct",
    "ATR_Pct",
    "ATR_Ratio",
    "BB_Width_PctRank",
    "Vol_ZScore",
    "UpDn_Vol_10D",
    "Close_In_Range",
    "RS_20D_Rank",
    "RS_60D_Rank",
    "Vol_Z_Rank",
    "UpDn_Vol_Rank",
    "BB_Width_Rank",
    "ATR_Pct_Rank",
    "Dist_52WH_Rank",
]

BASE_TABLE_COLUMNS = [
    "Date", "Symbol", "Strategy", "Action", "Hits", "Time",
    "LTP", "SL", "Risk_Pct", "Dist_Pct", "52W_Date", "R2",
    "RSI", "Turnover", "MCap", "Vol", "1W_Vol", "Chart",
]

LIVE_STREAM_HIDDEN_COLUMNS = {
    "MACD", "Signal", "Hist", "Prev_Hist", "Cross_Below_0", "Green_Candle",
    "MACD_Hook_Up", "Hist_Inflection", "Verdict_Confidence", "Entry", "Exit",
    "Risk", "Target", "Qty", "Trade_Risk_Rs", "Target_Gain_Rs", "TradingView_URL",
    "DMA_20", "DMA_200", "Pct_Below_20DMA", "Pct_Above_200DMA",
}

EXCLUDED_BANK_PSU_SYMBOLS = {
    "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "INDUSINDBK",
    "BANKBARODA", "PNB", "IDFCFIRSTB", "FEDERALBNK", "BANDHANBNK", "AUBANK",
    "RBLBANK", "YESBANK", "CANBK", "UNIONBANK", "INDIANB", "BANKINDIA",
    "MAHABANK", "UCOBANK", "CENTRALBK", "IOB", "PSB", "NTPC", "POWERGRID",
    "COALINDIA", "IOC", "BPCL", "HPCL", "GAIL", "ONGC", "OIL", "HAL", "BEL",
    "BHEL", "RECLTD", "PFC", "IRCTC", "RVNL", "IRFC", "CONCOR", "NMDC",
    "SAIL", "VEDL", "NHPC", "SJVN", "COCHINSHIP", "MAZDOCK", "BDL",
}


# -----------------------------------------------------------------------------
# 1. GOOGLE SHEETS & LOCAL JSON STORAGE HELPERS
# -----------------------------------------------------------------------------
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
            return gspread.service_account_from_dict(dict(st.secrets["gcp_service_account"]))
        if "service_account" in st.secrets:
            return gspread.service_account_from_dict(dict(st.secrets["service_account"]))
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
        ws = sh.add_worksheet(title=tab_name, rows=rows, cols=max(len(headers), 4))
        ws.update([headers], value_input_option="USER_ENTERED")
    return ws


def _build_tv_link(sym: str, raw_url: str = "") -> str:
    clean_url = str(raw_url or "").strip()
    if clean_url.startswith(("http://", "https://")):
        if "symbol=" in clean_url:
            return clean_url
        sep = "&" if "?" in clean_url else "?"
        return f"{clean_url}{sep}symbol=NSE:{sym}"
    return f"https://www.tradingview.com/chart/{TRADINGVIEW_LAYOUT_ID}/?symbol=NSE:{sym}&interval=D"


def _extract_symbol_from_link(val: str) -> str:
    s = str(val or "").strip()
    if "symbol=" in s:
        tail = s.split("symbol=", 1)[1].split("&", 1)[0]
        for prefix in ["NSE%3A", "NSE:", "NSE%3a", "nse:"]:
            if tail.startswith(prefix):
                tail = tail[len(prefix):]
        return tail.strip()
    return s


def _is_bank_or_psu(sym: str, sector: str = "", industry: str = "") -> bool:
    s_up = str(sym or "").upper().strip()
    if not s_up:
        return False
    if s_up in EXCLUDED_BANK_PSU_SYMBOLS:
        return True
    meta = f"{sector} {industry}".upper()
    return ("BANK" in meta) or ("PSU" in meta)


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_watchlist_from_sheet(sheet_name: str, sheet_id: str, sa_file: str) -> list[str] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = gc.open_by_key(sheet_id.strip()) if sheet_id and sheet_id.strip() else gc.open(sheet_name)
    ws = _get_or_create_worksheet(sh, WATCHLIST_TAB_NAME, ["Symbol", "Updated_At"])
    records = ws.get_all_records()
    symbols: list[str] = []
    for rec in records:
        sym = str(rec.get("Symbol", "")).strip()
        if sym and sym not in symbols:
            symbols.append(sym)
    return symbols


def load_watchlist_synced() -> list[str]:
    local_wl = load_json_store(WATCHLIST_FILE, [])
    try:
        sheet_wl = _fetch_watchlist_from_sheet(GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE)
        if sheet_wl is not None:
            save_json_store(WATCHLIST_FILE, sheet_wl)
            return sheet_wl
    except Exception:
        pass
    return list(dict.fromkeys(local_wl))


def save_watchlist_synced(watchlist_items: list[str]) -> None:
    clean_items = list(dict.fromkeys([str(s).strip() for s in watchlist_items if str(s).strip()]))
    save_json_store(WATCHLIST_FILE, clean_items)
    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(sh, WATCHLIST_TAB_NAME, ["Symbol", "Updated_At"])
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            rows = [["Symbol", "Updated_At"]] + [[sym, now_str] for sym in clean_items]
            ws.clear()
            ws.update(rows, value_input_option="USER_ENTERED")
            _fetch_watchlist_from_sheet.clear()
    except Exception as exc:
        st.warning(f"Watchlist sheet sync failed: {exc}")


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_notes_from_sheet(sheet_name: str, sheet_id: str, sa_file: str) -> dict[str, str] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = gc.open_by_key(sheet_id.strip()) if sheet_id and sheet_id.strip() else gc.open(sheet_name)
    ws = _get_or_create_worksheet(sh, NOTES_TAB_NAME, ["Symbol", "Note", "Updated_At"])
    records = ws.get_all_records()
    notes_map: dict[str, str] = {}
    for rec in records:
        sym = str(rec.get("Symbol", "")).strip()
        note_val = str(rec.get("Note", "")).strip()
        if sym and note_val:
            notes_map[sym] = note_val
    return notes_map


def load_notes_synced() -> dict[str, str]:
    local_notes = load_json_store(NOTES_FILE, {})
    try:
        sheet_notes = _fetch_notes_from_sheet(GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE)
        if sheet_notes is not None:
            save_json_store(NOTES_FILE, sheet_notes)
            return sheet_notes
    except Exception:
        pass
    return dict(local_notes)


def save_notes_synced(notes_map: dict[str, str]) -> None:
    clean_notes = {
        str(k).strip(): str(v).strip()
        for k, v in notes_map.items()
        if str(k).strip() and str(v).strip()
    }
    save_json_store(NOTES_FILE, clean_notes)
    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(sh, NOTES_TAB_NAME, ["Symbol", "Note", "Updated_At"])
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            rows = [["Symbol", "Note", "Updated_At"]] + [
                [sym, note_txt, now_str] for sym, note_txt in sorted(clean_notes.items())
            ]
            ws.clear()
            ws.update(rows, value_input_option="USER_ENTERED")
            _fetch_notes_from_sheet.clear()
    except Exception as exc:
        st.warning(f"Notes sheet sync failed: {exc}")


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_ai_snapshots_from_sheet(sheet_name: str, sheet_id: str, sa_file: str) -> list[dict] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = gc.open_by_key(sheet_id.strip()) if sheet_id and sheet_id.strip() else gc.open(sheet_name)
    try:
        ws = sh.worksheet(AI_SNAPSHOTS_TAB_NAME)
        return ws.get_all_records()
    except gspread.WorksheetNotFound:
        return []


def load_ai_snapshots_synced() -> list[dict]:
    local_snaps = load_json_store(AI_SNAPSHOTS_FILE, [])
    try:
        sheet_snaps = _fetch_ai_snapshots_from_sheet(GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE)
        if sheet_snaps is not None:
            save_json_store(AI_SNAPSHOTS_FILE, sheet_snaps)
            return sheet_snaps
    except Exception:
        pass
    return local_snaps


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_velocity_snapshots_from_sheet(sheet_name: str, sheet_id: str, sa_file: str) -> list[dict] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = gc.open_by_key(sheet_id.strip()) if sheet_id and sheet_id.strip() else gc.open(sheet_name)
    ws = _get_or_create_worksheet(sh, VELOCITY_SNAPSHOTS_TAB_NAME, VELOCITY_SNAPSHOT_HEADERS, rows=2000)
    all_vals = ws.get_all_values()
    if not all_vals or len(all_vals) < 2:
        return []
    headers = [str(h or "").strip() for h in all_vals[0]]
    width = len(headers)
    records: list[dict] = []
    for r in all_vals[1:]:
        if not any(str(c).strip() for c in r):
            continue
        padded = (r + [""] * max(0, width - len(r)))[:width]
        records.append(dict(zip(headers, padded)))
    return records


def load_velocity_snapshots_synced() -> list[dict]:
    local_snaps = load_json_store(VELOCITY_SNAPSHOTS_FILE, [])
    try:
        sheet_snaps = _fetch_velocity_snapshots_from_sheet(GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE)
        if sheet_snaps is not None:
            save_json_store(VELOCITY_SNAPSHOTS_FILE, sheet_snaps)
            return sheet_snaps
    except Exception:
        pass
    return local_snaps


def save_velocity_snapshot_synced(
    snapshot_date: str,
    lookback_days: int,
    model_metrics: dict,
    nifty_regime: str,
    df_ranked: pd.DataFrame,
) -> tuple[bool, str]:
    if df_ranked is None or df_ranked.empty:
        return False, "No ranked rows to save."

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_rows: list[dict] = []
    for _, r in df_ranked.iterrows():
        sym = str(r.get("Symbol", "")).strip().upper()
        if not sym:
            continue
        new_rows.append({
            "Snapshot_Date": snapshot_date,
            "Saved_At": now_str,
            "Lookback_Days": int(lookback_days),
            "Model_AUC": float(model_metrics.get("val_auc", 0.0)),
            "Model_Brier": float(model_metrics.get("val_brier", 0.0)),
            "Base_Rate_Pct": float(model_metrics.get("base_rate_pct", 0.0)),
            "Nifty_Regime": str(nifty_regime),
            "Symbol": sym,
            "Vel_ZScore": float(r.get("Vel_ZScore", 0.0)),
            "P_Fast_Move_Pct": float(r.get("P_Fast_Move_Pct", 0.0)),
            "EV_R": float(r.get("EV_R", 0.0)),
            "Hurst_60": float(r.get("Hurst_60", 0.5)),
            "RS_20D_Pct": float(r.get("RS_20D_Pct", 0.0)),
            "RS_Accel": float(r.get("RS_Accel", 0.0)),
            "Vol_Z": float(r.get("Vol_Z", 0.0)),
            "BB_Squeeze_Pct": float(r.get("BB_Squeeze_Pct", 0.0)),
            "ATR_Pct": float(r.get("ATR_Pct", 0.0)),
            "ADX_14": float(r.get("ADX_14", 0.0)),
            "RSI_14": float(r.get("RSI_14", 0.0)),
            "Ext_EMA20_ATR": float(r.get("Ext_EMA20_ATR", 0.0)),
            "Dist_52WH_Pct": float(r.get("Dist_52WH_Pct", 0.0)),
            "Corr_Nifty": float(r.get("Corr_Nifty", 0.0)),
            "Beta_60D": float(r.get("Beta_60D", 0.0)),
            "Cat_Count": int(r.get("Cat_Count", 1)),
            "LTP": float(r.get("LTP", 0.0)),
            "Stop_Loss": float(r.get("Stop_Loss", 0.0)),
            "Risk_Pct": float(r.get("Risk_Pct", 0.0)),
            "Target_1_5R": float(r.get("Target_1_5R", 0.0)),
            "Qty_500Risk": int(r.get("Qty_500Risk", 1)),
            "Categories": str(r.get("Categories", "")).strip(),
            "TradingView_URL": str(r.get("TradingView_URL", "")).strip(),
            "W_RSI": float(r.get("W_RSI", 0.0)),
            "UpDn_Vol": float(r.get("UpDn_Vol", 0.0)),
            "Pocket_Pivot": str(r.get("Pocket_Pivot", "NO")).strip(),
        })

    existing = load_velocity_snapshots_synced()
    kept_existing = [rec for rec in existing if str(rec.get("Snapshot_Date", "")).strip() != snapshot_date]
    merged_records = new_rows + kept_existing
    save_json_store(VELOCITY_SNAPSHOTS_FILE, merged_records)

    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(sh, VELOCITY_SNAPSHOTS_TAB_NAME, VELOCITY_SNAPSHOT_HEADERS, rows=2000)
            matrix = [VELOCITY_SNAPSHOT_HEADERS] + [
                [rec.get(h, "") for h in VELOCITY_SNAPSHOT_HEADERS] for rec in merged_records
            ]
            ws.clear()
            ws.update(matrix, value_input_option="USER_ENTERED")
            _fetch_velocity_snapshots_from_sheet.clear()
            return True, f"Saved {len(new_rows)} stocks to '{VELOCITY_SNAPSHOTS_TAB_NAME}' ({snapshot_date})."
    except Exception as exc:
        return False, f"Saved locally; Sheets sync failed: {exc}"
    return False, "Google Sheets unavailable; saved locally."


# -----------------------------------------------------------------------------
# 2. LOAD & NORMALIZE SIGNALS + LIVE STREAM
# -----------------------------------------------------------------------------
def _clean_num(series: pd.Series, default: float = 0.0) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.replace("₹", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(default)


def _normalize_signals(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame(columns=BASE_TABLE_COLUMNS)

    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    rename_map = {
        "Alert Count": "Hits", "Alerts": "Hits", "Last Seen": "Time",
        "LTP (₹)": "LTP", "Stop Loss (₹)": "SL", "Stop_Loss": "SL",
        "Risk (%)": "Risk_Pct", "52W High (₹)": "52WH",
        "52W High Date": "52W_Date", "52W_High_Date": "52W_Date",
        "Dist 52WH (%)": "Dist_Pct", "Dist_52WH_Pct": "Dist_Pct",
        "R²": "R2", "Smoothness": "R2", "Smoothness(R²)": "R2",
        "Daily RSI": "RSI", "Turnover (₹Cr)": "Turnover", "Turnover_Cr": "Turnover",
        "Market Cap (₹Cr)": "MCap", "Today's Volume": "Vol", "1W Avg Volume": "1W_Vol",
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

    df["Dist_Pct"] = df["Dist_Pct"].abs()
    df = df[df["Symbol"] != ""].copy()
    df["Chart"] = df["Symbol"].apply(_build_tv_link)
    return df


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_sheet_df(sheet_name: str, sheet_id: str, sa_file: str) -> pd.DataFrame | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = gc.open_by_key(sheet_id.strip()) if sheet_id and sheet_id.strip() else gc.open(sheet_name)
    records = sh.sheet1.get_all_records()
    return _normalize_signals(pd.DataFrame(records)) if records else pd.DataFrame(columns=BASE_TABLE_COLUMNS)


def load_signals() -> pd.DataFrame:
    try:
        sheet_df = _fetch_sheet_df(GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE)
        if sheet_df is not None:
            return sheet_df
    except Exception:
        pass
    if os.path.exists(CSV_FILE):
        return _normalize_signals(pd.read_csv(CSV_FILE))
    return pd.DataFrame(columns=BASE_TABLE_COLUMNS)


def _normalize_live_stream(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()
    df = raw_df.copy().dropna(how="all")
    df.columns = [str(c).strip() for c in df.columns]
    if df.empty:
        return pd.DataFrame()

    if "Date" not in df.columns:
        df["Date"] = ""
    else:
        df["Date"] = df["Date"].astype(str).str.strip()

    if "Category" not in df.columns:
        df["Category"] = "Uncategorized"
    else:
        df["Category"] = df["Category"].astype(str).str.strip().replace("", "Uncategorized")

    sym_col = next((c for c in ["Symbol", "Ticker", "Stock"] if c in df.columns), None)
    if sym_col:
        df["Symbol"] = df[sym_col].astype(str).str.strip()
        if sym_col != "Symbol":
            df = df.drop(columns=[sym_col])
        df = df[df["Symbol"] != ""].copy()
        df["Day_Hits"] = df.groupby(["Date", "Category", "Symbol"])["Symbol"].transform("count").astype(int)
        df = df.drop_duplicates(subset=["Date", "Category", "Symbol"], keep="last")

    drop_cols = [c for c in df.columns if c in LIVE_STREAM_HIDDEN_COLUMNS]
    if drop_cols:
        df = df.drop(columns=drop_cols)
    return df


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_live_stream_df(sheet_name: str, sheet_id: str, sa_file: str) -> pd.DataFrame | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = gc.open_by_key(sheet_id.strip()) if sheet_id and sheet_id.strip() else gc.open(sheet_name)
    ws = sh.worksheet("Signals")
    all_vals = ws.get_all_values()
    if not all_vals or len(all_vals) < 2:
        return pd.DataFrame()
    raw_headers = [str(h or "").strip() for h in all_vals[0]]
    seen: dict[str, int] = {}
    unique_headers: list[str] = []
    for idx, h in enumerate(raw_headers):
        base = h if h else f"Unnamed_{idx + 1}"
        cnt = seen.get(base, 0) + 1
        seen[base] = cnt
        unique_headers.append(base if cnt == 1 else f"{base}_{cnt}")
    width = len(unique_headers)
    padded = [(r + [""] * max(0, width - len(r)))[:width] for r in all_vals[1:]]
    return _normalize_live_stream(pd.DataFrame(padded, columns=unique_headers))


def load_live_stream() -> tuple[pd.DataFrame, str | None]:
    try:
        live_df = _fetch_live_stream_df(GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE)
        if live_df is not None:
            return live_df, None
        return pd.DataFrame(), "Google Sheets credentials not configured."
    except Exception as exc:
        return pd.DataFrame(), f"Unable to read 'Signals' tab: {exc}"


# -----------------------------------------------------------------------------
# 3. VELOCITY MODEL ENGINE (MARKET-NEUTRAL 50/50 LR+LGBM + 6 INSTITUTIONAL GATES)
# -----------------------------------------------------------------------------
def _vel_parse_date(date_str: str) -> pd.Timestamp | None:
    s = str(date_str or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y", "%Y/%m/%d"):
        try:
            return pd.Timestamp(datetime.strptime(s, fmt)).normalize()
        except ValueError:
            continue
    parsed = pd.to_datetime(s, errors="coerce")
    return parsed.normalize() if pd.notna(parsed) else None


def _vel_aggregate_signals(
    sig_df: pd.DataFrame,
    live_df: pd.DataFrame,
    lookback_days: int = 5,
    exclude_bank_psu: bool = True,
) -> pd.DataFrame:
    records: list[dict] = []
    if sig_df is not None and not sig_df.empty:
        for _, r in sig_df.iterrows():
            sym = str(r.get("Symbol", "")).replace(".NS", "").strip().upper()
            if sym:
                records.append({
                    "Date": _vel_parse_date(r.get("Date", "")),
                    "Symbol": sym,
                    "Category": str(r.get("Strategy", "Sheet1")).strip() or "Sheet1",
                    "Sector": "",
                    "Industry": "",
                })
    if live_df is not None and not live_df.empty and "Symbol" in live_df.columns:
        for _, r in live_df.iterrows():
            sym = _extract_symbol_from_link(r.get("Symbol", "")).replace(".NS", "").strip().upper()
            if sym:
                records.append({
                    "Date": _vel_parse_date(r.get("Date", "")),
                    "Symbol": sym,
                    "Category": str(r.get("Category", "Signals")).strip() or "Signals",
                    "Sector": str(r.get("Sector", "")).strip(),
                    "Industry": str(r.get("Industry", "")).strip(),
                })

    if not records:
        return pd.DataFrame()

    df_comb = pd.DataFrame(records).dropna(subset=["Date"])
    if df_comb.empty:
        return pd.DataFrame()

    max_dt = df_comb["Date"].max()
    df_comb = df_comb[df_comb["Date"] >= (max_dt - timedelta(days=int(lookback_days)))].copy()

    agg_rows: list[dict] = []
    for sym, grp in df_comb.groupby("Symbol"):
        cats = sorted(set(c for c in grp["Category"] if c))
        sectors = [s for s in grp["Sector"] if s and s.upper() != "N/A"]
        industries = [s for s in grp["Industry"] if s and s.upper() != "N/A"]
        sec_val = sectors[-1] if sectors else "N/A"
        ind_val = industries[-1] if industries else "N/A"
        if exclude_bank_psu and _is_bank_or_psu(sym, sec_val, ind_val):
            continue
        agg_rows.append({
            "Symbol": sym,
            "Latest_Signal_Date": grp["Date"].max().strftime("%Y-%m-%d"),
            "Category_Count": len(cats),
            "Categories": ", ".join(cats),
            "Sheet_Sector": sec_val,
        })
    return pd.DataFrame(agg_rows)


def _vel_extract_ohlcv(raw: pd.DataFrame, ticker: str, single: bool) -> pd.DataFrame | None:
    if raw is None or raw.empty:
        return None
    try:
        if isinstance(raw.columns, pd.MultiIndex):
            lvl0 = set(raw.columns.get_level_values(0))
            lvl1 = set(raw.columns.get_level_values(1))
            if single:
                df_s = raw.copy()
                df_s.columns = [
                    str(c[0]).strip() if str(c[0]).strip() in VELOCITY_REQUIRED_OHLCV else str(c[1]).strip()
                    for c in df_s.columns
                ]
            elif ticker in lvl0:
                df_s = raw[ticker].copy()
                if isinstance(df_s.columns, pd.MultiIndex):
                    df_s.columns = df_s.columns.get_level_values(0)
            elif ticker in lvl1:
                df_s = raw.xs(ticker, axis=1, level=1, drop_level=True).copy()
            else:
                return None
        else:
            df_s = raw.copy()
        df_s.columns = [str(c).strip() for c in df_s.columns]
        if not set(VELOCITY_REQUIRED_OHLCV).issubset(df_s.columns):
            return None
        df_s = df_s[VELOCITY_REQUIRED_OHLCV].dropna().copy()
        df_s.index = pd.DatetimeIndex(pd.to_datetime(df_s.index)).tz_localize(None)
        return df_s.sort_index()
    except Exception:
        return None


def _vel_download_market_data(symbols: list[str], period: str = "2y"):
    data_map: dict[str, pd.DataFrame] = {}
    nifty_raw = yf.download("^NSEI", period=period, interval="1d", auto_adjust=True, progress=False)
    nifty_df = _vel_extract_ohlcv(nifty_raw, "^NSEI", single=True)
    for start in range(0, len(symbols), VELOCITY_YF_BATCH_SIZE):
        chunk = symbols[start:start + VELOCITY_YF_BATCH_SIZE]
        yf_tickers = [f"{s}.NS" for s in chunk]
        try:
            raw = yf.download(
                tickers=yf_tickers, period=period, interval="1d",
                group_by="ticker", auto_adjust=True, threads=True, progress=False,
            )
            single = len(yf_tickers) == 1
            for sym, yf_t in zip(chunk, yf_tickers):
                df_s = _vel_extract_ohlcv(raw, yf_t, single)
                if df_s is not None and len(df_s) >= 160:
                    data_map[sym] = df_s
        except Exception:
            continue
    return data_map, nifty_df


def _vel_wilder_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    return (100.0 - (100.0 / (1.0 + rs))).where(avg_loss != 0.0, 100.0)


def _vel_compute_hurst(close_arr) -> float:
    if len(close_arr) < 40 or np.any(close_arr <= 0):
        return 0.50
    log_p = np.log(close_arr)
    lags = np.arange(2, min(20, len(log_p) // 3))
    tau = [np.std(log_p[lag:] - log_p[:-lag]) for lag in lags]
    valid = [(l, t) for l, t in zip(lags, tau) if t > 1e-12]
    if len(valid) < 4:
        return 0.50
    slope, _, _, _, _ = linregress(np.log([v[0] for v in valid]), np.log([v[1] for v in valid]))
    return float(np.clip(slope, 0.1, 0.9))


def _vel_check_weekly_alignment(df: pd.DataFrame) -> tuple[bool, float]:
    w_close = df["Close"].resample("W-FRI").last().dropna()
    if len(w_close) < 25:
        return False, 50.0
    w_ema20 = w_close.ewm(span=20, adjust=False).mean()
    w_rsi = _vel_wilder_rsi(w_close, 14)
    c_val, ema_now, ema_prev = float(w_close.iloc[-1]), float(w_ema20.iloc[-1]), float(w_ema20.iloc[-2])
    rsi_now = float(w_rsi.iloc[-1]) if pd.notna(w_rsi.iloc[-1]) else 50.0
    return bool((c_val > ema_now) and (ema_now >= ema_prev) and (52.0 <= rsi_now <= 75.0)), round(rsi_now, 1)


def _vel_check_accumulation(df: pd.DataFrame) -> tuple[float, bool]:
    r10 = df.iloc[-10:]
    up_v = float(r10.loc[r10["Close"] >= r10["Open"], "Volume"].sum())
    dn_v = float(r10.loc[r10["Close"] < r10["Open"], "Volume"].sum())
    ratio = min(up_v / dn_v, 5.0) if dn_v > 0 else 5.0
    latest = df.iloc[-1]
    prior_red = df.iloc[-11:-1].loc[df.iloc[-11:-1]["Close"] < df.iloc[-11:-1]["Open"], "Volume"]
    max_red = float(prior_red.max()) if not prior_red.empty else 0.0
    is_pp = bool((float(latest["Close"]) > float(latest["Open"])) and (max_red > 0) and (float(latest["Volume"]) > max_red))
    return round(ratio, 2), is_pp


def _vel_detect_hh_hl(df: pd.DataFrame, lookback: int = 90) -> dict:
    sub = df.iloc[-lookback:].copy()
    med_atr = float(sub["ATR14"].median()) if not sub["ATR14"].dropna().empty else float(sub["Close"].iloc[-1] * 0.02)
    highs, lows = sub["High"].values, sub["Low"].values
    latest_close = float(sub["Close"].iloc[-1])

    h_idx, l_idx = np.array([], dtype=int), np.array([], dtype=int)
    for mult in (1.0, 0.65):
        prom = max(med_atr * mult, latest_close * 0.01)
        h_idx, _ = find_peaks(highs, prominence=prom, distance=4)
        l_idx, _ = find_peaks(-lows, prominence=prom, distance=4)
        if len(h_idx) >= 2 and len(l_idx) >= 2:
            break

    recent_highs = [float(highs[i]) for i in h_idx[-3:]]
    recent_lows = [float(lows[i]) for i in l_idx[-3:]]
    hh_ok = ((recent_highs[-1] > recent_highs[-2]) or (latest_close > recent_highs[-1])) if len(recent_highs) >= 2 else (latest_close > recent_highs[-1] if len(recent_highs) == 1 else False)
    hl_ok = (recent_lows[-1] > recent_lows[-2]) if len(recent_lows) >= 2 else False
    last_swing_low = recent_lows[-1] if recent_lows else float(sub["Low"].iloc[-10:].min())
    return {"Is_HH_HL": bool(hh_ok and hl_ok and (latest_close > last_swing_low)), "Last_Swing_Low": round(last_swing_low, 2)}


def _vel_build_features(sym: str, df: pd.DataFrame, nifty_close: pd.Series | None) -> pd.DataFrame:
    out = df.copy()
    close, high, low, open_, vol = out["Close"], out["High"], out["Low"], out["Open"], out["Volume"]
    prev_c = close.shift(1)

    tr = pd.concat([(high - low).abs(), (high - prev_c).abs(), (low - prev_c).abs()], axis=1).max(axis=1)
    out["ATR14"] = tr.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean()
    out["ATR5"] = tr.ewm(alpha=1.0 / 5.0, min_periods=5, adjust=False).mean()
    out["ATR20"] = tr.ewm(alpha=1.0 / 20.0, min_periods=20, adjust=False).mean()
    out["ATR_Pct"] = (out["ATR14"] / close.replace(0.0, np.nan)) * 100.0
    out["ATR_Ratio"] = out["ATR5"] / out["ATR20"].replace(0.0, np.nan)

    out["EMA20"] = close.ewm(span=20, adjust=False).mean()
    out["SMA50"] = close.rolling(50).mean()
    out["EMA100"] = close.ewm(span=100, adjust=False).mean()
    out["EMA200"] = close.ewm(span=200, adjust=False).mean()
    out["Ext_EMA20_ATR"] = (close - out["EMA20"]) / out["ATR14"].replace(0.0, np.nan)
    out["Dist_EMA100_Pct"] = ((close - out["EMA100"]) / out["EMA100"].replace(0.0, np.nan)) * 100.0

    ret_20d, ret_60d, ret_5d = close.pct_change(20) * 100.0, close.pct_change(60) * 100.0, close.pct_change(5) * 100.0
    if nifty_close is not None:
        aligned_nifty = nifty_close.reindex(out.index).ffill()
        out["RS_20D"] = ret_20d - (aligned_nifty.pct_change(20) * 100.0)
        out["RS_60D"] = ret_60d - (aligned_nifty.pct_change(60) * 100.0)
        out["RS_5D"] = ret_5d - (aligned_nifty.pct_change(5) * 100.0)
        s_ret, n_ret = close.pct_change(), aligned_nifty.pct_change()
        out["Corr_Nifty"] = s_ret.rolling(60).corr(n_ret)
        out["Beta_60D"] = s_ret.rolling(60).cov(n_ret) / n_ret.rolling(60).var().replace(0.0, np.nan)
    else:
        out["RS_20D"], out["RS_60D"], out["RS_5D"], out["Corr_Nifty"], out["Beta_60D"] = ret_20d, ret_60d, ret_5d, 0.0, 1.0
    out["RS_Accel"] = out["RS_5D"] - (out["RS_20D"] / 4.0)

    up_move, down_move = high.diff(), -low.diff()
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=out.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=out.index)
    plus_di = 100.0 * (plus_dm.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean() / out["ATR14"].replace(0.0, np.nan))
    minus_di = 100.0 * (minus_dm.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean() / out["ATR14"].replace(0.0, np.nan))
    dx = 100.0 * ((plus_di - minus_di).abs() / (plus_di + minus_di).replace(0.0, np.nan))
    out["ADX_14"] = dx.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean()
    out["DI_Spread"] = plus_di - minus_di

    out["Vol_ZScore"] = ((vol - vol.rolling(20).mean()) / vol.rolling(20).std().replace(0.0, np.nan)).clip(-3.0, 5.0)
    up_v10 = pd.Series(np.where(close >= open_, vol, 0.0), index=out.index).rolling(10).sum()
    dn_v10 = pd.Series(np.where(close < open_, vol, 0.0), index=out.index).rolling(10).sum()
    out["UpDn_Vol_10D"] = (up_v10 / dn_v10.replace(0.0, np.nan)).fillna(5.0).clip(0.0, 5.0)
    out["Close_In_Range"] = ((close - low) / (high - low).replace(0.0, np.nan)).fillna(0.5)

    bb_mid = close.rolling(20).mean()
    bb_width = (4.0 * close.rolling(20).std()) / bb_mid.replace(0.0, np.nan)
    out["BB_Width_PctRank"] = bb_width.rolling(60).rank(pct=True)

    out["RSI_14"] = _vel_wilder_rsi(close, 14)
    high_252 = high.rolling(252, min_periods=100).max()
    out["Dist_52WH_Pct"] = ((close - high_252) / high_252.replace(0.0, np.nan)) * 100.0
    out["Avg_Turnover_Cr"] = (close * vol).rolling(20).mean() / 1e7
    out["Fwd_Ret_Pct"] = ((close.shift(-VELOCITY_FWD_HORIZON_DAYS) / close) - 1.0) * 100.0

    stage2 = (out["Close"] > out["SMA50"]) & (out["SMA50"] > out["EMA200"]) & (out["Avg_Turnover_Cr"] >= 5.0)
    near20 = (out["Ext_EMA20_ATR"] >= -0.5) & (out["Ext_EMA20_ATR"] <= 1.5) & (close > open_)
    coil = (out["BB_Width_PctRank"] <= 0.35) & (out["Close_In_Range"] >= 0.55)
    thrust = (out["Vol_ZScore"] >= 1.0) & (out["Close_In_Range"] >= 0.60) & (out["Ext_EMA20_ATR"] <= 2.5)
    out["Is_Setup_Bar"] = stage2 & (near20 | coil | thrust)
    out["Symbol"] = sym
    out["Date"] = out.index
    return out


def _vel_train_or_load_ensemble(panel_df: pd.DataFrame) -> dict:
    if joblib is not None and os.path.exists(VELOCITY_BUNDLE_PATH):
        try:
            b = joblib.load(VELOCITY_BUNDLE_PATH)
            if isinstance(b, dict) and b.get("feature_cols") == VELOCITY_MODEL_FEATURES and "clf" in b:
                bm = b.get("metrics", {})
                return {
                    "mode": "bundle",
                    "lgb_clf": b["clf"],
                    "platt": b.get("platt"),
                    "lr_clf": b.get("lr_clf"),
                    "scaler": b.get("scaler"),
                    "metrics": {
                        "val_auc": round(float(bm.get("lgb_auc", bm.get("test_auc", 0.5546))), 4),
                        "val_brier": round(float(bm.get("lgb_brier", 0.2206)), 4),
                        "base_rate_pct": round(float(bm.get("base_rate_pct", 33.25)), 2),
                    },
                }
        except Exception:
            pass

    panel_df["Fwd_Ret_Rank"] = panel_df.groupby("Date")["Fwd_Ret_Pct"].rank(pct=True)
    panel_df["Target_Top"] = np.where(
        panel_df["Fwd_Ret_Rank"].notna(),
        (panel_df["Fwd_Ret_Rank"] >= (1.0 - VELOCITY_TOP_PCT)).astype(float),
        np.nan,
    )
    setup_df = panel_df[panel_df["Is_Setup_Bar"]].dropna(subset=VELOCITY_MODEL_FEATURES + ["Target_Top"]).sort_values("Date").reset_index(drop=True)
    unique_dates = sorted(setup_df["Date"].unique())
    if len(unique_dates) < 60:
        return {"mode": "none", "metrics": {"val_auc": 0.50, "val_brier": 0.25, "base_rate_pct": 30.0}}

    tr_end = int(len(unique_dates) * 0.65)
    cal_start = min(tr_end + VELOCITY_PURGE_DAYS, len(unique_dates) - 20)
    cal_end = max(cal_start + 10, int(len(unique_dates) * 0.85))
    tr_df = setup_df[setup_df["Date"].isin(set(unique_dates[:tr_end]))]
    cal_df = setup_df[setup_df["Date"].isin(set(unique_dates[cal_start:cal_end]))]
    val_df = setup_df[setup_df["Date"].isin(set(unique_dates[cal_end:]))]
    if val_df.empty:
        val_df = cal_df

    X_tr, y_tr = tr_df[VELOCITY_MODEL_FEATURES].values, tr_df["Target_Top"].values.astype(int)
    X_cal, y_cal = cal_df[VELOCITY_MODEL_FEATURES].values, cal_df["Target_Top"].values.astype(int)
    X_val, y_val = val_df[VELOCITY_MODEL_FEATURES].values, val_df["Target_Top"].values.astype(int)

    scaler = StandardScaler()
    lr_clf = LogisticRegression(C=0.2, max_iter=500, random_state=42)
    lr_clf.fit(scaler.fit_transform(X_tr), y_tr)

    lgb_clf = lgb.LGBMClassifier(
        n_estimators=250, learning_rate=0.03, max_depth=4, num_leaves=12,
        min_child_samples=60, subsample=0.75, subsample_freq=1, colsample_bytree=0.70,
        reg_alpha=3.0, reg_lambda=8.0, random_state=42, n_jobs=-1, verbosity=-1,
    )
    lgb_clf.fit(
        X_tr, y_tr,
        eval_set=[(X_cal, y_cal)],
        eval_metric="auc",
        callbacks=[lgb.early_stopping(stopping_rounds=40, verbose=False)],
    )

    p_val = 0.5 * lr_clf.predict_proba(scaler.transform(X_val))[:, 1] + 0.5 * lgb_clf.predict_proba(X_val)[:, 1]
    auc = float(roc_auc_score(y_val, p_val)) if len(np.unique(y_val)) > 1 else 0.50
    brier = float(brier_score_loss(y_val, p_val))
    return {
        "mode": "ensemble",
        "lgb_clf": lgb_clf,
        "lr_clf": lr_clf,
        "scaler": scaler,
        "platt": None,
        "metrics": {
            "val_auc": round(auc, 4),
            "val_brier": round(brier, 4),
            "base_rate_pct": round(float(y_val.mean()) * 100.0, 2),
        },
    }


def _vel_predict_prob(model_obj: dict, X_row) -> float:
    if model_obj["mode"] == "none":
        return 0.30
    probs = []
    if model_obj.get("lgb_clf") is not None:
        raw_p = float(np.clip(model_obj["lgb_clf"].predict_proba(X_row)[0, 1], 1e-6, 1.0 - 1e-6))
        if model_obj.get("platt") is not None:
            raw_p = float(model_obj["platt"].predict_proba(np.array([[math.log(raw_p / (1.0 - raw_p))]]))[0, 1])
        probs.append(raw_p)
    if model_obj.get("lr_clf") is not None and model_obj.get("scaler") is not None:
        probs.append(float(model_obj["lr_clf"].predict_proba(model_obj["scaler"].transform(X_row))[0, 1]))
    return float(np.mean(probs)) if probs else 0.30


def _vel_winsorized_zscore(series: pd.Series) -> pd.Series:
    if series.empty or series.std() == 0 or series.isna().all():
        return pd.Series(0.0, index=series.index)
    clipped = series.clip(lower=series.quantile(0.05), upper=series.quantile(0.95))
    std = clipped.std()
    return pd.Series(0.0, index=series.index) if (std == 0 or np.isnan(std)) else (clipped - clipped.mean()) / std


def _vel_nifty_regime(nifty_df: pd.DataFrame | None) -> tuple[str, str]:
    if nifty_df is None or len(nifty_df) < 50:
        return "UNKNOWN", "UNKNOWN"
    nc = float(nifty_df["Close"].iloc[-1])
    n20 = float(nifty_df["Close"].ewm(span=20, adjust=False).mean().iloc[-1])
    n50 = float(nifty_df["Close"].rolling(50).mean().iloc[-1])
    if nc >= n20 and nc >= n50:
        return "GREEN", f"GREEN (Nifty {nc:,.0f} > 20E & 50D)"
    if nc >= n50:
        return "YELLOW", f"YELLOW (Nifty {nc:,.0f} < 20E, > 50D)"
    return "RED", f"RED (Nifty {nc:,.0f} < 50D)"


def run_velocity_pipeline_mobile(
    sig_df: pd.DataFrame,
    live_df: pd.DataFrame,
    lookback_days: int = 5,
    min_atr_pct: float = 1.6,
    max_ext_atr: float = 2.6,
    min_hurst: float = 0.48,
    min_rs_20d: float = 0.0,
    max_bb_squeeze: float = 45.0,
    max_risk_pct: float = 6.0,
    min_updn_vol: float = 1.25,
    exclude_bank_psu: bool = True,
) -> dict:
    df_meta = _vel_aggregate_signals(sig_df, live_df, lookback_days=lookback_days, exclude_bank_psu=exclude_bank_psu)
    if df_meta.empty:
        return {"error": "No recent signals found in Google Sheet for this lookback window."}

    symbols = df_meta["Symbol"].tolist()
    data_map, nifty_df = _vel_download_market_data(symbols, period="2y")
    nifty_close = nifty_df["Close"] if nifty_df is not None else None
    regime_code, nifty_regime = _vel_nifty_regime(nifty_df)

    feat_map = {sym: _vel_build_features(sym, df_raw, nifty_close) for sym, df_raw in data_map.items()}
    if not feat_map:
        return {"error": "Unable to download 2Y daily OHLCV via yfinance."}

    # Daily cross-sectional percentile ranks across downloaded universe
    panel_df = pd.concat(feat_map.values(), ignore_index=True)
    for col, rcol in [
        ("RS_20D", "RS_20D_Rank"),
        ("RS_60D", "RS_60D_Rank"),
        ("Vol_ZScore", "Vol_Z_Rank"),
        ("UpDn_Vol_10D", "UpDn_Vol_Rank"),
        ("BB_Width_PctRank", "BB_Width_Rank"),
        ("ATR_Pct", "ATR_Pct_Rank"),
        ("Dist_52WH_Pct", "Dist_52WH_Rank"),
    ]:
        panel_df[rcol] = panel_df.groupby("Date")[col].rank(pct=True)

    model_obj = _vel_train_or_load_ensemble(panel_df)
    model_metrics = model_obj["metrics"]
    latest_by_sym = panel_df.sort_values("Date").groupby("Symbol").tail(1).set_index("Symbol")

    candidates: list[dict] = []
    for _, meta_row in df_meta.iterrows():
        sym = meta_row["Symbol"]
        df_f = feat_map.get(sym)
        if df_f is None or len(df_f) < 120 or sym not in latest_by_sym.index:
            continue
        latest = latest_by_sym.loc[sym]
        if latest[VELOCITY_MODEL_FEATURES].isna().any():
            continue
        if float(latest["Avg_Turnover_Cr"]) < 5.0 or float(latest["Close"]) <= float(latest["SMA50"]):
            continue
        if float(latest["ATR_Pct"]) < float(min_atr_pct) or float(latest["Ext_EMA20_ATR"]) > float(max_ext_atr):
            continue

        # Gate 1: Weekly Trend Alignment
        w_ok, w_rsi = _vel_check_weekly_alignment(df_f)
        if not w_ok:
            continue

        # Daily HH/HL Structure
        hhhl = _vel_detect_hh_hl(df_f, lookback=90)
        if not hhhl["Is_HH_HL"]:
            continue

        # Gate 2: Institutional Accumulation & Candle Control
        up_dn_vol, is_pp = _vel_check_accumulation(df_f)
        if up_dn_vol < float(min_updn_vol) or float(latest["Close_In_Range"]) < 0.55:
            continue

        # Gate 3: Hard Pre-Ranking Quality Gates
        rs_20d = float(latest["RS_20D"])
        rs_accel = float(latest["RS_Accel"])
        bb_sqz_pct = float(latest["BB_Width_PctRank"]) * 100.0
        hurst = _vel_compute_hurst(df_f["Close"].iloc[-80:].values)
        if hurst < float(min_hurst) or rs_20d <= float(min_rs_20d) or rs_accel <= -1.0 or bb_sqz_pct > float(max_bb_squeeze):
            continue

        # Gate 4: Risk Cap & Overhead Supply / Runway Check
        ltp = float(latest["Close"])
        atr14 = float(latest["ATR14"])
        low_10d = float(df_f["Low"].iloc[-10:].min())
        sl = min(round(max(low_10d * 0.995, ltp - (1.5 * atr14)), 2), round(ltp * 0.985, 2))
        risk_per_share = max(ltp - sl, 0.05)
        risk_pct = (risk_per_share / ltp) * 100.0
        dist_52wh = float(latest["Dist_52WH_Pct"])
        prior_60d_high = float(df_f["High"].iloc[-63:-3].max()) if len(df_f) >= 63 else float(df_f["High"].iloc[:-1].max())
        if risk_pct > float(max_risk_pct) or not ((dist_52wh >= -3.0) or ((prior_60d_high - ltp) >= (1.5 * risk_per_share))):
            continue

        # Gate 5: Nifty YELLOW Regime Coupling Tightening
        corr_val = float(latest["Corr_Nifty"]) if pd.notna(latest["Corr_Nifty"]) else 0.0
        beta_val = float(latest["Beta_60D"]) if pd.notna(latest["Beta_60D"]) else 1.0
        if regime_code == "YELLOW" and (corr_val >= 0.45 or rs_20d <= 3.0):
            continue

        X_now = latest[VELOCITY_MODEL_FEATURES].values.reshape(1, -1)
        prob_top30 = _vel_predict_prob(model_obj, X_now)

        qty = max(1, math.floor(VELOCITY_MAX_RISK_INR / risk_per_share))
        target_px = round(ltp + (VELOCITY_DEFAULT_RR * risk_per_share), 2)
        ev_r = (prob_top30 * 1.5) - ((1.0 - prob_top30) * 1.0)

        candidates.append({
            "Symbol": sym,
            "P_Fast_Move_Pct": round(prob_top30 * 100.0, 1),
            "EV_R": round(ev_r, 2),
            "Hurst_60": round(hurst, 2),
            "W_RSI": w_rsi,
            "RS_20D_Pct": round(rs_20d, 2),
            "RS_Accel": round(rs_accel, 2),
            "UpDn_Vol": up_dn_vol,
            "Vol_Z": round(float(latest["Vol_ZScore"]), 2),
            "Pocket_Pivot": "YES" if is_pp else "NO",
            "BB_Squeeze_Pct": round(bb_sqz_pct, 1),
            "ATR_Pct": round(float(latest["ATR_Pct"]), 2),
            "ADX_14": round(float(latest["ADX_14"]), 1),
            "RSI_14": round(float(latest["RSI_14"]), 1),
            "Ext_EMA20_ATR": round(float(latest["Ext_EMA20_ATR"]), 2),
            "Dist_52WH_Pct": round(dist_52wh, 2),
            "Corr_Nifty": round(corr_val, 2),
            "Beta_60D": round(beta_val, 2),
            "Cat_Count": int(meta_row["Category_Count"]),
            "LTP": round(ltp, 2),
            "Stop_Loss": sl,
            "Risk_Pct": round(risk_pct, 2),
            "Target_1_5R": target_px,
            "Qty_500Risk": qty,
            "Categories": meta_row["Categories"],
            "TradingView_URL": _build_tv_link(sym),
        })

    if not candidates:
        return {"error": "No stocks passed all 6 institutional gates. Try relaxing Min Hurst or Lookback Days."}

    df_res = pd.DataFrame(candidates)
    z_prob = _vel_winsorized_zscore(df_res["P_Fast_Move_Pct"])
    z_rs = _vel_winsorized_zscore(df_res["RS_20D_Pct"]) + 0.5 * _vel_winsorized_zscore(df_res["RS_Accel"])
    z_accum = 0.6 * _vel_winsorized_zscore(df_res["UpDn_Vol"]) + 0.4 * _vel_winsorized_zscore(df_res["Vol_Z"])
    z_hurst = _vel_winsorized_zscore(df_res["Hurst_60"])
    z_squeeze = -_vel_winsorized_zscore(df_res["BB_Squeeze_Pct"])
    z_conf = _vel_winsorized_zscore(df_res["Cat_Count"].astype(float))
    pp_bonus = np.where(df_res["Pocket_Pivot"] == "YES", 0.25, 0.0)

    # Gate 6: Auto-AUC Safety Gate
    if model_metrics["val_auc"] >= VELOCITY_AUTO_AUC_THRESHOLD:
        df_res["Vel_ZScore"] = (
            0.35 * z_prob + 0.20 * z_rs + 0.15 * z_accum + 0.10 * z_hurst + 0.10 * z_squeeze + 0.10 * z_conf + pp_bonus
        ).round(2)
    else:
        df_res["Vel_ZScore"] = (
            0.30 * z_rs + 0.22 * z_accum + 0.18 * z_hurst + 0.15 * z_squeeze + 0.15 * z_conf + pp_bonus
        ).round(2)

    df_res = df_res.sort_values(by=["Vel_ZScore", "P_Fast_Move_Pct"], ascending=[False, False]).reset_index(drop=True)
    return {"error": None, "df_ranked": df_res, "model_metrics": model_metrics, "nifty_regime": nifty_regime}


# -----------------------------------------------------------------------------
# 4. SESSION STATE & DATA LOAD
# -----------------------------------------------------------------------------
if "watchlist" not in st.session_state:
    st.session_state.watchlist = load_watchlist_synced()
if "notes" not in st.session_state:
    st.session_state.notes = load_notes_synced()

df_all = load_signals()
df_live_all, live_stream_err = load_live_stream()

# Top Mobile Header + Refresh
h_left, h_right = st.columns([3.2, 1.0])
with h_left:
    st.markdown("### 📱 Market Signals Hub")
with h_right:
    if st.button("🔄 Sync", use_container_width=True, key="mob_top_sync"):
        st.cache_data.clear()
        st.session_state.watchlist = load_watchlist_synced()
        st.session_state.notes = load_notes_synced()
        st.rerun()

# Thumb-Friendly View Selector
VIEW_OPTIONS = [
    "🚀 Velocity Model",
    "✅ Chart Checklist",
    "📊 Signals",
    "⚡ Live Stream",
    "⭐ Watchlist",
    "📝 Notes",
    "🤖 Analytics",
]
active_view = st.selectbox(
    "Navigate",
    options=VIEW_OPTIONS,
    index=0,
    label_visibility="collapsed",
    key="mobile_active_view",
)


def _toggle_watchlist(sym: str) -> None:
    if sym in st.session_state.watchlist:
        st.session_state.watchlist.remove(sym)
    else:
        st.session_state.watchlist.append(sym)
    save_watchlist_synced(st.session_state.watchlist)
    st.rerun()


def _parse_note_kv_rows(note_text: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for raw_line in str(note_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            rows.append((k.strip(), v.strip()))
        else:
            rows.append(("NOTE", line))
    return rows


# -----------------------------------------------------------------------------
# VIEW 1: VELOCITY MODEL (MARKET-NEUTRAL 50/50 ENSEMBLE + 6 INSTITUTIONAL GATES)
# -----------------------------------------------------------------------------
if active_view == "🚀 Velocity Model":
    if not VELOCITY_DEPS_OK:
        st.error(f"Missing packages: {', '.join(_VELOCITY_MISSING_DEPS)}. Add them to requirements.txt.")
    else:
        vel_snaps = load_velocity_snapshots_synced()
        vel_dates = sorted(
            {str(r.get("Snapshot_Date", "")).strip() for r in vel_snaps if str(r.get("Snapshot_Date", "")).strip()},
            reverse=True,
        )
        today_str = datetime.now().strftime("%Y-%m-%d")

        sel_vdate = st.selectbox(
            "Saved Snapshot Date",
            options=vel_dates if vel_dates else ["No Saved Snapshots Yet"],
            index=0,
            key="mob_vel_date",
        )

        with st.expander("⚙️ Model Settings & 6 Institutional Gates", expanded=False):
            m_lookback = st.number_input("Lookback (Days)", 1, 30, 5, 1, key="mob_v_lb")
            m_top_n = st.number_input("Top N Cards", 5, 30, 12, 1, key="mob_v_topn")
            m_min_hurst = st.slider("Min Hurst (Trend Persistence)", 0.20, 0.70, 0.48, 0.02, key="mob_v_hurst")
            m_min_rs = st.number_input("Min RS vs Nifty 20D (%)", -10.0, 20.0, 0.0, 0.5, key="mob_v_rs")
            m_max_sqz = st.slider("Max BB Squeeze % (Anti-Blowoff)", 20.0, 100.0, 45.0, 5.0, key="mob_v_sqz")
            m_max_risk = st.slider("Max Stop-Loss Risk (%)", 3.0, 9.0, 6.0, 0.5, key="mob_v_risk")
            m_min_updn = st.slider("Min 10D Up/Down Volume Ratio", 0.80, 2.50, 1.25, 0.05, key="mob_v_updn")
            m_min_atr = st.number_input("Min Daily ATR (%)", 0.5, 5.0, 1.6, 0.2, key="mob_v_atr")
            m_max_ext = st.slider("Max EMA20 Extension (ATR)", 1.0, 4.0, 2.6, 0.2, key="mob_v_ext")
            m_excl_bp = st.checkbox("Exclude Banks & PSUs", value=True, key="mob_v_excl_bp")

        if st.button(f"⚡ Compute & Save ({today_str})", type="primary", use_container_width=True, key="mob_v_run"):
            with st.spinner("Running 6 Institutional Gates + Market-Neutral 50/50 Ensemble..."):
                res = run_velocity_pipeline_mobile(
                    sig_df=df_all, live_df=df_live_all,
                    lookback_days=int(m_lookback), min_atr_pct=float(m_min_atr),
                    max_ext_atr=float(m_max_ext), min_hurst=float(m_min_hurst),
                    min_rs_20d=float(m_min_rs), max_bb_squeeze=float(m_max_sqz),
                    max_risk_pct=float(m_max_risk), min_updn_vol=float(m_min_updn),
                    exclude_bank_psu=bool(m_excl_bp),
                )
            if res.get("error"):
                st.warning(res["error"])
            else:
                ok, msg = save_velocity_snapshot_synced(
                    today_str, int(m_lookback), res["model_metrics"], res["nifty_regime"], res["df_ranked"]
                )
                (st.success if ok else st.warning)(msg)
                st.rerun()

        if not vel_dates or sel_vdate == "No Saved Snapshots Yet":
            st.info("Tap **⚡ Compute & Save** above to run today's Velocity Model.")
        else:
            rows_day = [r for r in vel_snaps if str(r.get("Snapshot_Date", "")).strip() == sel_vdate]
            if rows_day:
                vdf = pd.DataFrame(rows_day)
                for nc in [
                    "Model_AUC", "Base_Rate_Pct", "Vel_ZScore", "P_Fast_Move_Pct", "EV_R",
                    "Hurst_60", "W_RSI", "RS_20D_Pct", "RS_Accel", "UpDn_Vol", "Vol_Z",
                    "BB_Squeeze_Pct", "ATR_Pct", "Ext_EMA20_ATR", "Corr_Nifty", "Beta_60D",
                    "Cat_Count", "LTP", "Stop_Loss", "Risk_Pct", "Target_1_5R", "Qty_500Risk",
                ]:
                    if nc in vdf.columns:
                        vdf[nc] = pd.to_numeric(vdf[nc], errors="coerce").fillna(0.0)
                vdf = vdf.sort_values(by=["Vel_ZScore", "P_Fast_Move_Pct"], ascending=[False, False]).reset_index(drop=True)

                meta0 = vdf.iloc[0]
                auc_val = float(meta0.get("Model_AUC", 0.0))
                regime_txt = str(meta0.get("Nifty_Regime", "N/A"))
                ml_mode = "ML Active (35%)" if auc_val >= VELOCITY_AUTO_AUC_THRESHOLD else "Auto-AUC Gate: ML 0% (Pure Quant)"

                st.caption(f"**Regime:** `{regime_txt}` | **AUC:** `{auc_val:.4f}` | **{ml_mode}**")

                # 2x2 KPI Grid
                pp_cnt = int((vdf.get("Pocket_Pivot", pd.Series([], dtype=str)).astype(str).str.upper() == "YES").sum())
                r1c1, r1c2 = st.columns(2)
                r1c1.metric("Elite Passing Stocks", len(vdf))
                r1c2.metric("Pocket Pivots", pp_cnt)
                r2c1, r2c2 = st.columns(2)
                r2c1.metric("Trending (H ≥ 0.55)", int((vdf["Hurst_60"] >= 0.55).sum()))
                r2c2.metric("Saved Days", len(vel_dates))

                for _, r in vdf.head(int(m_top_n)).iterrows():
                    sym = str(r["Symbol"])
                    tv_url = _build_tv_link(sym)
                    watched = sym in st.session_state.watchlist
                    pp_pill = '<span class="pill-badge pill-amber">Pocket Pivot</span>' if str(r.get("Pocket_Pivot", "")).upper() == "YES" else ""
                    with st.container(border=True):
                        st.markdown(
                            f'<a class="sym-link" href="{tv_url}" target="_blank">{sym} ↗</a> '
                            f'<span class="pill-badge pill-green">Vel Z {r["Vel_ZScore"]:.2f}</span>'
                            f'<span class="pill-badge">P(Top30) {r["P_Fast_Move_Pct"]:.0f}%</span>'
                            f'{pp_pill}',
                            unsafe_allow_html=True,
                        )
                        st.markdown(
                            f"**LTP:** ₹{r['LTP']:,.2f} | **SL:** ₹{r['Stop_Loss']:,.2f} (`{r['Risk_Pct']:.1f}%`) | "
                            f"**1.5R:** ₹{r['Target_1_5R']:,.2f} | **Qty:** `{int(r['Qty_500Risk'])}`"
                        )
                        st.caption(
                            f"Hurst `{r['Hurst_60']:.2f}` | W-RSI `{r.get('W_RSI', 0):.0f}` | "
                            f"RS 20D `{r['RS_20D_Pct']:+.1f}%` (Accel `{r['RS_Accel']:+.1f}`) | "
                            f"Up/Dn `{r.get('UpDn_Vol', 0):.2f}` | Vol Z `{r['Vol_Z']:+.2f}` | "
                            f"Sqz `{r['BB_Squeeze_Pct']:.0f}%` | Corr `{r['Corr_Nifty']:.2f}` | Cats ({int(r['Cat_Count'])}): {r['Categories']}"
                        )
                        b1, b2 = st.columns(2)
                        if b1.button("★ Watching" if watched else "☆ Watchlist", key=f"mv_wl_{sym}", use_container_width=True):
                            _toggle_watchlist(sym)
                        if b2.button("✅ Audit Chart", key=f"mv_chk_{sym}", use_container_width=True):
                            st.session_state["checklist_target_sym"] = sym
                            st.session_state["mobile_active_view"] = "✅ Chart Checklist"
                            st.rerun()


# -----------------------------------------------------------------------------
# VIEW 2: CHART VERIFICATION CHECKLIST (6-GATE MOBILE AUDIT)
# -----------------------------------------------------------------------------
elif active_view == "✅ Chart Checklist":
    vel_snaps = load_velocity_snapshots_synced()
    vel_dates = sorted(
        {str(r.get("Snapshot_Date", "")).strip() for r in vel_snaps if str(r.get("Snapshot_Date", "")).strip()},
        reverse=True,
    )
    if not vel_dates:
        st.info("Run the **🚀 Velocity Model** first to populate top-ranked names for chart verification.")
    else:
        c_date = st.selectbox("Snapshot Date", options=vel_dates, index=0, key="mob_chk_date")
        day_rows = [r for r in vel_snaps if str(r.get("Snapshot_Date", "")).strip() == c_date]
        vdf = pd.DataFrame(day_rows)
        for nc in ["Vel_ZScore", "P_Fast_Move_Pct", "Hurst_60", "W_RSI", "RS_20D_Pct", "RS_Accel", "UpDn_Vol", "Vol_Z", "BB_Squeeze_Pct", "Ext_EMA20_ATR", "Corr_Nifty", "Beta_60D", "LTP", "Stop_Loss", "Risk_Pct", "Target_1_5R", "Qty_500Risk"]:
            if nc in vdf.columns:
                vdf[nc] = pd.to_numeric(vdf[nc], errors="coerce").fillna(0.0)
        vdf = vdf.sort_values(by=["Vel_ZScore", "P_Fast_Move_Pct"], ascending=[False, False]).reset_index(drop=True)
        top_syms = vdf["Symbol"].head(20).tolist()

        default_sym = st.session_state.get("checklist_target_sym", top_syms[0])
        if default_sym not in top_syms:
            default_sym = top_syms[0]
        chk_sym = st.selectbox("Select Stock to Verify", options=top_syms, index=top_syms.index(default_sym), key="mob_chk_sym")
        sr = vdf[vdf["Symbol"] == chk_sym].iloc[0]
        regime_txt = str(sr.get("Nifty_Regime", "N/A"))
        tv_url = _build_tv_link(chk_sym)

        with st.container(border=True):
            st.markdown(f'<a class="sym-link" href="{tv_url}" target="_blank">Open {chk_sym} on TradingView ↗</a>', unsafe_allow_html=True)
            st.markdown(
                f"**LTP:** ₹{sr['LTP']:,.2f} | **SL:** ₹{sr['Stop_Loss']:,.2f} (`{sr['Risk_Pct']:.2f}%`)\n\n"
                f"**1.5R Target:** ₹{sr['Target_1_5R']:,.2f} | **Qty (₹500):** `{int(sr['Qty_500Risk'])}`"
            )
            st.caption(
                f"Vel Z `{sr['Vel_ZScore']:.2f}` | Hurst `{sr['Hurst_60']:.2f}` | "
                f"W-RSI `{sr.get('W_RSI', 0):.0f}` | RS 20D `{sr['RS_20D_Pct']:+.1f}%` | "
                f"Up/Dn `{sr.get('UpDn_Vol', 0):.2f}` | Corr N50 `{sr['Corr_Nifty']:.2f}`"
            )

        kp = f"mchk_{c_date}_{chk_sym}"
        g1 = st.checkbox(f"1. Index Regime & Coupling OK ({regime_txt}; Corr {sr['Corr_Nifty']:.2f})", key=f"{kp}_1")
        g2 = st.checkbox("2. 1D / 4H HH-HL Structure Visually Clean & Unbroken", key=f"{kp}_2")
        g3 = st.checkbox(f"3. Clear Runway to ₹{sr['Target_1_5R']:,.2f} Before Overhead Supply", key=f"{kp}_3")
        g4 = st.checkbox(f"4. Trigger Candle / Volume Thrust Confirmed (Vol Z {sr['Vol_Z']:+.2f})", key=f"{kp}_4")
        g5 = st.checkbox(f"5. Stop Loss ₹{sr['Stop_Loss']:,.2f} ({sr['Risk_Pct']:.2f}%) Below Real Structure", key=f"{kp}_5")
        g6 = st.checkbox(f"6. 1H / 15m Not Chasing (Ext {sr['Ext_EMA20_ATR']:.2f} ATR) & OCO Qty {int(sr['Qty_500Risk'])} Ready", key=f"{kp}_6")

        passed = sum([g1, g2, g3, g4, g5, g6])
        verdict = "READY FOR EXECUTION" if passed >= 5 else ("WAIT FOR TRIGGER" if passed >= 3 else "SKIP / REJECT")
        st.markdown(f"#### Score: `{passed} / 6` — **{verdict}**")

        c1, c2 = st.columns(2)
        if c1.button("💾 Save to Notes", type="primary", use_container_width=True, key=f"{kp}_save"):
            st.session_state.notes[chk_sym] = "\n".join([
                f"DATE: {c_date}",
                f"SOURCE: Velocity Model (Vel Z {sr['Vel_ZScore']:.2f} | Hurst {sr['Hurst_60']:.2f})",
                f"CHECKLIST: {passed}/6 — {verdict}",
                f"NIFTY_REGIME: {regime_txt}",
                f"ENTRY_LTP: ₹{sr['LTP']:.2f}",
                f"STOP_LOSS: ₹{sr['Stop_Loss']:.2f}",
                f"RISK_PCT: {sr['Risk_Pct']:.2f}%",
                f"TARGET_1_5R: ₹{sr['Target_1_5R']:.2f}",
                f"QTY_RS500: {int(sr['Qty_500Risk'])}",
                f"CORR_NIFTY: {sr['Corr_Nifty']:.2f} | Beta {sr['Beta_60D']:.2f}",
                f"CATEGORIES: {sr['Categories']}",
            ])
            save_notes_synced(st.session_state.notes)
            st.success(f"Saved checklist for {chk_sym} to Notes.")
        watched = chk_sym in st.session_state.watchlist
        if c2.button("★ In Watchlist" if watched else "☆ Add Watchlist", use_container_width=True, key=f"{kp}_wl"):
            _toggle_watchlist(chk_sym)


# -----------------------------------------------------------------------------
# VIEW 3: SIGNALS (SHEET1 — MOBILE CARDS)
# -----------------------------------------------------------------------------
elif active_view == "📊 Signals":
    if df_all.empty:
        st.info("No signals available.")
    else:
        dates = sorted(df_all["Date"].replace("", pd.NA).dropna().unique(), reverse=True)
        with st.expander("🔍 Filter Signals", expanded=False):
            sel_date = st.selectbox("Date", options=["Latest Session", "All Dates"] + dates, index=0, key="mob_sig_date")
            strats = sorted(df_all["Strategy"].replace("", pd.NA).dropna().unique())
            sel_strats = st.multiselect("Strategies", options=strats, default=strats, key="mob_sig_strats")
            only_ready = st.checkbox("Ready Setups Only", value=False, key="mob_sig_ready")
            only_wl = st.checkbox("Watchlist Only", value=False, key="mob_sig_wl")

        dv = df_all.copy()
        if sel_date == "Latest Session" and dates:
            dv = dv[dv["Date"] == dates[0]]
        elif sel_date not in {"Latest Session", "All Dates"}:
            dv = dv[dv["Date"] == sel_date]
        if sel_strats:
            dv = dv[dv["Strategy"].isin(sel_strats)]
        if only_ready:
            dv = dv[dv["Action"].str.contains("Ready", case=False, na=False)]
        if only_wl:
            dv = dv[dv["Symbol"].isin(st.session_state.watchlist)]

        dv = dv.sort_values(by=["Date", "Hits", "R2"], ascending=[False, False, False])
        k1, k2 = st.columns(2)
        k1.metric("Matching Signals", len(dv))
        k2.metric("Ready Setups", int(dv["Action"].str.contains("Ready", case=False, na=False).sum()))

        for idx, r in dv.head(40).iterrows():
            sym = r["Symbol"]
            watched = sym in st.session_state.watchlist
            with st.container(border=True):
                st.markdown(
                    f'<a class="sym-link" href="{r["Chart"]}" target="_blank">{sym} ↗</a> '
                    f'<span class="pill-badge">{r["Strategy"]}</span>'
                    f'<span class="pill-badge pill-green">{r["Action"]}</span>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f"**LTP:** ₹{r['LTP']:,.2f} | **SL:** ₹{r['SL']:,.2f} (`{r['Risk_Pct']:.1f}%`) | "
                    f"**R²:** {r['R2']:.2f} | **RSI:** {r['RSI']:.0f}"
                )
                st.caption(f"{r['Date']} ({r['Time']}) | 52WH Dist: {r['Dist_Pct']:.1f}% | Turnover: ₹{r['Turnover']:.1f} Cr | Hits: {r['Hits']}")
                if st.button("★ Watching" if watched else "☆ Shortlist", key=f"msig_wl_{idx}_{sym}", use_container_width=True):
                    _toggle_watchlist(sym)


# -----------------------------------------------------------------------------
# VIEW 4: LIVE STREAM ("Signals" TAB — MOBILE CARDS)
# -----------------------------------------------------------------------------
elif active_view == "⚡ Live Stream":
    if live_stream_err:
        st.warning(live_stream_err)
    elif df_live_all.empty:
        st.info("No live stream records found.")
    else:
        l_dates = sorted(df_live_all["Date"].replace("", pd.NA).dropna().unique(), reverse=True)
        l_cats = sorted(df_live_all["Category"].replace("", pd.NA).dropna().unique())
        with st.expander("🔍 Filter Live Stream", expanded=False):
            sel_ldate = st.selectbox("Date", options=(["Latest"] + l_dates + ["All Dates"]), index=0, key="mob_live_date")
            sel_lcats = st.multiselect("Category", options=l_cats, default=l_cats, key="mob_live_cats")

        dl = df_live_all.copy()
        if sel_ldate == "Latest" and l_dates:
            dl = dl[dl["Date"] == l_dates[0]]
        elif sel_ldate not in {"Latest", "All Dates"}:
            dl = dl[dl["Date"] == sel_ldate]
        if sel_lcats:
            dl = dl[dl["Category"].isin(sel_lcats)]

        k1, k2 = st.columns(2)
        k1.metric("Alerts Shown", len(dl))
        k2.metric("Unique Symbols", int(dl["Symbol"].nunique()) if "Symbol" in dl.columns else 0)

        for idx, r in dl.head(40).iterrows():
            sym = str(r.get("Symbol", "")).strip()
            tv_url = _build_tv_link(sym)
            watched = sym in st.session_state.watchlist
            close_val = r.get("Close", r.get("LTP", ""))
            rsi_val = r.get("RSI_14", r.get("RSI", ""))
            rvol_val = r.get("Vol_Ratio_20D", "")
            with st.container(border=True):
                st.markdown(
                    f'<a class="sym-link" href="{tv_url}" target="_blank">{sym} ↗</a> '
                    f'<span class="pill-badge">{r.get("Category", "")}</span>',
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"Date: {r.get('Date', '')} | Close: {close_val} | RSI: {rsi_val} | RVOL: {rvol_val} | Hits: {r.get('Day_Hits', 1)}"
                )
                if st.button("★ Watching" if watched else "☆ Shortlist", key=f"mlive_wl_{idx}_{sym}", use_container_width=True):
                    _toggle_watchlist(sym)


# -----------------------------------------------------------------------------
# VIEW 5: WATCHLIST (SYNCED WITH GOOGLE SHEETS)
# -----------------------------------------------------------------------------
elif active_view == "⭐ Watchlist":
    all_syms = sorted(
        set(
            (df_all["Symbol"].dropna().tolist() if not df_all.empty else [])
            + (df_live_all["Symbol"].dropna().tolist() if not df_live_all.empty and "Symbol" in df_live_all.columns else [])
        )
    )
    add_sym = st.selectbox("Add Symbol", options=[""] + all_syms, index=0, key="mob_wl_add_sel")
    if st.button("➕ Add to Watchlist", type="primary", use_container_width=True, key="mob_wl_add_btn") and add_sym:
        if add_sym not in st.session_state.watchlist:
            st.session_state.watchlist.append(add_sym)
            save_watchlist_synced(st.session_state.watchlist)
            st.rerun()

    if not st.session_state.watchlist:
        st.info("Your watchlist is empty.")
    else:
        for sym in list(dict.fromkeys(st.session_state.watchlist)):
            tv_url = _build_tv_link(sym)
            sig_m = df_all[df_all["Symbol"] == sym].sort_values(by=["Date", "Time"], ascending=[False, False]) if not df_all.empty else pd.DataFrame()
            with st.container(border=True):
                st.markdown(f'<a class="sym-link" href="{tv_url}" target="_blank">{sym} ↗</a>', unsafe_allow_html=True)
                if not sig_m.empty:
                    r0 = sig_m.iloc[0]
                    st.caption(f"{r0['Strategy']} | {r0['Action']} | LTP ₹{r0['LTP']:,.2f} | SL ₹{r0['SL']:,.2f} ({r0['Risk_Pct']:.1f}%)")
                if st.button("🗑️ Remove", key=f"mob_wl_rm_{sym}", use_container_width=True):
                    _toggle_watchlist(sym)


# -----------------------------------------------------------------------------
# VIEW 6: NOTES (SINGLE-COLUMN MOBILE READER & EDITOR)
# -----------------------------------------------------------------------------
elif active_view == "📝 Notes":
    noted_syms = sorted([k for k, v in st.session_state.notes.items() if str(v).strip()])
    all_syms = sorted(set(noted_syms + (df_all["Symbol"].dropna().tolist() if not df_all.empty else [])))

    sel_sym = st.selectbox("Select Symbol", options=(noted_syms if noted_syms else all_syms), key="mob_note_sym") if (noted_syms or all_syms) else ""
    if sel_sym:
        tv_url = _build_tv_link(sel_sym)
        st.markdown(f'<a class="sym-link" href="{tv_url}" target="_blank">{sel_sym} ↗</a>', unsafe_allow_html=True)

        existing_txt = st.session_state.notes.get(sel_sym, "")
        if existing_txt:
            kv_rows = _parse_note_kv_rows(existing_txt)
            rows_html = "".join(f"<tr><td class='kv-key-col'>{k}</td><td class='kv-val-col'>{v}</td></tr>" for k, v in kv_rows)
            st.markdown(
                "<div style='background:#f8fafc; border:1px solid #cbd5e1; border-radius:8px; padding:0.5rem 0.7rem;'>"
                f"<table class='kv-align-table'><tbody>{rows_html}</tbody></table></div>",
                unsafe_allow_html=True,
            )

        with st.expander("✏️ Edit / Add Note", expanded=(not bool(existing_txt))):
            draft = st.text_area("Trade Plan Note", value=existing_txt, height=220, key=f"mob_note_ed_{sel_sym}")
            c1, c2 = st.columns(2)
            if c1.button("💾 Save", type="primary", use_container_width=True, key=f"mob_note_sv_{sel_sym}"):
                if draft.strip():
                    st.session_state.notes[sel_sym] = draft.strip()
                else:
                    st.session_state.notes.pop(sel_sym, None)
                save_notes_synced(st.session_state.notes)
                st.success(f"Saved note for {sel_sym}.")
                st.rerun()
            if c2.button("🗑️ Delete", use_container_width=True, key=f"mob_note_dl_{sel_sym}"):
                st.session_state.notes.pop(sel_sym, None)
                save_notes_synced(st.session_state.notes)
                st.rerun()
    else:
        st.info("No notes saved yet.")


# -----------------------------------------------------------------------------
# VIEW 7: ANALYTICS (SAVED AI SNAPSHOTS — MOBILE CARDS)
# -----------------------------------------------------------------------------
elif active_view == "🤖 Analytics":
    snaps = load_ai_snapshots_synced()
    s_dates = sorted(
        {str(r.get("Snapshot_Date", "")).strip() for r in snaps if str(r.get("Snapshot_Date", "")).strip()},
        reverse=True,
    )
    if not s_dates:
        st.info("No saved AI Snapshots found in 'AI_Snapshots'. Run the Analytics tab on desktop to generate today's snapshot.")
    else:
        sel_adate = st.selectbox("AI Snapshot Date", options=s_dates, index=0, key="mob_ai_date")
        a_rows = [r for r in snaps if str(r.get("Snapshot_Date", "")).strip() == sel_adate]
        adf = pd.DataFrame(a_rows)
        for nc in ["AI_Score", "Live_Price", "Stop_Loss", "SL_Risk_Pct", "Target_1_25R", "Live_RSI_14", "Live_RVOL_20D"]:
            if nc in adf.columns:
                adf[nc] = pd.to_numeric(adf[nc], errors="coerce").fillna(0.0)
        adf = adf.sort_values(by="AI_Score", ascending=False)

        qual_cnt = int((adf["Verdict"].astype(str).str.upper() == "QUALIFIED").sum()) if "Verdict" in adf.columns else 0
        k1, k2 = st.columns(2)
        k1.metric("Scrutinized", len(adf))
        k2.metric("AI Qualified", qual_cnt)

        for _, r in adf.iterrows():
            sym = str(r.get("Symbol", "")).strip()
            tv_url = _build_tv_link(sym)
            verd = str(r.get("Verdict", "")).upper()
            pill_cls = "pill-green" if verd == "QUALIFIED" else ("pill-amber" if verd == "WATCH" else "pill-red")
            with st.container(border=True):
                st.markdown(
                    f'<a class="sym-link" href="{tv_url}" target="_blank">{sym} ↗</a> '
                    f'<span class="pill-badge {pill_cls}">{verd} ({r["AI_Score"]:.0f})</span>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f"**Px:** ₹{r['Live_Price']:,.2f} | **SL:** ₹{r['Stop_Loss']:,.2f} (`{r['SL_Risk_Pct']:.1f}%`) | "
                    f"**1.25R:** ₹{r['Target_1_25R']:,.2f}"
                )
                st.caption(f"Trend `{r.get('Trend', '')}` • Mom `{r.get('Momentum', '')}` • Risk `{r.get('Risk_Check', '')}`")
                st.caption(str(r.get("Rationale", "")))
