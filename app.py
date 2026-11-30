from datetime import datetime, timedelta
import json
import os
import re
import urllib.error
import urllib.request
import gspread
import pandas as pd
import streamlit as st

try:
    import yfinance as yf  # type: ignore
except Exception:
    yf = None

st.set_page_config(
    page_title="Market Signals Hub",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Tight layout CSS to minimize white space while keeping top header & title clear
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
      /* Override Streamlit primary button color globally so no maroon/red appears */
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
      /* Compact symbol buttons inside tab panels */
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
    </style>
    """,
    unsafe_allow_html=True,
)

CSV_FILE = "signals_log.csv"
WATCHLIST_FILE = "watchlist_store.json"
NOTES_FILE = "notes_store.json"
FILTER_PREFS_FILE = "filter_prefs_store.json"
GOOGLE_SHEET_NAME = os.getenv("GOOGLE_SHEET_NAME", "Market_Signals")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE", "service_account.json")
TRADINGVIEW_LAYOUT_ID = os.getenv("TRADINGVIEW_LAYOUT_ID", "qQrGXVOL")

GEMINI_KEYS = [
    "AIzaSyDBcMUfIPQre2YRs5yioU-99ptbnn29V1k",
    "AIzaSyBRjenCXtOZuV6aapfGDrUB2Gsz5LofC1M",
    "AIzaSyB6_AadZgNhqNwAws1t1xYhlq5nJP8vkmw",
    "AIzaSyC-8d3GO9UusoitmGKuKYHM1wWlyp0b3zs",
    "AIzaSyB97D8fO9ua4M-ODOxG6mNw2x6z7wjo8Bs",
    "AIzaSyACN1db7fSuxEsBaMpCDhBUI43Opr6lcJM",
]

WATCHLIST_TAB_NAME = "Watchlist"
NOTES_TAB_NAME = "Notes"

ALL_STRATEGIES = [
    "AVWAP Bounce",
    "EMA20 Pullback",
    "Liquidity Sweep",
    "Swing Low",
    "VCP Contraction",
    "VDU 50-DMA Coil",
    "VDU Absorption Coil",
    "VDU Pre-Breakout",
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


# -----------------------------------------------------------------------------
# 1. PERSISTENT WATCHLIST, NOTES & FILTER PREFERENCES HELPERS (GOOGLE SHEETS + JSON)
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


def _get_or_create_worksheet(sh, tab_name: str, headers: list[str], rows: int = 200):
    try:
        ws = sh.worksheet(tab_name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=tab_name, rows=rows, cols=max(len(headers), 4))
        ws.update([headers], value_input_option="USER_ENTERED")
    return ws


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


# -----------------------------------------------------------------------------
# 2. DATA ACCESS & NORMALIZATION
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


# -----------------------------------------------------------------------------
# 2A. LIVE STREAM DATA ACCESS ("Signals" TAB IN GOOGLE SHEETS)
# -----------------------------------------------------------------------------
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

    # Drop completely empty rows
    df = df.dropna(how="all")
    if df.empty:
        return pd.DataFrame()

    # Standardize common date column aliases to "Date"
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

    # Standardize common category column aliases to "Category"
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

    # Standardize Symbol column and turn Symbol itself into a clickable TradingView link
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

    # Compute same-day hits and across-dates hits before deduplicating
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

        # Keep one unique row per (Date, Category, Symbol), preferring latest time/row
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

    # Drop unwanted columns requested for Live Stream view
    drop_cols = [
        c
        for c in df.columns
        if c in LIVE_STREAM_HIDDEN_COLUMNS
        or c.lower() in {x.lower() for x in LIVE_STREAM_HIDDEN_COLUMNS}
    ]
    if drop_cols:
        df = df.drop(columns=drop_cols)

    # Convert numeric-looking columns cleanly for proper sorting & formatting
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
    records = ws.get_all_records()
    if not records:
        return pd.DataFrame()
    return _normalize_live_stream(pd.DataFrame(records))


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


# -----------------------------------------------------------------------------
# 2B. GEMINI AI SCRUTINY, YFINANCE CHECK & 4-WEEK ANALYTICS ENGINE
# -----------------------------------------------------------------------------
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


@st.cache_data(ttl=600, show_spinner=False)
def _fetch_yf_trend_snapshot(symbols_tuple: tuple[str, ...]) -> dict[str, str]:
    if yf is None or not symbols_tuple:
        return {}
    snapshots: dict[str, str] = {}
    for sym in symbols_tuple[:12]:
        ticker_str = f"{sym}.NS" if not sym.endswith(".NS") else sym
        try:
            hist = yf.Ticker(ticker_str).history(period="2mo", interval="1d")
            if hist is None or hist.empty or "Close" not in hist.columns:
                continue
            closes = hist["Close"].dropna()
            if len(closes) < 5:
                continue
            last_px = float(closes.iloc[-1])
            dma20 = float(closes.tail(20).mean())
            ret5d = (
                ((last_px - float(closes.iloc[-6])) / float(closes.iloc[-6])) * 100.0
                if len(closes) >= 6 and float(closes.iloc[-6]) > 0
                else 0.0
            )
            above20 = "Above20DMA" if last_px >= dma20 else "Below20DMA"
            snapshots[sym] = f"{above20},5d:{ret5d:+.1f}%"
        except Exception:
            continue
    return snapshots


@st.cache_data(ttl=900, show_spinner=False)
def _call_gemini_scrutiny_cached(
    window_start: str,
    window_end: str,
    candidates_json: str,
) -> tuple[dict[str, dict], str, bool]:
    if not GEMINI_KEYS:
        return {}, "No Gemini API keys configured.", False

    prompt = (
        "You are an institutional Indian equity swing-trading & quantitative risk analyst.\n"
        f"Review these candidate NSE stocks generated across the last 4 weeks ({window_start} to {window_end}).\n"
        "Perform strict technical, trend, momentum, volume/participation, and risk-reward scrutiny "
        "to identify which stock has the strongest immediate near-term upside potential.\n"
        "Rules:\n"
        "- Favor multi-category/multi-strategy confluence, actionable setups (Ready/Breakout/Reclaim/Confirm), "
        "smooth trends (higher R2), healthy momentum (RSI roughly 50-72, penalizing extreme >82 overbought stretch), "
        "strong liquidity/turnover, and controlled stop-loss risk.\n"
        "- Penalize or mark WATCH if SL is missing (0.0), risk is high, or RSI is overextended.\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "top_winner_symbol": "SYMBOL",\n'
        '  "evaluations": [\n'
        "    {\n"
        '      "symbol": "SYMBOL",\n'
        '      "verdict": "QUALIFIED",\n'
        '      "ai_score": 88.5,\n'
        '      "trend_check": "PASS",\n'
        '      "momentum_check": "PASS",\n'
        '      "risk_check": "PASS",\n'
        '      "rationale": "Concise 1-2 sentence institutional rationale"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        f"Candidates:\n{candidates_json}"
    )

    models = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    body_bytes = json.dumps(payload).encode("utf-8")
    last_err = None

    for key_idx, api_key in enumerate(GEMINI_KEYS, start=1):
        clean_key = str(api_key or "").strip()
        if not clean_key:
            continue
        for model_name in models:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_name}:generateContent?key={clean_key}"
            )
            req = urllib.request.Request(
                url,
                data=body_bytes,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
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
                    top_sym = str(parsed.get("top_winner_symbol", "")).strip().upper()
                    for item in parsed["evaluations"]:
                        if not isinstance(item, dict):
                            continue
                        s_key = str(item.get("symbol", "")).strip().upper()
                        if not s_key:
                            continue
                        eval_map[s_key] = {
                            "verdict": str(item.get("verdict", "WATCH")).upper().strip(),
                            "ai_score": float(item.get("ai_score", 0.0) or 0.0),
                            "trend_check": str(item.get("trend_check", "CHECK")).strip(),
                            "momentum_check": str(item.get("momentum_check", "CHECK")).strip(),
                            "risk_check": str(item.get("risk_check", "CHECK")).strip(),
                            "rationale": str(item.get("rationale", "")).strip(),
                            "is_gemini_winner": (s_key == top_sym),
                        }
                    if eval_map:
                        return (
                            eval_map,
                            f"Verified Gemini AI scrutiny via Key #{key_idx} ({model_name}).",
                            True,
                        )
                last_err = f"Key #{key_idx} ({model_name}) returned non-JSON or empty evaluations."
            except urllib.error.HTTPError as http_err:
                detail = ""
                try:
                    detail = http_err.read().decode("utf-8")[:140]
                except Exception:
                    pass
                last_err = f"Key #{key_idx} ({model_name}) HTTP {http_err.code}: {detail}"
            except Exception as exc:
                last_err = f"Key #{key_idx} ({model_name}) error: {exc}"

    return {}, f"Local Fallback active ({last_err or 'Gemini API unreachable'}). Using deterministic scrutiny.", False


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
            (c for c in ["Symbol", "Ticker", "Stock"] if c in live_df.columns), None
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

    # Category summary across last 4 weeks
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

    # Weekly cadence across the 4-week window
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

        r2_vals = grp.loc[grp["R2"] > 0, "R2"]
        best_r2 = float(r2_vals.max()) if not r2_vals.empty else 0.0

        rsi_vals = grp.loc[grp["RSI"] > 0, "RSI"]
        latest_rsi = float(rsi_vals.iloc[-1]) if not rsi_vals.empty else 50.0

        rvol_vals = grp.loc[grp["RVOL"] > 0, "RVOL"]
        best_rvol = float(rvol_vals.max()) if not rvol_vals.empty else 0.0

        vol_ratio_1w = (
            float(latest["Vol"]) / float(latest["Vol_1W"])
            if float(latest["Vol"]) > 0 and float(latest["Vol_1W"]) > 0
            else 0.0
        )
        turnover_val = float(grp["Turnover"].max())
        ltp_val = float(latest["LTP"])
        sl_val = float(latest["SL"])
        risk_pct_val = float(latest["Risk_Pct"])

        confluence_pts = min(
            30.0,
            (cat_count / min(4.0, float(max_cat_count))) * 22.0
            + min(8.0, (total_events - 1) * 2.0),
        )
        action_pts = min(
            22.0, actionable_events * 7.5 + recent_7d_events * 3.0
        )
        trend_pts = min(18.0, best_r2 * 18.0)

        if 50.0 <= latest_rsi <= 72.0:
            rsi_pts = 14.0
        elif 42.0 <= latest_rsi < 50.0 or 72.0 < latest_rsi <= 80.0:
            rsi_pts = 9.0
        elif latest_rsi > 80.0:
            rsi_pts = 4.0
        else:
            rsi_pts = 5.0

        vol_signal = max(best_rvol / 2.0, vol_ratio_1w / 1.5)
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
            "Categories_Count": cat_count,
            "Categories": ", ".join(cat_list),
            "Events_4W": total_events,
            "Actionable_4W": actionable_events,
            "Last_7D_Hits": recent_7d_events,
            "Max_Hits": int(max_hits),
            "Best_R2": round(best_r2, 2),
            "Latest_RSI": round(latest_rsi, 1),
            "Best_RVOL": round(best_rvol, 2),
            "Vol_Ratio_1W": round(vol_ratio_1w, 2),
            "LTP": round(ltp_val, 2),
            "SL": round(sl_val, 2),
            "Risk_Pct": round(risk_pct_val, 1),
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

    top_for_ai = base_candidates[:12]
    yf_snap_map = _fetch_yf_trend_snapshot(
        tuple(c["Symbol"] for c in top_for_ai)
    )
    enriched_for_ai = [
        {**c, "YF_Snapshot": yf_snap_map.get(c["Symbol"], "N/A")}
        for c in top_for_ai
    ]

    ai_eval_map, ai_status_msg, ai_verified = _call_gemini_scrutiny_cached(
        window_start_str,
        window_end_str,
        json.dumps(enriched_for_ai, ensure_ascii=False),
    )

    final_rows = []
    for cand in enriched_for_ai:
        sym = cand["Symbol"]
        ai_info = ai_eval_map.get(sym)

        has_valid_sl = (cand["SL"] > 0.0 and cand["SL"] < cand["LTP"]) or (
            0.0 < cand["Risk_Pct"] <= 6.5
        )
        det_trend = (
            "PASS"
            if (cand["Best_R2"] >= 0.35 or cand["Categories_Count"] >= 2)
            else "WEAK"
        )
        det_mom = (
            "PASS"
            if (48.0 <= cand["Latest_RSI"] <= 76.0)
            else ("HIGH" if cand["Latest_RSI"] > 76.0 else "SOFT")
        )
        det_risk = "PASS" if has_valid_sl else ("NO_SL" if cand["SL"] == 0.0 else "HIGH_RISK")

        if ai_info:
            verdict = ai_info["verdict"]
            score = (
                round(ai_info["ai_score"], 1)
                if ai_info["ai_score"] > 0
                else cand["Pre_Score"]
            )
            if ai_info["is_gemini_winner"]:
                score = max(score, 90.0)
            trend_chk = ai_info["trend_check"]
            mom_chk = ai_info["momentum_check"]
            risk_chk = ai_info["risk_check"]
            rationale = (
                ai_info["rationale"]
                or f"Gemini AI evaluated across {cand['Categories']}."
            )
            is_winner_flag = ai_info["is_gemini_winner"]
            ai_source_label = "Gemini AI"
        else:
            if det_risk == "HIGH_RISK" or det_mom == "HIGH":
                verdict = "WATCH"
            elif (
                cand["Actionable_4W"] > 0
                and has_valid_sl
                and (cand["Categories_Count"] >= 2 or cand["Pre_Score"] >= 45.0)
            ):
                verdict = "QUALIFIED"
            else:
                verdict = "WATCH"
            score = cand["Pre_Score"]
            trend_chk = det_trend
            mom_chk = det_mom
            risk_chk = det_risk
            rationale = (
                f"Rule check: {cand['Categories']} ({cand['Events_4W']} alerts, "
                f"{cand['Actionable_4W']} actionable, RSI {cand['Latest_RSI']:.0f}, {cand['YF_Snapshot']})."
            )
            is_winner_flag = False
            ai_source_label = "Local Fallback"

        final_rows.append({
            "AI_Source": ai_source_label,
            "Verdict": verdict,
            "AI_Score": score,
            "Symbol": sym,
            "Chart": cand["Chart"],
            "Trend": trend_chk,
            "Momentum": mom_chk,
            "Risk_Check": risk_chk,
            "YF_Trend": cand["YF_Snapshot"],
            "Categories_Count": cand["Categories_Count"],
            "Categories": cand["Categories"],
            "Events_4W": cand["Events_4W"],
            "Actionable_4W": cand["Actionable_4W"],
            "Best_R2": cand["Best_R2"],
            "Latest_RSI": cand["Latest_RSI"],
            "Best_RVOL": cand["Best_RVOL"],
            "LTP": cand["LTP"],
            "SL": cand["SL"],
            "Turnover_Cr": cand["Turnover_Cr"],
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

    # Prefer highest-scoring QUALIFIED setup with a defined stop loss; fallback to top row
    qualified_with_sl = scrutinized_df[
        (scrutinized_df["Verdict"].str.upper() == "QUALIFIED")
        & (scrutinized_df["SL"] > 0.0)
    ]
    qualified_any = scrutinized_df[
        scrutinized_df["Verdict"].str.upper() == "QUALIFIED"
    ]
    if not qualified_with_sl.empty:
        winning_pick = qualified_with_sl.iloc[0]
    elif not qualified_any.empty:
        winning_pick = qualified_any.iloc[0]
    else:
        winning_pick = scrutinized_df.iloc[0]

    multi_cat_stocks = int(
        (pd.Series([c["Categories_Count"] for c in base_candidates]) >= 2).sum()
    )

    return {
        "empty": False,
        "window_start": window_start_str,
        "window_end": window_end_str,
        "total_signals_4w": int(len(w4_df)),
        "unique_symbols_4w": int(w4_df["Symbol"].nunique()),
        "categories_4w": int(w4_df["Category"].nunique()),
        "multi_cat_stocks_4w": multi_cat_stocks,
        "qualified_count": int(len(qualified_any)),
        "ai_status_msg": ai_status_msg,
        "ai_verified": ai_verified,
        "cat_summary_df": cat_summary_df,
        "week_summary_df": week_summary_df,
        "scrutinized_df": scrutinized_df,
        "winning_pick": winning_pick,
    }


# -----------------------------------------------------------------------------
# 2C. COLUMN COLOR CONVENTIONS (TURNOVER, MCAP, VOL, 1W VOL)
# -----------------------------------------------------------------------------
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


# -----------------------------------------------------------------------------
# 3. INITIALIZE SESSION STATE FOR WATCHLIST, NOTES & NOTE EDITOR
# -----------------------------------------------------------------------------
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

# -----------------------------------------------------------------------------
# 4. SIDEBAR: SIGNAL FILTERS (PERSISTED CHECKBOXES)
# -----------------------------------------------------------------------------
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
        elif date_period == "Custom Date" and unique_dates:
            chosen = st.selectbox("Select Date", options=unique_dates, index=0)
            selected_dates = [chosen]
            active_date_label = chosen
        else:
            selected_dates = list(unique_dates)
            active_date_label = "All Dates"

        st.caption(f"Active Date: {active_date_label}")

        watchlist_only = st.checkbox(
            f"Show Watchlist Only ({len(st.session_state.watchlist)})",
            value=False,
        )

        st.markdown("### Strategy Selection")
        available_strats = list(
            dict.fromkeys(ALL_STRATEGIES + sorted(df_all["Strategy"].unique()))
        )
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
            s for s in available_strats if st.session_state.get(f"chk_strat_{s}", True)
        ]

        st.markdown("### Action Selection")
        available_actions = sorted(
            df_all["Action"].replace("", pd.NA).dropna().unique()
        )
        saved_unchecked_acts = load_unchecked_prefs("off_acts", "unchecked_actions")
        for act in available_actions:
            w_key = f"chk_act_{act}"
            if w_key not in st.session_state:
                st.session_state[w_key] = act not in saved_unchecked_acts
            st.checkbox(
                act,
                key=w_key,
                on_change=persist_checkbox_group,
                args=("act", available_actions, "chk_act_"),
            )
        selected_actions = [
            a for a in available_actions if st.session_state.get(f"chk_act_{a}", True)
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
        selected_actions = []
        min_r2 = 0.0

    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.session_state.watchlist = load_watchlist_synced()
        st.session_state.notes = load_notes_synced()
        st.rerun()

# -----------------------------------------------------------------------------
# 5. APPLY FILTERS
# -----------------------------------------------------------------------------
df_view = df_all.copy()

if not df_view.empty:
    if selected_dates:
        df_view = df_view[df_view["Date"].isin(selected_dates)]
    if selected_strategies:
        df_view = df_view[df_view["Strategy"].isin(selected_strategies)]
    else:
        df_view = df_view.iloc[0:0]
    if selected_actions:
        df_view = df_view[df_view["Action"].isin(selected_actions)]
    else:
        df_view = df_view.iloc[0:0]
    df_view = df_view[df_view["R2"] >= min_r2]
    if watchlist_only:
        df_view = df_view[df_view["Symbol"].isin(st.session_state.watchlist)]

# -----------------------------------------------------------------------------
# 6. HEADER, KPI CARDS & TABS
# -----------------------------------------------------------------------------
st.markdown("## 📊 Market Signals Hub")

ready_mask = df_view["Action"].str.contains("Ready", case=False, na=False)
k1, k2, k3, k4 = st.columns(4)
k1.metric("Active Ready Setups", int(ready_mask.sum()))
k2.metric("Swing Low Signals", int((df_view["Strategy"] == "Swing Low").sum()))
k3.metric("AVWAP Bounces", int((df_view["Strategy"] == "AVWAP Bounce").sum()))
k4.metric(
    "Liquidity Sweeps", int((df_view["Strategy"] == "Liquidity Sweep").sum())
)

tab_signals, tab_live_stream, tab_cards, tab_watchlist, tab_notes, tab_analytics = st.tabs([
    f"Signals ({len(df_view)})",
    f"Live Stream ({len(df_live_all)})",
    f"Cards ({len(df_view)})",
    f"Watchlist ({len(st.session_state.watchlist)})",
    f"Notes ({len(st.session_state.notes)})",
    "Analytics",
])

with tab_signals:
    if df_view.empty:
        st.info("No signals match the active sidebar filters.")
    else:
        table_df = (
            df_view[SIGNALS_TABLE_COLUMNS]
            .sort_values(by=["Date", "Hits", "R2"], ascending=[False, False, False])
            .copy()
        )
        raw_symbols_order = table_df["Symbol"].tolist()
        table_df["Symbol"] = [
            _build_tv_link(s) for s in raw_symbols_order
        ]
        table_df["Watchlist"] = [
            s in st.session_state.watchlist for s in raw_symbols_order
        ]
        table_df["Note"] = [
            bool(str(st.session_state.notes.get(s, "")).strip())
            for s in raw_symbols_order
        ]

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
                "Risk_Pct": st.column_config.NumberColumn("Risk%", format="%.1f%%"),
                "Dist_Pct": st.column_config.NumberColumn(
                    "Dist to 52WH%", format="%.1f%%"
                ),
                "52W_Date": st.column_config.TextColumn("52W Date"),
                "R2": st.column_config.NumberColumn("R²", format="%.2f"),
                "RSI": st.column_config.NumberColumn("RSI", format="%.0f"),
                "Turnover": st.column_config.NumberColumn(
                    "Turnover", format="₹%.1f Cr"
                ),
                "MCap": st.column_config.NumberColumn("MCap", format="₹%,.0f Cr"),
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
                index=view_syms.index(default_sym) if default_sym in view_syms else 0,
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
                current_trade_note = st.session_state.notes.get(chosen_note_sym, "")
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
                        st.session_state.notes[chosen_note_sym] = draft_note.strip()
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
            st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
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
            lead_cols = [c for c in ["Date", "Symbol"] if c in df_live_view.columns]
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
            display_live_df = df_live_view[lead_cols + mid_cols + tail_cols].copy()

            display_live_df["Watchlist"] = live_sym_names.isin(
                st.session_state.watchlist
            ).values
            display_live_df["Note"] = live_sym_names.apply(
                lambda s: bool(str(st.session_state.notes.get(s, "")).strip())
            ).values

            live_disabled_cols = [
                c for c in display_live_df.columns if c not in {"Watchlist", "Note"}
            ]

            live_col_config = {
                "Symbol": st.column_config.LinkColumn(
                    "Symbol",
                    display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*",
                ),
                "Day_Hits": st.column_config.NumberColumn("Day Hits", format="%d"),
                "Total_Hits": st.column_config.NumberColumn("Total Hits", format="%d"),
                "Watchlist": st.column_config.CheckboxColumn("Watchlist"),
                "Note": st.column_config.CheckboxColumn("Note"),
            }
            for col in display_live_df.columns:
                cl = col.lower()
                if col in {"Symbol", "Day_Hits", "Total_Hits", "Watchlist", "Note"}:
                    continue
                elif any(
                    k in cl
                    for k in ["ltp", "price", "close", "pivot", "breakout", "sl", "stop"]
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
                elif "pct" in cl or "%" in cl or "change" in cl or "dist" in cl:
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

            live_view_syms = sorted(
                {s for s in live_sym_names.tolist() if s}
            )
            default_live_sym = (
                st.session_state.editing_note_for
                if st.session_state.editing_note_for in live_view_syms
                else (live_view_syms[0] if live_view_syms else "")
            )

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
                            st.session_state.notes.pop(chosen_live_note_sym, None)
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

with tab_cards:
    if df_view.empty:
        st.info("No cards to display for current filter selection.")
    else:
        for _, row in df_view.iterrows():
            sym = row["Symbol"]
            is_watched = sym in st.session_state.watchlist
            with st.container(border=True):
                c_left, c_right = st.columns([4, 1])
                with c_left:
                    st.markdown(
                        f"**{sym}** — `{row['Strategy']}` | **{row['Action']}** | "
                        f"LTP: **₹{row['LTP']:,.2f}** | SL: **₹{row['SL']:,.2f}** ({row['Risk_Pct']:.1f}%) | "
                        f"R²: **{row['R2']:.2f}** | RSI: **{row['RSI']:.0f}**"
                    )
                    st.caption(
                        f"Date: {row['Date']} ({row['Time']}) | Dist to 52WH: {row['Dist_Pct']:.1f}% ({row['52W_Date']}) | "
                        f"Turnover: ₹{row['Turnover']:.1f} Cr | Vol: {row['Vol']:,} vs 1W Avg: {row['1W_Vol']:,} | [TradingView Chart]({row['Chart']})"
                    )
                with c_right:
                    btn_label = "★ Watching" if is_watched else "☆ Shortlist"
                    if st.button(
                        btn_label,
                        key=f"card_wl_{sym}_{row['Strategy']}",
                        use_container_width=True,
                    ):
                        if is_watched:
                            st.session_state.watchlist.remove(sym)
                        else:
                            st.session_state.watchlist.append(sym)
                        save_watchlist_synced(st.session_state.watchlist)
                        st.rerun()

with tab_watchlist:
    st.markdown("### ⭐ Shortlisted Watchlist")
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
    all_syms = sorted(
        list(
            dict.fromkeys(
                (sorted(df_all["Symbol"].unique()) if not df_all.empty else [])
                + live_syms_all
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
        for sym in unique_wl_syms:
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
                            str(lrow.get("Symbol", "")).strip() or _build_tv_link(sym)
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
                with c_right:
                    if st.button(
                        "★ Watching",
                        key=f"wl_single_card_{sym}",
                        use_container_width=True,
                    ):
                        if sym in st.session_state.watchlist:
                            st.session_state.watchlist.remove(sym)
                            save_watchlist_synced(st.session_state.watchlist)
                            st.rerun()
                    if st.button(
                        "🗑️ Delete",
                        key=f"wl_delete_card_{sym}",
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
                    st.caption(" | ".join(dict.fromkeys(t for t in matched_tags if t)))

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
    st.markdown("### 🤖 Gemini AI Scrutiny & 4-Week Upside Recommendation")
    a_opt1, a_opt2, a_opt3, a_opt4 = st.columns([2.0, 0.85, 0.85, 0.7])
    with a_opt1:
        st.caption(
            "Scrutinizes 4-week signals across categories using Gemini AI + technical/trend checks to pick the strongest near-term upside setup."
        )
    with a_opt2:
        exclude_bp = st.checkbox(
            "Exclude Banks & PSUs",
            value=True,
            key="analytics_exclude_bank_psu",
        )
    with a_opt3:
        show_all_scrutinized = st.checkbox(
            "Show Watch / Reject Too",
            value=True,
            key="analytics_show_all_scrutinized",
        )
    with a_opt4:
        if st.button(
            "⚡ Re-Run AI",
            use_container_width=True,
            key="btn_rerun_gemini_scrutiny",
        ):
            _call_gemini_scrutiny_cached.clear()
            _fetch_yf_trend_snapshot.clear()
            st.rerun()

    analytics_res = _build_four_week_ai_analytics(
        df_all, df_live_all, exclude_bank_psu=exclude_bp
    )

    if analytics_res.get("empty"):
        st.info("No signal data available in the 4-week window for AI scrutiny.")
    else:
        status_prefix = "✅" if analytics_res["ai_verified"] else "⚠️"
        st.caption(
            f"**4-Week Window:** `{analytics_res['window_start']}` to `{analytics_res['window_end']}` | "
            f"{status_prefix} {analytics_res['ai_status_msg']}"
        )

        ak1, ak2, ak3, ak4 = st.columns(4)
        ak1.metric("4W Total Signals", analytics_res["total_signals_4w"])
        ak2.metric("4W Unique Stocks", analytics_res["unique_symbols_4w"])
        ak3.metric("Categories Analyzed", analytics_res["categories_4w"])
        ak4.metric("AI Qualified Stocks", analytics_res["qualified_count"])

        winner = analytics_res["winning_pick"]
        with st.container(border=True):
            w_left, w_right = st.columns([3.6, 1.4])
            with w_left:
                st.markdown(
                    f"#### 🏆 Top Immediate-Upside Pick: [{winner['Symbol']} ↗]({winner['Chart']}) — `{winner['Verdict']}` (`{winner['AI_Score']}/100`) · *{winner['AI_Source']}*"
                )
                meta_bits = [
                    f"Trend: **{winner['Trend']}**",
                    f"Momentum: **{winner['Momentum']}**",
                    f"Risk: **{winner['Risk_Check']}**",
                ]
                if winner["YF_Trend"] and winner["YF_Trend"] != "N/A":
                    meta_bits.append(f"YF: **{winner['YF_Trend']}**")
                if winner["LTP"] > 0:
                    meta_bits.append(f"LTP: **₹{winner['LTP']:,.2f}**")
                if winner["SL"] > 0:
                    meta_bits.append(f"SL: **₹{winner['SL']:,.2f}**")
                if winner["Latest_RSI"] > 0:
                    meta_bits.append(f"RSI: **{winner['Latest_RSI']:.0f}**")
                st.markdown(" | ".join(meta_bits))
                st.caption(f"**Categories:** {winner['Categories']}")
                st.caption(f"**Scrutiny Rationale:** {winner['Rationale']}")
            with w_right:
                is_win_watched = winner["Symbol"] in st.session_state.watchlist
                if st.button(
                    "★ In Watchlist" if is_win_watched else "☆ Add Pick to Watchlist",
                    key="analytics_winner_wl_btn",
                    type="primary" if not is_win_watched else "secondary",
                    use_container_width=True,
                ):
                    if is_win_watched:
                        st.session_state.watchlist.remove(winner["Symbol"])
                    else:
                        st.session_state.watchlist.append(winner["Symbol"])
                    save_watchlist_synced(st.session_state.watchlist)
                    st.rerun()

        st.markdown("#### 🔍 Scrutinized Candidates (4-Week Pool)")
        scr_df = analytics_res["scrutinized_df"].copy()
        if not show_all_scrutinized:
            qualified_only = scr_df[scr_df["Verdict"].str.upper() == "QUALIFIED"]
            if not qualified_only.empty:
                scr_df = qualified_only

        scr_display_cols = [
            "AI_Source",
            "Verdict",
            "AI_Score",
            "Symbol",
            "Chart",
            "Trend",
            "Momentum",
            "Risk_Check",
            "YF_Trend",
            "Categories_Count",
            "Categories",
            "Events_4W",
            "Actionable_4W",
            "Best_R2",
            "Latest_RSI",
            "Best_RVOL",
            "LTP",
            "SL",
            "Turnover_Cr",
            "Rationale",
        ]
        st.dataframe(
            scr_df[scr_display_cols],
            column_config={
                "AI_Source": st.column_config.TextColumn("Engine"),
                "Verdict": st.column_config.TextColumn("Verdict"),
                "AI_Score": st.column_config.NumberColumn("Score", format="%.1f"),
                "Symbol": st.column_config.TextColumn("Symbol"),
                "Chart": st.column_config.LinkColumn("Chart", display_text="Open ↗"),
                "Trend": st.column_config.TextColumn("Trend"),
                "Momentum": st.column_config.TextColumn("Momentum"),
                "Risk_Check": st.column_config.TextColumn("Risk"),
                "YF_Trend": st.column_config.TextColumn("YF Snapshot"),
                "Categories_Count": st.column_config.NumberColumn("Cats", format="%d"),
                "Categories": st.column_config.TextColumn("Categories"),
                "Events_4W": st.column_config.NumberColumn("4W Alerts", format="%d"),
                "Actionable_4W": st.column_config.NumberColumn("Actionable", format="%d"),
                "Best_R2": st.column_config.NumberColumn("Best R²", format="%.2f"),
                "Latest_RSI": st.column_config.NumberColumn("RSI", format="%.1f"),
                "Best_RVOL": st.column_config.NumberColumn("Best RVOL", format="%.2fx"),
                "LTP": st.column_config.NumberColumn("LTP", format="₹%.2f"),
                "SL": st.column_config.NumberColumn("SL", format="₹%.2f"),
                "Turnover_Cr": st.column_config.NumberColumn("Turnover", format="₹%.1f Cr"),
                "Rationale": st.column_config.TextColumn("Scrutiny Rationale"),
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
                    "Signals_4W": st.column_config.NumberColumn("4W Signals", format="%d"),
                    "Unique_Stocks": st.column_config.NumberColumn("Stocks", format="%d"),
                    "Actionable_Setups": st.column_config.NumberColumn("Actionable", format="%d"),
                    "Avg_R2": st.column_config.NumberColumn("Avg R²", format="%.2f"),
                    "Avg_RSI": st.column_config.NumberColumn("Avg RSI", format="%.1f"),
                    "Avg_RVOL": st.column_config.NumberColumn("Avg RVOL", format="%.2fx"),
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
                        "Signals": st.column_config.NumberColumn("Signals", format="%d"),
                        "Unique_Stocks": st.column_config.NumberColumn("Stocks", format="%d"),
                        "Categories": st.column_config.NumberColumn("Categories", format="%d"),
                    },
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("No dated entries available for weekly breakdown.")
