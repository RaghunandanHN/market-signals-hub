from datetime import datetime, timedelta
import json
import math
import os
import re
import warnings
import gspread
import pandas as pd
import streamlit as st

warnings.filterwarnings("ignore", category=FutureWarning)

st.set_page_config(
    page_title="Market Signals Hub",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      .block-container {
        padding-top: 1.5rem !important;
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
      section[data-testid="stSidebar"] {
        display: none !important;
      }
      button[data-testid="collapsedControl"] {
        display: none !important;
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

WATCHLIST_TAB_NAME = "Watchlist"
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
        .replace("₹", "")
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
    except Exception:
        pass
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
        .str.replace("₹", "", regex=False)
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
        st.warning(f"Sheet read fallback: {exc}")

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
    clean_sym = str(sym or "").strip().upper()
    clean_url = str(raw_url or "").strip()
    if clean_url.startswith(("http://", "https://")):
        if "symbol=" in clean_url:
            return clean_url
        sep = "&" if "?" in clean_url else "?"
        return f"{clean_url}{sep}symbol=NSE:{clean_sym}"
    return f"https://www.tradingview.com/chart/{TRADINGVIEW_LAYOUT_ID}/?symbol=NSE:{clean_sym}&interval=D"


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


def _normalize_sector_quant(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all")
    if df.empty:
        return pd.DataFrame()

    sym_col = next(
        (c for c in ["Ticker", "Symbol", "Stock"] if c in df.columns), None
    )
    if not sym_col:
        return pd.DataFrame()

    url_col = next(
        (
            c
            for c in ["TradingView_URL", "TradingView", "Chart_URL", "Chart", "Link"]
            if c in df.columns
        ),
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

    if sym_col not in {"Symbol"} and sym_col in df.columns:
        df = df.drop(columns=[sym_col])

    # Derive normalized Date column for date-range filtering
    date_source_col = next(
        (
            c
            for c in [
                "Date",
                "Run_Date",
                "Signal_Date",
                "Snapshot_Date",
                "Run_Timestamp",
                "Timestamp",
                "Updated_At",
                "High_52W_Date",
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
        if c not in {"Symbol", "_Clean_Symbol", "Date"}
        and (
            c.lower().startswith("tradingview_url")
            or c.lower().startswith("tradingview")
        )
    ]
    if drop_urls:
        df = df.drop(columns=drop_urls)

    skip_numeric = {
        "Date",
        "Symbol",
        "_Clean_Symbol",
        "Tier",
        "High_52W_Date",
        "52W_Date",
        "DayPos/Wick",
        "1D/1H",
        "Today's Hourly Trajectory",
        "Legends Action Plan",
        "Action",
        "ER/Pole/TB%",
        "Vol(15D|1H)",
        "EPS/Rev%",
        "Qtr BT",
        "Sector",
        "Industry",
        "Timestamp",
        "Run_Timestamp",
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
    padded_rows = [
        (r + [""] * max(0, max_cols - len(r)))[:max_cols]
        for r in all_vals[1:]
    ]
    raw_df = pd.DataFrame(padded_rows, columns=unique_headers)
    return _normalize_sector_quant(raw_df)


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

        turnover_val = _safe_float(row.get("Turnover", 0.0))
        if "Turnover" in styles.index and turnover_val >= 400.0:
            styles["Turnover"] = "background-color: #e0f2fe; color: #0f172a;"

        mcap_val = _safe_float(row.get("MCap", 0.0))
        if "MCap" in styles.index:
            if mcap_val >= 100000.0:
                styles["MCap"] = "background-color: #e0e7ff; color: #1e293b;"
            else:
                styles["MCap"] = "background-color: #dcfce7; color: #15803d;"

        vol_val = _safe_float(row.get("Vol", 0.0))
        w1_vol_val = _safe_float(row.get("1W_Vol", 0.0))
        if "Vol" in styles.index and vol_val >= 5000000.0:
            styles["Vol"] = "background-color: #eff6ff; color: #0f172a;"
        if "1W_Vol" in styles.index and (
            w1_vol_val >= 5000000.0
            or (w1_vol_val > 0 and vol_val >= 1.5 * w1_vol_val)
        ):
            styles["1W_Vol"] = "background-color: #dbeafe; color: #0f172a;"

        return styles

    return df.style.apply(_style_row, axis=1)


def _build_unified_events(
    sig_df: pd.DataFrame,
    live_df: pd.DataFrame,
    inst_df: pd.DataFrame,
) -> pd.DataFrame:
    rows: list[dict] = []

    if sig_df is not None and not sig_df.empty:
        for _, r in sig_df.iterrows():
            sym = str(r.get("Symbol", "")).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            cat = str(r.get("Strategy", "")).strip() or "Uncategorized"
            if sym and dt:
                rows.append({
                    "Date": dt,
                    "Symbol": sym,
                    "Source": "Signals",
                    "Category": cat,
                    "Action": str(r.get("Action", "")).strip(),
                    "LTP": _safe_float(r.get("LTP", 0.0)),
                })

    if live_df is not None and not live_df.empty and "Symbol" in live_df.columns:
        for _, r in live_df.iterrows():
            sym = _extract_symbol_from_link(r.get("Symbol", "")).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            cat = str(r.get("Category", "")).strip() or "Live"
            px = _safe_float(
                r.get("Close", r.get("LTP", r.get("Price", 0.0))), 0.0
            )
            if sym and dt:
                rows.append({
                    "Date": dt,
                    "Symbol": sym,
                    "Source": "Live Stream",
                    "Category": f"Live: {cat}",
                    "Action": str(r.get("Action", cat)).strip(),
                    "LTP": px,
                })

    if inst_df is not None and not inst_df.empty:
        for _, r in inst_df.iterrows():
            sym = str(
                r.get("_Clean_Symbol", _extract_symbol_from_link(r.get("Symbol", "")))
            ).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            tier = str(r.get("Tier", "")).strip()
            cat = f"Institutional ({tier})" if tier else "Institutional Swing"
            act = str(
                r.get("Legends Action Plan", r.get("Action", ""))
            ).strip()
            px = _safe_float(r.get("LTP", 0.0))
            if sym and dt:
                rows.append({
                    "Date": dt,
                    "Symbol": sym,
                    "Source": "Institutional Swing",
                    "Category": cat,
                    "Action": act,
                    "LTP": px,
                })

    if not rows:
        return pd.DataFrame(
            columns=["Date", "Symbol", "Source", "Category", "Action", "LTP"]
        )
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------
# Session State & Data Load
# ------------------------------------------------------------------------------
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

df_all = load_signals()
df_live_all, live_stream_err = load_live_stream()
df_inst_all, inst_sheet_err = load_sector_quant()

st.markdown("## 📊 Market Signals Hub")

# Full-row hover overlay tracker for Glide grids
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

        if (y < sRect.top + 36 || y > sRect.bottom - 2 || e.clientX < sRect.left || e.clientX > sRect.right) {
          return hideOverlay();
        }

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

# Preserve active tab across in-tab button reruns
st.components.v1.html(
    """
    <script>
    (function() {
      const parentWin = window.parent;
      const parentDoc = parentWin.document;
      if (!parentDoc) return;

      function bindTabs() {
        const tabs = parentDoc.querySelectorAll('button[role="tab"]');
        if (!tabs || !tabs.length) return;

        tabs.forEach((btn, idx) => {
          if (!btn.__hnrTabBound) {
            btn.__hnrTabBound = true;
            btn.addEventListener("click", () => {
              try {
                parentWin.sessionStorage.setItem("hnr_active_tab_idx", String(idx));
              } catch (e) {}
            }, { passive: true });
          }
        });

        let savedIdx = null;
        try {
          savedIdx = parentWin.sessionStorage.getItem("hnr_active_tab_idx");
        } catch (e) {}

        if (savedIdx !== null) {
          const targetIdx = parseInt(savedIdx, 10);
          if (!isNaN(targetIdx) && targetIdx >= 0 && targetIdx < tabs.length) {
            const targetBtn = tabs[targetIdx];
            if (targetBtn && targetBtn.getAttribute("aria-selected") !== "true") {
              targetBtn.click();
            }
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

# Pre-create tabs in the exact requested order
(
    tab_summary,
    tab_signals,
    tab_live_stream,
    tab_institutional,
    tab_watchlist,
    tab_notes,
) = st.tabs([
    "Summary",
    f"Signals ({len(df_all)})",
    f"Live Stream ({len(df_live_all)})",
    f"Institutional Swing ({len(df_inst_all)})",
    f"Watchlist ({len(st.session_state.watchlist)})",
    f"Notes ({len(st.session_state.notes)})",
])

# ==============================================================================
# TAB 1: SUMMARY
# ==============================================================================
with tab_summary:
    st.markdown("### 📋 Daily Market Signals Summary & Confluence Analytics")

    unified_df = _build_unified_events(df_all, df_live_all, df_inst_all)
    available_summary_dates = sorted(
        {
            d
            for d in unified_df["Date"].dropna().unique().tolist()
            if str(d).strip()
        }
        | {today_iso_str},
        reverse=True,
    )
    default_sum_idx = (
        available_summary_dates.index(today_iso_str)
        if today_iso_str in available_summary_dates
        else 0
    )

    sc_top1, sc_top2 = st.columns([1.6, 4.4])
    with sc_top1:
        selected_summary_date = st.selectbox(
            "Filter Summary by Date",
            options=available_summary_dates,
            index=default_sum_idx,
            key="summary_date_combo",
        )
    with sc_top2:
        st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
        if st.button("🔄 Refresh All Tabs", key="btn_refresh_summary"):
            st.cache_data.clear()
            st.session_state.watchlist = load_watchlist_synced()
            st.session_state.notes = load_notes_synced()
            st.rerun()

    day_unified = (
        unified_df[unified_df["Date"] == selected_summary_date].copy()
        if not unified_df.empty
        else pd.DataFrame(columns=unified_df.columns)
    )
    prior_unified = (
        unified_df[unified_df["Date"] < selected_summary_date].copy()
        if not unified_df.empty
        else pd.DataFrame(columns=unified_df.columns)
    )

    sig_day_cnt = int((day_unified["Source"] == "Signals").sum()) if not day_unified.empty else 0
    live_day_cnt = int((day_unified["Source"] == "Live Stream").sum()) if not day_unified.empty else 0
    inst_day_cnt = int((day_unified["Source"] == "Institutional Swing").sum()) if not day_unified.empty else 0

    km1, km2, km3, km4, km5 = st.columns(5)
    km1.metric(f"Signals ({selected_summary_date})", sig_day_cnt)
    km2.metric(f"Live Stream ({selected_summary_date})", live_day_cnt)
    km3.metric(f"Institutional ({selected_summary_date})", inst_day_cnt)
    km4.metric("Watchlist", len(st.session_state.watchlist))
    km5.metric("Saved Notes", len(st.session_state.notes))

    if day_unified.empty:
        st.info(f"No signals recorded on **{selected_summary_date}** across Signals, Live Stream, or Institutional Swing. Select another date above to inspect historical confluence.")
    else:
        prior_dates_sorted = sorted(prior_unified["Date"].unique().tolist(), reverse=True)
        prev_day_str = prior_dates_sorted[0] if prior_dates_sorted else None

        # Cross-category confluence on the selected date
        conf_rows: list[dict] = []
        for sym, grp in day_unified.groupby("Symbol"):
            cats = sorted(grp["Category"].unique().tolist())
            srcs = sorted(grp["Source"].unique().tolist())
            if len(cats) >= 2 or len(srcs) >= 2:
                latest_ltp = grp.loc[grp["LTP"] > 0, "LTP"]
                conf_rows.append({
                    "Symbol": _build_tv_link(sym),
                    "Categories_Count": len(cats),
                    "Sources_Count": len(srcs),
                    "Sources": ", ".join(srcs),
                    "Categories": ", ".join(cats),
                    "Total_Hits": int(len(grp)),
                    "LTP": float(latest_ltp.iloc[-1]) if not latest_ltp.empty else 0.0,
                })

        # Continuation from previous day / earlier days
        cont_rows: list[dict] = []
        today_syms = sorted(day_unified["Symbol"].unique().tolist())
        for sym in today_syms:
            p_grp = prior_unified[prior_unified["Symbol"] == sym]
            if p_grp.empty:
                continue
            p_dates = sorted(p_grp["Date"].unique().tolist(), reverse=True)
            t_grp = day_unified[day_unified["Symbol"] == sym]
            t_cats = sorted(t_grp["Category"].unique().tolist())
            p_cats = sorted(p_grp["Category"].unique().tolist())
            is_prev_day = bool(prev_day_str and prev_day_str in p_dates)
            latest_ltp = t_grp.loc[t_grp["LTP"] > 0, "LTP"]
            cont_rows.append({
                "Symbol": _build_tv_link(sym),
                "Continuation": "Prev Day + Today" if is_prev_day else "Multi-Day Repeat",
                "Prior_Days": int(len(p_dates)),
                "Last_Seen_Before": p_dates[0],
                "Today_Categories": ", ".join(t_cats),
                "Prior_Categories": ", ".join(p_cats[:5]),
                "LTP": float(latest_ltp.iloc[-1]) if not latest_ltp.empty else 0.0,
            })

        c_left, c_right = st.columns(2, gap="medium")
        with c_left:
            st.markdown(f"#### 🔀 Cross-Category Confluence ({len(conf_rows)})")
            if not conf_rows:
                st.caption("No symbol repeated across multiple categories/tabs on this date.")
            else:
                conf_df = (
                    pd.DataFrame(conf_rows)
                    .sort_values(
                        by=["Sources_Count", "Categories_Count", "Total_Hits"],
                        ascending=[False, False, False],
                    )
                    .reset_index(drop=True)
                )
                st.dataframe(
                    conf_df,
                    column_config={
                        "Symbol": st.column_config.LinkColumn(
                            "Symbol",
                            display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*",
                        ),
                        "Categories_Count": st.column_config.NumberColumn("Cats", format="%d"),
                        "Sources_Count": st.column_config.NumberColumn("Tabs", format="%d"),
                        "Sources": st.column_config.TextColumn("Tabs Hit"),
                        "Categories": st.column_config.TextColumn("Categories"),
                        "Total_Hits": st.column_config.NumberColumn("Hits", format="%d"),
                        "LTP": st.column_config.NumberColumn("LTP", format="₹%.2f"),
                    },
                    hide_index=True,
                    use_container_width=True,
                    height=380,
                )

        with c_right:
            st.markdown(f"#### 🔁 Continuation from Previous Days ({len(cont_rows)})")
            if not cont_rows:
                st.caption("No symbols from today appeared on previous trading days.")
            else:
                cont_df = (
                    pd.DataFrame(cont_rows)
                    .sort_values(
                        by=["Prior_Days", "Last_Seen_Before"],
                        ascending=[False, False],
                    )
                    .reset_index(drop=True)
                )
                st.dataframe(
                    cont_df,
                    column_config={
                        "Symbol": st.column_config.LinkColumn(
                            "Symbol",
                            display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*",
                        ),
                        "Continuation": st.column_config.TextColumn("Status"),
                        "Prior_Days": st.column_config.NumberColumn("Prior Days", format="%d"),
                        "Last_Seen_Before": st.column_config.TextColumn("Last Seen"),
                        "Today_Categories": st.column_config.TextColumn("Today's Categories"),
                        "Prior_Categories": st.column_config.TextColumn("Prior Categories"),
                        "LTP": st.column_config.NumberColumn("LTP", format="₹%.2f"),
                    },
                    hide_index=True,
                    use_container_width=True,
                    height=380,
                )

        # Breakdown by tab & category for selected date
        st.markdown("#### 📊 Breakdown by Tab & Category")
        breakdown_df = (
            day_unified.groupby(["Source", "Category"], as_index=False)
            .agg(
                Alerts=("Symbol", "count"),
                Unique_Symbols=("Symbol", "nunique"),
            )
            .sort_values(by=["Source", "Unique_Symbols"], ascending=[True, False])
        )
        st.dataframe(
            breakdown_df,
            column_config={
                "Source": st.column_config.TextColumn("Tab / Source"),
                "Category": st.column_config.TextColumn("Category / Strategy"),
                "Alerts": st.column_config.NumberColumn("Alerts", format="%d"),
                "Unique_Symbols": st.column_config.NumberColumn("Unique Stocks", format="%d"),
            },
            hide_index=True,
            use_container_width=True,
            height=280,
        )

# ==============================================================================
# TAB 2: SIGNALS (WITH LHS CONTROLS MOVED TO TOP)
# ==============================================================================
with tab_signals:
    with st.container(border=True):
        st.markdown("### 🔍 Signal Filters")
        if not df_all.empty:
            fc1, fc2, fc3, fc4 = st.columns([1.4, 1.4, 1.4, 1.0])
            with fc1:
                date_period = st.selectbox(
                    "Date Period",
                    options=["Latest Session", "All Dates", "Custom Date"],
                    index=0,
                    key="sig_top_date_period",
                )
            unique_dates = sorted(
                df_all["Date"].replace("", pd.NA).dropna().unique(), reverse=True
            )
            active_date_label = unique_dates[0] if unique_dates else ""

            if date_period == "Latest Session" and unique_dates:
                selected_dates = [unique_dates[0]]
            elif date_period == "Custom Date" and unique_dates:
                parsed_valid_dates = sorted(
                    {
                        pd.to_datetime(d, errors="coerce").date()
                        for d in unique_dates
                        if pd.notna(pd.to_datetime(d, errors="coerce"))
                    }
                )
                min_d = parsed_valid_dates[0] if parsed_valid_dates else today_date_obj
                max_d = parsed_valid_dates[-1] if parsed_valid_dates else today_date_obj
                default_from = max(min_d, max_d - timedelta(days=7))
                with fc2:
                    from_dt = st.date_input(
                        "From Date",
                        value=default_from,
                        min_value=min_d,
                        max_value=max_d,
                        key="sig_custom_from_date",
                    )
                with fc3:
                    to_dt = st.date_input(
                        "To Date",
                        value=max_d,
                        min_value=min_d,
                        max_value=max_d,
                        key="sig_custom_to_date",
                    )
                start_bound, end_bound = (to_dt, from_dt) if from_dt > to_dt else (from_dt, to_dt)
                selected_dates = [
                    d
                    for d in unique_dates
                    if pd.notna(pd.to_datetime(d, errors="coerce"))
                    and start_bound <= pd.to_datetime(d, errors="coerce").date() <= end_bound
                ]
                active_date_label = f"{start_bound.strftime('%Y-%m-%d')} to {end_bound.strftime('%Y-%m-%d')}"
            else:
                selected_dates = list(unique_dates)
                active_date_label = "All Dates"
                with fc2:
                    st.caption(f"Active Date: **{active_date_label}**")

            with fc4:
                st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
                if st.button("🔄 Refresh Data", use_container_width=True, key="btn_sig_refresh"):
                    st.cache_data.clear()
                    st.session_state.watchlist = load_watchlist_synced()
                    st.session_state.notes = load_notes_synced()
                    st.rerun()

            if date_period != "All Dates":
                st.caption(f"Active Date: **{active_date_label}**")

            sc_wl, sc_act, sc_r2 = st.columns([1.4, 1.4, 2.2])
            with sc_wl:
                watchlist_only = st.checkbox(
                    f"Show Watchlist Only ({len(st.session_state.watchlist)})",
                    value=False,
                    key="sig_top_wl_only",
                )
            with sc_act:
                readiness_options = ["Ready", "Wait"]
                saved_unchecked_acts = load_unchecked_prefs("off_acts", "unchecked_actions")
                act_c1, act_c2 = st.columns(2)
                for i_act, r_opt in enumerate(readiness_options):
                    w_key = f"chk_readiness_{r_opt}"
                    if w_key not in st.session_state:
                        st.session_state[w_key] = r_opt not in saved_unchecked_acts
                    with (act_c1 if i_act == 0 else act_c2):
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
            with sc_r2:
                min_r2 = st.slider(
                    "Min Smoothness (R²)",
                    min_value=0.0,
                    max_value=1.0,
                    value=0.0,
                    step=0.05,
                    key="sig_top_min_r2",
                )

            available_strats = [
                s
                for s in dict.fromkeys(ALL_STRATEGIES + sorted(df_all["Strategy"].unique()))
                if s not in REMOVED_STRATEGIES
            ]
            saved_unchecked_strats = load_unchecked_prefs(
                "off_strats", "unchecked_strategies"
            )
            strat_cols = st.columns(max(1, len(available_strats)))
            for idx_s, strat in enumerate(available_strats):
                w_key = f"chk_strat_{strat}"
                if w_key not in st.session_state:
                    st.session_state[w_key] = strat not in saved_unchecked_strats
                with strat_cols[idx_s]:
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
        else:
            st.info("No signals available.")
            selected_dates = []
            watchlist_only = False
            selected_strategies = []
            selected_readiness = []
            min_r2 = 0.0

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

    if df_view.empty:
        st.info("No signals match the active filters.")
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

        styled_table = style_signal_columns(table_df).format({
            "Vol": lambda v: _format_indian_number_str(str(int(round(_safe_float(v, 0.0))))),
            "1W_Vol": lambda v: _format_indian_number_str(str(int(round(_safe_float(v, 0.0))))),
        })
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
                "Vol": st.column_config.TextColumn("Vol"),
                "1W_Vol": st.column_config.TextColumn("1W Vol"),
                "Watchlist": st.column_config.CheckboxColumn("Watchlist"),
                "Note": st.column_config.CheckboxColumn("Note"),
            },
            disabled=disabled_cols,
            hide_index=True,
            use_container_width=True,
            height=580,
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

# ==============================================================================
# TAB 3: LIVE STREAM
# ==============================================================================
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

# ==============================================================================
# TAB 4: INSTITUTIONAL SWING (FROM GOOGLE SHEET TAB "Sector_Quant")
# ==============================================================================
with tab_institutional:
    st.markdown("### 🏛️ Institutional Swing (Sector_Quant)")

    if inst_sheet_err:
        st.warning(inst_sheet_err)
    elif df_inst_all.empty:
        st.info(f"No records found in the '{SECTOR_QUANT_TAB_NAME}' worksheet.")
    else:
        inst_c1, inst_c2, inst_c3, inst_c4 = st.columns([1.4, 1.4, 2.2, 1.0])
        with inst_c1:
            inst_from_dt = st.date_input(
                "From Date",
                value=today_date_obj,
                key="inst_swing_from_date",
            )
        with inst_c2:
            inst_to_dt = st.date_input(
                "To Date",
                value=today_date_obj,
                key="inst_swing_to_date",
            )
        with inst_c3:
            if "Tier" in df_inst_all.columns:
                inst_tiers = sorted(
                    df_inst_all["Tier"].astype(str).replace("", pd.NA).dropna().unique().tolist()
                )
                selected_inst_tiers = st.multiselect(
                    "Filter by Tier",
                    options=inst_tiers,
                    default=inst_tiers,
                    key="inst_swing_tier_filter",
                )
            else:
                selected_inst_tiers = []
        with inst_c4:
            st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
            if st.button(
                "🔄 Sync Sector_Quant",
                use_container_width=True,
                key="btn_refresh_inst_swing",
            ):
                _fetch_sector_quant_df.clear()
                st.rerun()

        start_i, end_i = (inst_to_dt, inst_from_dt) if inst_from_dt > inst_to_dt else (inst_from_dt, inst_to_dt)
        df_inst_view = df_inst_all.copy()
        df_inst_view["_dt_obj"] = pd.to_datetime(df_inst_view["Date"], errors="coerce").dt.date
        df_inst_view = df_inst_view[
            df_inst_view["_dt_obj"].isna()
            | ((df_inst_view["_dt_obj"] >= start_i) & (df_inst_view["_dt_obj"] <= end_i))
        ].drop(columns=["_dt_obj"])

        if "Tier" in df_inst_view.columns and selected_inst_tiers:
            df_inst_view = df_inst_view[df_inst_view["Tier"].astype(str).isin(selected_inst_tiers)]

        im1, im2, im3 = st.columns(3)
        im1.metric("Stocks Shown", len(df_inst_view))
        im2.metric(
            "Unique Symbols",
            int(df_inst_view["_Clean_Symbol"].nunique()) if not df_inst_view.empty else 0,
        )
        im3.metric("Date Window", f"{start_i.strftime('%Y-%m-%d')} → {end_i.strftime('%Y-%m-%d')}")

        if df_inst_view.empty:
            st.info(
                f"No Institutional Swing rows found between **{start_i.strftime('%Y-%m-%d')}** and **{end_i.strftime('%Y-%m-%d')}**. Adjust the From / To date filters above."
            )
        else:
            lead_inst = [c for c in ["Date", "Tier", "Symbol"] if c in df_inst_view.columns]
            tail_inst = [
                c
                for c in df_inst_view.columns
                if c not in lead_inst and c != "_Clean_Symbol"
            ]
            display_inst_df = df_inst_view[lead_inst + tail_inst].copy()
            clean_inst_syms = df_inst_view["_Clean_Symbol"].tolist()

            display_inst_df["Watchlist"] = [
                s in st.session_state.watchlist for s in clean_inst_syms
            ]
            display_inst_df["Note"] = [
                bool(str(st.session_state.notes.get(s, "")).strip())
                for s in clean_inst_syms
            ]

            inst_col_config = {
                "Symbol": st.column_config.LinkColumn(
                    "Symbol",
                    display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*",
                ),
                "Watchlist": st.column_config.CheckboxColumn("Watchlist"),
                "Note": st.column_config.CheckboxColumn("Note"),
            }
            for col in display_inst_df.columns:
                cl = col.lower()
                if col in {"Symbol", "Watchlist", "Note", "Date", "Tier"}:
                    continue
                elif "mcap" in cl or "market cap" in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(
                        col, format="₹%,.0f Cr"
                    )
                elif any(k in cl for k in ["ltp", "sl", "tgt", "target", "entry", "price", "close"]):
                    if "pct" not in cl and "%" not in cl:
                        inst_col_config[col] = st.column_config.NumberColumn(
                            col, format="₹%.2f"
                        )
                elif "pct" in cl or "dist" in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(
                        col, format="%.2f%%"
                    )
                elif "rsi" in cl or "score" in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(
                        col, format="%.1f"
                    )
                elif "qty" in cl:
                    inst_col_config[col] = st.column_config.NumberColumn(
                        col, format="%d"
                    )

            inst_disabled_cols = [
                c for c in display_inst_df.columns if c not in {"Watchlist", "Note"}
            ]
            edited_inst_df = st.data_editor(
                display_inst_df,
                column_config=inst_col_config,
                disabled=inst_disabled_cols,
                hide_index=True,
                use_container_width=True,
                height=560,
                key="inst_swing_data_editor",
            )

            updated_inst_wl = list(st.session_state.watchlist)
            inst_wl_changed = False
            for _, irow in edited_inst_df.iterrows():
                sym = _extract_symbol_from_link(irow.get("Symbol", ""))
                if not sym:
                    continue
                checked_wl = bool(irow.get("Watchlist", False))
                if checked_wl and sym not in updated_inst_wl:
                    updated_inst_wl.append(sym)
                    inst_wl_changed = True
                elif not checked_wl and sym in updated_inst_wl:
                    updated_inst_wl.remove(sym)
                    inst_wl_changed = True

            if inst_wl_changed:
                st.session_state.watchlist = updated_inst_wl
                save_watchlist_synced(st.session_state.watchlist)
                st.rerun()

# ==============================================================================
# TAB 5: WATCHLIST
# ==============================================================================
with tab_watchlist:
    st.markdown("### ⭐ Shortlisted Watchlist")

    if not st.session_state.watchlist:
        st.info(
            "Your watchlist is empty. Check Watchlist in Signals, Live Stream, or Institutional Swing to shortlist symbols."
        )
    else:
        unique_wl_syms = list(dict.fromkeys(st.session_state.watchlist))
        wl_set = set(unique_wl_syms)

        sig_by_sym: dict[str, pd.DataFrame] = {}
        if not df_all.empty and "Symbol" in df_all.columns:
            sig_wl = df_all[df_all["Symbol"].isin(wl_set)].sort_values(
                by=["Date", "Time"], ascending=[False, False]
            )
            for s_key, grp in sig_wl.groupby("Symbol", sort=False):
                sig_by_sym[str(s_key)] = grp

        live_by_sym: dict[str, pd.DataFrame] = {}
        if not df_live_all.empty and "Symbol" in df_live_all.columns:
            live_tmp = df_live_all.copy()
            live_tmp["_clean_sym"] = live_tmp["Symbol"].apply(
                _extract_symbol_from_link
            )
            live_wl = live_tmp[live_tmp["_clean_sym"].isin(wl_set)]
            for s_key, grp in live_wl.groupby("_clean_sym", sort=False):
                live_by_sym[str(s_key)] = grp.drop(columns=["_clean_sym"])

        for wl_idx, sym in enumerate(unique_wl_syms):
            sig_matches = sig_by_sym.get(sym, pd.DataFrame())
            live_matches = live_by_sym.get(sym, pd.DataFrame())

            cat_counts: dict[str, int] = {}
            total_occurrences = 0

            if not sig_matches.empty:
                for _, mr in sig_matches.iterrows():
                    s_name = (
                        str(mr.get("Strategy", "")).strip() or "Uncategorized"
                    )
                    cat_counts[s_name] = cat_counts.get(s_name, 0) + 1
                    total_occurrences += 1

            if not live_matches.empty:
                for _, lr in live_matches.iterrows():
                    c_name = (
                        str(lr.get("Category", "")).strip() or "Uncategorized"
                    )
                    live_cat = f"Live: {c_name}"
                    cat_counts[live_cat] = cat_counts.get(live_cat, 0) + 1
                    total_occurrences += 1

            has_existing_note = bool(str(st.session_state.notes.get(sym, "")).strip())

            with st.container(border=True):
                c_left, c_right = st.columns([4.4, 1.6])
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

                    if cat_counts:
                        cat_summary_str = " · ".join(
                            f"{c_lbl} ({cnt})" for c_lbl, cnt in cat_counts.items()
                        )
                        st.caption(
                            f"**Included in ({total_occurrences}):** {cat_summary_str}"
                        )

                    if has_existing_note and st.session_state.wl_editing_note_for != sym:
                        first_line = str(st.session_state.notes.get(sym, "")).splitlines()[0]
                        st.caption(f"📝 **Note:** {first_line[:110]}")

                with c_right:
                    b_note_col, b_del_col = st.columns(2, gap="small")
                    with b_note_col:
                        note_btn_label = "📝 Edit Note" if has_existing_note else "📝 Add Note"
                        if st.button(
                            note_btn_label,
                            key=f"wl_add_note_{wl_idx}_{sym}",
                            use_container_width=True,
                        ):
                            st.session_state.wl_editing_note_for = (
                                None if st.session_state.wl_editing_note_for == sym else sym
                            )
                    with b_del_col:
                        if st.button(
                            "🗑️ Delete",
                            key=f"wl_delete_card_{wl_idx}_{sym}",
                            use_container_width=True,
                        ):
                            if sym in st.session_state.watchlist:
                                st.session_state.watchlist.remove(sym)
                                save_watchlist_synced(st.session_state.watchlist)
                                if st.session_state.wl_editing_note_for == sym:
                                    st.session_state.wl_editing_note_for = None
                                st.rerun()

                if st.session_state.wl_editing_note_for == sym:
                    existing_txt = st.session_state.notes.get(sym, "")
                    wl_note_draft = st.text_area(
                        f"Note for {sym}",
                        value=existing_txt,
                        height=140,
                        placeholder="Enter trade plan, entry trigger, SL, target, or thesis...",
                        label_visibility="collapsed",
                        key=f"wl_note_textarea_{wl_idx}_{sym}",
                    )
                    n_save, n_clear, n_cancel = st.columns([1, 1, 1])
                    if n_save.button(
                        "Save Note",
                        type="primary",
                        key=f"wl_save_note_{wl_idx}_{sym}",
                        use_container_width=True,
                    ):
                        if wl_note_draft.strip():
                            st.session_state.notes[sym] = wl_note_draft.strip()
                        else:
                            st.session_state.notes.pop(sym, None)
                        save_notes_synced(st.session_state.notes)
                        st.session_state.wl_editing_note_for = None
                        st.rerun()
                    if n_clear.button(
                        "Clear Note",
                        key=f"wl_clear_note_{wl_idx}_{sym}",
                        use_container_width=True,
                    ):
                        st.session_state.notes.pop(sym, None)
                        save_notes_synced(st.session_state.notes)
                        st.session_state.wl_editing_note_for = None
                        st.rerun()
                    if n_cancel.button(
                        "Close",
                        key=f"wl_close_note_{wl_idx}_{sym}",
                        use_container_width=True,
                    ):
                        st.session_state.wl_editing_note_for = None
                        st.rerun()

# ==============================================================================
# TAB 6: NOTES
# ==============================================================================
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
