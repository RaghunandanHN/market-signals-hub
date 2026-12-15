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
    page_title="Market Signals Hub",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {
        padding-top: 2.25rem !important;
        padding-bottom: 0.55rem !important;
        padding-left: 1.0rem !important;
        padding-right: 1.0rem !important;
        max-width: 100% !important;
      }
      div[data-testid="stVerticalBlock"] > div {
        gap: 0.35rem !important;
      }
      div[data-testid="stMetric"] {
        padding: 0.1rem 0.25rem !important;
      }
      div[data-testid="stMetricValue"] {
        font-size: 1.55rem !important;
        line-height: 1.15 !important;
      }
      div[data-testid="stMetricLabel"] {
        font-size: 0.8rem !important;
      }
      section[data-testid="stSidebar"] .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 0.65rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
      }
      section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] > div {
        gap: 0.2rem !important;
      }
      section[data-testid="stSidebar"] .stCheckbox {
        margin-bottom: -0.35rem !important;
      }
      h2 {
        margin-top: 0.15rem !important;
        margin-bottom: 0.15rem !important;
        padding-top: 0.2rem !important;
        font-size: 1.45rem !important;
      }
      h3 {
        margin-top: 0.25rem !important;
        margin-bottom: 0.1rem !important;
        font-size: 0.95rem !important;
      }
      .stTabs [data-baseweb="tab-list"] {
        gap: 0.6rem !important;
        margin-bottom: 0.1rem !important;
      }
      .stTabs [data-baseweb="tab"] {
        padding-top: 0.25rem !important;
        padding-bottom: 0.25rem !important;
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
      div[role="tabpanel"] div[data-testid="stVerticalBlock"] > div {
        gap: 0.22rem !important;
      }
      div[role="tabpanel"] button[data-testid="stBaseButton-secondary"],
      div[role="tabpanel"] button[data-testid="stBaseButton-primary"],
      div[role="tabpanel"] .stButton > button {
        min-height: 1.85rem !important;
        height: 1.85rem !important;
        padding: 0.1rem 0.45rem !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        line-height: 1.1 !important;
        border-radius: 6px !important;
      }
      div[role="tabpanel"] button[data-testid="stBaseButton-secondary"],
      div[role="tabpanel"] .stButton > button[kind="secondary"] {
        background-color: #f8fafc !important;
        color: #1e293b !important;
        border: 1px solid #cbd5e1 !important;
      }
      div[role="tabpanel"] button[data-testid="stBaseButton-secondary"]:hover,
      div[role="tabpanel"] .stButton > button[kind="secondary"]:hover {
        background-color: #e0f2fe !important;
        border-color: #7dd3fc !important;
        color: #0369a1 !important;
      }
      .notes-sym-link {
        color: #0369a1 !important;
        text-decoration: none;
        font-weight: 700;
        font-size: 1.15rem;
      }
      .notes-sym-link:hover {
        text-decoration: underline;
      }
      .kv-align-table {
        width: 100%;
        border-collapse: collapse;
        border: none !important;
        background: transparent !important;
        margin-top: 0.25rem;
      }
      .kv-align-table tr {
        border: none !important;
        background: transparent !important;
      }
      .kv-align-table td {
        border: none !important;
        border-color: transparent !important;
        background: transparent !important;
        padding: 0.22rem 0.5rem 0.22rem 0 !important;
        vertical-align: top;
        font-size: 0.88rem;
        line-height: 1.35;
      }
      .kv-key-col {
        color: #0369a1 !important;
        font-weight: 600;
        white-space: nowrap;
        width: 24%;
      }
      .kv-val-col {
        color: #0f172a !important;
        font-weight: 400;
        word-break: break-word;
      }
      /* High-visibility active row hover for Glide Data Grid (st.data_editor / st.dataframe) & HTML tables */
      [data-testid="stTable"] tbody tr:hover,
      table tbody tr:hover {
        background-color: #dbeafe !important;
        transition: background-color 0.12s ease-in-out;
      }
      [data-testid="stDataFrame"] [role="row"]:hover,
      [data-testid="stDataEditor"] [role="row"]:hover,
      .dvn-scroller [role="row"]:hover,
      [data-testid="stDataFrame"] .glideDataEditor [role="row"]:hover,
      [data-testid="stDataEditor"] .glideDataEditor [role="row"]:hover {
        background-color: #dbeafe !important;
      }
      [data-testid="stDataFrame"] [role="gridcell"]:hover,
      [data-testid="stDataEditor"] [role="gridcell"]:hover,
      .dvn-scroller [role="gridcell"]:hover {
        background-color: #bfdbfe !important;
        color: #0f172a !important;
      }
      #hnr-grid-row-hover-overlay {
        position: fixed;
        pointer-events: none;
        z-index: 9998;
        background-color: rgba(14, 165, 233, 0.16);
        border-top: 1.5px solid rgba(2, 132, 199, 0.55);
        border-bottom: 1.5px solid rgba(2, 132, 199, 0.55);
        box-sizing: border-box;
        display: none;
        transition: top 0.04s linear, height 0.04s linear;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

CSV_FILE = "signals_log.csv"
WATCHLIST_FILE = "watchlist_store.json"
NOTES_FILE = "notes_store.json"
FILTER_PREFS_FILE = "filter_prefs_store.json"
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
QUANT_TAB_NAME = "Quant"
OHLCV_CACHE_TAB_NAME = "OHLCV_Cache"
OHLCV_CACHE_HEADERS = ["Symbol", "Date", "Open", "High", "Low", "Close", "Volume", "Updated_At"]
OHLCV_LOCAL_CACHE_FILE = "ohlcv_cache_store.json"
CONFIG_HEADERS = ["Key_Name", "Key_Value", "Updated_At"]

AI_SNAPSHOT_HEADERS = [
    "Snapshot_Date",
    "Saved_At",
    "Window_Range",
    "AI_Model",
    "Is_Winner",
    "Verdict",
    "AI_Score",
    "Symbol",
    "Source_Tag",
    "Trend",
    "Momentum",
    "Risk_Check",
    "Live_Price",
    "Signal_LTP",
    "Stop_Loss",
    "SL_Risk_Pct",
    "Target_1_25R",
    "Live_RSI_14",
    "Live_RVOL_20D",
    "ATR_14_Pct",
    "Best_R2",
    "Turnover_Cr",
    "Categories",
    "Events_4W",
    "Actionable_4W",
    "Rationale",
]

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

EXCLUDED_BANK_PSU_SYMBOLS = {
    "HDFCBANK",
    "ICICIBANK",
    "SBIN",
    "AXISBANK",
    "KOTAKBANK",
    "INDUSINDBK",
    "BANKBARODA",
    "PNB",
    "IDFCFIRSTB",
    "FEDERALBNK",
    "BANDHANBNK",
    "AUBANK",
    "RBLBANK",
    "YESBANK",
    "CANBK",
    "UNIONBANK",
    "INDIANB",
    "BANKINDIA",
    "MAHABANK",
    "UCOBANK",
    "CENTRALBK",
    "IOB",
    "PSB",
    "NTPC",
    "POWERGRID",
    "COALINDIA",
    "IOC",
    "BPCL",
    "HPCL",
    "GAIL",
    "ONGC",
    "OIL",
    "HAL",
    "BEL",
    "BHEL",
    "RECLTD",
    "PFC",
    "IRCTC",
    "RVNL",
    "IRFC",
    "CONCOR",
    "NMDC",
    "SAIL",
    "VEDL",
    "NHPC",
    "SJVN",
    "COCHINSHIP",
    "MAZDOCK",
    "BDL",
}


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
        ws = sh.add_worksheet(title=tab_name, rows=rows, cols=max(len(headers), 4))
        ws.update([headers], value_input_option="USER_ENTERED")
    return ws


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_gemini_keys_from_sheet(
    sheet_name: str, sheet_id: str, sa_file: str
) -> tuple[list[str], str | None]:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return [], "Google Sheets credentials not configured for 'Config' tab."
    try:
        sh = (
            gc.open_by_key(sheet_id.strip())
            if sheet_id and sheet_id.strip()
            else gc.open(sheet_name)
        )
        ws = _get_or_create_worksheet(sh, CONFIG_TAB_NAME, CONFIG_HEADERS, rows=100)
        all_values = ws.get_all_values()
        if not all_values:
            return [], f"'{CONFIG_TAB_NAME}' tab is empty."

        keys: list[str] = []
        headers_row = [str(h).strip().lower() for h in all_values[0]]
        preferred_idx = [
            idx
            for idx, h in enumerate(headers_row)
            if any(
                token in h
                for token in ["key_value", "value", "api_key", "gemini", "key"]
            )
            and "name" not in h
        ]

        for row in all_values[1:]:
            if not row:
                continue
            ordered_cells = [row[i] for i in preferred_idx if i < len(row)] + [
                cell for idx, cell in enumerate(row) if idx not in preferred_idx
            ]
            for cell in ordered_cells:
                token = str(cell or "").strip()
                if (
                    (token.startswith("AIza") or token.startswith("AQ."))
                    and len(token) >= 20
                    and token not in keys
                ):
                    keys.append(token)

        if not keys:
            return (
                [],
                f"No Gemini API keys found in '{CONFIG_TAB_NAME}' tab (add rows with Key_Name and Key_Value).",
            )
        return keys, None
    except Exception as exc:
        return [], f"Unable to read '{CONFIG_TAB_NAME}' tab: {exc}"


def load_gemini_keys_synced() -> tuple[list[str], str | None]:
    return _fetch_gemini_keys_from_sheet(
        GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
    )


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_watchlist_from_sheet(
    sheet_name: str, sheet_id: str, sa_file: str
) -> list[str] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = (
        gc.open_by_key(sheet_id.strip())
        if sheet_id and sheet_id.strip()
        else gc.open(sheet_name)
    )
    ws = _get_or_create_worksheet(sh, WATCHLIST_TAB_NAME, ["Symbol", "Updated_At"])
    records = ws.get_all_records()
    symbols: list[str] = []
    for rec in records:
        sym = str(rec.get("Symbol", "")).strip()
        if sym and sym not in symbols:
            symbols.append(sym)
    return symbols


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
        sym = str(rec.get("Symbol", "")).strip()
        note_val = str(rec.get("Note", "")).strip()
        if sym and note_val:
            notes_map[sym] = note_val
    return notes_map


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_ai_snapshots_from_sheet(
    sheet_name: str, sheet_id: str, sa_file: str
) -> list[dict] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = (
        gc.open_by_key(sheet_id.strip())
        if sheet_id and sheet_id.strip()
        else gc.open(sheet_name)
    )
    ws = _get_or_create_worksheet(
        sh, AI_SNAPSHOTS_TAB_NAME, AI_SNAPSHOT_HEADERS, rows=1000
    )
    records = ws.get_all_records()
    return records if records else []


def load_ai_snapshots_synced() -> list[dict]:
    local_snaps = load_json_store(AI_SNAPSHOTS_FILE, [])
    try:
        sheet_snaps = _fetch_ai_snapshots_from_sheet(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if sheet_snaps is not None:
            if not sheet_snaps and local_snaps:
                return local_snaps
            save_json_store(AI_SNAPSHOTS_FILE, sheet_snaps)
            return sheet_snaps
    except Exception as exc:
        st.sidebar.warning(f"AI Snapshots read fallback: {exc}")
    return local_snaps


def save_ai_snapshot_synced(
    snapshot_date: str,
    window_range: str,
    ai_model: str,
    scrutinized_df: pd.DataFrame,
    winner_symbol: str,
) -> tuple[bool, str]:
    if scrutinized_df is None or scrutinized_df.empty:
        return False, "No rows to snapshot."

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_rows: list[dict] = []
    for _, r in scrutinized_df.iterrows():
        sym = str(r.get("Symbol", "")).strip().upper()
        if not sym:
            continue
        new_rows.append({
            "Snapshot_Date": snapshot_date,
            "Saved_At": now_str,
            "Window_Range": window_range,
            "AI_Model": ai_model,
            "Is_Winner": "YES" if sym == winner_symbol else "NO",
            "Verdict": str(r.get("Verdict", "")).strip(),
            "AI_Score": round(float(r.get("AI_Score", 0.0) or 0.0), 1),
            "Symbol": sym,
            "Source_Tag": str(r.get("Source_Tag", "")).strip(),
            "Trend": str(r.get("Trend", "")).strip(),
            "Momentum": str(r.get("Momentum", "")).strip(),
            "Risk_Check": str(r.get("Risk_Check", "")).strip(),
            "Live_Price": round(float(r.get("Live_Price", 0.0) or 0.0), 2),
            "Signal_LTP": round(float(r.get("LTP", 0.0) or 0.0), 2),
            "Stop_Loss": round(float(r.get("SL", 0.0) or 0.0), 2),
            "SL_Risk_Pct": round(float(r.get("SL_Risk_Pct", 0.0) or 0.0), 2),
            "Target_1_25R": round(float(r.get("Target_1_25R", 0.0) or 0.0), 2),
            "Live_RSI_14": round(float(r.get("Latest_RSI", 0.0) or 0.0), 1),
            "Live_RVOL_20D": round(float(r.get("Best_RVOL", 0.0) or 0.0), 2),
            "ATR_14_Pct": round(float(r.get("ATR_14_Pct", 0.0) or 0.0), 2),
            "Best_R2": round(float(r.get("Best_R2", 0.0) or 0.0), 2),
            "Turnover_Cr": round(float(r.get("Turnover_Cr", 0.0) or 0.0), 1),
            "Categories": str(r.get("Categories", "")).strip(),
            "Events_4W": int(r.get("Events_4W", 0) or 0),
            "Actionable_4W": int(r.get("Actionable_4W", 0) or 0),
            "Rationale": str(r.get("Rationale", "")).strip(),
        })

    existing = load_ai_snapshots_synced()
    kept_existing = [
        rec
        for rec in existing
        if str(rec.get("Snapshot_Date", "")).strip() != snapshot_date
    ]
    merged_records = new_rows + kept_existing
    save_json_store(AI_SNAPSHOTS_FILE, merged_records)

    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(
                sh, AI_SNAPSHOTS_TAB_NAME, AI_SNAPSHOT_HEADERS, rows=1000
            )
            matrix = [AI_SNAPSHOT_HEADERS] + [
                [rec.get(h, "") for h in AI_SNAPSHOT_HEADERS]
                for rec in merged_records
            ]
            ws.clear()
            ws.update(matrix, value_input_option="USER_ENTERED")
            _fetch_ai_snapshots_from_sheet.clear()
            return (
                True,
                f"Snapshot for {snapshot_date} synced to '{AI_SNAPSHOTS_TAB_NAME}' tab ({len(new_rows)} stocks).",
            )
    except Exception as exc:
        return (
            False,
            f"Saved locally, but Google Sheets '{AI_SNAPSHOTS_TAB_NAME}' sync failed: {exc}",
        )
    return False, "Google Sheets client unavailable; snapshot saved locally."


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_velocity_snapshots_from_sheet(
    sheet_name: str, sheet_id: str, sa_file: str
) -> list[dict] | None:
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return None
    sh = (
        gc.open_by_key(sheet_id.strip())
        if sheet_id and sheet_id.strip()
        else gc.open(sheet_name)
    )
    ws = _get_or_create_worksheet(
        sh, VELOCITY_SNAPSHOTS_TAB_NAME, VELOCITY_SNAPSHOT_HEADERS, rows=2000
    )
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
        sheet_snaps = _fetch_velocity_snapshots_from_sheet(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if sheet_snaps is not None:
            if not sheet_snaps and local_snaps:
                return local_snaps
            save_json_store(VELOCITY_SNAPSHOTS_FILE, sheet_snaps)
            return sheet_snaps
    except Exception as exc:
        st.sidebar.warning(f"Velocity Snapshots read fallback: {exc}")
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
    kept_existing = [
        rec
        for rec in existing
        if str(rec.get("Snapshot_Date", "")).strip() != snapshot_date
    ]
    merged_records = new_rows + kept_existing
    save_json_store(VELOCITY_SNAPSHOTS_FILE, merged_records)

    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(
                sh, VELOCITY_SNAPSHOTS_TAB_NAME, VELOCITY_SNAPSHOT_HEADERS, rows=2000
            )
            matrix = [VELOCITY_SNAPSHOT_HEADERS] + [
                [rec.get(h, "") for h in VELOCITY_SNAPSHOT_HEADERS]
                for rec in merged_records
            ]
            ws.clear()
            ws.update(matrix, value_input_option="USER_ENTERED")
            _fetch_velocity_snapshots_from_sheet.clear()
            return (
                True,
                f"Velocity snapshot for {snapshot_date} saved to '{VELOCITY_SNAPSHOTS_TAB_NAME}' ({len(new_rows)} passing stocks).",
            )
    except Exception as exc:
        return (
            False,
            f"Saved locally, but Google Sheets '{VELOCITY_SNAPSHOTS_TAB_NAME}' sync failed: {exc}",
        )
    return False, "Google Sheets client unavailable; velocity snapshot saved locally."


def load_watchlist_synced() -> list[str]:
    local_wl = load_json_store(WATCHLIST_FILE, [])
    try:
        sheet_wl = _fetch_watchlist_from_sheet(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if sheet_wl is not None:
            if not sheet_wl and local_wl:
                save_watchlist_synced(local_wl)
                return list(dict.fromkeys(local_wl))
            save_json_store(WATCHLIST_FILE, sheet_wl)
            return sheet_wl
    except Exception as exc:
        st.sidebar.warning(f"Watchlist sheet sync fallback: {exc}")
    return list(dict.fromkeys(local_wl))


def save_watchlist_synced(watchlist_items: list[str]) -> None:
    clean_items = list(
        dict.fromkeys([str(s).strip() for s in watchlist_items if str(s).strip()])
    )
    save_json_store(WATCHLIST_FILE, clean_items)
    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(
                sh, WATCHLIST_TAB_NAME, ["Symbol", "Updated_At"]
            )
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            rows = [["Symbol", "Updated_At"]] + [
                [sym, now_str] for sym in clean_items
            ]
            ws.clear()
            ws.update(rows, value_input_option="USER_ENTERED")
            _fetch_watchlist_from_sheet.clear()
    except Exception as exc:
        st.warning(f"Saved locally, but Google Sheets Watchlist sync failed: {exc}")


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
    except Exception as exc:
        st.sidebar.warning(f"Notes sheet sync fallback: {exc}")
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
    """
    Maps internal screener Action values into two plain-English buckets:
    - 'Ready': immediately actionable setups/breakouts/reclaims
    - 'Wait': coiling bases, pullbacks, or setups waiting for trigger/retest
    """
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
        "Alert Count": "Hits",
        "Alerts": "Hits",
        "Last Seen": "Time",
        "LTP (₹)": "LTP",
        "Stop Loss (₹)": "SL",
        "Stop_Loss": "SL",
        "Risk (%)": "Risk_Pct",
        "52W High (₹)": "52WH",
        "52W High Date": "52W_Date",
        "52W_High_Date": "52W_Date",
        "Dist 52WH (%)": "Dist_Pct",
        "Dist_52WH_Pct": "Dist_Pct",
        "R²": "R2",
        "Smoothness": "R2",
        "Smoothness(R²)": "R2",
        "Daily RSI": "RSI",
        "Turnover (₹Cr)": "Turnover",
        "Turnover_Cr": "Turnover",
        "Market Cap (₹Cr)": "MCap",
        "Today's Volume": "Vol",
        "1W Avg Volume": "1W_Vol",
    }
    df = df.rename(
        columns={k: v for k, v in rename_map.items() if k in df.columns}
    )

    for col in BASE_TABLE_COLUMNS:
        if col not in df.columns:
            if col in {
                "Date",
                "Symbol",
                "Strategy",
                "Action",
                "Time",
                "52W_Date",
                "Chart",
            }:
                df[col] = ""
            else:
                df[col] = 0.0

    for txt_col in ["Date", "Symbol", "Strategy", "Action", "Time", "52W_Date"]:
        df[txt_col] = df[txt_col].astype(str).str.strip()

    df["Hits"] = _clean_num(df["Hits"], default=1).astype(int)
    df["Vol"] = _clean_num(df["Vol"], default=0).astype(int)
    df["1W_Vol"] = _clean_num(df["1W_Vol"], default=0).astype(int)

    for num_col in [
        "LTP",
        "SL",
        "Risk_Pct",
        "Dist_Pct",
        "R2",
        "RSI",
        "Turnover",
        "MCap",
    ]:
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
        st.sidebar.warning(f"Sheet read fallback: {exc}")

    if os.path.exists(CSV_FILE):
        return _normalize_signals(pd.read_csv(CSV_FILE))
    return pd.DataFrame(columns=BASE_TABLE_COLUMNS)


def _parse_indian_cr_value(val) -> float:
    s = str(val).replace("₹", "").replace(",", "").replace("Cr", "").strip()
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
                tail = tail[len(prefix) :]
        return tail.strip()
    return s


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
    m = re.fullmatch(r"(₹\s*)?([+-]?\d[\d,]*(?:\.\d+)?)", trimmed)
    if m:
        prefix = m.group(1) or ""
        return f"{prefix}{_format_indian_number_str(m.group(2))}"
    return trimmed



INDUSTRY_TO_SECTOR = {
    "Drug Manufacturers - Specialty & Generic": "Healthcare",
    "Drug Manufacturers - General": "Healthcare",
    "Biotechnology": "Healthcare",
    "Medical Devices": "Healthcare",
    "Diagnostics & Research": "Healthcare",
    "Banks - Regional": "Financial Services",
    "Banks - Diversified": "Financial Services",
    "Credit Services": "Financial Services",
    "Capital Markets": "Financial Services",
    "Insurance - Life": "Financial Services",
    "Insurance - Property & Casualty": "Financial Services",
    "Auto Parts": "Consumer Cyclical",
    "Auto Manufacturers": "Consumer Cyclical",
    "Specialty Retail": "Consumer Cyclical",
    "Apparel Manufacturing": "Consumer Cyclical",
    "Footwear & Accessories": "Consumer Cyclical",
    "Resorts & Casinos": "Consumer Cyclical",
    "Restaurants": "Consumer Cyclical",
    "Metal Fabrication": "Basic Materials",
    "Steel": "Basic Materials",
    "Aluminum": "Basic Materials",
    "Specialty Chemicals": "Basic Materials",
    "Chemicals": "Basic Materials",
    "Oil & Gas Refining & Marketing": "Energy",
    "Oil & Gas Integrated": "Energy",
    "Oil & Gas E&P": "Energy",
    "Utilities - Regulated Electric": "Utilities",
    "Utilities - Independent Power Producers": "Utilities",
    "Software - Application": "Technology",
    "Software - Infrastructure": "Technology",
    "Information Technology Services": "Technology",
    "Semiconductors": "Technology",
    "Aerospace & Defense": "Industrials",
    "Engineering & Construction": "Industrials",
    "Electrical Equipment & Parts": "Industrials",
    "Industrial Distribution": "Industrials",
    "Railroads": "Industrials",
    "Packaged Foods": "Consumer Defensive",
    "Household & Personal Products": "Consumer Defensive",
    "Beverages - Non-Alcoholic": "Consumer Defensive",
    "Tobacco": "Consumer Defensive",
    "Real Estate Services": "Real Estate",
    "Telecom Services": "Communication Services",
}


def _infer_sector_from_industry(industry_val: str) -> str:
    ind = str(industry_val or "").strip()
    if not ind or ind.upper() in {"N/A", "NA", "NONE", "NAN", "-"}:
        return "N/A"
    if ind in INDUSTRY_TO_SECTOR:
        return INDUSTRY_TO_SECTOR[ind]
    ind_l = ind.lower()
    for k, v in INDUSTRY_TO_SECTOR.items():
        if k.lower() in ind_l or ind_l in k.lower():
            return v
    if any(w in ind_l for w in ["pharma", "drug", "health", "hospital", "biotech", "medical"]):
        return "Healthcare"
    if any(w in ind_l for w in ["bank", "credit", "finance", "finserv", "insurance", "capital", "nbfc", "wealth"]):
        return "Financial Services"
    if any(w in ind_l for w in ["auto", "vehicle", "tyre", "tire", "retail", "apparel", "hotel", "travel", "consumer cycl"]):
        return "Consumer Cyclical"
    if any(w in ind_l for w in ["steel", "metal", "aluminum", "aluminium", "copper", "zinc", "chemical", "mining", "material"]):
        return "Basic Materials"
    if any(w in ind_l for w in ["oil", "gas", "petro", "refin", "energy", "fuel"]):
        return "Energy"
    if any(w in ind_l for w in ["power", "electric", "utility", "utilities", "grid"]):
        return "Utilities"
    if any(w in ind_l for w in ["software", "it ", "tech", "infotech", "cyber", "semiconductor", "digital"]):
        return "Technology"
    if any(w in ind_l for w in ["defense", "defence", "engineering", "construction", "infra", "industrial", "machinery", "cap goods", "capital goods", "logistic", "transport"]):
        return "Industrials"
    if any(w in ind_l for w in ["food", "fmcg", "beverage", "agro", "agri", "dairy", "sugar"]):
        return "Consumer Defensive"
    if any(w in ind_l for w in ["realty", "real estate", "housing", "property"]):
        return "Real Estate"
    if any(w in ind_l for w in ["telecom", "media", "broadcast", "entertainment"]):
        return "Communication Services"
    return ind


def format_indian_number(value, decimals: int = 0, prefix: str = "", suffix: str = "") -> str:
    """Formats numeric values in Indian numbering system (xx,xx,xx,xxx)."""
    if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
        return "N/A"
    try:
        num = float(value)
    except Exception:
        return str(value)
    sign = "-" if num < 0 else ""
    abs_num = abs(num)
    if decimals > 0:
        fixed = f"{abs_num:.{decimals}f}"
        int_part, dec_part = fixed.split(".")
        dec_str = f".{dec_part}"
    else:
        int_part = f"{round(abs_num):d}"
        dec_str = ""
    return f"{sign}{prefix}{_format_indian_number_str(int_part)}{dec_str}{suffix}"


def _parse_note_kv_rows(note_text: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for raw_line in str(note_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ":" in line:
            k_part, v_part = line.split(":", 1)
            key_clean = k_part.strip()
            val_clean = _format_note_value_indian(v_part)
            rows.append((key_clean, val_clean))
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
                df["Date"] = (
                    df[alt].astype(str).str.strip().str.split().str[0]
                )
                break
    if "Date" not in df.columns:
        df["Date"] = ""
    else:
        df["Date"] = df["Date"].astype(str).str.strip()

    if "Category" not in df.columns:
        for alt in ["Strategy", "Setup", "Signal Type", "Type"]:
            if alt in df.columns:
                df["Category"] = df[alt].astype(str).str.strip()
                break
    if "Category" not in df.columns:
        df["Category"] = "Uncategorized"
    else:
        df["Category"] = (
            df["Category"]
            .astype(str)
            .str.strip()
            .replace("", "Uncategorized")
        )

    sym_col = next(
        (c for c in ["Symbol", "Ticker", "Stock"] if c in df.columns), None
    )
    url_col = next(
        (
            c
            for c in ["TradingView_URL", "TradingView", "Chart_URL", "Chart", "Link"]
            if c in df.columns
        ),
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
        df["Symbol"] = [
            _build_tv_link(s, u) for s, u in zip(df["Symbol"], url_series)
        ]

    if "Symbol" in df.columns and not df.empty:
        raw_sym_key = df["Symbol"].apply(_extract_symbol_from_link)
        day_counts = (
            df.assign(_sym=raw_sym_key)
            .groupby(["Date", "Category", "_sym"])["_sym"]
            .transform("count")
        )
        total_counts = (
            df.assign(_sym=raw_sym_key)
            .groupby(["Category", "_sym"])["_sym"]
            .transform("count")
        )
        df["Day_Hits"] = day_counts.astype(int)
        df["Total_Hits"] = total_counts.astype(int)

        time_cols = [
            c for c in ["Date", "Time", "Timestamp"] if c in df.columns
        ]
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
        or c.lower().startswith("tradingview_url")
        or c.lower().startswith("tradingview")
    ]
    if drop_cols:
        df = df.drop(columns=drop_cols)

    skip_numeric = {
        "Date",
        "Time",
        "Timestamp",
        "Last Seen",
        "Symbol",
        "Ticker",
        "Stock",
        "Category",
        "Strategy",
        "Action",
        "Notes",
        "Remarks",
        "52W_Date",
        "52W High Date",
        "High_52W_Date",
        "Sector",
        "Industry",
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
            .str.replace("₹", "", regex=False)
            .str.replace(",", "", regex=False)
            .str.replace("%", "", regex=False)
            .str.replace("Cr", "", regex=False)
            .str.replace("x", "", regex=False)
            .str.strip()
        )
        numeric_vals = pd.to_numeric(cleaned, errors="coerce")
        non_empty_count = (df[col].astype(str).str.strip() != "").sum()
        if non_empty_count > 0 and numeric_vals.notna().sum() >= 0.7 * non_empty_count:
            df[col] = numeric_vals.fillna(0.0)

    # Normalize common typos / aliases for Volume Ratio, RSI_14, Sector, and Industry
    typo_aliases = {
        "Vol_tatio_20D": "Vol_Ratio_20D",
        "vol_tatio_20d": "Vol_Ratio_20D",
        "Vol_ratio_20D": "Vol_Ratio_20D",
        "vol_ratio_20d": "Vol_Ratio_20D",
        "Vol_Ratio": "Vol_Ratio_20D",
        "RVOL": "Vol_Ratio_20D",
        "rsi_14": "RSI_14",
        "RSI": "RSI_14",
        "sector": "Sector",
        "industry": "Industry",
    }
    for src_col, dst_col in typo_aliases.items():
        if src_col in df.columns and src_col != dst_col:
            if dst_col not in df.columns:
                df[dst_col] = df[src_col]
            else:
                # Prefer non-zero / non-N/A values from alias if destination is zero or N/A
                if dst_col in {"Sector", "Industry"}:
                    mask_empty = df[dst_col].astype(str).str.strip().isin(["", "N/A", "None", "nan", "-"])
                    df.loc[mask_empty, dst_col] = df.loc[mask_empty, src_col]
                else:
                    dst_num = pd.to_numeric(df[dst_col], errors="coerce").fillna(0.0)
                    src_num = pd.to_numeric(df[src_col], errors="coerce").fillna(0.0)
                    df[dst_col] = np.where((dst_num == 0.0) & (src_num != 0.0), src_num, dst_num) if np is not None else dst_num

    # Ensure Vol_Ratio_20D and RSI_14 are numeric columns
    for ind_col in ["Vol_Ratio_20D", "RSI_14"]:
        if ind_col in df.columns:
            df[ind_col] = pd.to_numeric(df[ind_col], errors="coerce").fillna(0.0)

    # Compute Vol_Ratio_20D if zero/missing and Volume + 20D avg (or 1W_Vol) is available
    vol_col_name = "Volume" if "Volume" in df.columns else ("Vol" if "Vol" in df.columns else None)
    if vol_col_name is not None:
        vol_series = pd.to_numeric(df[vol_col_name], errors="coerce").fillna(0.0)
        avg20_col = next((c for c in ["Vol_20D_Avg", "Avg_Vol_20D", "20D_Avg_Vol", "1W_Vol"] if c in df.columns), None)
        if avg20_col is not None:
            avg20_series = pd.to_numeric(df[avg20_col], errors="coerce").fillna(0.0)
            if "Vol_Ratio_20D" not in df.columns:
                df["Vol_Ratio_20D"] = 0.0
            vr_cur = pd.to_numeric(df["Vol_Ratio_20D"], errors="coerce").fillna(0.0)
            calc_mask = (vr_cur == 0.0) & (vol_series > 0.0) & (avg20_series > 0.0)
            if calc_mask.any():
                df.loc[calc_mask, "Vol_Ratio_20D"] = (vol_series[calc_mask] / avg20_series[calc_mask]).round(2)

    # Compute RSI_14 per symbol if zero/missing and sufficient close history exists in stream
    price_col_name = next((c for c in ["Close", "LTP", "Price"] if c in df.columns), None)
    if price_col_name is not None and "Symbol" in df.columns and not df.empty:
        if "RSI_14" not in df.columns:
            df["RSI_14"] = 0.0
        rsi_cur = pd.to_numeric(df["RSI_14"], errors="coerce").fillna(0.0)
        if (rsi_cur == 0.0).any():
            sym_keys = df["Symbol"].apply(_extract_symbol_from_link)
            px_series = pd.to_numeric(df[price_col_name], errors="coerce").fillna(0.0)
            temp_df = pd.DataFrame({"_sym": sym_keys, "_px": px_series, "_idx": df.index}).sort_values("_idx")
            for s_k, g in temp_df.groupby("_sym"):
                px_list = [float(x) for x in g["_px"].tolist() if float(x) > 0]
                if len(px_list) > 14:
                    calc_rsi = _compute_wilder_rsi(px_list, 14)
                    if calc_rsi is not None and calc_rsi > 0:
                        for row_idx in g.index:
                            if float(pd.to_numeric(df.loc[row_idx, "RSI_14"], errors="coerce") or 0.0) == 0.0:
                                df.loc[row_idx, "RSI_14"] = float(calc_rsi)

    # Populate Sector from Industry when Sector is N/A or blank
    if "Industry" not in df.columns:
        df["Industry"] = "N/A"
    if "Sector" not in df.columns:
        df["Sector"] = "N/A"
    df["Industry"] = df["Industry"].astype(str).str.strip().replace("", "N/A")
    df["Sector"] = df["Sector"].astype(str).str.strip().replace("", "N/A")
    need_sec_mask = df["Sector"].str.upper().isin(["N/A", "NA", "NONE", "NAN", "-"])
    if need_sec_mask.any():
        df.loc[need_sec_mask, "Sector"] = df.loc[need_sec_mask, "Industry"].apply(_infer_sector_from_industry)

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
    padded_rows = [
        (r + [""] * max(0, max_cols - len(r)))[:max_cols]
        for r in all_vals[1:]
    ]
    raw_df = pd.DataFrame(padded_rows, columns=unique_headers)
    return _normalize_live_stream(raw_df)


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


def _normalize_quant_sheet(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all")
    if df.empty:
        return pd.DataFrame()

    if "Ticker" not in df.columns:
        for alt in ["Symbol", "Stock"]:
            if alt in df.columns:
                df["Ticker"] = df[alt].astype(str).str.strip()
                break
    if "Ticker" not in df.columns:
        return pd.DataFrame()

    df["Ticker"] = df["Ticker"].astype(str).str.strip().str.upper()
    df = df[df["Ticker"] != ""].copy()

    if "TradingView_URL" not in df.columns:
        df["TradingView_URL"] = df["Ticker"].apply(
            lambda s: f"https://www.tradingview.com/chart/?symbol=NSE%3A{s}"
        )
    else:
        df["TradingView_URL"] = [
            _build_tv_link(sym, raw_u)
            for sym, raw_u in zip(df["Ticker"], df["TradingView_URL"])
        ]

    df["Stock_Link"] = df["TradingView_URL"]

    for txt_col in [
        "Run_Timestamp",
        "Recommended_Status",
        "Decision_Note",
        "Sector",
        "Industry",
        "Sector_State",
        "Latest_Date",
        "High_52W_Date",
    ]:
        if txt_col not in df.columns:
            df[txt_col] = ""
        else:
            df[txt_col] = df[txt_col].astype(str).str.strip()

    if "Latest_Date" in df.columns:
        missing_dt = df["Latest_Date"] == ""
        if missing_dt.any() and "Run_Timestamp" in df.columns:
            df.loc[missing_dt, "Latest_Date"] = (
                df.loc[missing_dt, "Run_Timestamp"].str.split().str[0]
            )

    int_cols = [
        "Diag_Rank",
        "Sector_Rank",
        "Qty_PerTradeCap",
        "Qty_TotalPortCap",
        "Sample_Size_N",
        "Stock_Own_Matches",
    ]
    for col in int_cols:
        if col not in df.columns:
            df[col] = 0
        else:
            df[col] = _clean_num(df[col], default=0.0).astype(int)

    float_cols = [
        "Market_Cap_Cr",
        "Sector_Rel_20D_Pct",
        "Close",
        "Ref_Entry_Rs",
        "Stop_Loss_Rs",
        "Target_Rs",
        "High_52W_Rs",
        "Dist_52W_High_Pct",
        "NetLoss_PerTrade_Rs",
        "TaxesAndSlip_Rs",
        "NetLoss_TotalPort_Rs",
        "Capital_Req_Rs",
        "ATR14",
        "ATR_Pct",
        "RSI14",
        "ADX14",
        "Residual_Sharpe_60D",
        "Mom_Sharpe_60D",
        "FIP_Score",
        "Up_Down_Vol_Ratio",
        "Stock_Alpha_Score",
        "Composite_Mom_Score",
        "KNN_Win_Prob_Pct",
        "LogReg_Prob_Pct",
        "RF_Prob_Pct",
        "LGBM_Prob_Pct",
        "ML_Ensemble_Prob_Pct",
        "ML_Applied_Weight_Pct",
        "Combined_Win_Prob_Pct",
        "MW_P_Value",
        "Welch_P_Value",
        "Binom_P_Value",
        "P_Value",
        "Avg_Win_Pct",
        "Avg_Loss_Pct",
        "Median_MFE_Pct",
        "Median_MAE_Pct",
        "Avg_Days_Held",
        "Net_EV_Pct",
        "Next_Day_Avg_Ret_Pct",
        "Profit_Factor",
    ]
    for col in float_cols:
        if col not in df.columns:
            df[col] = 0.0
        else:
            df[col] = _clean_num(df[col], default=0.0)

    if "Statistically_Significant" in df.columns:
        df["Statistically_Significant"] = (
            df["Statistically_Significant"]
            .astype(str)
            .str.strip()
            .str.upper()
            .isin({"TRUE", "1", "YES"})
        )
    else:
        df["Statistically_Significant"] = False

    entry_safe = df["Ref_Entry_Rs"].replace(0, pd.NA)
    df["Risk_Pct_Calc"] = (
        ((df["Ref_Entry_Rs"] - df["Stop_Loss_Rs"]) / entry_safe) * 100.0
    ).fillna(0.0).round(2)
    df["Reward_Pct_Calc"] = (
        ((df["Target_Rs"] - df["Ref_Entry_Rs"]) / entry_safe) * 100.0
    ).fillna(0.0).round(2)
    risk_safe = (df["Ref_Entry_Rs"] - df["Stop_Loss_Rs"]).replace(0, pd.NA)
    df["RR_Ratio"] = (
        (df["Target_Rs"] - df["Ref_Entry_Rs"]) / risk_safe
    ).fillna(0.0).round(2)

    df["Verdict_Clean"] = df["Recommended_Status"].apply(
        lambda s: "✅ BUY NEXT OPEN"
        if "RECOMMENDED" in str(s).upper() and "NOT RECOMMENDED" not in str(s).upper()
        else "👀 WATCHLIST"
    )
    df["Plain_Reason"] = df["Decision_Note"].apply(
        lambda note: "Passed all statistical, trend & risk gates"
        if str(note).strip() == "ALL_GATES_PASSED"
        else str(note).strip()
    )
    df["Sector_Trend_Clean"] = df["Sector_State"].replace({
        "LEADING": "Leading",
        "WAITING_FOR_TURN": "Coiled Turn",
        "WEAKENING": "Weakening",
        "LAGGING": "Lagging",
    })

    return df


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_quant_df(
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
    ws = sh.worksheet(QUANT_TAB_NAME)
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
    padded_rows = [
        (r + [""] * max(0, max_cols - len(r)))[:max_cols]
        for r in all_vals[1:]
    ]
    raw_df = pd.DataFrame(padded_rows, columns=unique_headers)
    return _normalize_quant_sheet(raw_df)


def load_quant_data() -> tuple[pd.DataFrame, str | None]:
    try:
        q_df = _fetch_quant_df(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        if q_df is not None:
            return q_df, None
        return pd.DataFrame(), "Google Sheets credentials not configured."
    except Exception as exc:
        return pd.DataFrame(), f"Unable to read '{QUANT_TAB_NAME}' tab: {exc}"


def _is_bank_or_psu(sym: str, sector: str = "", industry: str = "") -> bool:
    s_up = str(sym or "").upper().strip()
    if not s_up:
        return False
    if s_up in EXCLUDED_BANK_PSU_SYMBOLS:
        return True
    meta = f"{sector} {industry}".upper()
    if "BANK" in meta or "PSU" in meta:
        return True
    return False


def _extract_json_block(raw_text: str) -> dict | None:
    txt = str(raw_text or "").strip()
    if not txt:
        return None
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", txt, flags=re.DOTALL)
    candidate = fenced.group(1) if fenced else txt
    try:
        return json.loads(candidate)
    except Exception:
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(candidate[start : end + 1])
            except Exception:
                return None
    return None


def _compute_wilder_rsi(closes: list[float], period: int = 14) -> float | None:
    if len(closes) <= period:
        return None
    deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(d, 0.0) for d in deltas]
    losses = [max(-d, 0.0) for d in deltas]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(deltas)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return round(100.0 - (100.0 / (1.0 + rs)), 1)


def _compute_atr_pct(
    highs: list[float], lows: list[float], closes: list[float], period: int = 14
) -> float | None:
    if len(closes) <= period or len(highs) != len(closes) or len(lows) != len(closes):
        return None
    trs: list[float] = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    if len(trs) < period or closes[-1] <= 0:
        return None
    atr = sum(trs[:period]) / period
    for i in range(period, len(trs)):
        atr = (atr * (period - 1) + trs[i]) / period
    return round((atr / closes[-1]) * 100.0, 2)


@st.cache_data(ttl=600, show_spinner=False)
def _fetch_nse_live_metrics_urllib(
    symbols_tuple: tuple[str, ...],
) -> tuple[dict[str, dict], int]:
    metrics_map: dict[str, dict] = {}
    fetched_count = 0
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json,text/plain,*/*",
    }

    for sym in symbols_tuple[:18]:
        clean_sym = str(sym or "").strip().upper()
        if not clean_sym:
            continue
        ns_ticker = urllib.parse.quote(f"{clean_sym}.NS")
        for host in ["query1.finance.yahoo.com", "query2.finance.yahoo.com"]:
            url = (
                f"https://{host}/v8/finance/chart/{ns_ticker}"
                "?range=3mo&interval=1d&includePrePost=false"
            )
            req = urllib.request.Request(url, headers=headers, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=8) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                result_list = payload.get("chart", {}).get("result") or []
                if not result_list:
                    continue
                res0 = result_list[0]
                quote = (res0.get("indicators", {}).get("quote") or [{}])[0]
                raw_c = quote.get("close") or []
                raw_h = quote.get("high") or []
                raw_l = quote.get("low") or []
                raw_v = quote.get("volume") or []

                closes: list[float] = []
                highs: list[float] = []
                lows: list[float] = []
                vols: list[float] = []
                for c_v, h_v, l_v, v_v in zip(raw_c, raw_h, raw_l, raw_v):
                    if c_v is None or h_v is None or l_v is None:
                        continue
                    closes.append(float(c_v))
                    highs.append(float(h_v))
                    lows.append(float(l_v))
                    vols.append(float(v_v or 0.0))

                if len(closes) < 20:
                    continue

                last_close = round(closes[-1], 2)
                dma20 = round(sum(closes[-20:]) / 20.0, 2)
                dma50 = (
                    round(sum(closes[-50:]) / 50.0, 2)
                    if len(closes) >= 50
                    else round(sum(closes) / len(closes), 2)
                )
                rsi14 = _compute_wilder_rsi(closes, 14)
                atr_pct = _compute_atr_pct(highs, lows, closes, 14)
                avg_vol20 = (
                    sum(vols[-21:-1]) / 20.0
                    if len(vols) >= 21
                    else (sum(vols[:-1]) / max(1, len(vols) - 1))
                )
                rvol20 = (
                    round(vols[-1] / avg_vol20, 2)
                    if avg_vol20 > 0 and vols[-1] > 0
                    else 0.0
                )
                ret5d = (
                    round(((closes[-1] - closes[-6]) / closes[-6]) * 100.0, 2)
                    if len(closes) >= 6 and closes[-6] > 0
                    else 0.0
                )
                high_3m = max(highs)
                dist_3m_high = (
                    round(((high_3m - closes[-1]) / high_3m) * 100.0, 2)
                    if high_3m > 0
                    else 0.0
                )

                metrics_map[clean_sym] = {
                    "live_close": last_close,
                    "dma20": dma20,
                    "dma50": dma50,
                    "above_dma20": last_close >= dma20,
                    "above_dma50": last_close >= dma50,
                    "live_rsi14": rsi14,
                    "live_rvol20": rvol20,
                    "atr14_pct": atr_pct,
                    "ret5d_pct": ret5d,
                    "dist_3m_high_pct": dist_3m_high,
                }
                fetched_count += 1
                break
            except Exception:
                continue

    return metrics_map, fetched_count


@st.cache_data(ttl=900, show_spinner=False)
def _call_gemini_scrutiny_cached(
    gemini_keys_tuple: tuple[str, ...],
    config_err: str | None,
    window_start: str,
    window_end: str,
    candidates_json: str,
) -> tuple[dict[str, dict], str, bool, str]:
    if not gemini_keys_tuple:
        reason = (
            config_err
            or f"No Gemini API keys configured in '{CONFIG_TAB_NAME}' tab."
        )
        return (
            {},
            f"Deterministic fallback active — {reason}",
            False,
            "Deterministic Fallback",
        )

    prompt = (
        "You are a strict institutional Indian NSE swing-trading risk & setup auditor.\n"
        f"Window analyzed: {window_start} to {window_end} (last 4 weeks).\n"
        "CRITICAL ZERO-HALLUCINATION & ZERO-ASSUMPTION CONTRACT:\n"
        "1. Use ONLY the exact numbers provided in the JSON candidate objects below. NEVER guess, approximate, or invent any percentage, price, indicator, news event, or fundamental fact not present in the JSON.\n"
        "2. If you mention stop-loss risk percentage, copy the exact `exact_sl_risk_pct` value from JSON verbatim.\n"
        "3. If `live_close` is null/missing, explicitly treat live market feed as unavailable for that ticker rather than assuming live price.\n"
        "4. Qualification criteria for highest probability of hitting a 1:1.25+ swing target:\n"
        "   - Must have a defined stop loss (`signal_sl` > 0 and `exact_sl_risk_pct` between 1.0% and 6.5%). If `signal_sl` == 0, verdict MUST be WATCH or REJECT (never QUALIFIED).\n"
        "   - If live market metrics are present (`live_close` is not null): `live_close` should hold above `signal_sl` (not already stopped out) and ideally hold above `dma20` or `dma50` without overbought exhaustion (`effective_rsi` <= 75).\n"
        "   - Favor multi-category confluence (`categories_count` >= 2), actionable setups (`actionable_4w` >= 1), trend smoothness (`best_r2` >= 0.40), and relative volume confirmation (`effective_rvol` >= 1.2).\n"
        "Return ONLY valid JSON matching this schema:\n"
        "{\n"
        '  "top_winner_symbol": "SYMBOL",\n'
        '  "evaluations": [\n'
        "    {\n"
        '      "symbol": "SYMBOL",\n'
        '      "verdict": "QUALIFIED",\n'
        '      "ai_score": 86.5,\n'
        '      "trend_check": "PASS",\n'
        '      "momentum_check": "PASS",\n'
        '      "risk_check": "PASS",\n'
        '      "rationale": "Factual 1-2 sentence rationale citing ONLY exact JSON fields"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        f"Candidate JSON:\n{candidates_json}"
    )

    models = ["gemini-3.5-flash-lite", "gemini-3.6-flash"]
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.0,
            "responseMimeType": "application/json",
        },
    }
    body_bytes = json.dumps(payload).encode("utf-8")
    error_log: list[str] = []

    for key_idx, api_key in enumerate(gemini_keys_tuple, start=1):
        clean_key = str(api_key or "").strip()
        if not clean_key:
            error_log.append(f"ConfigKey#{key_idx}: empty")
            continue
        for model_name in models:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_name}:generateContent?key={urllib.parse.quote(clean_key, safe='')}"
            )
            req = urllib.request.Request(
                url,
                data=body_bytes,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": clean_key,
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=28) as resp:
                    resp_data = json.loads(resp.read().decode("utf-8"))
                parts = (
                    resp_data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [])
                )
                joined_text = "".join(
                    p.get("text", "") for p in parts if isinstance(p, dict)
                )
                parsed = _extract_json_block(joined_text)
                if isinstance(parsed, dict) and isinstance(
                    parsed.get("evaluations"), list
                ):
                    eval_map: dict[str, dict] = {}
                    top_sym = (
                        str(parsed.get("top_winner_symbol", ""))
                        .strip()
                        .upper()
                    )
                    for item in parsed["evaluations"]:
                        if not isinstance(item, dict):
                            continue
                        s_key = str(item.get("symbol", "")).strip().upper()
                        if not s_key:
                            continue
                        eval_map[s_key] = {
                            "verdict": str(item.get("verdict", "WATCH"))
                            .upper()
                            .strip(),
                            "ai_score": float(item.get("ai_score", 0.0) or 0.0),
                            "trend_check": str(
                                item.get("trend_check", "CHECK")
                            ).strip(),
                            "momentum_check": str(
                                item.get("momentum_check", "CHECK")
                            ).strip(),
                            "risk_check": str(
                                item.get("risk_check", "CHECK")
                            ).strip(),
                            "rationale": str(
                                item.get("rationale", "")
                            ).strip(),
                            "is_gemini_winner": (s_key == top_sym),
                        }
                    if eval_map:
                        return (
                            eval_map,
                            f"Verified Gemini AI scrutiny via Config Key #{key_idx} ({model_name}).",
                            True,
                            model_name,
                        )
                error_log.append(
                    f"ConfigKey#{key_idx}/{model_name}: invalid or empty JSON"
                )
            except urllib.error.HTTPError as http_err:
                detail = ""
                try:
                    raw_body = http_err.read().decode("utf-8")
                    parsed_err = json.loads(raw_body)
                    detail = (
                        parsed_err.get("error", {}).get("message")
                        or raw_body[:140]
                    )
                except Exception:
                    detail = str(http_err.reason or "")[:120]
                error_log.append(
                    f"ConfigKey#{key_idx}/{model_name} HTTP {http_err.code}: {detail}"
                )
            except Exception as exc:
                error_log.append(f"ConfigKey#{key_idx}/{model_name}: {exc}")

    unique_errs = list(dict.fromkeys(error_log))
    summary_err = " | ".join(unique_errs[:4])
    if len(unique_errs) > 4:
        summary_err += f" (+{len(unique_errs) - 4} more)"

    return (
        {},
        f"Deterministic fallback active — Gemini error(s): {summary_err or 'Gemini API unreachable'}.",
        False,
        "Deterministic Fallback",
    )


def _build_four_week_ai_analytics(
    sig_df: pd.DataFrame, live_df: pd.DataFrame, exclude_bank_psu: bool = True
) -> dict:
    combined_records: list[dict] = []
    parsed_dates: list[pd.Timestamp] = []

    if sig_df is not None and not sig_df.empty:
        for _, r in sig_df.iterrows():
            sym = str(r.get("Symbol", "")).strip().upper()
            if not sym:
                continue
            dt_val = pd.to_datetime(r.get("Date", ""), errors="coerce")
            if pd.notna(dt_val):
                parsed_dates.append(dt_val)
            combined_records.append({
                "Source": "Signals",
                "Raw_Category": str(r.get("Strategy", "Uncategorized")).strip()
                or "Uncategorized",
                "Category": str(r.get("Strategy", "Uncategorized")).strip()
                or "Uncategorized",
                "Action": str(r.get("Action", "")).strip(),
                "Symbol": sym,
                "Date": str(r.get("Date", "")).strip(),
                "Parsed_Date": dt_val,
                "Hits": float(r.get("Hits", 1) or 1),
                "LTP": float(r.get("LTP", 0.0) or 0.0),
                "SL": float(r.get("SL", 0.0) or 0.0),
                "Risk_Pct": float(r.get("Risk_Pct", 0.0) or 0.0),
                "R2": float(r.get("R2", 0.0) or 0.0),
                "RSI": float(r.get("RSI", 0.0) or 0.0),
                "Turnover": float(r.get("Turnover", 0.0) or 0.0),
                "Vol": float(r.get("Vol", 0.0) or 0.0),
                "Vol_1W": float(r.get("1W_Vol", 0.0) or 0.0),
                "RVOL": 0.0,
                "Sector": "",
                "Industry": "",
            })

    if live_df is not None and not live_df.empty:
        sym_col = next(
            (c for c in ["Symbol", "Ticker", "Stock"] if c in live_df.columns),
            None,
        )
        for _, r in live_df.iterrows():
            sym = (
                _extract_symbol_from_link(r.get(sym_col, ""))
                if sym_col
                else ""
            ).strip().upper()
            if not sym:
                continue
            dt_val = pd.to_datetime(r.get("Date", ""), errors="coerce")
            if pd.notna(dt_val):
                parsed_dates.append(dt_val)
            rsi_val = float(r.get("RSI_14", r.get("RSI", 0.0)) or 0.0)
            vol_val = float(r.get("Volume", r.get("Vol", 0.0)) or 0.0)
            rvol_val = float(
                r.get("Vol_Ratio_20D", r.get("Vol_Ratio", r.get("RVOL", 0.0)))
                or 0.0
            )
            ltp_val = float(
                r.get("Close", r.get("LTP", r.get("Price", 0.0))) or 0.0
            )
            cat_val = str(r.get("Category", "Live")).strip() or "Live"
            combined_records.append({
                "Source": "Live Stream",
                "Raw_Category": cat_val,
                "Category": f"Live: {cat_val}",
                "Action": str(r.get("Action", cat_val)).strip(),
                "Symbol": sym,
                "Date": str(r.get("Date", "")).strip(),
                "Parsed_Date": dt_val,
                "Hits": float(r.get("Day_Hits", 1) or 1),
                "LTP": ltp_val,
                "SL": 0.0,
                "Risk_Pct": 0.0,
                "R2": 0.0,
                "RSI": rsi_val,
                "Turnover": float(r.get("Turnover", 0.0) or 0.0),
                "Vol": vol_val,
                "Vol_1W": 0.0,
                "RVOL": rvol_val,
                "Sector": str(r.get("Sector", "")).strip(),
                "Industry": str(r.get("Industry", "")).strip(),
            })

    if not combined_records:
        return {"empty": True}

    all_4w_df = pd.DataFrame(combined_records)
    anchor_date = max(parsed_dates) if parsed_dates else pd.Timestamp.now().normalize()
    cutoff_date = anchor_date - timedelta(days=28)

    w4_df = all_4w_df[
        all_4w_df["Parsed_Date"].isna() | (all_4w_df["Parsed_Date"] >= cutoff_date)
    ].copy()
    if w4_df.empty:
        w4_df = all_4w_df.copy()

    if exclude_bank_psu:
        w4_df = w4_df[
            ~w4_df.apply(
                lambda x: _is_bank_or_psu(x["Symbol"], x["Sector"], x["Industry"]),
                axis=1,
            )
        ].copy()

    window_start_str = cutoff_date.strftime("%Y-%m-%d")
    window_end_str = anchor_date.strftime("%Y-%m-%d")

    if w4_df.empty:
        return {
            "empty": True,
            "window_start": window_start_str,
            "window_end": window_end_str,
        }

    cat_rows = []
    for cat_name, grp in w4_df.groupby("Category"):
        ready_cnt = int(
            grp["Action"]
            .str.contains(
                "Ready|Breakout|Reclaim|Buy|Confirm", case=False, na=False
            )
            .sum()
        )
        avg_r2 = (
            float(grp.loc[grp["R2"] > 0, "R2"].mean())
            if (grp["R2"] > 0).any()
            else 0.0
        )
        avg_rsi = (
            float(grp.loc[grp["RSI"] > 0, "RSI"].mean())
            if (grp["RSI"] > 0).any()
            else 0.0
        )
        avg_rvol = (
            float(grp.loc[grp["RVOL"] > 0, "RVOL"].mean())
            if (grp["RVOL"] > 0).any()
            else 0.0
        )
        cat_rows.append({
            "Category": cat_name,
            "Signals_4W": int(len(grp)),
            "Unique_Stocks": int(grp["Symbol"].nunique()),
            "Actionable_Setups": ready_cnt,
            "Avg_R2": round(avg_r2, 2),
            "Avg_RSI": round(avg_rsi, 1),
            "Avg_RVOL": round(avg_rvol, 2),
        })
    cat_summary_df = pd.DataFrame(cat_rows).sort_values(
        by=["Signals_4W", "Actionable_Setups"], ascending=[False, False]
    )

    dated_only = w4_df[w4_df["Parsed_Date"].notna()].copy()
    if not dated_only.empty:
        dated_only["Week_Bucket"] = (
            (anchor_date - dated_only["Parsed_Date"]).dt.days // 7
        ).clip(0, 3)
        week_labels = {
            3: "Week 1 (22–28d ago)",
            2: "Week 2 (15–21d ago)",
            1: "Week 3 (8–14d ago)",
            0: "Week 4 (Latest 7d)",
        }
        dated_only["Week"] = dated_only["Week_Bucket"].map(week_labels)
        week_summary_df = (
            dated_only.groupby(["Week_Bucket", "Week"], as_index=False)
            .agg(
                Signals=("Symbol", "count"),
                Unique_Stocks=("Symbol", "nunique"),
                Categories=("Category", "nunique"),
            )
            .sort_values("Week_Bucket", ascending=False)[
                ["Week", "Signals", "Unique_Stocks", "Categories"]
            ]
        )
    else:
        week_summary_df = pd.DataFrame(
            columns=["Week", "Signals", "Unique_Stocks", "Categories"]
        )

    max_cat_count = max(1, int(w4_df["Category"].nunique()))
    max_turnover = max(1.0, float(w4_df["Turnover"].max()))

    base_candidates = []
    for sym, grp in w4_df.groupby("Symbol"):
        grp_sorted = grp.sort_values(
            by=["Parsed_Date", "Hits"], ascending=[True, True]
        )
        latest = grp_sorted.iloc[-1]

        cat_list = sorted(grp["Category"].unique().tolist())
        cat_count = len(cat_list)
        total_events = int(len(grp))
        max_hits = float(grp["Hits"].max())
        actionable_events = int(
            grp["Action"]
            .str.contains(
                "Ready|Breakout|Reclaim|Buy|Confirm", case=False, na=False
            )
            .sum()
        )
        recent_7d_events = int(
            (
                grp["Parsed_Date"].notna()
                & ((anchor_date - grp["Parsed_Date"]).dt.days <= 7)
            ).sum()
        )

        has_signals_sheet = bool((grp["Source"] == "Signals").any())
        live_grp = grp[grp["Source"] == "Live Stream"]
        has_live_sheet = bool(not live_grp.empty)
        live_cats_list = sorted(
            live_grp["Raw_Category"].replace("", pd.NA).dropna().unique().tolist()
        )
        if has_signals_sheet and has_live_sheet:
            source_tag = f"Signals+Live ({', '.join(live_cats_list[:3])})"
        elif has_live_sheet:
            source_tag = f"Live Only ({', '.join(live_cats_list[:3])})"
        else:
            source_tag = "Signals Only"

        r2_vals = grp.loc[grp["R2"] > 0, "R2"]
        best_r2 = float(r2_vals.max()) if not r2_vals.empty else 0.0

        rsi_vals = grp.loc[grp["RSI"] > 0, "RSI"]
        sheet_rsi = float(rsi_vals.iloc[-1]) if not rsi_vals.empty else 0.0

        rvol_vals = grp.loc[grp["RVOL"] > 0, "RVOL"]
        sheet_rvol = float(rvol_vals.max()) if not rvol_vals.empty else 0.0

        vol_ratio_1w = (
            float(latest["Vol"]) / float(latest["Vol_1W"])
            if float(latest["Vol"]) > 0 and float(latest["Vol_1W"]) > 0
            else 0.0
        )
        turnover_val = float(grp["Turnover"].max())
        ltp_val = float(latest["LTP"])

        sl_rows = grp_sorted[grp_sorted["SL"] > 0.0]
        if not sl_rows.empty:
            sl_val = float(sl_rows.iloc[-1]["SL"])
            ref_ltp_for_sl = (
                float(sl_rows.iloc[-1]["LTP"])
                if float(sl_rows.iloc[-1]["LTP"]) > 0
                else ltp_val
            )
        else:
            sl_val = 0.0
            ref_ltp_for_sl = ltp_val

        exact_sl_risk_pct = (
            round(((ref_ltp_for_sl - sl_val) / ref_ltp_for_sl) * 100.0, 2)
            if ref_ltp_for_sl > 0 and 0 < sl_val < ref_ltp_for_sl
            else 0.0
        )

        confluence_pts = min(
            30.0,
            (cat_count / min(4.0, float(max_cat_count))) * 22.0
            + min(8.0, (total_events - 1) * 2.0),
        )
        action_pts = min(
            22.0, actionable_events * 7.5 + recent_7d_events * 3.0
        )
        trend_pts = min(18.0, best_r2 * 18.0)

        eval_rsi = sheet_rsi if sheet_rsi > 0 else 50.0
        if 50.0 <= eval_rsi <= 72.0:
            rsi_pts = 14.0
        elif 42.0 <= eval_rsi < 50.0 or 72.0 < eval_rsi <= 80.0:
            rsi_pts = 9.0
        elif eval_rsi > 80.0:
            rsi_pts = 4.0
        else:
            rsi_pts = 5.0

        vol_signal = max(sheet_rvol / 2.0, vol_ratio_1w / 1.5)
        vol_pts = min(10.0, max(0.0, vol_signal * 6.0))
        liq_pts = min(6.0, (turnover_val / max_turnover) * 6.0)
        pre_score = round(
            confluence_pts + action_pts + trend_pts + rsi_pts + vol_pts + liq_pts,
            1,
        )

        base_candidates.append({
            "Pre_Score": pre_score,
            "Symbol": sym,
            "Chart": _build_tv_link(sym),
            "Has_Live_Sheet": has_live_sheet,
            "Source_Tag": source_tag,
            "Categories_Count": cat_count,
            "Categories": ", ".join(cat_list),
            "Events_4W": total_events,
            "Actionable_4W": actionable_events,
            "Last_7D_Hits": recent_7d_events,
            "Max_Hits": int(max_hits),
            "Best_R2": round(best_r2, 2),
            "Sheet_RSI": round(sheet_rsi, 1),
            "Sheet_RVOL": round(sheet_rvol, 2),
            "Vol_Ratio_1W": round(vol_ratio_1w, 2),
            "Signal_LTP": round(ltp_val, 2),
            "Signal_SL": round(sl_val, 2),
            "Exact_SL_Risk_Pct": exact_sl_risk_pct,
            "Turnover_Cr": round(turnover_val, 1),
            "Latest_Date": str(latest["Date"]),
            "Latest_Action": str(latest["Action"]),
        })

    base_candidates.sort(
        key=lambda x: (
            x["Pre_Score"],
            x["Categories_Count"],
            x["Actionable_4W"],
            x["Events_4W"],
        ),
        reverse=True,
    )

    live_ranked = sorted(
        [c for c in base_candidates if c["Has_Live_Sheet"]],
        key=lambda x: (
            x["Sheet_RVOL"],
            x["Actionable_4W"],
            x["Events_4W"],
            x["Turnover_Cr"],
            x["Pre_Score"],
        ),
        reverse=True,
    )

    top_pool: list[dict] = []
    seen_syms: set[str] = set()

    for lc in live_ranked[:5]:
        if lc["Symbol"] not in seen_syms:
            top_pool.append(lc)
            seen_syms.add(lc["Symbol"])

    for bc in base_candidates:
        if len(top_pool) >= 14:
            break
        if bc["Symbol"] not in seen_syms:
            top_pool.append(bc)
            seen_syms.add(bc["Symbol"])

    live_nse_map, live_fetched_cnt = _fetch_nse_live_metrics_urllib(
        tuple(c["Symbol"] for c in top_pool)
    )

    enriched_candidates = []
    for c in top_pool:
        sym = c["Symbol"]
        lm = live_nse_map.get(sym, {})
        live_px = float(lm.get("live_close", 0.0) or 0.0)
        ref_px = live_px if live_px > 0 else c["Signal_LTP"]
        sl_px = c["Signal_SL"]

        if ref_px > 0 and 0 < sl_px < ref_px:
            sl_risk_pct = round(((ref_px - sl_px) / ref_px) * 100.0, 2)
            target_1_25r = round(ref_px + 1.25 * (ref_px - sl_px), 2)
        else:
            sl_risk_pct = c["Exact_SL_Risk_Pct"]
            target_1_25r = 0.0

        eff_rsi = (
            float(lm["live_rsi14"])
            if lm.get("live_rsi14") is not None
            else c["Sheet_RSI"]
        )
        eff_rvol = (
            float(lm["live_rvol20"])
            if lm.get("live_rvol20")
            else (
                c["Sheet_RVOL"]
                if c["Sheet_RVOL"] > 0
                else c["Vol_Ratio_1W"]
            )
        )
        atr_pct = float(lm.get("atr14_pct", 0.0) or 0.0)

        enriched_candidates.append({
            "symbol": sym,
            "source_tag": c["Source_Tag"],
            "has_live_sheet": c["Has_Live_Sheet"],
            "categories_count": c["Categories_Count"],
            "categories": c["Categories"],
            "events_4w": c["Events_4W"],
            "actionable_4w": c["Actionable_4W"],
            "last_7d_hits": c["Last_7D_Hits"],
            "best_r2": c["Best_R2"],
            "signal_ltp": c["Signal_LTP"],
            "live_close": live_px if live_px > 0 else None,
            "signal_sl": sl_px,
            "exact_sl_risk_pct": sl_risk_pct,
            "target_1_25r": target_1_25r,
            "dma20": lm.get("dma20"),
            "dma50": lm.get("dma50"),
            "above_dma20": lm.get("above_dma20"),
            "above_dma50": lm.get("above_dma50"),
            "effective_rsi": eff_rsi,
            "effective_rvol": eff_rvol,
            "atr14_pct": atr_pct if atr_pct > 0 else None,
            "ret5d_pct": lm.get("ret5d_pct"),
            "turnover_cr": c["Turnover_Cr"],
            "latest_date": c["Latest_Date"],
            "latest_action": c["Latest_Action"],
            "_chart": c["Chart"],
            "_pre_score": c["Pre_Score"],
        })

    sheet_gemini_keys, config_key_err = load_gemini_keys_synced()
    ai_eval_map, ai_status_msg, ai_verified, ai_model_used = (
        _call_gemini_scrutiny_cached(
            tuple(sheet_gemini_keys),
            config_key_err,
            window_start_str,
            window_end_str,
            json.dumps(enriched_candidates, ensure_ascii=False),
        )
    )

    final_rows = []
    for item in enriched_candidates:
        sym = item["symbol"]
        ai_info = ai_eval_map.get(sym)
        live_px = float(item["live_close"] or 0.0)
        ref_px = live_px if live_px > 0 else item["signal_ltp"]
        sl_px = item["signal_sl"]
        sl_risk_pct = item["exact_sl_risk_pct"]

        has_valid_sl = (
            ref_px > 0
            and 0 < sl_px < ref_px
            and 0.8 <= sl_risk_pct <= 6.5
        )
        above_ma_ok = (
            True
            if item["above_dma20"] is None
            else bool(item["above_dma20"] or item["above_dma50"])
        )
        det_trend = (
            "PASS"
            if (
                above_ma_ok
                and (item["best_r2"] >= 0.35 or item["categories_count"] >= 2)
            )
            else "WEAK"
        )
        det_mom = (
            "PASS"
            if (48.0 <= item["effective_rsi"] <= 75.0)
            else ("HIGH" if item["effective_rsi"] > 75.0 else "SOFT")
        )
        det_risk = (
            "PASS"
            if has_valid_sl
            else (
                "NO_SL"
                if sl_px == 0.0
                else ("STOPPED_OUT" if sl_px >= ref_px else "HIGH_RISK")
            )
        )

        if ai_info:
            verdict = ai_info["verdict"]
            score = (
                round(ai_info["ai_score"], 1)
                if ai_info["ai_score"] > 0
                else item["_pre_score"]
            )
            if not has_valid_sl and verdict == "QUALIFIED":
                verdict = "WATCH"
            trend_chk = ai_info["trend_check"]
            mom_chk = ai_info["momentum_check"]
            risk_chk = ai_info["risk_check"] if has_valid_sl else det_risk
            rationale = ai_info["rationale"]
            is_winner_flag = bool(ai_info["is_gemini_winner"] and has_valid_sl)
            ai_source_label = f"Gemini ({ai_model_used})"
        else:
            if det_risk != "PASS" or det_mom == "HIGH" or det_trend != "PASS":
                verdict = "WATCH"
            elif item["actionable_4w"] > 0 and item["categories_count"] >= 2:
                verdict = "QUALIFIED"
            else:
                verdict = "WATCH"
            score = item["_pre_score"]
            trend_chk = det_trend
            mom_chk = det_mom
            risk_chk = det_risk
            rationale = (
                f"Verified metrics: {item['categories']} | SL risk {sl_risk_pct:.2f}% | "
                f"RSI {item['effective_rsi']:.1f} | RVOL {item['effective_rvol']:.2f}x."
            )
            is_winner_flag = False
            ai_source_label = "Deterministic Fallback"

        final_rows.append({
            "AI_Source": ai_source_label,
            "Verdict": verdict,
            "AI_Score": score,
            "Symbol": sym,
            "Chart": item["_chart"],
            "Source_Tag": item["source_tag"],
            "Trend": trend_chk,
            "Momentum": mom_chk,
            "Risk_Check": risk_chk,
            "Live_Price": round(live_px, 2),
            "LTP": item["signal_ltp"],
            "SL": sl_px,
            "SL_Risk_Pct": sl_risk_pct,
            "Target_1_25R": item["target_1_25r"],
            "Latest_RSI": item["effective_rsi"],
            "Best_RVOL": item["effective_rvol"],
            "ATR_14_Pct": float(item["atr14_pct"] or 0.0),
            "Best_R2": item["best_r2"],
            "Categories_Count": item["categories_count"],
            "Categories": item["categories"],
            "Events_4W": item["events_4w"],
            "Actionable_4W": item["actionable_4w"],
            "Turnover_Cr": item["turnover_cr"],
            "Rationale": rationale,
            "_is_gemini_winner": is_winner_flag,
        })

    scrutinized_df = (
        pd.DataFrame(final_rows)
        .sort_values(
            by=[
                "_is_gemini_winner",
                "AI_Score",
                "Actionable_4W",
                "Categories_Count",
            ],
            ascending=[False, False, False, False],
        )
        .reset_index(drop=True)
    )

    qualified_any = scrutinized_df[
        scrutinized_df["Verdict"].str.upper() == "QUALIFIED"
    ].reset_index(drop=True)

    winning_pick = (
        qualified_any.iloc[0]
        if not qualified_any.empty
        else scrutinized_df.iloc[0]
    )

    live_scrutinized_count = int(
        scrutinized_df["Source_Tag"].str.contains("Live", case=False, na=False).sum()
    )

    return {
        "empty": False,
        "window_start": window_start_str,
        "window_end": window_end_str,
        "total_signals_4w": int(len(w4_df)),
        "unique_symbols_4w": int(w4_df["Symbol"].nunique()),
        "categories_4w": int(w4_df["Category"].nunique()),
        "qualified_count": int(len(qualified_any)),
        "live_scrutinized_count": live_scrutinized_count,
        "live_fetched_cnt": live_fetched_cnt,
        "keys_loaded_count": len(sheet_gemini_keys),
        "ai_status_msg": ai_status_msg,
        "ai_verified": ai_verified,
        "ai_model_used": ai_model_used,
        "cat_summary_df": cat_summary_df,
        "week_summary_df": week_summary_df,
        "scrutinized_df": scrutinized_df,
        "winning_pick": winning_pick,
    }


def _vel_parse_flexible_date(date_str: str) -> pd.Timestamp | None:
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


def _vel_load_prohibited_sectors() -> set[str]:
    if not os.path.exists(PROHIBITED_SECTORS_FILE):
        return set()
    try:
        with open(PROHIBITED_SECTORS_FILE, "r", encoding="utf-8") as f:
            return {line.strip().upper() for line in f if line.strip()}
    except Exception:
        return set()


def _vel_aggregate_sheet_signals(
    sig_df: pd.DataFrame,
    live_df: pd.DataFrame,
    lookback_days: int = 5,
    filter_prohibited: bool = False,
    exclude_bank_psu: bool = True,
) -> pd.DataFrame:
    records: list[dict] = []

    if sig_df is not None and not sig_df.empty:
        for _, r in sig_df.iterrows():
            sym = str(r.get("Symbol", "")).replace(".NS", "").strip().upper()
            if not sym:
                continue
            dt = _vel_parse_flexible_date(r.get("Date", ""))
            records.append({
                "Date": dt,
                "Symbol": sym,
                "Category": str(r.get("Strategy", "Sheet1")).strip() or "Sheet1",
                "Sector": "",
                "Industry": "",
            })

    if live_df is not None and not live_df.empty and "Symbol" in live_df.columns:
        for _, r in live_df.iterrows():
            sym = _extract_symbol_from_link(r.get("Symbol", "")).replace(".NS", "").strip().upper()
            if not sym:
                continue
            dt = _vel_parse_flexible_date(r.get("Date", ""))
            records.append({
                "Date": dt,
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
    cutoff = max_dt - timedelta(days=int(lookback_days))
    df_comb = df_comb[df_comb["Date"] >= cutoff].copy()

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

    df_meta = pd.DataFrame(agg_rows)
    if filter_prohibited and not df_meta.empty:
        prohibited = _vel_load_prohibited_sectors()
        if prohibited:
            df_meta = df_meta[~df_meta["Sheet_Sector"].str.upper().isin(prohibited)].copy()
    return df_meta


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


def _vel_download_market_data(
    symbols: list[str], period: str = "2y"
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame | None]:
    data_map: dict[str, pd.DataFrame] = {}
    nifty_raw = yf.download("^NSEI", period=period, interval="1d", auto_adjust=True, progress=False)
    nifty_df = _vel_extract_ohlcv(nifty_raw, "^NSEI", single=True)

    for start in range(0, len(symbols), VELOCITY_YF_BATCH_SIZE):
        chunk = symbols[start : start + VELOCITY_YF_BATCH_SIZE]
        yf_tickers = [f"{s}.NS" for s in chunk]
        try:
            raw = yf.download(
                tickers=yf_tickers,
                period=period,
                interval="1d",
                group_by="ticker",
                auto_adjust=True,
                threads=True,
                progress=False,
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
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.where(avg_loss != 0.0, 100.0)


def _vel_compute_hurst(close_arr) -> float:
    if len(close_arr) < 40 or np.any(close_arr <= 0):
        return 0.50
    log_p = np.log(close_arr)
    lags = np.arange(2, min(20, len(log_p) // 3))
    tau = [np.std(log_p[lag:] - log_p[:-lag]) for lag in lags]
    valid = [(l, t) for l, t in zip(lags, tau) if t > 1e-12]
    if len(valid) < 4:
        return 0.50
    x = np.log([v[0] for v in valid])
    y = np.log([v[1] for v in valid])
    slope, _, _, _, _ = linregress(x, y)
    return float(np.clip(slope, 0.1, 0.9))


def _vel_check_weekly_alignment(df: pd.DataFrame) -> tuple[bool, float]:
    w_close = df["Close"].resample("W-FRI").last().dropna()
    if len(w_close) < 25:
        return False, 50.0
    w_ema20 = w_close.ewm(span=20, adjust=False).mean()
    w_rsi = _vel_wilder_rsi(w_close, 14)
    c_val = float(w_close.iloc[-1])
    ema_now = float(w_ema20.iloc[-1])
    ema_prev = float(w_ema20.iloc[-2])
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
    is_pp = bool(
        (float(latest["Close"]) > float(latest["Open"]))
        and (max_red > 0)
        and (float(latest["Volume"]) > max_red)
    )
    return round(ratio, 2), is_pp


def _vel_detect_hh_hl(df: pd.DataFrame, lookback: int = 90) -> dict:
    sub = df.iloc[-lookback:].copy()
    med_atr = (
        float(sub["ATR14"].median())
        if not sub["ATR14"].dropna().empty
        else float(sub["Close"].iloc[-1] * 0.02)
    )
    highs = sub["High"].values
    lows = sub["Low"].values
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

    hh_ok = False
    hl_ok = False
    last_swing_low = float(sub["Low"].iloc[-10:].min())

    if len(recent_highs) >= 2:
        hh_ok = (recent_highs[-1] > recent_highs[-2]) or (latest_close > recent_highs[-1])
    elif len(recent_highs) == 1:
        hh_ok = latest_close > recent_highs[-1]

    if len(recent_lows) >= 2:
        hl_ok = recent_lows[-1] > recent_lows[-2]
        last_swing_low = recent_lows[-1]
    elif len(recent_lows) == 1:
        last_swing_low = recent_lows[-1]

    return {
        "Is_HH_HL": bool(hh_ok and hl_ok and (latest_close > last_swing_low)),
        "Last_Swing_Low": round(last_swing_low, 2),
    }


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

    ret_20d = close.pct_change(20) * 100.0
    ret_60d = close.pct_change(60) * 100.0
    ret_5d = close.pct_change(5) * 100.0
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
    if std == 0 or np.isnan(std):
        return pd.Series(0.0, index=series.index)
    return (clipped - clipped.mean()) / std


def _vel_compute_nifty_regime(nifty_df: pd.DataFrame | None) -> tuple[str, str]:
    if nifty_df is None or len(nifty_df) < 50:
        return "UNKNOWN", "UNKNOWN (Nifty data unavailable)"
    n_close = float(nifty_df["Close"].iloc[-1])
    n_ema20 = float(nifty_df["Close"].ewm(span=20, adjust=False).mean().iloc[-1])
    n_sma50 = float(nifty_df["Close"].rolling(50).mean().iloc[-1])
    if n_close >= n_ema20 and n_close >= n_sma50:
        return "GREEN", f"GREEN (Nifty {n_close:,.0f} > 20E & 50D)"
    if n_close >= n_sma50:
        return "YELLOW", f"YELLOW (Nifty {n_close:,.0f} < 20E, > 50D)"
    return "RED", f"RED (Nifty {n_close:,.0f} < 50D)"


def run_velocity_model_pipeline(
    sig_df: pd.DataFrame,
    live_df: pd.DataFrame,
    lookback_days: int = 5,
    min_atr_pct: float = 1.6,
    max_ext_atr: float = 2.6,
    min_hurst: float = 0.48,
    max_bb_squeeze: float = 45.0,
    max_risk_pct: float = 6.0,
    min_updn_vol: float = 1.25,
    filter_prohibited: bool = False,
    exclude_bank_psu: bool = True,
) -> dict:
    df_meta = _vel_aggregate_sheet_signals(
        sig_df,
        live_df,
        lookback_days=lookback_days,
        filter_prohibited=filter_prohibited,
        exclude_bank_psu=exclude_bank_psu,
    )
    if df_meta.empty:
        return {"error": "No recent signals found in Google Sheet for the selected lookback window."}

    symbols = df_meta["Symbol"].tolist()
    data_map, nifty_df = _vel_download_market_data(symbols, period="2y")
    nifty_close = nifty_df["Close"] if nifty_df is not None else None
    regime_code, nifty_regime = _vel_compute_nifty_regime(nifty_df)

    feat_map = {sym: _vel_build_features(sym, df_raw, nifty_close) for sym, df_raw in data_map.items()}
    if not feat_map:
        return {"error": "Unable to download 2Y daily OHLCV via yfinance for any active symbols."}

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

        w_ok, w_rsi = _vel_check_weekly_alignment(df_f)
        if not w_ok:
            continue

        hhhl = _vel_detect_hh_hl(df_f, lookback=90)
        if not hhhl["Is_HH_HL"]:
            continue

        up_dn_vol, is_pp = _vel_check_accumulation(df_f)
        if up_dn_vol < float(min_updn_vol) or float(latest["Close_In_Range"]) < 0.55:
            continue

        hurst = _vel_compute_hurst(df_f["Close"].iloc[-80:].values)
        rs_20d = float(latest["RS_20D"])
        rs_accel = float(latest["RS_Accel"])
        bb_sqz_pct = float(latest["BB_Width_PctRank"]) * 100.0
        if hurst < float(min_hurst) or rs_20d <= 0.0 or rs_accel <= -1.0 or bb_sqz_pct > float(max_bb_squeeze):
            continue

        ltp = float(latest["Close"])
        atr14 = float(latest["ATR14"])
        low_10d = float(df_f["Low"].iloc[-10:].min())
        sl = round(max(low_10d * 0.995, ltp - (1.5 * atr14)), 2)
        sl = min(sl, round(ltp * 0.985, 2))
        risk_per_share = max(ltp - sl, 0.05)
        risk_pct = (risk_per_share / ltp) * 100.0
        dist_52wh = float(latest["Dist_52WH_Pct"])
        prior_60d_high = float(df_f["High"].iloc[-63:-3].max()) if len(df_f) >= 63 else float(df_f["High"].iloc[:-1].max())
        if risk_pct > float(max_risk_pct) or not ((dist_52wh >= -3.0) or ((prior_60d_high - ltp) >= (1.5 * risk_per_share))):
            continue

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
        return {"error": "No symbols passed all 6 strict institutional & quality gates. Try relaxing Min Hurst or Lookback Days."}

    df_res = pd.DataFrame(candidates)
    z_prob = _vel_winsorized_zscore(df_res["P_Fast_Move_Pct"])
    z_rs = _vel_winsorized_zscore(df_res["RS_20D_Pct"]) + 0.5 * _vel_winsorized_zscore(df_res["RS_Accel"])
    z_accum = 0.6 * _vel_winsorized_zscore(df_res["UpDn_Vol"]) + 0.4 * _vel_winsorized_zscore(df_res["Vol_Z"])
    z_hurst = _vel_winsorized_zscore(df_res["Hurst_60"])
    z_squeeze = -_vel_winsorized_zscore(df_res["BB_Squeeze_Pct"])
    z_conf = _vel_winsorized_zscore(df_res["Cat_Count"].astype(float))
    pp_bonus = np.where(df_res["Pocket_Pivot"] == "YES", 0.25, 0.0)

    if model_metrics["val_auc"] >= VELOCITY_AUTO_AUC_THRESHOLD:
        df_res["Vel_ZScore"] = (
            0.35 * z_prob
            + 0.20 * z_rs
            + 0.15 * z_accum
            + 0.10 * z_hurst
            + 0.10 * z_squeeze
            + 0.10 * z_conf
            + pp_bonus
        ).round(2)
    else:
        df_res["Vel_ZScore"] = (
            0.30 * z_rs
            + 0.22 * z_accum
            + 0.18 * z_hurst
            + 0.15 * z_squeeze
            + 0.15 * z_conf
            + pp_bonus
        ).round(2)

    df_res = df_res.sort_values(
        by=["Vel_ZScore", "P_Fast_Move_Pct"], ascending=[False, False]
    ).reset_index(drop=True)

    return {
        "error": None,
        "df_ranked": df_res,
        "model_metrics": model_metrics,
        "nifty_regime": nifty_regime,
        "scanned_count": len(symbols),
    }




# -----------------------------------------------------------------------------
# 2E. CATEGORY PERFORMANCE ENGINE + GOOGLE SHEETS OHLCV CACHE
# -----------------------------------------------------------------------------
PERFORMANCE_DURATION_DAYS = {
    "Last Week": 7,
    "Last 2 Weeks": 14,
    "Last Month": 30,
    "Last 2 Months": 60,
    "Last 3 Months": 90,
}


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_ohlcv_cache_from_sheet(
    sheet_name: str, sheet_id: str, sa_file: str
) -> dict[str, list[dict]]:
    cache_by_sym: dict[str, list[dict]] = {}
    gc = _get_gspread_client(sa_file)
    if gc is None:
        return cache_by_sym
    try:
        sh = (
            gc.open_by_key(sheet_id.strip())
            if sheet_id and sheet_id.strip()
            else gc.open(sheet_name)
        )
        ws = _get_or_create_worksheet(
            sh, OHLCV_CACHE_TAB_NAME, OHLCV_CACHE_HEADERS, rows=4000
        )
        all_vals = ws.get_all_values()
        if not all_vals or len(all_vals) < 2:
            return cache_by_sym
        headers = [str(h or "").strip() for h in all_vals[0]]
        width = len(headers)
        for r in all_vals[1:]:
            if not any(str(c).strip() for c in r):
                continue
            padded = (r + [""] * max(0, width - len(r)))[:width]
            rec = dict(zip(headers, padded))
            sym = str(rec.get("Symbol", "")).strip().upper()
            dt_s = str(rec.get("Date", "")).strip()
            if not sym or not dt_s:
                continue
            try:
                bar = {
                    "Date": dt_s[:10],
                    "Open": float(rec.get("Open", 0.0) or 0.0),
                    "High": float(rec.get("High", 0.0) or 0.0),
                    "Low": float(rec.get("Low", 0.0) or 0.0),
                    "Close": float(rec.get("Close", 0.0) or 0.0),
                    "Volume": float(rec.get("Volume", 0.0) or 0.0),
                }
                if bar["Close"] > 0:
                    cache_by_sym.setdefault(sym, []).append(bar)
            except Exception:
                continue
        for sym in cache_by_sym:
            dedup = {b["Date"]: b for b in cache_by_sym[sym]}
            cache_by_sym[sym] = [dedup[k] for k in sorted(dedup.keys())]
    except Exception:
        pass
    return cache_by_sym


def _save_ohlcv_cache_to_sheet(cache_by_sym: dict[str, list[dict]]) -> tuple[bool, str]:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows_matrix: list[list] = [OHLCV_CACHE_HEADERS]
    for sym in sorted(cache_by_sym.keys()):
        bars = cache_by_sym.get(sym) or []
        # Keep recent ~220 trading bars per symbol so the sheet stays fast & compact
        for b in bars[-220:]:
            rows_matrix.append([
                sym,
                b["Date"],
                round(float(b["Open"]), 2),
                round(float(b["High"]), 2),
                round(float(b["Low"]), 2),
                round(float(b["Close"]), 2),
                int(round(float(b["Volume"]))),
                now_str,
            ])

    save_json_store(OHLCV_LOCAL_CACHE_FILE, {
        "updated_at": now_str,
        "symbols": cache_by_sym,
    })

    if len(rows_matrix) <= 1:
        return False, "No OHLCV rows to persist."

    try:
        gc = _get_gspread_client(SERVICE_ACCOUNT_FILE)
        sh = _open_spreadsheet(gc)
        if sh is not None:
            ws = _get_or_create_worksheet(
                sh, OHLCV_CACHE_TAB_NAME, OHLCV_CACHE_HEADERS, rows=max(len(rows_matrix) + 50, 1000)
            )
            ws.clear()
            ws.update(range_name="A1", values=rows_matrix, value_input_option="USER_ENTERED")
            _fetch_ohlcv_cache_from_sheet.clear()
            return True, f"Cached {len(rows_matrix) - 1} OHLCV bars across {len(cache_by_sym)} symbols in '{OHLCV_CACHE_TAB_NAME}'."
    except Exception as exc:
        return False, f"Saved locally; Google Sheets '{OHLCV_CACHE_TAB_NAME}' cache write note: {exc}"
    return False, "Google Sheets unavailable; OHLCV cached locally."


def _fetch_daily_bars_for_perf(symbols: list[str], force_refresh: bool = False) -> tuple[dict[str, pd.DataFrame], str]:
    local_payload = load_json_store(OHLCV_LOCAL_CACHE_FILE, {"symbols": {}})
    cache_by_sym: dict[str, list[dict]] = {}
    if isinstance(local_payload, dict) and isinstance(local_payload.get("symbols"), dict):
        for s_k, b_list in local_payload["symbols"].items():
            if isinstance(b_list, list) and b_list:
                cache_by_sym[str(s_k).upper()] = b_list

    if not force_refresh:
        sheet_cache = _fetch_ohlcv_cache_from_sheet(
            GOOGLE_SHEET_NAME, GOOGLE_SHEET_ID, SERVICE_ACCOUNT_FILE
        )
        for s_k, b_list in sheet_cache.items():
            if b_list:
                cache_by_sym[s_k] = b_list

    today_iso = datetime.now().strftime("%Y-%m-%d")
    missing_or_stale: list[str] = []
    for sym in symbols:
        s_up = sym.strip().upper()
        if not s_up:
            continue
        bars = cache_by_sym.get(s_up) or []
        if force_refresh or len(bars) < 25:
            missing_or_stale.append(s_up)
        else:
            last_bar_dt = str(bars[-1].get("Date", ""))
            # Refresh if latest cached bar is more than 3 calendar days behind today
            try:
                days_lag = (
                    pd.Timestamp(today_iso) - pd.Timestamp(last_bar_dt)
                ).days
                if days_lag > 3:
                    missing_or_stale.append(s_up)
            except Exception:
                missing_or_stale.append(s_up)

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json,text/plain,*/*",
    }

    newly_fetched = 0
    for sym in missing_or_stale[:35]:
        ns_ticker = urllib.parse.quote(f"{sym}.NS")
        fetched_ok = False
        for host in ["query1.finance.yahoo.com", "query2.finance.yahoo.com"]:
            url = (
                f"https://{host}/v8/finance/chart/{ns_ticker}"
                "?range=6mo&interval=1d&includePrePost=false"
            )
            req = urllib.request.Request(url, headers=headers, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=8) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                result_list = payload.get("chart", {}).get("result") or []
                if not result_list:
                    continue
                res0 = result_list[0]
                ts_list = res0.get("timestamp") or []
                quote = (res0.get("indicators", {}).get("quote") or [{}])[0]
                raw_o = quote.get("open") or []
                raw_h = quote.get("high") or []
                raw_l = quote.get("low") or []
                raw_c = quote.get("close") or []
                raw_v = quote.get("volume") or []

                dedup_bars: dict[str, dict] = {
                    b["Date"]: b for b in (cache_by_sym.get(sym) or []) if b.get("Date")
                }
                for ts_v, o_v, h_v, l_v, c_v, v_v in zip(
                    ts_list, raw_o, raw_h, raw_l, raw_c, raw_v
                ):
                    if ts_v is None or c_v is None or h_v is None or l_v is None:
                        continue
                    dt_str = datetime.fromtimestamp(int(ts_v)).strftime("%Y-%m-%d")
                    c_f = float(c_v)
                    if c_f <= 0:
                        continue
                    dedup_bars[dt_str] = {
                        "Date": dt_str,
                        "Open": float(o_v if o_v is not None else c_f),
                        "High": float(h_v),
                        "Low": float(l_v),
                        "Close": c_f,
                        "Volume": float(v_v or 0.0),
                    }
                if dedup_bars:
                    cache_by_sym[sym] = [dedup_bars[k] for k in sorted(dedup_bars.keys())]
                    newly_fetched += 1
                    fetched_ok = True
                    break
            except Exception:
                continue
        if not fetched_ok:
            continue

    cache_status_msg = f"Cache ready ({len(cache_by_sym)} symbols in '{OHLCV_CACHE_TAB_NAME}')."
    if newly_fetched > 0:
        ok_c, c_msg = _save_ohlcv_cache_to_sheet(cache_by_sym)
        cache_status_msg = f"Fetched {newly_fetched} fresh symbol(s) · {c_msg}" if ok_c else f"Fetched {newly_fetched} symbol(s) · {c_msg}"

    dfs_out: dict[str, pd.DataFrame] = {}
    for sym in symbols:
        s_up = sym.strip().upper()
        bars = cache_by_sym.get(s_up) or []
        if not bars:
            continue
        bdf = pd.DataFrame(bars)
        bdf["DT"] = pd.to_datetime(bdf["Date"], errors="coerce")
        bdf = bdf.dropna(subset=["DT"]).sort_values("DT").reset_index(drop=True)
        if not bdf.empty:
            dfs_out[s_up] = bdf

    return dfs_out, cache_status_msg


def build_category_performance_report(
    sig_df: pd.DataFrame,
    live_df: pd.DataFrame,
    vel_snapshots: list[dict],
    quant_df: pd.DataFrame,
    duration_label: str = "Last Month",
    force_refresh_ohlcv: bool = False,
) -> dict:
    days_win = PERFORMANCE_DURATION_DAYS.get(duration_label, 30)
    discoveries: list[dict] = []
    all_dates: list[pd.Timestamp] = []

    # 1. Signals (sheet1)
    if sig_df is not None and not sig_df.empty:
        for _, r in sig_df.iterrows():
            sym = str(r.get("Symbol", "")).strip().upper()
            cat = str(r.get("Strategy", "")).strip() or "Uncategorized"
            dt = _vel_parse_flexible_date(r.get("Date", ""))
            px = float(r.get("LTP", 0.0) or 0.0)
            if sym and dt is not None:
                all_dates.append(dt)
                discoveries.append({
                    "Source": "Signals",
                    "Category": cat,
                    "Symbol": sym,
                    "Signal_Date": dt,
                    "Signal_Date_Str": dt.strftime("%Y-%m-%d"),
                    "Disc_Price": px,
                })

    # 2. Live Stream ('Signals' tab -> 20DMA, MACD, Increasing Trend, etc.)
    if live_df is not None and not live_df.empty and "Symbol" in live_df.columns:
        for _, r in live_df.iterrows():
            sym = _extract_symbol_from_link(r.get("Symbol", "")).strip().upper()
            raw_cat = str(r.get("Category", "")).strip() or "Live"
            cat = f"Live: {raw_cat}"
            dt = _vel_parse_flexible_date(r.get("Date", ""))
            px = float(r.get("Close", r.get("LTP", r.get("Price", 0.0))) or 0.0)
            if sym and dt is not None:
                all_dates.append(dt)
                discoveries.append({
                    "Source": "Live Stream",
                    "Category": cat,
                    "Symbol": sym,
                    "Signal_Date": dt,
                    "Signal_Date_Str": dt.strftime("%Y-%m-%d"),
                    "Disc_Price": px,
                })

    # 3. Velocity Model snapshots
    if vel_snapshots:
        for r in vel_snapshots:
            sym = str(r.get("Symbol", "")).strip().upper()
            dt = _vel_parse_flexible_date(r.get("Snapshot_Date", ""))
            px = float(r.get("LTP", 0.0) or 0.0)
            if sym and dt is not None:
                all_dates.append(dt)
                discoveries.append({
                    "Source": "Velocity Model",
                    "Category": "Velocity Model",
                    "Symbol": sym,
                    "Signal_Date": dt,
                    "Signal_Date_Str": dt.strftime("%Y-%m-%d"),
                    "Disc_Price": px,
                })

    # 4. Quant tab
    if quant_df is not None and not quant_df.empty:
        for _, r in quant_df.iterrows():
            sym = str(r.get("Ticker", "")).strip().upper()
            dt = _vel_parse_flexible_date(r.get("Latest_Date", ""))
            px = float(r.get("Ref_Entry_Rs", r.get("Close", 0.0)) or 0.0)
            if sym and dt is not None:
                all_dates.append(dt)
                discoveries.append({
                    "Source": "Quant",
                    "Category": "Quant Engine",
                    "Symbol": sym,
                    "Signal_Date": dt,
                    "Signal_Date_Str": dt.strftime("%Y-%m-%d"),
                    "Disc_Price": px,
                })

    if not discoveries:
        return {"empty": True, "message": "No dated signal discoveries found across sheets."}

    anchor_dt = max(all_dates)
    cutoff_dt = anchor_dt - timedelta(days=days_win)

    win_disc = [d for d in discoveries if d["Signal_Date"] >= cutoff_dt]
    if not win_disc:
        return {
            "empty": True,
            "message": f"No discoveries found in '{duration_label}' ({cutoff_dt.strftime('%Y-%m-%d')} to {anchor_dt.strftime('%Y-%m-%d')}).",
        }

    # Deduplicate unique discoveries per (Category, Symbol, Signal_Date)
    unique_map: dict[tuple[str, str, str], dict] = {}
    for d in win_disc:
        key = (d["Category"], d["Symbol"], d["Signal_Date_Str"])
        if key not in unique_map:
            unique_map[key] = d
        else:
            if unique_map[key]["Disc_Price"] <= 0 and d["Disc_Price"] > 0:
                unique_map[key]["Disc_Price"] = d["Disc_Price"]

    unique_discoveries = list(unique_map.values())
    unique_syms = sorted({d["Symbol"] for d in unique_discoveries})

    bars_map, cache_status_msg = _fetch_daily_bars_for_perf(
        unique_syms, force_refresh=force_refresh_ohlcv
    )

    evaluated_rows: list[dict] = []
    for d in unique_discoveries:
        sym = d["Symbol"]
        sig_dt = d["Signal_Date"]
        bdf = bars_map.get(sym)
        if bdf is None or bdf.empty:
            continue

        # Discovery price: use sheet Disc_Price if > 0, else close on/before Signal_Date
        disc_px = float(d["Disc_Price"] or 0.0)
        on_or_before = bdf[bdf["DT"] <= sig_dt]
        if disc_px <= 0:
            if not on_or_before.empty:
                disc_px = float(on_or_before.iloc[-1]["Close"])
            else:
                disc_px = float(bdf.iloc[0]["Close"])

        if disc_px <= 0:
            continue

        # Prior 52-week (~252 trading days) high up to Signal_Date
        prior_252 = on_or_before.iloc[-252:] if len(on_or_before) > 0 else bdf.iloc[:1]
        prior_52w_high = float(prior_252["High"].max()) if not prior_252.empty else disc_px

        # Bars strictly AFTER Signal_Date
        later_bars = bdf[bdf["DT"] > sig_dt]
        latest_bar = bdf.iloc[-1]
        latest_px = float(latest_bar["Close"])
        latest_bar_dt_str = str(latest_bar["Date"])

        ret_today_pct = ((latest_px - disc_px) / disc_px) * 100.0

        if not later_bars.empty:
            max_later_high = float(later_bars["High"].max())
            best_later_close = float(later_bars["Close"].max())
            max_gain_pct = ((max_later_high - disc_px) / disc_px) * 100.0
            hit_2pct = max_gain_pct >= 2.0
            hit_3pct = max_gain_pct >= 3.0
            hit_5pct = max_gain_pct >= 5.0
            hit_52w_high = bool(
                (max_later_high > prior_52w_high * 0.999)
                or (latest_px >= float(bdf["High"].tail(252).max()) * 0.999 and ret_today_pct > 0)
            )
            later_sessions = int(len(later_bars))
        else:
            # Discovered on the latest trading bar itself
            max_later_high = float(latest_bar["High"])
            best_later_close = latest_px
            max_gain_pct = max(0.0, ((max_later_high - disc_px) / disc_px) * 100.0)
            hit_2pct = max_gain_pct >= 2.0
            hit_3pct = max_gain_pct >= 3.0
            hit_5pct = max_gain_pct >= 5.0
            hit_52w_high = bool(max_later_high >= prior_52w_high * 0.999 and ret_today_pct >= 0)
            later_sessions = 0

        evaluated_rows.append({
            "Source": d["Source"],
            "Category": d["Category"],
            "Symbol": sym,
            "TradingView_URL": _build_tv_link(sym),
            "Signal_Date": d["Signal_Date_Str"],
            "Sessions_After": later_sessions,
            "Disc_Price": round(disc_px, 2),
            "Latest_Price": round(latest_px, 2),
            "Latest_Bar_Date": latest_bar_dt_str,
            "Ret_Today_Pct": round(ret_today_pct, 2),
            "Max_Post_Gain_Pct": round(max_gain_pct, 2),
            "Hit_2Pct": bool(hit_2pct),
            "Hit_3Pct": bool(hit_3pct),
            "Hit_5Pct": bool(hit_5pct),
            "Hit_52W_High": bool(hit_52w_high),
        })

    if not evaluated_rows:
        return {
            "empty": True,
            "message": "Could not match OHLCV bars for the selected window.",
            "cache_status_msg": cache_status_msg,
        }

    detail_df = pd.DataFrame(evaluated_rows)

    cat_summary_rows: list[dict] = []
    for cat_name, grp in detail_df.groupby("Category"):
        n_sig = int(len(grp))
        rate_2 = float(grp["Hit_2Pct"].mean() * 100.0)
        rate_3 = float(grp["Hit_3Pct"].mean() * 100.0)
        rate_5 = float(grp["Hit_5Pct"].mean() * 100.0)
        rate_52w = float(grp["Hit_52W_High"].mean() * 100.0)
        avg_ret_today = float(grp["Ret_Today_Pct"].mean())
        avg_max_gain = float(grp["Max_Post_Gain_Pct"].mean())
        pos_today_rate = float((grp["Ret_Today_Pct"] > 0).mean() * 100.0)

        # Composite effectiveness score (0-100) weighting >=3% hit rate, >=2% hit rate, 52W breakout, and return to today
        eff_score = (
            0.35 * rate_3
            + 0.25 * rate_2
            + 0.15 * rate_52w
            + 0.25 * max(-20.0, min(25.0, avg_ret_today * 2.0 + 10.0))
        )

        cat_summary_rows.append({
            "Category": cat_name,
            "Source": str(grp["Source"].iloc[0]),
            "Signals_N": n_sig,
            "Hit_2Pct_Rate": round(rate_2, 1),
            "Hit_3Pct_Rate": round(rate_3, 1),
            "Hit_5Pct_Rate": round(rate_5, 1),
            "Hit_52W_High_Rate": round(rate_52w, 1),
            "Pos_Today_Rate": round(pos_today_rate, 1),
            "Avg_Ret_Today_Pct": round(avg_ret_today, 2),
            "Avg_Max_Gain_Pct": round(avg_max_gain, 2),
            "Effectiveness_Score": round(max(0.0, min(100.0, eff_score)), 1),
        })

    cat_perf_df = (
        pd.DataFrame(cat_summary_rows)
        .sort_values(
            by=["Effectiveness_Score", "Hit_3Pct_Rate", "Avg_Ret_Today_Pct"],
            ascending=[False, False, False],
        )
        .reset_index(drop=True)
    )

    detail_df = detail_df.sort_values(
        by=["Signal_Date", "Ret_Today_Pct"], ascending=[False, False]
    ).reset_index(drop=True)

    return {
        "empty": False,
        "duration_label": duration_label,
        "window_start": cutoff_dt.strftime("%Y-%m-%d"),
        "window_end": anchor_dt.strftime("%Y-%m-%d"),
        "cache_status_msg": cache_status_msg,
        "total_unique_signals": int(len(detail_df)),
        "categories_count": int(len(cat_perf_df)),
        "overall_3pct_rate": round(float(detail_df["Hit_3Pct"].mean() * 100.0), 1),
        "overall_ret_today": round(float(detail_df["Ret_Today_Pct"].mean()), 2),
        "cat_perf_df": cat_perf_df,
        "detail_df": detail_df,
    }


def style_signal_columns(df: pd.DataFrame):
    def _style_row(row):
        styles = pd.Series("", index=row.index)

        turnover_val = float(row.get("Turnover", 0.0))
        if "Turnover" in styles.index and turnover_val >= 400.0:
            styles["Turnover"] = "background-color: #e0f2fe; color: #0f172a;"

        mcap_val = float(row.get("MCap", 0.0))
        if "MCap" in styles.index:
            if mcap_val >= 100000.0:
                styles["MCap"] = "background-color: #e0e7ff; color: #1e293b;"
            else:
                styles["MCap"] = "background-color: #dcfce7; color: #15803d;"

        vol_val = float(row.get("Vol", 0.0))
        w1_vol_val = float(row.get("1W_Vol", 0.0))
        if "Vol" in styles.index and vol_val >= 5000000.0:
            styles["Vol"] = "background-color: #eff6ff; color: #0f172a;"
        if "1W_Vol" in styles.index and (
            w1_vol_val >= 5000000.0
            or (w1_vol_val > 0 and vol_val >= 1.5 * w1_vol_val)
        ):
            styles["1W_Vol"] = "background-color: #dbeafe; color: #0f172a;"

        return styles

    return df.style.apply(_style_row, axis=1)


if "watchlist" not in st.session_state:
    st.session_state.watchlist = load_watchlist_synced()

if "notes" not in st.session_state:
    st.session_state.notes = load_notes_synced()

if "editing_note_for" not in st.session_state:
    st.session_state.editing_note_for = None

if "selected_note_viewer_sym" not in st.session_state:
    st.session_state.selected_note_viewer_sym = None

df_all = load_signals()
df_live_all, live_stream_err = load_live_stream()
df_quant_all, quant_sheet_err = load_quant_data()

with st.sidebar:
    st.markdown("## 🔍 Signal Filters")

    if not df_all.empty:
        date_period = st.selectbox(
            "Date Period",
            options=["Latest Session", "All Dates", "Custom Date"],
            index=0,
        )
        unique_dates = sorted(
            df_all["Date"].replace("", pd.NA).dropna().unique(), reverse=True
        )
        active_date_label = unique_dates[0] if unique_dates else ""

        if date_period == "Latest Session" and unique_dates:
            selected_dates = [unique_dates[0]]
            custom_date_range = None
        elif date_period == "Custom Date" and unique_dates:
            parsed_valid_dates = sorted(
                {
                    pd.to_datetime(d, errors="coerce").date()
                    for d in unique_dates
                    if pd.notna(pd.to_datetime(d, errors="coerce"))
                }
            )
            min_d = parsed_valid_dates[0] if parsed_valid_dates else datetime.now().date()
            max_d = parsed_valid_dates[-1] if parsed_valid_dates else datetime.now().date()
            default_from = max(min_d, max_d - timedelta(days=7))
            from_dt = st.date_input(
                "From Date",
                value=default_from,
                min_value=min_d,
                max_value=max_d,
                key="sidebar_custom_from_date",
            )
            to_dt = st.date_input(
                "To Date",
                value=max_d,
                min_value=min_d,
                max_value=max_d,
                key="sidebar_custom_to_date",
            )
            if from_dt > to_dt:
                st.caption("⚠️ 'From Date' is after 'To Date'; using swapped bounds.")
                start_bound, end_bound = to_dt, from_dt
            else:
                start_bound, end_bound = from_dt, to_dt
            custom_date_range = (start_bound, end_bound)
            selected_dates = [
                d
                for d in unique_dates
                if pd.notna(pd.to_datetime(d, errors="coerce"))
                and start_bound <= pd.to_datetime(d, errors="coerce").date() <= end_bound
            ]
            active_date_label = f"{start_bound.strftime('%Y-%m-%d')} to {end_bound.strftime('%Y-%m-%d')}"
        else:
            selected_dates = list(unique_dates)
            custom_date_range = None
            active_date_label = "All Dates"

        st.caption(f"Active Date: {active_date_label}")

        watchlist_only = st.checkbox(
            f"Show Watchlist Only ({len(st.session_state.watchlist)})",
            value=False,
        )

        st.markdown("### Strategy Selection")
        available_strats = [
            s
            for s in dict.fromkeys(ALL_STRATEGIES + sorted(df_all["Strategy"].unique()))
            if s not in REMOVED_STRATEGIES
        ]
        saved_unchecked_strats = load_unchecked_prefs(
            "off_strats", "unchecked_strategies"
        )
        for strat in available_strats:
            w_key = f"chk_strat_{strat}"
            if w_key not in st.session_state:
                st.session_state[w_key] = strat not in saved_unchecked_strats
            st.checkbox(
                strat,
                key=w_key,
                on_change=persist_checkbox_group,
                args=("strat", available_strats, "chk_strat_"),
            )
        selected_strategies = [
            s
            for s in available_strats
            if st.session_state.get(f"chk_strat_{s}", True)
        ]

        st.markdown("### Action Selection")
        readiness_options = ["Ready", "Wait"]
        saved_unchecked_acts = load_unchecked_prefs("off_acts", "unchecked_actions")
        for r_opt in readiness_options:
            w_key = f"chk_readiness_{r_opt}"
            if w_key not in st.session_state:
                st.session_state[w_key] = r_opt not in saved_unchecked_acts
            st.checkbox(
                r_opt,
                key=w_key,
                on_change=persist_checkbox_group,
                args=("act", readiness_options, "chk_readiness_"),
            )
        selected_readiness = [
            r_opt
            for r_opt in readiness_options
            if st.session_state.get(f"chk_readiness_{r_opt}", True)
        ]

        st.markdown("### Smoothness Filter")
        min_r2 = st.slider(
            "Min Smoothness (R²)",
            min_value=0.0,
            max_value=1.0,
            value=0.0,
            step=0.05,
        )
    else:
        st.info("No signals available.")
        selected_dates = []
        watchlist_only = False
        selected_strategies = []
        selected_readiness = []
        min_r2 = 0.0

    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.session_state.watchlist = load_watchlist_synced()
        st.session_state.notes = load_notes_synced()
        st.rerun()

df_view = df_all.copy()

if not df_view.empty:
    if selected_dates:
        df_view = df_view[df_view["Date"].isin(selected_dates)]
    if selected_strategies:
        df_view = df_view[df_view["Strategy"].isin(selected_strategies)]
    else:
        df_view = df_view.iloc[0:0]
    if selected_readiness:
        df_view["_readiness_bucket"] = df_view["Action"].apply(_classify_signal_readiness)
        df_view = df_view[df_view["_readiness_bucket"].isin(selected_readiness)].drop(
            columns=["_readiness_bucket"]
        )
    else:
        df_view = df_view.iloc[0:0]
    df_view = df_view[df_view["R2"] >= min_r2]
    if watchlist_only:
        df_view = df_view[df_view["Symbol"].isin(st.session_state.watchlist)]

st.markdown("## 📊 Market Signals Hub")

ready_mask = df_view["Action"].str.contains("Ready", case=False, na=False)
k1, k2, k3, k4 = st.columns(4)
k1.metric("Active Ready Setups", int(ready_mask.sum()))
k2.metric("Swing Low Signals", int((df_view["Strategy"] == "Swing Low").sum()))
k3.metric("AVWAP Bounces", int((df_view["Strategy"] == "AVWAP Bounce").sum()))
k4.metric(
    "Liquidity Sweeps", int((df_view["Strategy"] == "Liquidity Sweep").sum())
)


# Inject full-row hover overlay tracker for Streamlit Glide grids & tables across all tabs
st.components.v1.html(
    """
    <script>
    (function() {
      const parentWin = window.parent;
      const parentDoc = parentWin.document;
      if (!parentDoc || parentWin.__hnrRowHoverInstalled) return;
      parentWin.__hnrRowHoverInstalled = true;

      let overlay = parentDoc.getElementById("hnr-grid-row-hover-overlay");
      if (!overlay) {
        overlay = parentDoc.createElement("div");
        overlay.id = "hnr-grid-row-hover-overlay";
        parentDoc.body.appendChild(overlay);
      }

      function hideOverlay() {
        overlay.style.display = "none";
      }

      parentDoc.addEventListener("mousemove", function(e) {
        const target = e.target;
        if (!target) return hideOverlay();

        const gridWrap = target.closest('[data-testid="stDataFrame"], [data-testid="stDataEditor"]');
        if (!gridWrap) return hideOverlay();

        const scroller = gridWrap.querySelector(".dvn-scroller") || gridWrap;
        const sRect = scroller.getBoundingClientRect();
        const y = e.clientY;

        // Ignore header area (roughly top 38px of scroller) and outside scroller bounds
        if (y < sRect.top + 36 || y > sRect.bottom - 2 || e.clientX < sRect.left || e.clientX > sRect.right) {
          return hideOverlay();
        }

        // Standard Streamlit dataframe/data_editor row height is ~35px
        const rowH = 35;
        const headerOffset = 38;
        const relY = y - (sRect.top + headerOffset);
        if (relY < 0) return hideOverlay();

        const rowIdx = Math.floor(relY / rowH);
        const rowTop = sRect.top + headerOffset + rowIdx * rowH;
        const clampedBottom = Math.min(rowTop + rowH, sRect.bottom);
        if (clampedBottom - rowTop < 8) return hideOverlay();

        overlay.style.left = Math.max(sRect.left, 0) + "px";
        overlay.style.width = Math.max(0, Math.min(sRect.right, parentWin.innerWidth) - Math.max(sRect.left, 0)) + "px";
        overlay.style.top = rowTop + "px";
        overlay.style.height = (clampedBottom - rowTop) + "px";
        overlay.style.display = "block";
      }, { passive: true });

      parentDoc.addEventListener("mouseleave", hideOverlay, { passive: true });
      parentWin.addEventListener("scroll", hideOverlay, { passive: true, capture: true });
    })();
    </script>
    """,
    height=0,
)

(
    tab_signals,
    tab_live_stream,
    tab_watchlist,
    tab_notes,
    tab_analytics,
    tab_velocity,
    tab_quant,
    tab_performance,
) = st.tabs([
    f"Signals ({len(df_view)})",
    f"Live Stream ({len(df_live_all)})",
    f"Watchlist ({len(st.session_state.watchlist)})",
    f"Notes ({len(st.session_state.notes)})",
    "Analytics",
    "Velocity Model",
    f"Quant ({len(df_quant_all)})",
    "Performance",
])

with tab_signals:
    if df_view.empty:
        st.info("No signals match the active sidebar filters.")
    else:
        table_df = (
            df_view[SIGNALS_TABLE_COLUMNS]
            .sort_values(
                by=["Date", "Hits", "R2"], ascending=[False, False, False]
            )
            .copy()
        )
        raw_symbols_order = table_df["Symbol"].tolist()
        table_df["Symbol"] = [_build_tv_link(s) for s in raw_symbols_order]
        table_df["Watchlist"] = [
            s in st.session_state.watchlist for s in raw_symbols_order
        ]
        table_df["Note"] = [
            bool(str(st.session_state.notes.get(s, "")).strip())
            for s in raw_symbols_order
        ]

        table_df["Vol"] = pd.to_numeric(table_df["Vol"], errors="coerce").fillna(0).astype("int64")
        table_df["1W_Vol"] = pd.to_numeric(table_df["1W_Vol"], errors="coerce").fillna(0).astype("int64")
        table_df["Hits"] = pd.to_numeric(table_df["Hits"], errors="coerce").fillna(0).astype("int64")
        for _nc in ["LTP", "SL", "Risk_Pct", "Dist_Pct", "R2", "RSI", "Turnover", "MCap"]:
            if _nc in table_df.columns:
                table_df[_nc] = pd.to_numeric(table_df[_nc], errors="coerce").fillna(0.0).astype("float64")
        styled_table = style_signal_columns(table_df)
        disabled_cols = [
            c for c in table_df.columns if c not in {"Watchlist", "Note"}
        ]

        edited_df = st.data_editor(
            styled_table,
            column_config={
                "Symbol": st.column_config.LinkColumn(
                    "Symbol",
                    display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*",
                ),
                "Hits": st.column_config.NumberColumn("Hits", format="%d"),
                "LTP": st.column_config.NumberColumn("LTP", format="₹%.2f"),
                "SL": st.column_config.NumberColumn("SL", format="₹%.2f"),
                "Risk_Pct": st.column_config.NumberColumn(
                    "Risk%", format="%.1f%%"
                ),
                "Dist_Pct": st.column_config.NumberColumn(
                    "Dist to 52WH%", format="%.1f%%"
                ),
                "52W_Date": st.column_config.TextColumn("52W Date"),
                "R2": st.column_config.NumberColumn("R²", format="%.2f"),
                "RSI": st.column_config.NumberColumn("RSI", format="%.0f"),
                "Turnover": st.column_config.NumberColumn(
                    "Turnover", format="₹%.1f Cr"
                ),
                "MCap": st.column_config.NumberColumn(
                    "MCap", format="₹%,.0f Cr"
                ),
                "Vol": st.column_config.NumberColumn("Vol", format="%d"),
                "1W_Vol": st.column_config.NumberColumn("1W Vol", format="%d"),
                "Watchlist": st.column_config.CheckboxColumn("Watchlist"),
                "Note": st.column_config.CheckboxColumn("Note"),
            },
            disabled=disabled_cols,
            hide_index=True,
            use_container_width=True,
            height=600,
            key="signals_data_editor",
        )

        updated_watchlist = list(st.session_state.watchlist)
        watchlist_changed = False
        for _, erow in edited_df.iterrows():
            sym = _extract_symbol_from_link(erow["Symbol"])
            checked_wl = bool(erow["Watchlist"])
            if checked_wl and sym not in updated_watchlist:
                updated_watchlist.append(sym)
                watchlist_changed = True
            elif not checked_wl and sym in updated_watchlist:
                updated_watchlist.remove(sym)
                watchlist_changed = True

        if watchlist_changed:
            st.session_state.watchlist = updated_watchlist
            save_watchlist_synced(st.session_state.watchlist)
            st.rerun()

        view_syms = sorted({s for s in raw_symbols_order if s})
        default_sym = (
            st.session_state.editing_note_for
            if st.session_state.editing_note_for in view_syms
            else (view_syms[0] if view_syms else "")
        )

        st.markdown("Select Symbol to view / edit trade plan note:")
        c_combo, c_btn = st.columns([5, 1])
        with c_combo:
            chosen_note_sym = st.selectbox(
                "Select Symbol to view / edit trade plan note:",
                options=view_syms,
                index=(
                    view_syms.index(default_sym)
                    if default_sym in view_syms
                    else 0
                ),
                label_visibility="collapsed",
                key="quick_note_symbol_select",
            )
        with c_btn:
            if st.button(
                "Edit Note", use_container_width=True, key="btn_edit_note_below"
            ):
                st.session_state.editing_note_for = chosen_note_sym

        if chosen_note_sym and (
            st.session_state.editing_note_for == chosen_note_sym
            or st.session_state.notes.get(chosen_note_sym)
        ):
            with st.container(border=True):
                st.markdown(f"**Trade Plan Note — {chosen_note_sym}**")
                current_trade_note = st.session_state.notes.get(
                    chosen_note_sym, ""
                )
                draft_note = st.text_area(
                    f"Trade plan note for {chosen_note_sym}",
                    value=current_trade_note,
                    height=380,
                    label_visibility="collapsed",
                    key=f"inline_note_area_{chosen_note_sym}",
                )
                b_save, b_clear, b_close = st.columns([1, 1, 1])
                if b_save.button(
                    "Save Trade Note",
                    type="primary",
                    key=f"save_inline_note_{chosen_note_sym}",
                ):
                    if draft_note.strip():
                        st.session_state.notes[chosen_note_sym] = (
                            draft_note.strip()
                        )
                    else:
                        st.session_state.notes.pop(chosen_note_sym, None)
                    save_notes_synced(st.session_state.notes)
                    st.success(f"Saved note for {chosen_note_sym}.")
                    st.rerun()
                if b_clear.button(
                    "Clear Note", key=f"clear_inline_note_{chosen_note_sym}"
                ):
                    st.session_state.notes.pop(chosen_note_sym, None)
                    save_notes_synced(st.session_state.notes)
                    st.session_state.editing_note_for = None
                    st.rerun()
                if b_close.button(
                    "Close Editor", key=f"close_inline_note_{chosen_note_sym}"
                ):
                    st.session_state.editing_note_for = None
                    st.rerun()

with tab_live_stream:
    if live_stream_err:
        st.warning(live_stream_err)
    elif df_live_all.empty:
        st.info("No records found in the 'Signals' worksheet.")
    else:
        live_dates = sorted(
            df_live_all["Date"].replace("", pd.NA).dropna().unique(), reverse=True
        )
        live_categories = sorted(
            df_live_all["Category"].replace("", pd.NA).dropna().unique()
        )

        f_col1, f_col2, f_col3 = st.columns([1.4, 2.6, 1.0])
        with f_col1:
            date_options = ["All Dates"] + live_dates
            selected_live_date = st.selectbox(
                "Filter by Date",
                options=date_options,
                index=0,
                key="live_stream_date_filter",
            )
        with f_col2:
            selected_live_categories = st.multiselect(
                "Filter by Category",
                options=live_categories,
                default=live_categories,
                key="live_stream_category_filter",
            )
        with f_col3:
            st.markdown(
                "<div style='height: 1.65rem;'></div>", unsafe_allow_html=True
            )
            if st.button(
                "🔄 Sync Live Stream",
                use_container_width=True,
                key="btn_refresh_live_stream",
            ):
                st.cache_data.clear()
                st.session_state.watchlist = load_watchlist_synced()
                st.session_state.notes = load_notes_synced()
                st.rerun()

        df_live_view = df_live_all.copy()
        if selected_live_date != "All Dates":
            df_live_view = df_live_view[df_live_view["Date"] == selected_live_date]
        if selected_live_categories:
            df_live_view = df_live_view[
                df_live_view["Category"].isin(selected_live_categories)
            ]
        else:
            df_live_view = df_live_view.iloc[0:0]

        sort_cols = [
            c for c in ["Date", "Time", "Timestamp"] if c in df_live_view.columns
        ]
        if sort_cols and not df_live_view.empty:
            df_live_view = df_live_view.sort_values(
                by=sort_cols, ascending=[False] * len(sort_cols)
            )

        live_sym_names = (
            df_live_view["Symbol"].apply(_extract_symbol_from_link)
            if "Symbol" in df_live_view.columns and not df_live_view.empty
            else pd.Series([], dtype=str)
        )
        m1, m2, m3 = st.columns(3)
        m1.metric("Unique Alerts Shown", len(df_live_view))
        m2.metric(
            "Unique Symbols",
            int(live_sym_names.nunique()) if not live_sym_names.empty else 0,
        )
        m3.metric(
            "Categories Shown",
            int(df_live_view["Category"].nunique())
            if not df_live_view.empty
            else 0,
        )

        if df_live_view.empty:
            st.info(
                "No live stream signals match the selected Date and Category filters."
            )
        else:
            preferred_after_2nd = [
                "Category",
                "Day_Hits",
                "Total_Hits",
                "Time",
                "Timestamp",
                "Action",
                "LTP",
                "Close",
                "Price",
                "Pivot",
                "Breakout",
                "SL",
                "Stop Loss",
                "Risk_Pct",
                "Risk (%)",
                "Vol",
                "Volume",
                "Vol_Ratio",
                "Vol_Ratio_20D",
                "RVOL",
                "RSI",
                "RSI_14",
                "Turnover",
                "MCap",
                "Mcap",
            ]
            lead_cols = [
                c for c in ["Date", "Symbol"] if c in df_live_view.columns
            ]
            mid_cols = [
                c
                for c in preferred_after_2nd
                if c in df_live_view.columns and c not in lead_cols
            ]
            tail_cols = [
                c
                for c in df_live_view.columns
                if c not in lead_cols and c not in mid_cols
            ]
            display_live_df = df_live_view[
                lead_cols + mid_cols + tail_cols
            ].copy()

            display_live_df["Watchlist"] = live_sym_names.isin(
                st.session_state.watchlist
            ).values
            display_live_df["Note"] = live_sym_names.apply(
                lambda s: bool(str(st.session_state.notes.get(s, "")).strip())
            ).values

            live_disabled_cols = [
                c
                for c in display_live_df.columns
                if c not in {"Watchlist", "Note"}
            ]

            live_col_config = {
                "Symbol": st.column_config.LinkColumn(
                    "Symbol",
                    display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*",
                ),
                "Day_Hits": st.column_config.NumberColumn(
                    "Day Hits", format="%d"
                ),
                "Total_Hits": st.column_config.NumberColumn(
                    "Total Hits", format="%d"
                ),
                "Watchlist": st.column_config.CheckboxColumn("Watchlist"),
                "Note": st.column_config.CheckboxColumn("Note"),
            }
            for col in display_live_df.columns:
                cl = col.lower()
                if col in {
                    "Symbol",
                    "Day_Hits",
                    "Total_Hits",
                    "Watchlist",
                    "Note",
                }:
                    continue
                elif any(
                    k in cl
                    for k in [
                        "ltp",
                        "price",
                        "close",
                        "pivot",
                        "breakout",
                        "sl",
                        "stop",
                    ]
                ):
                    if "pct" not in cl and "%" not in cl:
                        live_col_config[col] = st.column_config.NumberColumn(
                            col, format="₹%.2f"
                        )
                elif "turnover" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(
                        col, format="₹%.1f Cr"
                    )
                elif "mcap" in cl or "market cap" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(
                        col, format="₹%,.0f Cr"
                    )
                elif (
                    "pct" in cl
                    or "%" in cl
                    or "change" in cl
                    or "dist" in cl
                ):
                    live_col_config[col] = st.column_config.NumberColumn(
                        col, format="%.2f%%"
                    )
                elif "rvol" in cl or "ratio" in cl or "mult" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(
                        col, format="%.2fx"
                    )
                elif "rsi" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(
                        col, format="%.1f"
                    )
                elif "vol" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(
                        col, format="%,.0f"
                    )

            def _style_live_stream(df_in: pd.DataFrame):
                def _row_styler(row):
                    styles = pd.Series("", index=row.index)
                    if "Category" in styles.index:
                        styles["Category"] = (
                            "background-color: #eef2ff; color: #1e3a8a; font-weight: 600;"
                        )
                    if "Action" in styles.index:
                        act_txt = str(row.get("Action", "")).lower()
                        if (
                            "buy" in act_txt
                            or "breakout" in act_txt
                            or "ready" in act_txt
                        ):
                            styles["Action"] = (
                                "background-color: #dcfce7; color: #15803d; font-weight: 600;"
                            )
                    return styles

                return df_in.style.apply(_row_styler, axis=1)

            for _lcol in display_live_df.columns:
                if _lcol in {"Date", "Symbol", "Category", "Action", "Time", "Timestamp", "52W_Date", "52W High Date", "High_52W_Date", "Sector", "Industry", "Watchlist", "Note"}:
                    continue
                if pd.api.types.is_numeric_dtype(display_live_df[_lcol]):
                    if _lcol in {"Day_Hits", "Total_Hits", "Volume", "Vol", "1W_Vol"}:
                        display_live_df[_lcol] = pd.to_numeric(display_live_df[_lcol], errors="coerce").fillna(0).astype("int64")
                    else:
                        display_live_df[_lcol] = pd.to_numeric(display_live_df[_lcol], errors="coerce").fillna(0.0).astype("float64")

            edited_live_df = st.data_editor(
                _style_live_stream(display_live_df),
                column_config=live_col_config,
                disabled=live_disabled_cols,
                hide_index=True,
                use_container_width=True,
                height=580,
                key="live_stream_data_editor",
            )

            updated_live_wl = list(st.session_state.watchlist)
            live_wl_changed = False
            for _, erow in edited_live_df.iterrows():
                sym = _extract_symbol_from_link(erow.get("Symbol", ""))
                if not sym:
                    continue
                checked_wl = bool(erow.get("Watchlist", False))
                if checked_wl and sym not in updated_live_wl:
                    updated_live_wl.append(sym)
                    live_wl_changed = True
                elif not checked_wl and sym in updated_live_wl:
                    updated_live_wl.remove(sym)
                    live_wl_changed = True

            if live_wl_changed:
                st.session_state.watchlist = updated_live_wl
                save_watchlist_synced(st.session_state.watchlist)
                st.rerun()

            live_view_syms = sorted({s for s in live_sym_names.tolist() if s})
            default_live_sym = (
                st.session_state.editing_note_for
                if st.session_state.editing_note_for in live_view_syms
                else (live_view_syms[0] if live_view_syms else "")
            )

            with st.expander("🇮🇳 Indian Comma-Separated Reference (xx,xx,xx,xxx)", expanded=False):
                ind_cols_show = [c for c in display_live_df.columns if c not in {"Watchlist", "Note"}]
                ind_ref_df = display_live_df[ind_cols_show].copy()
                if "Symbol" in ind_ref_df.columns:
                    ind_ref_df["Symbol"] = ind_ref_df["Symbol"].apply(_extract_symbol_from_link)
                for _ic in ind_ref_df.columns:
                    if pd.api.types.is_numeric_dtype(ind_ref_df[_ic]):
                        icl = _ic.lower()
                        if any(k in icl for k in ["ltp", "price", "close", "pivot", "breakout", "sl", "stop"]) and "pct" not in icl:
                            ind_ref_df[_ic] = ind_ref_df[_ic].apply(lambda x: format_indian_number(x, decimals=2, prefix="₹"))
                        elif "turnover" in icl:
                            ind_ref_df[_ic] = ind_ref_df[_ic].apply(lambda x: format_indian_number(x, decimals=1, prefix="₹", suffix=" Cr"))
                        elif "mcap" in icl or "market cap" in icl:
                            ind_ref_df[_ic] = ind_ref_df[_ic].apply(lambda x: format_indian_number(x, decimals=0, prefix="₹", suffix=" Cr"))
                        elif "pct" in icl or "%" in icl or "dist" in icl:
                            ind_ref_df[_ic] = ind_ref_df[_ic].apply(lambda x: f"{float(x):.2f}%")
                        elif "rvol" in icl or "ratio" in icl:
                            ind_ref_df[_ic] = ind_ref_df[_ic].apply(lambda x: f"{float(x):.2f}x")
                        elif "rsi" in icl:
                            ind_ref_df[_ic] = ind_ref_df[_ic].apply(lambda x: f"{float(x):.1f}")
                        else:
                            ind_ref_df[_ic] = ind_ref_df[_ic].apply(lambda x: format_indian_number(x, decimals=0))
                st.dataframe(ind_ref_df, hide_index=True, use_container_width=True)

            st.markdown("Select Symbol to view / edit trade plan note:")
            lc_combo, lc_btn = st.columns([5, 1])
            with lc_combo:
                chosen_live_note_sym = st.selectbox(
                    "Select Symbol to view / edit trade plan note:",
                    options=live_view_syms,
                    index=(
                        live_view_syms.index(default_live_sym)
                        if default_live_sym in live_view_syms
                        else 0
                    ),
                    label_visibility="collapsed",
                    key="live_quick_note_symbol_select",
                )
            with lc_btn:
                if st.button(
                    "Edit Note",
                    use_container_width=True,
                    key="btn_live_edit_note_below",
                ):
                    st.session_state.editing_note_for = chosen_live_note_sym

            if chosen_live_note_sym and (
                st.session_state.editing_note_for == chosen_live_note_sym
                or st.session_state.notes.get(chosen_live_note_sym)
            ):
                with st.container(border=True):
                    st.markdown(f"**Trade Plan Note — {chosen_live_note_sym}**")
                    current_live_note = st.session_state.notes.get(
                        chosen_live_note_sym, ""
                    )
                    draft_live_note = st.text_area(
                        f"Trade plan note for {chosen_live_note_sym}",
                        value=current_live_note,
                        height=380,
                        label_visibility="collapsed",
                        key=f"live_inline_note_area_{chosen_live_note_sym}",
                    )
                    lb_save, lb_clear, lb_close = st.columns([1, 1, 1])
                    if lb_save.button(
                        "Save Trade Note",
                        type="primary",
                        key=f"save_live_inline_note_{chosen_live_note_sym}",
                    ):
                        if draft_live_note.strip():
                            st.session_state.notes[chosen_live_note_sym] = (
                                draft_live_note.strip()
                            )
                        else:
                            st.session_state.notes.pop(
                                chosen_live_note_sym, None
                            )
                        save_notes_synced(st.session_state.notes)
                        st.success(f"Saved note for {chosen_live_note_sym}.")
                        st.rerun()
                    if lb_clear.button(
                        "Clear Note",
                        key=f"clear_live_inline_note_{chosen_live_note_sym}",
                    ):
                        st.session_state.notes.pop(chosen_live_note_sym, None)
                        save_notes_synced(st.session_state.notes)
                        st.session_state.editing_note_for = None
                        st.rerun()
                    if lb_close.button(
                        "Close Editor",
                        key=f"close_live_inline_note_{chosen_live_note_sym}",
                    ):
                        st.session_state.editing_note_for = None
                        st.rerun()



def _build_watchlist_category_context(
    sym: str,
    parts_list: list[str],
    cat_perf_df: pd.DataFrame | None,
    detail_df: pd.DataFrame | None,
) -> tuple[list[str], list[str]]:
    """
    Matches a shortlisted stock's discovery categories/sources against the
    historical Category Scorecard and Signal-by-Signal history from the Performance tab.
    Returns (category_insights_lines, stock_past_hits_lines).
    """
    cat_lines: list[str] = []
    past_lines: list[str] = []

    if cat_perf_df is None or cat_perf_df.empty:
        return cat_lines, past_lines

    perf_lookup: dict[str, dict] = {}
    for _, pr in cat_perf_df.iterrows():
        c_name = str(pr.get("Category", "")).strip()
        if c_name:
            perf_lookup[c_name.lower()] = pr.to_dict()

    matched_cats: list[str] = []
    for label in parts_list:
        raw_part = label.split(" (")[0].split(" — ")[0].strip()
        candidates_to_check = [raw_part]
        if raw_part.startswith("Live: "):
            candidates_to_check.append(raw_part.replace("Live: ", "", 1).strip())
        if raw_part.upper() == "QUANT":
            candidates_to_check.append("Quant Engine")
        if raw_part.upper() == "VELOCITY MODEL":
            candidates_to_check.append("Velocity Model")

        for cand in candidates_to_check:
            p_info = perf_lookup.get(cand.lower())
            if p_info and p_info["Category"] not in matched_cats:
                matched_cats.append(p_info["Category"])
                n_val = int(p_info.get("Signals_N", 0) or 0)
                h2_val = float(p_info.get("Hit_2Pct_Rate", 0.0) or 0.0)
                h3_val = float(p_info.get("Hit_3Pct_Rate", 0.0) or 0.0)
                h52_val = float(p_info.get("Hit_52W_High_Rate", 0.0) or 0.0)
                avg_t_val = float(p_info.get("Avg_Ret_Today_Pct", 0.0) or 0.0)
                cat_lines.append(
                    f"`{p_info['Category']}` (N={n_val}): ≥+2% `{h2_val:.1f}%` · ≥+3% `{h3_val:.1f}%` · 52W High `{h52_val:.1f}%` · Avg Today `{avg_t_val:+.2f}%`"
                )
                break

    if detail_df is not None and not detail_df.empty and "Symbol" in detail_df.columns:
        s_hist = detail_df[detail_df["Symbol"].str.upper() == sym.strip().upper()]
        if not s_hist.empty:
            for _, sr in s_hist.head(4).iterrows():
                sig_d = str(sr.get("Signal_Date", "")).strip()
                s_cat = str(sr.get("Category", "")).strip()
                ret_t = float(sr.get("Ret_Today_Pct", 0.0) or 0.0)
                peak_p = float(sr.get("Max_Post_Gain_Pct", 0.0) or 0.0)
                flags = []
                if bool(sr.get("Hit_2Pct")):
                    flags.append("≥+2%")
                if bool(sr.get("Hit_3Pct")):
                    flags.append("≥+3%")
                if bool(sr.get("Hit_52W_High")):
                    flags.append("52W High")
                flag_txt = ", ".join(flags) if flags else "No target hit yet"
                past_lines.append(
                    f"`{sig_d}` [{s_cat}]: Peak `{peak_p:+.2f}%` · Today `{ret_t:+.2f}%` ({flag_txt})"
                )

    return cat_lines, past_lines


with tab_watchlist:
    st.markdown("### ⭐ Shortlisted Watchlist")
    wl_perf_dur = st.selectbox(
        "Category Performance Window",
        options=list(PERFORMANCE_DURATION_DAYS.keys()),
        index=2,  # Default: "Last Month"
        key="wl_perf_window_combo",
    )
    wl_perf_report = build_category_performance_report(
        sig_df=df_all,
        live_df=df_live_all,
        vel_snapshots=load_velocity_snapshots_synced(),
        quant_df=df_quant_all,
        duration_label=wl_perf_dur,
        force_refresh_ohlcv=False,
    )
    wl_cat_perf_df = None if wl_perf_report.get("empty") else wl_perf_report.get("cat_perf_df")
    wl_detail_df = None if wl_perf_report.get("empty") else wl_perf_report.get("detail_df")
    live_syms_all = (
        sorted(
            {
                _extract_symbol_from_link(s)
                for s in df_live_all["Symbol"].dropna().tolist()
                if _extract_symbol_from_link(s)
            }
        )
        if not df_live_all.empty and "Symbol" in df_live_all.columns
        else []
    )
    quant_syms_all = (
        sorted(df_quant_all["Ticker"].dropna().unique().tolist())
        if not df_quant_all.empty and "Ticker" in df_quant_all.columns
        else []
    )
    all_syms = sorted(
        list(
            dict.fromkeys(
                (sorted(df_all["Symbol"].unique()) if not df_all.empty else [])
                + live_syms_all
                + quant_syms_all
            )
        )
    )
    add_sym = st.selectbox(
        "Add Symbol to Watchlist", options=[""] + all_syms, index=0
    )
    if st.button("Add to Watchlist") and add_sym:
        if add_sym not in st.session_state.watchlist:
            st.session_state.watchlist.append(add_sym)
            save_watchlist_synced(st.session_state.watchlist)
            st.rerun()

    if not st.session_state.watchlist:
        st.info(
            "Your watchlist is empty. Shortlist symbols from Cards, check Watchlist in Signals, or add one above."
        )
    else:
        unique_wl_syms = list(dict.fromkeys(st.session_state.watchlist))
        for wl_idx, sym in enumerate(unique_wl_syms):
            sig_matches = (
                df_all[df_all["Symbol"] == sym]
                .sort_values(by=["Date", "Time"], ascending=[False, False])
                if not df_all.empty and "Symbol" in df_all.columns
                else pd.DataFrame()
            )
            live_matches = (
                df_live_all[
                    df_live_all["Symbol"].apply(_extract_symbol_from_link) == sym
                ]
                if not df_live_all.empty and "Symbol" in df_live_all.columns
                else pd.DataFrame()
            )

            parts_list: list[str] = []
            if not sig_matches.empty:
                for _, mr in sig_matches.iterrows():
                    s_name = str(mr.get("Strategy", "")).strip()
                    a_name = str(mr.get("Action", "")).strip()
                    d_name = str(mr.get("Date", "")).strip()
                    label = f"{s_name} — {a_name}".strip(" —")
                    if d_name:
                        label = f"{label} ({d_name})"
                    if label and label not in parts_list:
                        parts_list.append(label)

            if not live_matches.empty:
                for _, lr in live_matches.iterrows():
                    c_name = str(lr.get("Category", "")).strip()
                    a_name = str(lr.get("Action", "")).strip()
                    d_name = str(lr.get("Date", "")).strip()
                    live_label = f"Live: {c_name}"
                    if a_name:
                        live_label = f"{live_label} — {a_name}"
                    if d_name:
                        live_label = f"{live_label} ({d_name})"
                    if live_label not in parts_list:
                        parts_list.append(live_label)

            with st.container(border=True):
                c_left, c_right = st.columns([4, 1])
                with c_left:
                    if not sig_matches.empty:
                        row = sig_matches.iloc[0]
                        st.markdown(
                            f"**{sym}** — `{row['Strategy']}` | **{row['Action']}** | "
                            f"LTP: **₹{row['LTP']:,.2f}** | SL: **₹{row['SL']:,.2f}** ({row['Risk_Pct']:.1f}%) | "
                            f"R²: **{row['R2']:.2f}** | RSI: **{row['RSI']:.0f}**"
                        )
                        st.caption(
                            f"Date: {row['Date']} ({row['Time']}) | Dist to 52WH: {row['Dist_Pct']:.1f}% ({row['52W_Date']}) | "
                            f"Turnover: ₹{row['Turnover']:.1f} Cr | Vol: {row['Vol']:,} vs 1W Avg: {row['1W_Vol']:,} | [TradingView Chart]({row['Chart']})"
                        )
                    elif not live_matches.empty:
                        lrow = live_matches.iloc[0]
                        tv_url = (
                            str(lrow.get("Symbol", "")).strip()
                            or _build_tv_link(sym)
                        )
                        st.markdown(
                            f"**{sym}** — `{lrow.get('Category', '')}`"
                            + (
                                f" | **{lrow.get('Action', '')}**"
                                if str(lrow.get("Action", "")).strip()
                                else ""
                            )
                        )
                        st.caption(
                            f"Date: {lrow.get('Date', '')} | [TradingView Chart]({tv_url})"
                        )
                    else:
                        tv_url = _build_tv_link(sym)
                        st.markdown(f"**{sym}**")
                        st.caption(f"[TradingView Chart]({tv_url})")

                    if parts_list:
                        st.caption(
                            f"**Included in ({len(parts_list)}):** "
                            + " • ".join(parts_list)
                        )

                    cat_perf_lines, sym_past_lines = _build_watchlist_category_context(
                        sym=sym,
                        parts_list=parts_list,
                        cat_perf_df=wl_cat_perf_df,
                        detail_df=wl_detail_df,
                    )
                    if cat_perf_lines:
                        st.caption(
                            f"**Category Past Track Record ({wl_perf_dur}):** "
                            + " | ".join(cat_perf_lines)
                        )
                    if sym_past_lines:
                        st.caption(
                            f"**{sym} Past Discovery Outcomes ({wl_perf_dur}):** "
                            + " • ".join(sym_past_lines)
                        )
                with c_right:
                    if st.button(
                        "★ Watching",
                        key=f"wl_single_card_{wl_idx}_{sym}",
                        use_container_width=True,
                    ):
                        if sym in st.session_state.watchlist:
                            st.session_state.watchlist.remove(sym)
                            save_watchlist_synced(st.session_state.watchlist)
                            st.rerun()
                    if st.button(
                        "🗑️ Delete",
                        key=f"wl_delete_card_{wl_idx}_{sym}",
                        use_container_width=True,
                    ):
                        if sym in st.session_state.watchlist:
                            st.session_state.watchlist.remove(sym)
                            save_watchlist_synced(st.session_state.watchlist)
                            st.rerun()

with tab_notes:
    st.markdown("### 📝 Saved Signal Notes")
    noted_items = {
        str(sym).strip(): str(txt).strip()
        for sym, txt in st.session_state.notes.items()
        if str(sym).strip() and str(txt).strip()
    }

    if not noted_items:
        st.info("No signals currently have saved notes.")
    else:
        noted_syms = list(noted_items.keys())
        if st.session_state.selected_note_viewer_sym not in noted_items:
            st.session_state.selected_note_viewer_sym = noted_syms[0]

        active_note_sym = st.session_state.selected_note_viewer_sym
        pane_left, pane_right = st.columns([1.15, 2.85], gap="medium")

        with pane_left:
            with st.container(border=True):
                st.markdown(f"**Noted Symbols ({len(noted_syms)})**")
                for idx in range(0, len(noted_syms), 2):
                    btn_col1, btn_col2 = st.columns(2, gap="small")
                    sym1 = noted_syms[idx]
                    is_sel1 = sym1 == active_note_sym
                    with btn_col1:
                        if st.button(
                            f"{'▸ ' if is_sel1 else ''}{sym1}",
                            key=f"note_pane_btn_{sym1}",
                            type="primary" if is_sel1 else "secondary",
                            use_container_width=True,
                        ):
                            st.session_state.selected_note_viewer_sym = sym1
                            st.rerun()

                    if idx + 1 < len(noted_syms):
                        sym2 = noted_syms[idx + 1]
                        is_sel2 = sym2 == active_note_sym
                        with btn_col2:
                            if st.button(
                                f"{'▸ ' if is_sel2 else ''}{sym2}",
                                key=f"note_pane_btn_{sym2}",
                                type="primary" if is_sel2 else "secondary",
                                use_container_width=True,
                            ):
                                st.session_state.selected_note_viewer_sym = sym2
                                st.rerun()

        with pane_right:
            with st.container(border=True):
                tv_href = _build_tv_link(active_note_sym)
                hdr_col, del_col = st.columns([4.2, 0.8])
                with hdr_col:
                    st.markdown(
                        f'<a class="notes-sym-link" href="{tv_href}" target="_blank" rel="noopener noreferrer">{active_note_sym} ↗</a>',
                        unsafe_allow_html=True,
                    )
                with del_col:
                    if st.button(
                        "🗑️ Delete Note",
                        key=f"delete_note_viewer_{active_note_sym}",
                        use_container_width=True,
                    ):
                        st.session_state.notes.pop(active_note_sym, None)
                        if st.session_state.editing_note_for == active_note_sym:
                            st.session_state.editing_note_for = None
                        remaining = [
                            s for s in noted_syms if s != active_note_sym
                        ]
                        st.session_state.selected_note_viewer_sym = (
                            remaining[0] if remaining else None
                        )
                        save_notes_synced(st.session_state.notes)
                        st.rerun()

                matched_tags = []
                if not df_all.empty and "Symbol" in df_all.columns:
                    m_sig = df_all[df_all["Symbol"] == active_note_sym]
                    for _, r in m_sig.iterrows():
                        matched_tags.append(
                            f"{r.get('Strategy', '')} ({r.get('Action', '')})".strip()
                        )
                if not df_live_all.empty and "Symbol" in df_live_all.columns:
                    live_syms_clean = df_live_all["Symbol"].apply(
                        _extract_symbol_from_link
                    )
                    m_live = df_live_all[live_syms_clean == active_note_sym]
                    for _, r in m_live.iterrows():
                        matched_tags.append(
                            f"Live: {r.get('Category', '')} [{r.get('Date', '')}]".strip()
                        )
                if matched_tags:
                    st.caption(
                        " | ".join(dict.fromkeys(t for t in matched_tags if t))
                    )

                kv_rows = _parse_note_kv_rows(noted_items[active_note_sym])
                rows_html = []
                for k_str, v_str in kv_rows:
                    rows_html.append(
                        f"<tr><td class='kv-key-col'>{k_str}</td><td class='kv-val-col'>{v_str}</td></tr>"
                    )
                st.markdown(
                    "<div style='background:#f8fafc; border-radius:6px; padding:0.45rem 0.7rem;'>"
                    "<table class='kv-align-table'><tbody>"
                    + "".join(rows_html)
                    + "</tbody></table></div>",
                    unsafe_allow_html=True,
                )

with tab_analytics:
    st.markdown("### 🤖 Gemini AI Scrutiny & Daily Snapshot History")

    all_snapshots = load_ai_snapshots_synced()
    saved_snap_dates = sorted(
        {
            str(r.get("Snapshot_Date", "")).strip()
            for r in all_snapshots
            if str(r.get("Snapshot_Date", "")).strip()
        },
        reverse=True,
    )

    today_str = datetime.now().strftime("%Y-%m-%d")
    live_mode_label = f"Live Run ({today_str})"
    snap_options = [live_mode_label] + [
        d for d in saved_snap_dates if d != today_str
    ]
    if today_str in saved_snap_dates:
        snap_options = [live_mode_label, f"{today_str} (Saved)"] + [
            d for d in saved_snap_dates if d != today_str
        ]

    top_c1, top_c2, top_c3, top_c4 = st.columns([1.6, 0.9, 0.9, 0.8])
    with top_c1:
        selected_snap_choice = st.selectbox(
            "Browse AI Snapshot Date",
            options=snap_options,
            index=0,
            key="analytics_snapshot_date_select",
        )
    with top_c2:
        exclude_bp = st.checkbox(
            "Exclude Banks & PSUs",
            value=True,
            key="analytics_exclude_bank_psu",
        )
    with top_c3:
        show_all_scrutinized = st.checkbox(
            "Show Watch / Reject Too",
            value=True,
            key="analytics_show_all_scrutinized",
        )
    with top_c4:
        st.markdown(
            "<div style='height: 1.65rem;'></div>", unsafe_allow_html=True
        )
        if st.button(
            "⚡ Re-Run & Save",
            use_container_width=True,
            key="btn_rerun_gemini_scrutiny",
        ):
            _fetch_gemini_keys_from_sheet.clear()
            _call_gemini_scrutiny_cached.clear()
            _fetch_nse_live_metrics_urllib.clear()
            st.session_state["force_save_ai_snapshot"] = True
            st.rerun()

    if selected_snap_choice != live_mode_label:
        target_date = selected_snap_choice.replace(" (Saved)", "").strip()
        snap_rows = [
            r
            for r in all_snapshots
            if str(r.get("Snapshot_Date", "")).strip() == target_date
        ]
        if not snap_rows:
            st.info(f"No saved snapshot rows found for {target_date}.")
        else:
            snap_df = pd.DataFrame(snap_rows)
            for num_col in [
                "AI_Score",
                "Live_Price",
                "Signal_LTP",
                "Stop_Loss",
                "SL_Risk_Pct",
                "Target_1_25R",
                "Live_RSI_14",
                "Live_RVOL_20D",
                "ATR_14_Pct",
                "Best_R2",
                "Turnover_Cr",
                "Events_4W",
                "Actionable_4W",
            ]:
                if num_col in snap_df.columns:
                    snap_df[num_col] = pd.to_numeric(
                        snap_df[num_col], errors="coerce"
                    ).fillna(0.0)

            snap_df["Chart"] = snap_df["Symbol"].apply(_build_tv_link)
            saved_at_val = str(snap_df.iloc[0].get("Saved_At", "")).strip()
            win_range_val = str(snap_df.iloc[0].get("Window_Range", "")).strip()
            ai_mod_val = str(snap_df.iloc[0].get("AI_Model", "")).strip()

            st.caption(
                f"📁 **Saved Snapshot Date:** `{target_date}` | **Saved At:** `{saved_at_val}` | "
                f"**4W Window:** `{win_range_val}` | **Model:** `{ai_mod_val}`"
            )

            qual_snap = snap_df[snap_df["Verdict"].str.upper() == "QUALIFIED"]
            sk1, sk2, sk3, sk4 = st.columns(4)
            sk1.metric("Snapshot Date", target_date)
            sk2.metric("Scrutinized Stocks", len(snap_df))
            sk3.metric("AI Qualified", len(qual_snap))
            sk4.metric("Saved Snapshots", len(saved_snap_dates))

            win_rows = snap_df[
                snap_df["Is_Winner"].astype(str).str.upper() == "YES"
            ]
            w_row = win_rows.iloc[0] if not win_rows.empty else snap_df.iloc[0]
            with st.container(border=True):
                st.markdown(
                    f"#### 🏆 Saved Pick ({target_date}): [{w_row['Symbol']} ↗]({w_row['Chart']}) — `{w_row['Verdict']}` (`{w_row['AI_Score']}/100`)"
                )
                w_src = str(w_row.get("Source_Tag", "")).strip()
                st.markdown(
                    f"Source: **{w_src or 'N/A'}** | Trend: **{w_row['Trend']}** | Momentum: **{w_row['Momentum']}** | Risk: **{w_row['Risk_Check']}** | "
                    f"Live Px: **₹{w_row['Live_Price']:,.2f}** | SL: **₹{w_row['Stop_Loss']:,.2f}** (`{w_row['SL_Risk_Pct']:.2f}%`) | "
                    f"Target 1.25R: **₹{w_row['Target_1_25R']:,.2f}**"
                )
                st.caption(f"**Categories:** {w_row['Categories']}")
                st.caption(f"**AI Rationale:** {w_row['Rationale']}")

            disp_snap = snap_df.copy()
            if not show_all_scrutinized and not qual_snap.empty:
                disp_snap = qual_snap.copy()

            snap_cols = [
                "Verdict",
                "AI_Score",
                "Symbol",
                "Chart",
                "Source_Tag",
                "Trend",
                "Momentum",
                "Risk_Check",
                "Live_Price",
                "Signal_LTP",
                "Stop_Loss",
                "SL_Risk_Pct",
                "Target_1_25R",
                "Live_RSI_14",
                "Live_RVOL_20D",
                "ATR_14_Pct",
                "Best_R2",
                "Turnover_Cr",
                "Categories",
                "Rationale",
            ]
            st.dataframe(
                disp_snap[[c for c in snap_cols if c in disp_snap.columns]],
                column_config={
                    "Verdict": st.column_config.TextColumn("Verdict"),
                    "AI_Score": st.column_config.NumberColumn(
                        "Score", format="%.1f"
                    ),
                    "Symbol": st.column_config.TextColumn("Symbol"),
                    "Chart": st.column_config.LinkColumn(
                        "Chart", display_text="Open ↗"
                    ),
                    "Source_Tag": st.column_config.TextColumn("Source Tag"),
                    "Trend": st.column_config.TextColumn("Trend"),
                    "Momentum": st.column_config.TextColumn("Momentum"),
                    "Risk_Check": st.column_config.TextColumn("Risk"),
                    "Live_Price": st.column_config.NumberColumn(
                        "Live Px", format="₹%.2f"
                    ),
                    "Signal_LTP": st.column_config.NumberColumn(
                        "Sig LTP", format="₹%.2f"
                    ),
                    "Stop_Loss": st.column_config.NumberColumn(
                        "SL", format="₹%.2f"
                    ),
                    "SL_Risk_Pct": st.column_config.NumberColumn(
                        "SL Risk%", format="%.2f%%"
                    ),
                    "Target_1_25R": st.column_config.NumberColumn(
                        "1.25R Tgt", format="₹%.2f"
                    ),
                    "Live_RSI_14": st.column_config.NumberColumn(
                        "RSI(14)", format="%.1f"
                    ),
                    "Live_RVOL_20D": st.column_config.NumberColumn(
                        "RVOL", format="%.2fx"
                    ),
                    "ATR_14_Pct": st.column_config.NumberColumn(
                        "ATR%", format="%.2f%%"
                    ),
                    "Best_R2": st.column_config.NumberColumn(
                        "Best R²", format="%.2f"
                    ),
                    "Turnover_Cr": st.column_config.NumberColumn(
                        "Turnover", format="₹%.1f Cr"
                    ),
                    "Categories": st.column_config.TextColumn("Categories"),
                    "Rationale": st.column_config.TextColumn("AI Rationale"),
                },
                hide_index=True,
                use_container_width=True,
            )

    else:
        analytics_res = _build_four_week_ai_analytics(
            df_all, df_live_all, exclude_bank_psu=exclude_bp
        )

        if analytics_res.get("empty"):
            st.info("No signal data available in the 4-week window for AI scrutiny.")
        else:
            winner = analytics_res["winning_pick"]
            scr_df = analytics_res["scrutinized_df"].copy()

            force_save = bool(
                st.session_state.pop("force_save_ai_snapshot", False)
            )
            already_saved_today = today_str in saved_snap_dates
            if analytics_res["ai_verified"] and (
                force_save or not already_saved_today
            ):
                ok_snap, snap_msg = save_ai_snapshot_synced(
                    snapshot_date=today_str,
                    window_range=f"{analytics_res['window_start']} to {analytics_res['window_end']}",
                    ai_model=analytics_res["ai_model_used"],
                    scrutinized_df=scr_df,
                    winner_symbol=str(winner["Symbol"]),
                )
                if ok_snap:
                    st.toast(snap_msg, icon="💾")

            status_prefix = "✅" if analytics_res["ai_verified"] else "⚠️"
            st.caption(
                f"**4-Week Window:** `{analytics_res['window_start']}` to `{analytics_res['window_end']}` | "
                f"**Config Keys Loaded:** `{analytics_res['keys_loaded_count']}` | "
                f"**'Signals' Tab Stocks Scrutinized:** `{analytics_res['live_scrutinized_count']}` | "
                f"**Live OHLCV Verified:** `{analytics_res['live_fetched_cnt']}` | "
                f"{status_prefix} {analytics_res['ai_status_msg']}"
            )

            ak1, ak2, ak3, ak4 = st.columns(4)
            ak1.metric("4W Total Signals", analytics_res["total_signals_4w"])
            ak2.metric(
                "'Signals' Tab Scrutinized",
                analytics_res["live_scrutinized_count"],
            )
            ak3.metric("AI Qualified Stocks", analytics_res["qualified_count"])
            ak4.metric("Saved Snapshots", len(saved_snap_dates))

            with st.container(border=True):
                w_left, w_right = st.columns([3.6, 1.4])
                with w_left:
                    st.markdown(
                        f"#### 🏆 Top Immediate-Upside Pick: [{winner['Symbol']} ↗]({winner['Chart']}) — `{winner['Verdict']}` (`{winner['AI_Score']}/100`) · *{winner['AI_Source']}*"
                    )
                    px_display = (
                        f"Live Px: **₹{winner['Live_Price']:,.2f}**"
                        if winner["Live_Price"] > 0
                        else f"Signal LTP: **₹{winner['LTP']:,.2f}**"
                    )
                    meta_bits = [
                        f"Source: **{winner['Source_Tag']}**",
                        px_display,
                        f"SL: **₹{winner['SL']:,.2f}** (`{winner['SL_Risk_Pct']:.2f}%`)",
                        f"1.25R Target: **₹{winner['Target_1_25R']:,.2f}**",
                        f"RSI(14): **{winner['Latest_RSI']:.1f}**",
                        f"RVOL: **{winner['Best_RVOL']:.2f}x**",
                    ]
                    st.markdown(" | ".join(meta_bits))
                    st.caption(
                        f"**Checks:** Trend `{winner['Trend']}` • Momentum `{winner['Momentum']}` • Risk `{winner['Risk_Check']}` | "
                        f"**Categories:** {winner['Categories']}"
                    )
                    st.caption(
                        f"**AI Scrutiny Rationale:** {winner['Rationale']}"
                    )
                with w_right:
                    is_win_watched = (
                        winner["Symbol"] in st.session_state.watchlist
                    )
                    if st.button(
                        (
                            "★ In Watchlist"
                            if is_win_watched
                            else "☆ Add Pick to Watchlist"
                        ),
                        key="analytics_winner_wl_btn",
                        type="primary" if not is_win_watched else "secondary",
                        use_container_width=True,
                    ):
                        if is_win_watched:
                            st.session_state.watchlist.remove(
                                winner["Symbol"]
                            )
                        else:
                            st.session_state.watchlist.append(winner["Symbol"])
                        save_watchlist_synced(st.session_state.watchlist)
                        st.rerun()

            st.markdown("#### 🔍 Scrutinized Candidates (4-Week Pool)")
            if not show_all_scrutinized:
                qualified_only = scr_df[
                    scr_df["Verdict"].str.upper() == "QUALIFIED"
                ]
                if not qualified_only.empty:
                    scr_df = qualified_only

            scr_display_cols = [
                "AI_Source",
                "Verdict",
                "AI_Score",
                "Symbol",
                "Chart",
                "Source_Tag",
                "Trend",
                "Momentum",
                "Risk_Check",
                "Live_Price",
                "LTP",
                "SL",
                "SL_Risk_Pct",
                "Target_1_25R",
                "Latest_RSI",
                "Best_RVOL",
                "ATR_14_Pct",
                "Best_R2",
                "Categories_Count",
                "Categories",
                "Events_4W",
                "Actionable_4W",
                "Turnover_Cr",
                "Rationale",
            ]
            st.dataframe(
                scr_df[scr_display_cols],
                column_config={
                    "AI_Source": st.column_config.TextColumn("Engine"),
                    "Verdict": st.column_config.TextColumn("Verdict"),
                    "AI_Score": st.column_config.NumberColumn(
                        "Score", format="%.1f"
                    ),
                    "Symbol": st.column_config.TextColumn("Symbol"),
                    "Chart": st.column_config.LinkColumn(
                        "Chart", display_text="Open ↗"
                    ),
                    "Source_Tag": st.column_config.TextColumn("Source Tag"),
                    "Trend": st.column_config.TextColumn("Trend"),
                    "Momentum": st.column_config.TextColumn("Momentum"),
                    "Risk_Check": st.column_config.TextColumn("Risk"),
                    "Live_Price": st.column_config.NumberColumn(
                        "Live Px", format="₹%.2f"
                    ),
                    "LTP": st.column_config.NumberColumn(
                        "Sig LTP", format="₹%.2f"
                    ),
                    "SL": st.column_config.NumberColumn("SL", format="₹%.2f"),
                    "SL_Risk_Pct": st.column_config.NumberColumn(
                        "SL Risk%", format="%.2f%%"
                    ),
                    "Target_1_25R": st.column_config.NumberColumn(
                        "1.25R Tgt", format="₹%.2f"
                    ),
                    "Latest_RSI": st.column_config.NumberColumn(
                        "RSI(14)", format="%.1f"
                    ),
                    "Best_RVOL": st.column_config.NumberColumn(
                        "RVOL", format="%.2fx"
                    ),
                    "ATR_14_Pct": st.column_config.NumberColumn(
                        "ATR%", format="%.2f%%"
                    ),
                    "Best_R2": st.column_config.NumberColumn(
                        "Best R²", format="%.2f"
                    ),
                    "Categories_Count": st.column_config.NumberColumn(
                        "Cats", format="%d"
                    ),
                    "Categories": st.column_config.TextColumn("Categories"),
                    "Events_4W": st.column_config.NumberColumn(
                        "4W Alerts", format="%d"
                    ),
                    "Actionable_4W": st.column_config.NumberColumn(
                        "Actionable", format="%d"
                    ),
                    "Turnover_Cr": st.column_config.NumberColumn(
                        "Turnover", format="₹%.1f Cr"
                    ),
                    "Rationale": st.column_config.TextColumn("AI Rationale"),
                },
                hide_index=True,
                use_container_width=True,
            )

            b_col1, b_col2 = st.columns([2.4, 1.6], gap="medium")
            with b_col1:
                st.markdown("#### 📊 4-Week Performance by Category / Strategy")
                st.dataframe(
                    analytics_res["cat_summary_df"],
                    column_config={
                        "Category": st.column_config.TextColumn("Category"),
                        "Signals_4W": st.column_config.NumberColumn(
                            "4W Signals", format="%d"
                        ),
                        "Unique_Stocks": st.column_config.NumberColumn(
                            "Stocks", format="%d"
                        ),
                        "Actionable_Setups": st.column_config.NumberColumn(
                            "Actionable", format="%d"
                        ),
                        "Avg_R2": st.column_config.NumberColumn(
                            "Avg R²", format="%.2f"
                        ),
                        "Avg_RSI": st.column_config.NumberColumn(
                            "Avg RSI", format="%.1f"
                        ),
                        "Avg_RVOL": st.column_config.NumberColumn(
                            "Avg RVOL", format="%.2fx"
                        ),
                    },
                    hide_index=True,
                    use_container_width=True,
                )
            with b_col2:
                st.markdown("#### 🗓️ Weekly Signal Cadence (Last 4 Weeks)")
                week_df = analytics_res["week_summary_df"]
                if not week_df.empty:
                    st.dataframe(
                        week_df,
                        column_config={
                            "Week": st.column_config.TextColumn("Week"),
                            "Signals": st.column_config.NumberColumn(
                                "Signals", format="%d"
                            ),
                            "Unique_Stocks": st.column_config.NumberColumn(
                                "Stocks", format="%d"
                            ),
                            "Categories": st.column_config.NumberColumn(
                                "Categories", format="%d"
                            ),
                        },
                        hide_index=True,
                        use_container_width=True,
                    )
                else:
                    st.info("No dated entries available for weekly breakdown.")

with tab_velocity:
    st.markdown("### 🚀 Velocity Model — Market-Neutral 50/50 Ensemble & 6 Institutional Gates")

    if not VELOCITY_DEPS_OK:
        st.error(
            "Missing packages required for Velocity Model: "
            + ", ".join(_VELOCITY_MISSING_DEPS)
            + ". Install with: `pip install "
            + " ".join(_VELOCITY_MISSING_DEPS)
            + "`"
        )
    else:
        vel_snapshots = load_velocity_snapshots_synced()
        vel_saved_dates = sorted(
            {
                str(r.get("Snapshot_Date", "")).strip()
                for r in vel_snapshots
                if str(r.get("Snapshot_Date", "")).strip()
            },
            reverse=True,
        )
        vel_today_str = datetime.now().strftime("%Y-%m-%d")

        vc1, vc2, vc3, vc4, vc5 = st.columns([1.4, 0.85, 0.85, 0.9, 1.3])
        with vc1:
            selected_vel_date = st.selectbox(
                "Browse Saved Snapshot Date",
                options=vel_saved_dates if vel_saved_dates else ["No Saved Snapshots Yet"],
                index=0,
                key="vel_snapshot_date_select",
            )
        with vc2:
            vel_lookback = st.number_input(
                "Lookback (Days)",
                min_value=1,
                max_value=30,
                value=5,
                step=1,
                key="vel_lookback_days",
            )
        with vc3:
            vel_top_n = st.number_input(
                "Top N Shown",
                min_value=5,
                max_value=50,
                value=15,
                step=5,
                key="vel_top_n",
            )
        with vc4:
            vel_min_hurst = st.number_input(
                "Min Hurst",
                min_value=0.30,
                max_value=0.70,
                value=0.48,
                step=0.02,
                key="vel_min_hurst",
            )
        with vc5:
            st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
            run_vel_clicked = st.button(
                f"⚡ Compute & Save ({vel_today_str})",
                type="primary",
                use_container_width=True,
                key="btn_compute_save_velocity",
            )

        vf1, vf2, vf3, vf4, vf5 = st.columns([1.0, 1.0, 1.0, 1.0, 1.0])
        with vf1:
            vel_max_sqz = st.slider(
                "Max BB Squeeze %",
                min_value=20.0,
                max_value=80.0,
                value=45.0,
                step=5.0,
                key="vel_max_sqz",
            )
        with vf2:
            vel_max_risk = st.slider(
                "Max Stop-Loss Risk %",
                min_value=3.0,
                max_value=9.0,
                value=6.0,
                step=0.5,
                key="vel_max_risk",
            )
        with vf3:
            vel_min_updn = st.slider(
                "Min 10D Up/Dn Vol",
                min_value=0.80,
                max_value=2.50,
                value=1.25,
                step=0.05,
                key="vel_min_updn",
            )
        with vf4:
            vel_exclude_bp = st.checkbox(
                "Exclude Banks & PSUs",
                value=True,
                key="vel_exclude_bank_psu",
            )
        with vf5:
            vel_filter_prohib = st.checkbox(
                "Apply prohibited_sectors.txt",
                value=False,
                key="vel_filter_prohibited",
            )

        if run_vel_clicked:
            with st.spinner(
                "Running 6 Institutional Gates + Market-Neutral 50/50 LR/LGBM Ensemble & saving to 'Velocity_Snapshots'..."
            ):
                vel_out = run_velocity_model_pipeline(
                    sig_df=df_all,
                    live_df=df_live_all,
                    lookback_days=int(vel_lookback),
                    min_hurst=float(vel_min_hurst),
                    max_bb_squeeze=float(vel_max_sqz),
                    max_risk_pct=float(vel_max_risk),
                    min_updn_vol=float(vel_min_updn),
                    filter_prohibited=bool(vel_filter_prohib),
                    exclude_bank_psu=bool(vel_exclude_bp),
                )
            if vel_out.get("error"):
                st.warning(vel_out["error"])
            else:
                ok_v, v_msg = save_velocity_snapshot_synced(
                    snapshot_date=vel_today_str,
                    lookback_days=int(vel_lookback),
                    model_metrics=vel_out["model_metrics"],
                    nifty_regime=vel_out["nifty_regime"],
                    df_ranked=vel_out["df_ranked"],
                )
                if ok_v:
                    st.success(v_msg)
                else:
                    st.warning(v_msg)
                st.rerun()

        if not vel_saved_dates or selected_vel_date == "No Saved Snapshots Yet":
            st.info(
                "No daily Velocity Model snapshots saved yet. Click **⚡ Compute & Save** above to run the 6-Gate + Market-Neutral Ensemble on your active Google Sheet signals."
            )
        else:
            day_rows = [
                r
                for r in vel_snapshots
                if str(r.get("Snapshot_Date", "")).strip() == selected_vel_date
            ]
            if not day_rows:
                st.info(f"No saved Velocity rows found for {selected_vel_date}.")
            else:
                vdf = pd.DataFrame(day_rows)
                numeric_vel_cols = [
                    "Model_AUC",
                    "Model_Brier",
                    "Base_Rate_Pct",
                    "Vel_ZScore",
                    "P_Fast_Move_Pct",
                    "EV_R",
                    "Hurst_60",
                    "W_RSI",
                    "RS_20D_Pct",
                    "RS_Accel",
                    "UpDn_Vol",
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
                ]
                for nc in numeric_vel_cols:
                    if nc in vdf.columns:
                        vdf[nc] = pd.to_numeric(vdf[nc], errors="coerce").fillna(0.0)

                vdf = vdf.sort_values(
                    by=["Vel_ZScore", "P_Fast_Move_Pct"], ascending=[False, False]
                ).reset_index(drop=True)

                meta0 = vdf.iloc[0]
                saved_at_txt = str(meta0.get("Saved_At", "")).strip()
                regime_txt = str(meta0.get("Nifty_Regime", "N/A")).strip()
                auc_val = float(meta0.get("Model_AUC", 0.0))
                brier_val = float(meta0.get("Model_Brier", 0.0))
                ml_mode_txt = (
                    "ML Active (35%)"
                    if auc_val >= VELOCITY_AUTO_AUC_THRESHOLD
                    else "Auto-AUC Gate: ML 0% (Pure Quant)"
                )

                st.caption(
                    f"📁 **Snapshot Date:** `{selected_vel_date}` | **Saved At:** `{saved_at_txt}` | "
                    f"**Nifty Regime:** `{regime_txt}` | **OOS ROC-AUC:** `{auc_val:.4f}` | "
                    f"**Brier:** `{brier_val:.4f}` | **Mode:** `{ml_mode_txt}`"
                )

                pp_cnt = int(
                    (
                        vdf.get("Pocket_Pivot", pd.Series([], dtype=str))
                        .astype(str)
                        .str.upper()
                        == "YES"
                    ).sum()
                )
                vk1, vk2, vk3, vk4 = st.columns(4)
                vk1.metric("Elite Passing Setups", len(vdf))
                vk2.metric("Pocket Pivots", pp_cnt)
                vk3.metric("Trending Regime (Hurst ≥ 0.55)", int((vdf["Hurst_60"] >= 0.55).sum()))
                vk4.metric("Saved Daily Runs", len(vel_saved_dates))

                vdf_top = vdf.head(int(vel_top_n)).copy()
                vdf_top["Chart"] = vdf_top["Symbol"].apply(_build_tv_link)

                vel_display_cols = [
                    "Symbol",
                    "Chart",
                    "Vel_ZScore",
                    "P_Fast_Move_Pct",
                    "Hurst_60",
                    "W_RSI",
                    "RS_20D_Pct",
                    "RS_Accel",
                    "UpDn_Vol",
                    "Vol_Z",
                    "Pocket_Pivot",
                    "BB_Squeeze_Pct",
                    "Corr_Nifty",
                    "Beta_60D",
                    "LTP",
                    "Stop_Loss",
                    "Risk_Pct",
                    "Target_1_5R",
                    "Qty_500Risk",
                    "Cat_Count",
                    "Categories",
                ]
                st.dataframe(
                    vdf_top[[c for c in vel_display_cols if c in vdf_top.columns]],
                    column_config={
                        "Symbol": st.column_config.TextColumn("Symbol"),
                        "Chart": st.column_config.LinkColumn("Chart", display_text="Open ↗"),
                        "Vel_ZScore": st.column_config.NumberColumn("Vel Z", format="%.2f"),
                        "P_Fast_Move_Pct": st.column_config.NumberColumn("P(Top30)%", format="%.1f%%"),
                        "Hurst_60": st.column_config.NumberColumn("Hurst", format="%.2f"),
                        "W_RSI": st.column_config.NumberColumn("W-RSI", format="%.1f"),
                        "RS_20D_Pct": st.column_config.NumberColumn("RS 20D%", format="%.2f%%"),
                        "RS_Accel": st.column_config.NumberColumn("RS Accel", format="%.2f"),
                        "UpDn_Vol": st.column_config.NumberColumn("Up/Dn Vol", format="%.2f"),
                        "Vol_Z": st.column_config.NumberColumn("Vol Z", format="%.2f"),
                        "Pocket_Pivot": st.column_config.TextColumn("Pocket Pivot"),
                        "BB_Squeeze_Pct": st.column_config.NumberColumn("BB Sqz%", format="%.1f%%"),
                        "Corr_Nifty": st.column_config.NumberColumn("Corr N50", format="%.2f"),
                        "Beta_60D": st.column_config.NumberColumn("Beta", format="%.2f"),
                        "LTP": st.column_config.NumberColumn("LTP", format="₹%.2f"),
                        "Stop_Loss": st.column_config.NumberColumn("SL", format="₹%.2f"),
                        "Risk_Pct": st.column_config.NumberColumn("Risk%", format="%.2f%%"),
                        "Target_1_5R": st.column_config.NumberColumn("1.5R Tgt", format="₹%.2f"),
                        "Qty_500Risk": st.column_config.NumberColumn("Qty (₹500)", format="%d"),
                        "Cat_Count": st.column_config.NumberColumn("Cats", format="%d"),
                        "Categories": st.column_config.TextColumn("Categories"),
                    },
                    hide_index=True,
                    use_container_width=True,
                    height=440,
                )

                st.markdown("#### ✅ Chart Verification Checklist (Top Ranked Names)")
                top_syms = vdf_top["Symbol"].tolist()
                if top_syms:
                    chk_top1, chk_top2 = st.columns([2.2, 2.8])
                    with chk_top1:
                        chk_sym = st.selectbox(
                            "Select Ranked Stock to Audit on TradingView",
                            options=top_syms,
                            index=0,
                            key=f"vel_chk_sym_{selected_vel_date}",
                        )
                    sel_row = vdf_top[vdf_top["Symbol"] == chk_sym].iloc[0]
                    chk_tv_url = _build_tv_link(chk_sym)

                    with chk_top2:
                        st.markdown("<div style='height: 1.75rem;'></div>", unsafe_allow_html=True)
                        st.markdown(
                            f'<a class="notes-sym-link" href="{chk_tv_url}" target="_blank" rel="noopener noreferrer">Open {chk_sym} on TradingView ↗</a>'
                            f" &nbsp;|&nbsp; **LTP:** ₹{sel_row['LTP']:,.2f} &nbsp;|&nbsp; "
                            f"**SL:** ₹{sel_row['Stop_Loss']:,.2f} (`{sel_row['Risk_Pct']:.2f}%`) &nbsp;|&nbsp; "
                            f"**1.5R Target:** ₹{sel_row['Target_1_5R']:,.2f} &nbsp;|&nbsp; **Qty:** `{int(sel_row['Qty_500Risk'])}`",
                            unsafe_allow_html=True,
                        )

                    with st.container(border=True):
                        st.caption(
                            f"**Model Snapshot ({selected_vel_date}):** Vel Z `{sel_row['Vel_ZScore']:.2f}` | "
                            f"P(Top30) `{sel_row['P_Fast_Move_Pct']:.1f}%` | Hurst `{sel_row['Hurst_60']:.2f}` | "
                            f"W-RSI `{sel_row.get('W_RSI', 0.0):.1f}` | RS 20D `{sel_row['RS_20D_Pct']:+.2f}%` (Accel `{sel_row['RS_Accel']:+.2f}`) | "
                            f"Up/Dn Vol `{sel_row.get('UpDn_Vol', 0.0):.2f}` | Vol Z `{sel_row['Vol_Z']:+.2f}` | "
                            f"Pocket Pivot `{sel_row.get('Pocket_Pivot', 'NO')}` | BB Squeeze `{sel_row['BB_Squeeze_Pct']:.1f}%` | "
                            f"Corr N50 `{sel_row['Corr_Nifty']:.2f}` | Beta `{sel_row['Beta_60D']:.2f}`"
                        )

                        g_col1, g_col2 = st.columns(2)
                        k_pref = f"vel_gate_{selected_vel_date}_{chk_sym}"
                        with g_col1:
                            g1 = st.checkbox(
                                f"1. Index Regime & Coupling OK ({regime_txt}; Corr N50: {sel_row['Corr_Nifty']:.2f})",
                                key=f"{k_pref}_g1",
                            )
                            g2 = st.checkbox(
                                "2. 1D / 4H HH-HL Structure Visually Clean & Unbroken",
                                key=f"{k_pref}_g2",
                            )
                            g3 = st.checkbox(
                                f"3. Clear Runway to 1.5R Target (₹{sel_row['Target_1_5R']:,.2f}) Before Resistance",
                                key=f"{k_pref}_g3",
                            )
                        with g_col2:
                            g4 = st.checkbox(
                                f"4. Accumulation / Volume Thrust Confirmed (Up/Dn: {sel_row.get('UpDn_Vol', 0.0):.2f} | Vol Z: {sel_row['Vol_Z']:+.2f})",
                                key=f"{k_pref}_g4",
                            )
                            g5 = st.checkbox(
                                f"5. Stop Loss (₹{sel_row['Stop_Loss']:,.2f} | {sel_row['Risk_Pct']:.2f}%) Sits Below Structure",
                                key=f"{k_pref}_g5",
                            )
                            g6 = st.checkbox(
                                f"6. 1H / 15m Entry Not Chasing (Ext: {sel_row['Ext_EMA20_ATR']:.2f} ATR) & OCO Qty ({int(sel_row['Qty_500Risk'])}) Ready",
                                key=f"{k_pref}_g6",
                            )

                        gates_passed = sum([g1, g2, g3, g4, g5, g6])
                        verdict_txt = (
                            "READY FOR EXECUTION"
                            if gates_passed >= 5
                            else ("WATCH / WAIT FOR TRIGGER" if gates_passed >= 3 else "SKIP / REJECT")
                        )

                        act_c1, act_c2, act_c3 = st.columns([2.2, 1.4, 1.4])
                        with act_c1:
                            st.markdown(
                                f"**Checklist Score:** `{gates_passed} / 6` — **{verdict_txt}**"
                            )
                        with act_c2:
                            if st.button(
                                "💾 Save Checklist to Notes",
                                type="primary",
                                use_container_width=True,
                                key=f"{k_pref}_save_note",
                            ):
                                note_payload = "\n".join([
                                    f"DATE: {selected_vel_date}",
                                    f"SOURCE: Velocity Model 6-Gate Ensemble (Vel Z {sel_row['Vel_ZScore']:.2f} | P_Top30 {sel_row['P_Fast_Move_Pct']:.1f}% | Hurst {sel_row['Hurst_60']:.2f})",
                                    f"CHECKLIST: {gates_passed}/6 — {verdict_txt}",
                                    f"NIFTY_REGIME: {regime_txt}",
                                    f"ENTRY_LTP: ₹{sel_row['LTP']:.2f}",
                                    f"STOP_LOSS: ₹{sel_row['Stop_Loss']:.2f}",
                                    f"RISK_PCT: {sel_row['Risk_Pct']:.2f}%",
                                    f"TARGET_1_5R: ₹{sel_row['Target_1_5R']:.2f}",
                                    f"QTY_RS500: {int(sel_row['Qty_500Risk'])}",
                                    f"RS_20D: {sel_row['RS_20D_Pct']:+.2f}% (Accel {sel_row['RS_Accel']:+.2f})",
                                    f"UPDN_VOL: {sel_row.get('UpDn_Vol', 0.0):.2f} | Pocket Pivot: {sel_row.get('Pocket_Pivot', 'NO')}",
                                    f"CORR_NIFTY: {sel_row['Corr_Nifty']:.2f} | Beta {sel_row['Beta_60D']:.2f}",
                                    f"CATEGORIES: {sel_row['Categories']}",
                                ])
                                st.session_state.notes[chk_sym] = note_payload
                                save_notes_synced(st.session_state.notes)
                                st.success(f"Saved Velocity checklist note for {chk_sym}.")
                        with act_c3:
                            is_v_watched = chk_sym in st.session_state.watchlist
                            if st.button(
                                "★ In Watchlist" if is_v_watched else "☆ Add to Watchlist",
                                use_container_width=True,
                                key=f"{k_pref}_wl_btn",
                            ):
                                if is_v_watched:
                                    st.session_state.watchlist.remove(chk_sym)
                                else:
                                    st.session_state.watchlist.append(chk_sym)
                                save_watchlist_synced(st.session_state.watchlist)
                                st.rerun()

with tab_quant:
    st.markdown("### 🎯 NSE 750 Quant Engine — Next-Day Swing Trade Plan")

    if quant_sheet_err:
        st.warning(quant_sheet_err)
    elif df_quant_all.empty:
        st.info("No records found in the 'Quant' tab of Market_Signals.")
    else:
        date_labels = (
            df_quant_all["Latest_Date"]
            .replace("", pd.NA)
            .dropna()
            .unique()
            .tolist()
        )
        date_labels_sorted = sorted(date_labels, reverse=True)
        date_combo_options = (
            date_labels_sorted
            if len(date_labels_sorted) <= 1
            else ["All Dates"] + date_labels_sorted
        )

        qf1, qf2, qf3, qf4, qf5 = st.columns([1.3, 1.4, 1.5, 1.1, 0.9])
        with qf1:
            selected_q_date = st.selectbox(
                "Signal Date",
                options=date_combo_options,
                index=0,
                key="quant_tab_date_combo",
            )
        with qf2:
            selected_q_status = st.selectbox(
                "Trade Decision",
                options=["All Setups", "Buy Next Open Only", "Watchlist Only"],
                index=0,
                key="quant_tab_status_filter",
            )
        with qf3:
            q_sectors = sorted(
                df_quant_all["Sector"].replace("", pd.NA).dropna().unique().tolist()
            )
            selected_q_sectors = st.multiselect(
                "Sector",
                options=q_sectors,
                default=[],
                placeholder="All Sectors",
                key="quant_tab_sector_filter",
            )
        with qf4:
            q_states = sorted(
                df_quant_all["Sector_Trend_Clean"]
                .replace("", pd.NA)
                .dropna()
                .unique()
                .tolist()
            )
            selected_q_states = st.multiselect(
                "Sector Trend",
                options=q_states,
                default=[],
                placeholder="All Trends",
                key="quant_tab_state_filter",
            )
        with qf5:
            st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
            if st.button(
                "🔄 Sync Quant",
                use_container_width=True,
                key="btn_refresh_quant_tab",
            ):
                _fetch_quant_df.clear()
                st.rerun()

        df_q_view = df_quant_all.copy()
        if selected_q_date != "All Dates":
            df_q_view = df_q_view[df_q_view["Latest_Date"] == selected_q_date]
        if selected_q_status == "Buy Next Open Only":
            df_q_view = df_q_view[
                df_q_view["Verdict_Clean"].str.contains("BUY NEXT OPEN", na=False)
            ]
        elif selected_q_status == "Watchlist Only":
            df_q_view = df_q_view[
                df_q_view["Verdict_Clean"].str.contains("WATCHLIST", na=False)
            ]
        if selected_q_sectors:
            df_q_view = df_q_view[df_q_view["Sector"].isin(selected_q_sectors)]
        if selected_q_states:
            df_q_view = df_q_view[
                df_q_view["Sector_Trend_Clean"].isin(selected_q_states)
            ]

        df_q_view = df_q_view.sort_values(
            by=["Diag_Rank", "Net_EV_Pct"], ascending=[True, False]
        ).reset_index(drop=True)

        run_ts_display = (
            str(df_q_view.iloc[0].get("Run_Timestamp", "")).strip()
            if not df_q_view.empty
            else str(df_quant_all.iloc[0].get("Run_Timestamp", "")).strip()
        )
        if run_ts_display:
            st.caption(
                f"Engine Run Timestamp: `{run_ts_display}` · 15-Day Swing Horizon (+3.0 ATR Target / -1.3 ATR Stop-Loss) · Click any **Stock** name to open its TradingView chart."
            )

        buy_q = df_q_view[
            df_q_view["Verdict_Clean"].str.contains("BUY NEXT OPEN", na=False)
        ]
        avg_win_q = (
            float(df_q_view["Combined_Win_Prob_Pct"].mean())
            if not df_q_view.empty
            else 0.0
        )
        best_ev_q = (
            float(df_q_view["Net_EV_Pct"].max()) if not df_q_view.empty else 0.0
        )

        qm1, qm2, qm3, qm4 = st.columns(4)
        qm1.metric("Buy Next Open Picks", int(len(buy_q)))
        qm2.metric("Shortlisted Candidates", int(len(df_q_view)))
        qm3.metric("Avg Historical Win Chance", f"{avg_win_q:.1f}%")
        qm4.metric("Best Net Edge / Trade", f"{best_ev_q:+.2f}%")

        if not buy_q.empty:
            for _, b_row in buy_q.iterrows():
                b_sym = str(b_row["Ticker"])
                b_url = str(b_row["TradingView_URL"])
                with st.container(border=True):
                    bc_l, bc_r = st.columns([3.8, 1.2])
                    with bc_l:
                        st.markdown(
                            f"#### 🏆 Actionable Pick: [{b_sym} ↗]({b_url}) — `{b_row['Sector']}` ({b_row['Sector_Trend_Clean']})"
                        )
                        st.markdown(
                            f"**Buy Near:** ₹{b_row['Ref_Entry_Rs']:,.2f} | "
                            f"**Stop Loss:** ₹{b_row['Stop_Loss_Rs']:,.2f} (`-{b_row['Risk_Pct_Calc']:.2f}%`) | "
                            f"**Target:** ₹{b_row['Target_Rs']:,.2f} (`+{b_row['Reward_Pct_Calc']:.2f}%`, R:R `1:{b_row['RR_Ratio']:.2f}`)"
                        )
                        st.caption(
                            f"**Position Size (₹500 Max Loss):** **{int(b_row['Qty_PerTradeCap'])} shares** "
                            f"(Capital Needed: ₹{b_row['Capital_Req_Rs']:,.2f} · Max Net Loss incl. Taxes: ₹{b_row['NetLoss_PerTrade_Rs']:,.2f}) | "
                            f"**Win Chance:** {b_row['Combined_Win_Prob_Pct']:.1f}% · **Net Edge:** {b_row['Net_EV_Pct']:+.2f}% · "
                            f"**Avg Hold:** {b_row['Avg_Days_Held']:.1f} days · **52W High:** ₹{b_row['High_52W_Rs']:,.2f} ({b_row['High_52W_Date']}, {b_row['Dist_52W_High_Pct']:+.2f}%)"
                        )
                    with bc_r:
                        is_q_watched = b_sym in st.session_state.watchlist
                        if st.button(
                            "★ In Watchlist" if is_q_watched else "☆ Shortlist Pick",
                            key=f"quant_buy_wl_{b_sym}",
                            type="primary" if not is_q_watched else "secondary",
                            use_container_width=True,
                        ):
                            if is_q_watched:
                                st.session_state.watchlist.remove(b_sym)
                            else:
                                st.session_state.watchlist.append(b_sym)
                            save_watchlist_synced(st.session_state.watchlist)
                            st.rerun()

        if df_q_view.empty:
            st.info("No Quant candidates match the selected filters.")
        else:
            q_display_df = df_q_view[
                [
                    "Diag_Rank",
                    "Stock_Link",
                    "Verdict_Clean",
                    "Plain_Reason",
                    "Sector",
                    "Sector_Trend_Clean",
                    "Ref_Entry_Rs",
                    "Stop_Loss_Rs",
                    "Target_Rs",
                    "Risk_Pct_Calc",
                    "Reward_Pct_Calc",
                    "RR_Ratio",
                    "Qty_PerTradeCap",
                    "NetLoss_PerTrade_Rs",
                    "Capital_Req_Rs",
                    "Combined_Win_Prob_Pct",
                    "Net_EV_Pct",
                    "Profit_Factor",
                    "Avg_Days_Held",
                    "P_Value",
                    "High_52W_Rs",
                    "High_52W_Date",
                    "Dist_52W_High_Pct",
                    "Market_Cap_Cr",
                ]
            ].copy()

            q_display_df["Watchlist"] = (
                df_q_view["Ticker"].isin(st.session_state.watchlist).values
            )

            def _style_quant_table(df_in: pd.DataFrame):
                def _row_styler(row):
                    styles = pd.Series("", index=row.index)
                    verdict_str = str(row.get("Verdict_Clean", ""))
                    if "Verdict_Clean" in styles.index:
                        if "BUY NEXT OPEN" in verdict_str:
                            styles["Verdict_Clean"] = (
                                "background-color: #dcfce7; color: #15803d; font-weight: 700;"
                            )
                        else:
                            styles["Verdict_Clean"] = (
                                "background-color: #f1f5f9; color: #334155;"
                            )
                    if "Net_EV_Pct" in styles.index:
                        ev_val = float(row.get("Net_EV_Pct", 0.0))
                        if ev_val >= 0.60:
                            styles["Net_EV_Pct"] = (
                                "background-color: #e0f2fe; color: #0369a1; font-weight: 600;"
                            )
                    return styles

                return df_in.style.apply(_row_styler, axis=1)

            q_disabled_cols = [
                c for c in q_display_df.columns if c != "Watchlist"
            ]

            edited_q_df = st.data_editor(
                _style_quant_table(q_display_df),
                column_config={
                    "Diag_Rank": st.column_config.NumberColumn(
                        "Rank", format="%d"
                    ),
                    "Stock_Link": st.column_config.LinkColumn(
                        "Stock",
                        display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*",
                    ),
                    "Verdict_Clean": st.column_config.TextColumn("Verdict"),
                    "Plain_Reason": st.column_config.TextColumn(
                        "Why / Gate Result"
                    ),
                    "Sector": st.column_config.TextColumn("Sector"),
                    "Sector_Trend_Clean": st.column_config.TextColumn(
                        "Sector Trend"
                    ),
                    "Ref_Entry_Rs": st.column_config.NumberColumn(
                        "Entry (₹)", format="₹%.2f"
                    ),
                    "Stop_Loss_Rs": st.column_config.NumberColumn(
                        "Stop Loss (₹)", format="₹%.2f"
                    ),
                    "Target_Rs": st.column_config.NumberColumn(
                        "Target (₹)", format="₹%.2f"
                    ),
                    "Risk_Pct_Calc": st.column_config.NumberColumn(
                        "Risk %", format="%.2f%%"
                    ),
                    "Reward_Pct_Calc": st.column_config.NumberColumn(
                        "Upside %", format="+%.2f%%"
                    ),
                    "RR_Ratio": st.column_config.NumberColumn(
                        "R:R", format="1:%.2f"
                    ),
                    "Qty_PerTradeCap": st.column_config.NumberColumn(
                        "Qty (₹500 Risk)", format="%d"
                    ),
                    "NetLoss_PerTrade_Rs": st.column_config.NumberColumn(
                        "Max Loss (₹)", format="₹%.2f"
                    ),
                    "Capital_Req_Rs": st.column_config.NumberColumn(
                        "Capital Needed", format="₹%,.0f"
                    ),
                    "Combined_Win_Prob_Pct": st.column_config.NumberColumn(
                        "Win Chance %", format="%.1f%%"
                    ),
                    "Net_EV_Pct": st.column_config.NumberColumn(
                        "Net Edge %", format="%+.2f%%"
                    ),
                    "Profit_Factor": st.column_config.NumberColumn(
                        "Profit Factor", format="%.2f"
                    ),
                    "Avg_Days_Held": st.column_config.NumberColumn(
                        "Avg Hold (Days)", format="%.1f"
                    ),
                    "P_Value": st.column_config.NumberColumn(
                        "Stat Proof (p)", format="%.4f"
                    ),
                    "High_52W_Rs": st.column_config.NumberColumn(
                        "52W High (₹)", format="₹%.2f"
                    ),
                    "High_52W_Date": st.column_config.TextColumn(
                        "52W High Date"
                    ),
                    "Dist_52W_High_Pct": st.column_config.NumberColumn(
                        "From 52W High", format="%+.2f%%"
                    ),
                    "Market_Cap_Cr": st.column_config.NumberColumn(
                        "Market Cap", format="₹%,.0f Cr"
                    ),
                    "Watchlist": st.column_config.CheckboxColumn("Watchlist"),
                },
                disabled=q_disabled_cols,
                hide_index=True,
                use_container_width=True,
                height=560,
                key="quant_tab_data_editor",
            )

            updated_q_wl = list(st.session_state.watchlist)
            q_wl_changed = False
            for _, qrow in edited_q_df.iterrows():
                sym = _extract_symbol_from_link(qrow.get("Stock_Link", ""))
                if not sym:
                    continue
                checked_wl = bool(qrow.get("Watchlist", False))
                if checked_wl and sym not in updated_q_wl:
                    updated_q_wl.append(sym)
                    q_wl_changed = True
                elif not checked_wl and sym in updated_q_wl:
                    updated_q_wl.remove(sym)
                    q_wl_changed = True

            if q_wl_changed:
                st.session_state.watchlist = updated_q_wl
                save_watchlist_synced(st.session_state.watchlist)
                st.rerun()

            with st.expander("📘 Plain-English Guide to Columns"):
                st.markdown(
                    "- **Verdict (`✅ BUY NEXT OPEN` vs `👀 WATCHLIST`)**: Only stocks passing statistical proof (`p <= 0.05`), historical win probability (`>= 46%`), and net expected return (`>= +0.60%` after Indian CNC taxes & slippage) get `BUY NEXT OPEN`.\n"
                    "- **Entry / Stop Loss / Target**: Reference buy price near open, protective exit price (`-1.3 ATR`), and 15-day swing profit target (`+3.0 ATR`).\n"
                    "- **Qty (₹500 Risk) & Max Loss (₹)**: Exact integer shares you can buy so that even if Stop Loss hits, your total net loss including STT, stamp duty, exchange fees, GST, DP charges, and slippage stays at or below **₹500**.\n"
                    "- **Win Chance % & Net Edge %**: Historical percentage of similar 15-year setups that hit target before stop-loss, and average net % return per trade after all charges.\n"
                    "- **Stat Proof (p)**: Statistical p-value comparing similar historical setups against random entries; values below **0.05** confirm a genuine historical edge rather than luck."
                )

with tab_performance:
    st.markdown("### 📈 Category Effectiveness & Post-Signal Performance")

    pc1, pc2, pc3 = st.columns([1.5, 2.3, 1.2])
    with pc1:
        selected_perf_duration = st.selectbox(
            "Time Duration",
            options=list(PERFORMANCE_DURATION_DAYS.keys()),
            index=2,  # Default: "Last Month"
            key="perf_tab_duration_combo",
        )
    with pc2:
        st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
        st.caption(
            "Evaluates unique `(Category, Symbol, Signal_Date)` discoveries across Signals, Live Stream (20DMA, MACD, etc.), Velocity Model & Quant against post-signal highs, 52W highs, and latest price."
        )
    with pc3:
        st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
        refresh_perf_clicked = st.button(
            "🔄 Refresh & Cache Bars",
            use_container_width=True,
            key="btn_refresh_perf_tab",
        )

    if refresh_perf_clicked:
        _fetch_ohlcv_cache_from_sheet.clear()
        st.session_state["perf_force_refresh_ohlcv"] = True
        st.rerun()

    force_perf_dl = bool(st.session_state.pop("perf_force_refresh_ohlcv", False))
    vel_snaps_for_perf = load_velocity_snapshots_synced()

    with st.spinner("Computing category hit rates & post-signal price trajectories..."):
        perf_res = build_category_performance_report(
            sig_df=df_all,
            live_df=df_live_all,
            vel_snapshots=vel_snaps_for_perf,
            quant_df=df_quant_all,
            duration_label=selected_perf_duration,
            force_refresh_ohlcv=force_perf_dl,
        )

    if perf_res.get("empty"):
        st.info(perf_res.get("message", "No performance data available for this duration."))
    else:
        cat_perf_df = perf_res["cat_perf_df"]
        detail_df = perf_res["detail_df"]
        best_cat_row = cat_perf_df.iloc[0]

        st.caption(
            f"**Window:** `{perf_res['window_start']}` to `{perf_res['window_end']}` ({perf_res['duration_label']}) · "
            f"**Top Category:** `{best_cat_row['Category']}` ({best_cat_row['Hit_3Pct_Rate']:.1f}% hit ≥3% · {best_cat_row['Avg_Ret_Today_Pct']:+.2f}% avg to latest) · "
            f"**{perf_res['cache_status_msg']}**"
        )

        pm1, pm2, pm3, pm4 = st.columns(4)
        pm1.metric("Unique Signals Tracked", perf_res["total_unique_signals"])
        pm2.metric("Categories Evaluated", perf_res["categories_count"])
        pm3.metric("Overall ≥3% Hit Rate", f"{perf_res['overall_3pct_rate']:.1f}%")
        pm4.metric("Avg Return to Latest", f"{perf_res['overall_ret_today']:+.2f}%")

        # Category Scorecard Table
        st.markdown("#### 📋 Category Scorecard")
        perf_cat_display = cat_perf_df.copy()
        st.dataframe(
            perf_cat_display,
            column_config={
                "Category": st.column_config.TextColumn("Category"),
                "Source": st.column_config.TextColumn("Source"),
                "Signals_N": st.column_config.NumberColumn("Signals (N)", format="%d"),
                "Hit_2Pct_Rate": st.column_config.NumberColumn("Hit ≥2%", format="%.1f%%"),
                "Hit_3Pct_Rate": st.column_config.NumberColumn("Hit ≥3%", format="%.1f%%"),
                "Hit_5Pct_Rate": st.column_config.NumberColumn("Hit ≥5%", format="%.1f%%"),
                "Hit_52W_High_Rate": st.column_config.NumberColumn("52W High%", format="%.1f%%"),
                "Pos_Today_Rate": st.column_config.NumberColumn("Green Today%", format="%.1f%%"),
                "Avg_Ret_Today_Pct": st.column_config.NumberColumn("Avg Today %", format="%+.2f%%"),
                "Avg_Max_Gain_Pct": st.column_config.NumberColumn("Avg Peak %", format="%+.2f%%"),
                "Effectiveness_Score": st.column_config.NumberColumn("Score", format="%.1f"),
            },
            hide_index=True,
            use_container_width=True,
            height=340,
        )

        # Drill-down table of individual signals with clickable TradingView stock links
        st.markdown("#### 🔎 Signal-by-Signal Post-Discovery Breakdown")
        p_cats_all = sorted(detail_df["Category"].dropna().unique().tolist())
        selected_p_cats = st.multiselect(
            "Filter Signals by Category",
            options=p_cats_all,
            default=[],
            placeholder="All Categories",
            key="perf_detail_cat_filter",
        )
        df_p_detail = detail_df.copy()
        if selected_p_cats:
            df_p_detail = df_p_detail[df_p_detail["Category"].isin(selected_p_cats)]

        df_p_detail_show = df_p_detail.copy()
        df_p_detail_show["Hit_2Pct"] = df_p_detail_show["Hit_2Pct"].map(lambda x: "✅ Yes" if x else "—")
        df_p_detail_show["Hit_3Pct"] = df_p_detail_show["Hit_3Pct"].map(lambda x: "✅ Yes" if x else "—")
        df_p_detail_show["Hit_5Pct"] = df_p_detail_show["Hit_5Pct"].map(lambda x: "✅ Yes" if x else "—")
        df_p_detail_show["Hit_52W_High"] = df_p_detail_show["Hit_52W_High"].map(lambda x: "🏆 Yes" if x else "—")

        p_cols = [
            "Category",
            "TradingView_URL",
            "Signal_Date",
            "Sessions_After",
            "Disc_Price",
            "Latest_Price",
            "Ret_Today_Pct",
            "Max_Post_Gain_Pct",
            "Hit_2Pct",
            "Hit_3Pct",
            "Hit_5Pct",
            "Hit_52W_High",
        ]
        st.dataframe(
            df_p_detail_show[p_cols],
            column_config={
                "Category": st.column_config.TextColumn("Category"),
                "TradingView_URL": st.column_config.LinkColumn(
                    "Stock",
                    display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*",
                ),
                "Signal_Date": st.column_config.TextColumn("Discovered"),
                "Sessions_After": st.column_config.NumberColumn("Days After", format="%d"),
                "Disc_Price": st.column_config.NumberColumn("Disc Px", format="₹%.2f"),
                "Latest_Price": st.column_config.NumberColumn("Latest Px", format="₹%.2f"),
                "Ret_Today_Pct": st.column_config.NumberColumn("To Latest %", format="%+.2f%%"),
                "Max_Post_Gain_Pct": st.column_config.NumberColumn("Peak Post %", format="%+.2f%%"),
                "Hit_2Pct": st.column_config.TextColumn("≥ +2%"),
                "Hit_3Pct": st.column_config.TextColumn("≥ +3%"),
                "Hit_5Pct": st.column_config.TextColumn("≥ +5%"),
                "Hit_52W_High": st.column_config.TextColumn("52W High"),
            },
            hide_index=True,
            use_container_width=True,
            height=420,
        )
