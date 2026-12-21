from datetime import datetime, timedelta
import html
import json
import math
import os
import re
import urllib.parse
import urllib.request
import warnings
import email.utils
import xml.etree.ElementTree as ET

try:
    import yfinance as yf
except Exception:
    yf = None
import gspread
import pandas as pd
import streamlit as st

warnings.filterwarnings("ignore", category=FutureWarning)

st.set_page_config(
    page_title="Market Signals Hub",
    page_icon="\U0001f4ca",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      header[data-testid="stHeader"] {
        display: none !important;
        height: 0 !important;
      }
      div[data-testid="stToolbar"] {
        display: none !important;
      }
      .block-container {
        padding-top: 0.3rem !important;
        padding-bottom: 0.4rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
        max-width: 100% !important;
      }
      div[data-testid="stVerticalBlock"] > div {
        gap: 0.22rem !important;
      }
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
        margin: 0 !important;
        padding: 0 !important;
      }
      h2 {
        margin-top: 0 !important;
        margin-bottom: 0.1rem !important;
        padding-top: 0 !important;
        font-size: 1.35rem !important;
        line-height: 1.2 !important;
      }
      h3 {
        margin-top: 0.1rem !important;
        margin-bottom: 0.1rem !important;
        font-size: 0.98rem !important;
      }
      h4 {
        margin-top: 0.15rem !important;
        margin-bottom: 0.1rem !important;
      }
      .stTabs [data-baseweb="tab-list"] {
        gap: 0.6rem !important;
        margin-top: 0 !important;
        margin-bottom: 0.15rem !important;
      }
      .stTabs [data-baseweb="tab"] {
        padding-top: 0.2rem !important;
        padding-bottom: 0.2rem !important;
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
        gap: 0.18rem !important;
      }
      div[role="tabpanel"] button[data-testid="stBaseButton-secondary"],
      div[role="tabpanel"] button[data-testid="stBaseButton-primary"],
      div[role="tabpanel"] .stButton > button {
        min-height: 1.85rem !important;
        height: 1.85rem !important;
        padding: 0.1rem 0.45rem !important;
        font-size: 0.8rem !important;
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
      .sig-compact-row div[data-testid="stCheckbox"] {
        margin-bottom: 0 !important;
        padding-top: 0.25rem;
      }
      .sig-compact-row div[data-testid="stSlider"] {
        padding-top: 0 !important;
      }
      .sig-compact-row label p {
        font-size: 0.82rem !important;
        white-space: nowrap;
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
        font-size: 0.9rem;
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
      /* Zero-Scroll Single-Viewport Dashboard Command Center */
      .hnr-kpi-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
        color: #f8fafc;
        border-radius: 7px;
        padding: 0.24rem 0.65rem;
        margin-bottom: 0.2rem;
        font-size: 0.84rem;
        box-shadow: 0 1px 3px rgba(15,23,42,0.12);
      }
      .hnr-kpi-group {
        display: flex;
        align-items: center;
        gap: 0.8rem;
        flex-wrap: wrap;
      }
      .hnr-kpi-item {
        display: inline-flex;
        align-items: center;
        gap: 0.28rem;
      }
      .hnr-kpi-num {
        font-weight: 800;
        color: #38bdf8;
        font-size: 0.94rem;
      }
      .hnr-kpi-gold {
        font-weight: 800;
        color: #facc15;
        font-size: 0.94rem;
      }
      .hnr-kpi-green {
        font-weight: 800;
        color: #4ade80;
        font-size: 0.94rem;
      }
      .hnr-kpi-red {
        font-weight: 800;
        color: #f87171;
        font-size: 0.94rem;
      }
      .hnr-panel-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 8px;
        padding: 0.28rem 0.46rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
      }
      .hnr-panel-hdr {
        font-size: 0.92rem;
        font-weight: 700;
        color: #0f172a;
        padding-bottom: 0.16rem;
        margin-bottom: 0.16rem;
        border-bottom: 1.5px solid #e2e8f0;
        display: flex;
        align-items: center;
        justify-content: space-between;
      }
      .hnr-panel-sub {
        font-size: 0.76rem;
        font-weight: 600;
        color: #475569;
      }
      .hnr-rank-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.84rem;
      }
      .hnr-rank-table th {
        text-align: left;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.02em;
        color: #475569;
        background: #f8fafc;
        padding: 0.16rem 0.32rem;
        border-bottom: 1px solid #cbd5e1;
        white-space: nowrap;
      }
      .hnr-rank-table td {
        padding: 0.16rem 0.32rem;
        border-bottom: 1px solid #f1f5f9;
        vertical-align: middle;
        line-height: 1.18;
      }
      .hnr-rank-table tr:last-child td {
        border-bottom: none;
      }
      .hnr-rank-badge {
        display: inline-block;
        font-weight: 800;
        font-size: 0.76rem;
        padding: 0.04rem 0.28rem;
        border-radius: 4px;
        white-space: nowrap;
      }
      .hnr-t1-badge {
        background: #dcfce7;
        color: #166534;
        border: 1px solid #86efac;
      }
      .hnr-t2-badge {
        background: #e0f2fe;
        color: #075985;
        border: 1px solid #7dd3fc;
      }
      .hnr-t3-badge {
        background: #fef3c7;
        color: #92400e;
        border: 1px solid #fde68a;
      }
      .hnr-conf-pill {
        display: inline-block;
        font-weight: 700;
        font-size: 0.78rem;
        color: #0f172a;
        background: #f1f5f9;
        padding: 0.03rem 0.28rem;
        border-radius: 4px;
        white-space: nowrap;
      }
      .hnr-stock-chip {
        display: inline-flex;
        align-items: center;
        gap: 0.22rem;
        padding: 0.03rem 0.22rem 0.03rem 0.3rem;
        margin: 0.03rem 0.12rem 0.03rem 0;
        border-radius: 4px;
        background: #f0f9ff;
        border: 1px solid #bae6fd;
        color: #0369a1;
        font-weight: 700;
        font-size: 0.81rem;
        white-space: nowrap;
        transition: all 0.1s ease-in-out;
      }
      .hnr-stock-chip-link {
        color: inherit !important;
        text-decoration: none !important;
      }
      .hnr-stock-chip:hover {
        background: #0284c7;
        color: #ffffff;
        border-color: #0369a1;
      }
      .hnr-stock-chip-conf {
        background: #fef9c3;
        border: 1.5px solid #eab308;
        color: #854d0e;
      }
      .hnr-stock-chip-conf:hover {
        background: #ca8a04;
        color: #ffffff;
        border-color: #a16207;
      }
      .hnr-stock-chip-wl {
        box-shadow: inset 0 0 0 1px #16a34a;
      }
      .hnr-wl-round-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 14px;
        height: 14px;
        border-radius: 9999px;
        border: 1.5px solid #0284c7;
        background: #ffffff;
        color: #0284c7 !important;
        text-decoration: none !important;
        font-size: 0.6rem;
        line-height: 1;
        cursor: pointer;
        padding: 0;
        flex-shrink: 0;
      }
      .hnr-wl-round-btn.is-checked {
        background: #16a34a;
        border-color: #15803d;
        color: #ffffff !important;
      }
      .hnr-stock-chip-conf .hnr-wl-round-btn {
        border-color: #a16207;
        color: #854d0e !important;
      }
      .hnr-stock-chip-conf .hnr-wl-round-btn.is-checked {
        background: #16a34a;
        border-color: #15803d;
        color: #ffffff !important;
      }
      .hnr-mini-tag {
        display: inline-block;
        padding: 0.02rem 0.24rem;
        margin: 0.03rem 0.08rem 0.03rem 0;
        border-radius: 3px;
        font-size: 0.74rem;
        font-weight: 600;
        background: #f1f5f9;
        color: #334155;
        border: 1px solid #e2e8f0;
        white-space: nowrap;
      }
      .hnr-mini-tag-t1 {
        background: #dcfce7;
        color: #166534;
        border-color: #86efac;
      }
      .hnr-mini-tag-t2 {
        background: #e0f2fe;
        color: #075985;
        border-color: #7dd3fc;
      }
      .hnr-mini-tag-t3 {
        background: #fef3c7;
        color: #92400e;
        border-color: #fde68a;
      }
      .hnr-relay-flow {
        font-size: 0.78rem;
        font-weight: 600;
        color: #0f172a;
      }
      .hnr-relay-arrow {
        color: #0284c7;
        font-weight: 800;
        padding: 0 0.15rem;
      }
      .hnr-scroll-box {
        max-height: 265px;
        overflow-y: auto;
        padding-right: 2px;
      }
      /* Compact 2-Column Watchlist Command Grid */
      .wl-cmd-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 4px solid #0284c7;
        border-radius: 7px;
        padding: 0.28rem 0.44rem 0.24rem 0.44rem;
        margin-bottom: 0.22rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
      }
      .wl-cmd-card-gold {
        border-color: #fde047;
        border-left: 4px solid #eab308;
        background: linear-gradient(180deg, #fefce8 0%, #ffffff 34%);
        box-shadow: 0 1px 4px rgba(234, 179, 8, 0.18);
      }
      .wl-cmd-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.3rem;
        flex-wrap: wrap;
        margin-bottom: 0.14rem;
      }
      .wl-sym-link {
        font-size: 0.98rem;
        font-weight: 800;
        color: #0369a1 !important;
        text-decoration: none !important;
      }
      .wl-sym-link:hover {
        text-decoration: underline !important;
      }
      .wl-gold-badge {
        display: inline-block;
        background: #fef08a;
        color: #854d0e;
        border: 1px solid #eab308;
        border-radius: 4px;
        padding: 0.02rem 0.28rem;
        font-size: 0.72rem;
        font-weight: 800;
        white-space: nowrap;
      }
      .wl-hdr-actions {
        display: inline-flex;
        align-items: center;
        gap: 0.24rem;
        margin: 0 auto;
      }
      .wl-hdr-btn {
        display: inline-flex;
        align-items: center;
        gap: 0.16rem;
        padding: 0.03rem 0.36rem;
        border-radius: 4px;
        font-size: 0.72rem;
        font-weight: 700;
        line-height: 1.2;
        text-decoration: none !important;
        white-space: nowrap;
        cursor: pointer;
        transition: all 0.1s ease-in-out;
      }
      .wl-hdr-btn-note {
        background: #f0f9ff;
        color: #0369a1 !important;
        border: 1px solid #bae6fd;
      }
      .wl-hdr-btn-note:hover,
      .wl-hdr-btn-note.is-active {
        background: #0284c7;
        color: #ffffff !important;
        border-color: #0369a1;
      }
      .wl-hdr-btn-del {
        background: #fff1f2;
        color: #be123c !important;
        border: 1px solid #fecdd3;
      }
      .wl-hdr-btn-del:hover {
        background: #e11d48;
        color: #ffffff !important;
        border-color: #be123c;
      }
      .wl-meta-pills {
        display: inline-flex;
        align-items: center;
        gap: 0.28rem;
        font-size: 0.76rem;
        color: #475569;
        font-weight: 600;
      }
      .wl-price-strip {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.28rem;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 5px;
        padding: 0.14rem 0.38rem;
        margin-bottom: 0.16rem;
        font-size: 0.82rem;
        color: #0f172a;
        font-variant-numeric: tabular-nums;
      }
      .wl-delta-pill {
        display: inline-block;
        font-weight: 800;
        font-size: 0.77rem;
        padding: 0.02rem 0.32rem;
        border-radius: 9999px;
        white-space: nowrap;
      }
      .wl-delta-pos {
        background: #dcfce7;
        color: #166534;
        border: 1px solid #86efac;
      }
      .wl-delta-neg {
        background: #fee2e2;
        color: #991b1b;
        border: 1px solid #fca5a5;
      }
      .wl-delta-flat {
        background: #f1f5f9;
        color: #475569;
        border: 1px solid #cbd5e1;
      }
      .wl-sizing-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.8rem;
        font-variant-numeric: tabular-nums;
      }
      .wl-sizing-table th {
        text-align: right;
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.015em;
        color: #475569;
        background: #f1f5f9;
        padding: 0.12rem 0.22rem;
        border-bottom: 1px solid #cbd5e1;
        white-space: nowrap;
      }
      .wl-sizing-table th:first-child,
      .wl-sizing-table td:first-child {
        text-align: left;
      }
      .wl-sizing-table td {
        text-align: right;
        padding: 0.12rem 0.22rem;
        border-bottom: 1px solid #f1f5f9;
        color: #0f172a;
        line-height: 1.2;
        white-space: nowrap;
      }
      .wl-sizing-table tr:last-child td {
        border-bottom: none;
      }
      .wl-sl-txt {
        color: #b91c1c;
        font-weight: 700;
      }
      .wl-tgt-txt {
        color: #15803d;
        font-weight: 700;
      }
      .wl-qty-txt {
        color: #0369a1;
        font-weight: 800;
      }
      .wl-note-preview {
        margin-top: 0.12rem;
        font-size: 0.76rem;
        color: #334155;
        background: #f0f9ff;
        border-left: 2.5px solid #0284c7;
        padding: 0.08rem 0.32rem;
        border-radius: 0 4px 4px 0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      /* Deep Dive Institutional Execution & Sentiment Cards */
      .dd-card {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-top: 4px solid #0284c7;
        border-radius: 8px;
        padding: 0.55rem 0.7rem;
        margin-bottom: 0.55rem;
        box-shadow: 0 2px 5px rgba(15, 23, 42, 0.06);
      }
      .dd-card-aplus {
        border-top: 4px solid #16a34a;
        background: linear-gradient(180deg, #f0fdf4 0%, #ffffff 18%);
      }
      .dd-card-warn {
        border-top: 4px solid #d97706;
        background: linear-gradient(180deg, #fffbeb 0%, #ffffff 18%);
      }
      .dd-hdr {
        display: flex;
        align-items: center;
        justify-content: space-between;
        border-bottom: 1.5px solid #e2e8f0;
        padding-bottom: 0.3rem;
        margin-bottom: 0.38rem;
        gap: 0.4rem;
      }
      .dd-sym {
        font-size: 1.2rem;
        font-weight: 800;
        color: #0369a1 !important;
        text-decoration: none !important;
      }
      .dd-score-pill {
        font-size: 0.94rem;
        font-weight: 800;
        padding: 0.14rem 0.55rem;
        border-radius: 9999px;
        white-space: nowrap;
      }
      .dd-score-hi { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
      .dd-score-md { background: #e0f2fe; color: #075985; border: 1px solid #7dd3fc; }
      .dd-score-lo { background: #fef3c7; color: #92400e; border: 1px solid #fde68a; }
      .dd-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.36rem;
        margin-bottom: 0.42rem;
      }
      .dd-metric-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 0.34rem 0.46rem;
      }
      .dd-m-lbl {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        color: #64748b;
        letter-spacing: 0.02em;
      }
      .dd-m-val {
        font-size: 0.96rem;
        font-weight: 800;
        color: #0f172a;
        margin-top: 0.08rem;
        font-variant-numeric: tabular-nums;
      }
      .dd-m-sub {
        font-size: 0.82rem;
        color: #475569;
        margin-top: 0.05rem;
      }
      .dd-badge {
        display: inline-block;
        padding: 0.06rem 0.38rem;
        border-radius: 4px;
        font-size: 0.8rem;
        font-weight: 700;
        margin-right: 0.24rem;
        margin-bottom: 0.16rem;
        white-space: nowrap;
      }
      .dd-b-green { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
      .dd-b-amber { background: #fef3c7; color: #92400e; border: 1px solid #fde68a; }
      .dd-b-red { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
      .dd-b-blue { background: #e0f2fe; color: #075985; border: 1px solid #7dd3fc; }
      .dd-b-slate { background: #f1f5f9; color: #334155; border: 1px solid #cbd5e1; }
      .dd-idx-pill {
        display: inline-block;
        padding: 0.04rem 0.34rem;
        border-radius: 4px;
        font-size: 0.76rem;
        font-weight: 700;
        background: #ede9fe;
        color: #5b21b6;
        border: 1px solid #c4b5fd;
        margin-left: 0.26rem;
        vertical-align: middle;
      }
      .dd-sec-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 0.36rem 0.5rem;
        margin-bottom: 0.36rem;
        font-size: 0.86rem;
      }
      .dd-sec-title {
        font-size: 0.8rem;
        font-weight: 800;
        text-transform: uppercase;
        color: #334155;
        margin-bottom: 0.2rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.25rem;
      }
      .dd-fund-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.3rem 0.55rem;
        padding-top: 0.14rem;
        font-size: 0.84rem;
        font-weight: 700;
        color: #0f172a;
        font-variant-numeric: tabular-nums;
      }
      .dd-fund-item {
        display: inline-flex;
        align-items: center;
        gap: 0.22rem;
        white-space: nowrap;
      }
      .dd-dot {
        display: inline-block;
        width: 9px;
        height: 9px;
        border-radius: 9999px;
        flex-shrink: 0;
      }
      .dd-dot-green { background: #16a34a; }
      .dd-dot-orange { background: #f97316; }
      .dd-dot-red { background: #dc2626; }
      .dd-post-item {
        font-size: 0.84rem;
        color: #1e293b;
        padding: 0.14rem 0;
        border-bottom: 1px dashed #e2e8f0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .dd-post-item:last-child { border-bottom: none; }
      .dd-post-link {
        color: #0369a1 !important;
        text-decoration: none !important;
        font-weight: 600;
      }
      .dd-post-link:hover { text-decoration: underline !important; }
      .dd-verdict-bar {
        background: #0f172a;
        color: #f8fafc;
        border-radius: 6px;
        padding: 0.34rem 0.55rem;
        font-size: 0.88rem;
        font-weight: 700;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.4rem;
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
            .str.replace("\u20b9", "", regex=False)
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
            .str.replace("\u20b9", "", regex=False)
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


# Definitive Power Ranking of All 9 Institutional Screeners (Ranked by Live-Trade Edge)
DEFINITIVE_POWER_RANKING = [
    {
        "rank": 1,
        "tier": "Tier 1",
        "tier_cls": "hnr-t1-badge",
        "tag_cls": "hnr-mini-tag-t1",
        "confidence": 94,
        "name": "Sub-Zero MACD Velocity",
        "short_label": "#1 MACD (94%)",
        "compact_label": "#1 MACD",
        "script": "HNR_MACD_ZeroCross_Pullback.py (v3.1.3)",
        "stage": 2,
        "stage_name": "Stage 2: Momentum Ignition",
    },
    {
        "rank": 2,
        "tier": "Tier 1",
        "tier_cls": "hnr-t1-badge",
        "tag_cls": "hnr-mini-tag-t1",
        "confidence": 93,
        "name": "Institutional Swing (1D+1H)",
        "short_label": "#2 Inst Swing (93%)",
        "compact_label": "#2 Inst Swing",
        "script": "institutional_swing_engine.py (v2.9.4)",
        "stage": 2,
        "stage_name": "Stage 2: MTF EMA Pullback",
    },
    {
        "rank": 3,
        "tier": "Tier 1",
        "tier_cls": "hnr-t1-badge",
        "tag_cls": "hnr-mini-tag-t1",
        "confidence": 92,
        "name": "VCP Contraction",
        "short_label": "#3 VCP (92%)",
        "compact_label": "#3 VCP",
        "script": "HNR_VCP_2.py (v3.0.8)",
        "stage": 3,
        "stage_name": "Stage 3: Volatility Coil",
    },
    {
        "rank": 4,
        "tier": "Tier 1",
        "tier_cls": "hnr-t1-badge",
        "tag_cls": "hnr-mini-tag-t1",
        "confidence": 90,
        "name": "EMA20 Pullback Reversal",
        "short_label": "#4 EMA20 (90%)",
        "compact_label": "#4 EMA20",
        "script": "HNR_EMA20_Pullback_Reversal_2.py (v3.0.9)",
        "stage": 2,
        "stage_name": "Stage 2: 20-EMA Bounce",
    },
    {
        "rank": 5,
        "tier": "Tier 2",
        "tier_cls": "hnr-t2-badge",
        "tag_cls": "hnr-mini-tag-t2",
        "confidence": 88,
        "name": "VDU 50-DMA Coil",
        "short_label": "#5 VDU Coil (88%)",
        "compact_label": "#5 VDU Coil",
        "script": "HNR_Volume_Dryup.py (v3.1.1)",
        "stage": 3,
        "stage_name": "Stage 3: Seller Dry-Up",
    },
    {
        "rank": 6,
        "tier": "Tier 2",
        "tier_cls": "hnr-t2-badge",
        "tag_cls": "hnr-mini-tag-t2",
        "confidence": 86,
        "name": "AVWAP / Liquidity Sweep",
        "short_label": "#6 AVWAP (86%)",
        "compact_label": "#6 AVWAP",
        "script": "HNR_VWAP_Liquidity_2.py (v3.0.8)",
        "stage": 1,
        "stage_name": "Stage 1: Stop-Hunt / AVWAP",
    },
    {
        "rank": 7,
        "tier": "Tier 2",
        "tier_cls": "hnr-t2-badge",
        "tag_cls": "hnr-mini-tag-t2",
        "confidence": 84,
        "name": "20D Pivot Volume Breakout",
        "short_label": "#7 20DMA BO (84%)",
        "compact_label": "#7 20DMA BO",
        "script": "HNR_20D_Pivot_Volume_Breakout.py (v3.1.8)",
        "stage": 4,
        "stage_name": "Stage 4: Pivot Expansion",
    },
    {
        "rank": 8,
        "tier": "Tier 3",
        "tier_cls": "hnr-t3-badge",
        "tag_cls": "hnr-mini-tag-t3",
        "confidence": 82,
        "name": "MTF RSI Low Hook-Up",
        "short_label": "#8 RSI Low (82%)",
        "compact_label": "#8 RSI Low",
        "script": "HNR_RSI_Low_Screener.py (v3.1.3)",
        "stage": 1,
        "stage_name": "Stage 1: Oversold Hook-Up",
    },
    {
        "rank": 9,
        "tier": "Tier 3",
        "tier_cls": "hnr-t3-badge",
        "tag_cls": "hnr-mini-tag-t3",
        "confidence": 79,
        "name": "Structural Swing Low",
        "short_label": "#9 Swing Low (79%)",
        "compact_label": "#9 Swing Low",
        "script": "hnr_swing_low_scanner_2.py (v3.0.6)",
        "stage": 1,
        "stage_name": "Stage 1: Support Pivot",
    },
]

RANK_META_BY_NUM = {item["rank"]: item for item in DEFINITIVE_POWER_RANKING}


def _map_signal_to_power_rank(source: str, category: str) -> int | None:
    src = str(source or "").strip().lower()
    cat = str(category or "").strip().lower()

    if "institutional" in src or "sector_quant" in src or cat.startswith("institutional"):
        if "(t6)" in cat:
            return None
        return 2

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
        "symbols": {
            "tickers": tickers,
            "query": {"types": []},
        },
        "columns": [
            "close",
            "change",
            "RSI",
            "price_52_week_high",
            "EMA20",
            "ATR",
            "SMA20",
        ],
    }

    quotes: dict[str, dict] = {}
    try:
        req = urllib.request.Request(
            "https://scanner.tradingview.com/india/scan",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (compatible; MarketSignalsHub/1.0)",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))

        for row in body.get("data", []):
            tv_sym = str(row.get("s", "")).strip().upper()
            orig_sym = tv_to_orig.get(tv_sym, tv_sym.replace("NSE:", ""))
            vals = row.get("d", []) or []
            if len(vals) < 7:
                vals = list(vals) + [None] * (7 - len(vals))
            ltp = _safe_float(vals[0], 0.0)
            chg_pct = _safe_float(vals[1], 0.0)
            rsi_14 = _safe_float(vals[2], 0.0)
            high_52w = _safe_float(vals[3], 0.0)
            ema_20 = _safe_float(vals[4], 0.0)
            atr_14 = _safe_float(vals[5], 0.0)
            sma_20 = _safe_float(vals[6], 0.0)
            quotes[orig_sym] = {
                "ltp": round(ltp, 2),
                "change_pct": round(chg_pct, 2),
                "rsi": round(rsi_14, 1),
                "high_52w": round(high_52w, 2),
                "ema20": round(ema_20, 2),
                "atr": round(atr_14, 2),
                "sma20": round(sma_20, 2),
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
        live_q = live_quotes.get(sym, {})
        live_ltp = _safe_float(live_q.get("ltp", 0.0))

        # Populate primary screener from highest-ranked trigger if missing
        if not prim_scr:
            if not sym_events.empty:
                valid_ranks = sorted(
                    {int(r) for r in sym_events["Rank"].dropna().tolist()}
                )
                if valid_ranks:
                    prim_scr = RANK_META_BY_NUM[valid_ranks[0]]["compact_label"]
                else:
                    prim_scr = str(sym_events.iloc[0].get("Category", "")).strip() or "Manual"
            else:
                prim_scr = "Manual"
            meta_changed = True

        # Populate discovered date if missing
        if not disc_dt:
            if not sym_events.empty:
                valid_dates = sorted(
                    d for d in sym_events["Date"].dropna().unique().tolist() if str(d).strip()
                )
                disc_dt = valid_dates[0] if valid_dates else today_iso
            else:
                disc_dt = today_iso
            meta_changed = True

        # Populate discovered price if missing
        if disc_px <= 0:
            if not sym_events.empty:
                sorted_ev = sym_events.sort_values(by=["Date"], ascending=[True])
                px_candidates = [
                    _safe_float(v, 0.0) for v in sorted_ev["LTP"].tolist() if _safe_float(v, 0.0) > 0
                ]
                if px_candidates:
                    disc_px = round(px_candidates[0], 2)
            if disc_px <= 0 and live_ltp > 0:
                disc_px = round(live_ltp, 2)
            if disc_px > 0:
                meta_changed = True

        # Resolve latest LTP (live TV quote preferred, fallback to latest sheet LTP / discovered price)
        resolved_ltp = live_ltp
        if resolved_ltp <= 0 and not sym_events.empty:
            sorted_latest = sym_events.sort_values(by=["Date"], ascending=[False])
            px_latest = [
                _safe_float(v, 0.0) for v in sorted_latest["LTP"].tolist() if _safe_float(v, 0.0) > 0
            ]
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
    """
    Computes exact \u20b9500 Mandate position sizing for a specific screener:
      Net Price Risk = \u20b9450.00 + \u20b950.00 Buffer = Max \u20b9500.00 Loss
      Shares = floor(450.0 / (Entry - SL))
    """
    entry = float(entry_price or 0.0)
    if entry <= 0:
        return {
            "screener": screener_label,
            "entry": 0.0,
            "sl": 0.0,
            "risk_pct": 0.0,
            "target": 0.0,
            "shares": 0,
            "cap_req": 0.0,
            "max_loss": 0.0,
            "gain_2r": 0.0,
        }

    net_risk_budget = 450.0
    buffer_rs = 50.0

    # Anchor to sheet's structural SL if valid below current LTP; otherwise ATR-based / default
    if sheet_sl > 0 and sheet_sl < entry:
        raw_sl = sheet_sl
    elif atr_14 > 0:
        atr_mult = 1.0 if rank == 2 else 1.25
        raw_sl = entry - (atr_mult * atr_14)
    else:
        default_pct = 0.0125 if rank == 2 else 0.0200
        raw_sl = entry * (1.0 - default_pct)

    raw_risk_pct = (entry - raw_sl) / entry

    if rank == 2:
        # Rank #2 (Institutional Swing): [1.00%, 1.50%] stop distance and +2.40% target
        clamped_pct = min(max(raw_risk_pct, 0.0100), 0.0150)
        sl = round(entry * (1.0 - clamped_pct), 2)
        risk_per_share = max(entry - sl, 0.01)
        target = round(entry * 1.0240, 2)
    elif rank == 8:
        # Rank #8 (MTF RSI Low): [0.70%, 4.50%] structural stop and max(2R, 20-DMA magnet) target
        clamped_pct = min(max(raw_risk_pct, 0.0070), 0.0450)
        sl = round(entry * (1.0 - clamped_pct), 2)
        risk_per_share = max(entry - sl, 0.01)
        target_2r = entry + (2.0 * risk_per_share)
        magnet_20dma = sma_20 if sma_20 > entry else (ema_20 if ema_20 > entry else 0.0)
        target = round(max(target_2r, magnet_20dma), 2)
    else:
        # Ranks #1, #3-#7, #9: [0.70%, 4.50%] structural stop and 1:2.0 R:R (2R, min +2.40%) target
        clamped_pct = min(max(raw_risk_pct, 0.0070), 0.0450)
        sl = round(entry * (1.0 - clamped_pct), 2)
        risk_per_share = max(entry - sl, 0.01)
        target_2r = entry + (2.0 * risk_per_share)
        target = round(max(target_2r, entry * 1.0240), 2)

    risk_per_share = max(entry - sl, 0.01)
    shares = int(math.floor(net_risk_budget / risk_per_share))
    cap_req = shares * entry
    max_loss = (shares * risk_per_share + buffer_rs) if shares > 0 else 0.0
    gain_2r = shares * max(target - entry, 0.0)

    return {
        "screener": screener_label,
        "entry": round(entry, 2),
        "sl": sl,
        "risk_pct": round(((entry - sl) / entry) * 100.0, 2),
        "target": target,
        "shares": shares,
        "cap_req": round(cap_req, 2),
        "max_loss": round(max_loss, 2),
        "gain_2r": round(gain_2r, 2),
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
    cls_str = " ".join(cls_list)
    title_attr = f' title="{html.escape(tooltip, quote=True)}"' if tooltip else ""
    suffix_html = (
        f" <span style='font-size:0.71rem;opacity:0.88;'>{html.escape(badge_suffix)}</span>"
        if badge_suffix
        else ""
    )
    chk_cls = "hnr-wl-round-btn is-checked" if is_watchlist else "hnr-wl-round-btn"
    chk_glyph = "\u25cf" if is_watchlist else "\u25cb"
    chk_title = "Remove from Watchlist" if is_watchlist else "Add to Watchlist"
    wl_hash = f"#wl:{html.escape(clean_sym, quote=True)}"

    return (
        f'<span class="{cls_str}"{title_attr}>'
        f'<a class="hnr-stock-chip-link" href="{html.escape(tv_url, quote=True)}" '
        f'target="_blank" rel="noopener noreferrer">{html.escape(clean_sym)}{suffix_html}</a>'
        f'<a class="{chk_cls}" href="{wl_hash}" '
        f'title="{chk_title}" aria-label="{chk_title} {html.escape(clean_sym)}">{chk_glyph}</a>'
        f"</span>"
    )


def _passes_macd_v313_gate(row: pd.Series) -> bool:
    """
    MACD v3.1.3 Quality Gate for Live Stream rows:
      Green_Candle == True, Close_In_Range >= 0.50, RSI_14 in [48.5, 65.0],
      Vol_Ratio_20D >= 0.80, Pct_From_52W_High >= -28.0, Close > DMA_200,
      Pct_Below_20DMA in [-1.00, +3.80].
    Checks only columns present in the worksheet row so partial schemas pass gracefully.
    """
    if "Green_Candle" in row.index and str(row.get("Green_Candle", "")).strip() != "":
        gc_val = str(row.get("Green_Candle", "")).strip().lower()
        if gc_val in {"false", "0", "no", "f"}:
            return False
    if "Close_In_Range" in row.index and _safe_float(row.get("Close_In_Range", -1), -1) >= 0:
        if _safe_float(row.get("Close_In_Range", 0.0)) < 0.50:
            return False
    rsi_col = "RSI_14" if "RSI_14" in row.index else ("RSI" if "RSI" in row.index else None)
    if rsi_col and _safe_float(row.get(rsi_col, 0.0)) > 0:
        rsi_v = _safe_float(row.get(rsi_col, 0.0))
        if not (48.5 <= rsi_v <= 65.0):
            return False
    vol_col = "Vol_Ratio_20D" if "Vol_Ratio_20D" in row.index else ("RVOL" if "RVOL" in row.index else None)
    if vol_col and _safe_float(row.get(vol_col, 0.0)) > 0:
        if _safe_float(row.get(vol_col, 0.0)) < 0.80:
            return False
    if "Pct_From_52W_High" in row.index and str(row.get("Pct_From_52W_High", "")).strip() != "":
        if _safe_float(row.get("Pct_From_52W_High", 0.0)) < -28.0:
            return False
    if "Close" in row.index and "DMA_200" in row.index:
        c_v = _safe_float(row.get("Close", 0.0))
        d200 = _safe_float(row.get("DMA_200", 0.0))
        if c_v > 0 and d200 > 0 and c_v <= d200:
            return False
    if "Pct_Below_20DMA" in row.index and str(row.get("Pct_Below_20DMA", "")).strip() != "":
        p20 = _safe_float(row.get("Pct_Below_20DMA", 0.0))
        if not (-1.00 <= p20 <= 3.80):
            return False
    return True


def _build_unified_events(
    sig_df: pd.DataFrame,
    live_df: pd.DataFrame,
    inst_df: pd.DataFrame,
) -> pd.DataFrame:
    rows: list[dict] = []

    # 1. Signals (sheet1): Filter for 'Ready' status only (exclude 'Wait' rows)
    if sig_df is not None and not sig_df.empty:
        for _, r in sig_df.iterrows():
            sym = str(r.get("Symbol", "")).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            cat = str(r.get("Strategy", "")).strip() or "Uncategorized"
            act = str(r.get("Action", "")).strip()
            if _classify_signal_readiness(act) != "Ready":
                continue
            if sym and dt:
                rk = _map_signal_to_power_rank("Signals", cat)
                rows.append({
                    "Date": dt,
                    "Symbol": sym,
                    "Source": "Signals",
                    "Category": cat,
                    "Action": act,
                    "LTP": _safe_float(r.get("LTP", 0.0)),
                    "SL": _safe_float(r.get("SL", 0.0)),
                    "Rank": rk,
                })

    # 2. Live Stream (Signals tab): Apply MACD v3.1.3 Quality Gate on MACD rows
    if live_df is not None and not live_df.empty and "Symbol" in live_df.columns:
        for _, r in live_df.iterrows():
            sym = _extract_symbol_from_link(r.get("Symbol", "")).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            cat = str(r.get("Category", "")).strip() or "Live"
            if "macd" in cat.lower() and not _passes_macd_v313_gate(r):
                continue
            px = _safe_float(
                r.get("Close", r.get("LTP", r.get("Price", 0.0))), 0.0
            )
            sl_val = _safe_float(
                r.get("SL", r.get("Stop Loss", r.get("Stop_Loss", 0.0))), 0.0
            )
            if sym and dt:
                rk = _map_signal_to_power_rank("Live Stream", cat)
                rows.append({
                    "Date": dt,
                    "Symbol": sym,
                    "Source": "Live Stream",
                    "Category": f"Live: {cat}",
                    "Action": str(r.get("Action", cat)).strip(),
                    "LTP": px,
                    "SL": sl_val,
                    "Rank": rk,
                })

    # 3. Institutional Swing (Sector_Quant): VIP Tier Gate (T1, T2, T3 only for Rank #2 / Relays)
    if inst_df is not None and not inst_df.empty:
        for _, r in inst_df.iterrows():
            sym = str(
                r.get("_Clean_Symbol", _extract_symbol_from_link(r.get("Symbol", "")))
            ).strip().upper()
            dt = _parse_iso_date_str(r.get("Date", ""))
            tier = str(r.get("Tier", "")).strip().upper()
            if tier == "T6":
                continue
            # Only actionable VIP tiers (T1, T2, T3) receive the 93% Tier-1 Rank #2 & trigger relays
            is_vip_tier = any(tier.startswith(t) for t in ("T1", "T2", "T3")) or tier == ""
            cat = f"Institutional ({tier})" if tier else "Institutional Swing"
            act = str(
                r.get("Legends Action Plan", r.get("Action", ""))
            ).strip()
            px = _safe_float(r.get("LTP", 0.0))
            sl_val = _safe_float(
                r.get("SL", r.get("Stop Loss", r.get("Stop_Loss", 0.0))), 0.0
            )
            if sym and dt:
                rk = 2 if is_vip_tier else None
                rows.append({
                    "Date": dt,
                    "Symbol": sym,
                    "Source": "Institutional Swing",
                    "Category": cat,
                    "Action": act,
                    "LTP": px,
                    "SL": sl_val,
                    "Rank": rk,
                })

    if not rows:
        return pd.DataFrame(
            columns=["Date", "Symbol", "Source", "Category", "Action", "LTP", "SL", "Rank"]
        )
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------
# Deep Dive Quantitative, Event-Risk, Fundamentals & Social Sentiment Engine
# ------------------------------------------------------------------------------
_BULLISH_LEXICON = {
    "breakout", "bullish", "buy", "accumulate", "strong", "rally", "surge",
    "momentum", "target", "upgrade", "outperform", "beat", "growth", "high",
    "profit", "expansion", "order", "win", "contract", "long", "support",
    "rebound", "up", "positive", "boom", "multibagger", "conviction",
}
_BEARISH_LEXICON = {
    "bearish", "sell", "crash", "fall", "drop", "weak", "downgrade", "miss",
    "loss", "slump", "plunge", "resistance", "reject", "short", "exit",
    "overvalued", "trap", "dilution", "pledge", "fraud", "warning", "cut",
    "down", "negative", "risk", "correction", "dump",
}

_NIFTY_50_SET = {
    "ADANIENT", "ADANIPORTS", "APOLLOHOSP", "ASIANPAINT", "AXISBANK",
    "BAJAJ-AUTO", "BAJFINANCE", "BAJAJFINSV", "BEL", "BHARTIARTL",
    "CIPLA", "COALINDIA", "DRREDDY", "EICHERMOT", "ETERNAL", "GRASIM",
    "HCLTECH", "HDFCBANK", "HDFCLIFE", "HEROMOTOCO", "HINDALCO",
    "HINDUNILVR", "ICICIBANK", "INDUSINDBK", "INFY", "ITC", "JIOFIN",
    "JSWSTEEL", "KOTAKBANK", "LT", "M&M", "MARUTI", "NESTLEIND", "NTPC",
    "ONGC", "POWERGRID", "RELIANCE", "SBILIFE", "SHRIRAMFIN", "SBIN",
    "SUNPHARMA", "TCS", "TATACONSUM", "TATAMOTORS", "TATASTEEL", "TECHM",
    "TITAN", "TRENT", "ULTRACEMCO", "WIPRO",
}

_NIFTY_NEXT_50_SET = {
    "ABB", "ADANIENSOL", "ADANIGREEN", "ADANIPOWER", "AMBUJACEM",
    "BAJAJHLDNG", "BAJAJHFL", "BANKBARODA", "BPCL", "BOSCHLTD",
    "BRITANNIA", "CANBK", "CGPOWER", "CHOLAFIN", "DABUR", "DIVISLAB",
    "DLF", "DMART", "GAIL", "GODREJCP", "HAL", "HAVELLS", "HYUNDAI",
    "ICICIGI", "ICICIPRULI", "INDHOTEL", "INDIGO", "IOC", "IRFC",
    "JINDALSTEL", "JSWENERGY", "LICI", "LODHA", "LTIM", "MOTHERSON",
    "NAUKRI", "PIDILITIND", "PFC", "PNB", "RECLTD", "SHREECEM",
    "SIEMENS", "SWIGGY", "TATAPOWER", "TORNTPHARM", "TVSMOTOR",
    "UNITDSPR", "VBL", "VEDL", "ZYDUSLIFE",
}


def _get_index_membership(sym: str, mcap_cr: float = 0.0) -> list[str]:
    s = str(sym or "").strip().upper()
    tags: list[str] = []
    if s in _NIFTY_50_SET:
        tags.append("NIFTY 50")
    elif s in _NIFTY_NEXT_50_SET:
        tags.append("NIFTY NEXT 50")
    elif mcap_cr >= 20000:
        tags.append("NIFTY MIDCAP 150")
    elif mcap_cr >= 5000:
        tags.append("NIFTY SMALLCAP 250")
    else:
        tags.append("NIFTY 500 / NSE")
    return tags


@st.cache_data(ttl=600, show_spinner=False)
def _fetch_tv_sector_industry_ranks(symbols: tuple[str, ...]) -> dict[str, dict]:
    clean_syms = {str(s).strip().upper() for s in symbols if str(s).strip()}
    if not clean_syms:
        return {}
    ranks_out: dict[str, dict] = {}
    try:
        payload = {
            "filter": [{"left": "exchange", "operation": "equal", "right": "NSE"}],
            "options": {"lang": "en"},
            "markets": ["india"],
            "symbols": {"query": {"types": ["stock"]}, "tickers": []},
            "columns": ["name", "sector", "industry", "market_cap_basic"],
            "sort": {"sortBy": "market_cap_basic", "sortOrder": "desc"},
            "range": [0, 1800],
        }
        req = urllib.request.Request(
            "https://scanner.tradingview.com/india/scan",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (compatible; HNRQuantDeepDive/1.0)",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))

        sec_lists: dict[str, list[str]] = {}
        ind_lists: dict[str, list[str]] = {}
        sym_meta: dict[str, tuple[str, str, float]] = {}

        for row in body.get("data", []):
            vals = row.get("d", []) or []
            if len(vals) < 4:
                continue
            nm = str(vals[0] or "").strip().upper()
            sec = str(vals[1] or "Unknown").strip()
            ind = str(vals[2] or "Unknown").strip()
            mcap_raw = _safe_float(vals[3], 0.0)
            mcap_cr = mcap_raw / 1e7 if mcap_raw > 1e7 else mcap_raw
            if not nm:
                continue
            sec_lists.setdefault(sec, []).append(nm)
            ind_lists.setdefault(ind, []).append(nm)
            if nm in clean_syms or nm.replace("_", "-") in clean_syms or nm.replace("_", "&") in clean_syms:
                sym_meta[nm] = (sec, ind, mcap_cr)

        for target in clean_syms:
            san = target.replace("-", "_").replace("&", "_")
            key_hit = target if target in sym_meta else (san if san in sym_meta else None)
            if not key_hit:
                continue
            sec, ind, mcap_cr = sym_meta[key_hit]
            s_list = sec_lists.get(sec, [])
            i_list = ind_lists.get(ind, [])
            s_rk = (s_list.index(key_hit) + 1) if key_hit in s_list else 0
            i_rk = (i_list.index(key_hit) + 1) if key_hit in i_list else 0
            ranks_out[target] = {
                "sector": sec,
                "industry": ind,
                "sector_rank": f"#{s_rk}/{len(s_list)}" if s_rk > 0 else "N/A",
                "industry_rank": f"#{i_rk}/{len(i_list)}" if i_rk > 0 else "N/A",
                "mcap_cr": round(mcap_cr, 1),
            }
    except Exception:
        pass
    return ranks_out


def _traffic_dot(val: float | None, good_thresh: float = 10.0, warn_thresh: float = 0.0) -> str:
    if val is None:
        return "<span class='dd-dot dd-dot-orange'></span>"
    if val >= good_thresh:
        return "<span class='dd-dot dd-dot-green'></span>"
    if val >= warn_thresh:
        return "<span class='dd-dot dd-dot-orange'></span>"
    return "<span class='dd-dot dd-dot-red'></span>"


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_deep_dive_quant_pack(symbols: tuple[str, ...]) -> dict[str, dict]:
    clean_syms = [str(s).strip().upper() for s in symbols if str(s).strip()]
    result: dict[str, dict] = {}
    if not clean_syms or yf is None:
        return result

    yf_tickers = [f"{s}.NS" for s in clean_syms]
    all_dl = list(dict.fromkeys(yf_tickers + ["^NSEI"]))

    hist_df = pd.DataFrame()
    try:
        hist_df = yf.download(
            tickers=all_dl,
            period="1y",
            interval="1d",
            auto_adjust=True,
            group_by="ticker",
            progress=False,
            threads=True,
        )
    except Exception:
        hist_df = pd.DataFrame()

    def _extract_ticker_df(df_in: pd.DataFrame, tkr: str) -> pd.DataFrame:
        if df_in is None or df_in.empty:
            return pd.DataFrame()
        if isinstance(df_in.columns, pd.MultiIndex):
            if tkr in df_in.columns.get_level_values(0):
                return df_in[tkr].dropna(how="all").copy()
            return pd.DataFrame()
        return df_in.dropna(how="all").copy()

    nifty_df = _extract_ticker_df(hist_df, "^NSEI")
    nifty_20d_ret = 0.0
    if not nifty_df.empty and len(nifty_df) >= 21 and "Close" in nifty_df.columns:
        c_n = nifty_df["Close"].dropna()
        if len(c_n) >= 21 and float(c_n.iloc[-21]) > 0:
            nifty_20d_ret = ((float(c_n.iloc[-1]) / float(c_n.iloc[-21])) - 1.0) * 100.0

    today_dt = datetime.now().date()

    for sym in clean_syms:
        tkr = f"{sym}.NS"
        sdf = _extract_ticker_df(hist_df, tkr)
        metrics = {
            "ltp": 0.0,
            "prev_close": 0.0,
            "open_today": 0.0,
            "gap_pct": 0.0,
            "bar_range_pct": 0.0,
            "cir": 0.0,
            "rvol_20d": 0.0,
            "ret_20d": 0.0,
            "rs_vs_nifty_20d": 0.0,
            "next_supply_price": 0.0,
            "room_to_run_pct": 0.0,
            "clear_sky_tag": "N/A",
            "sector": "Unknown",
            "industry": "Unknown",
            "earnings_date": "",
            "earnings_days": None,
            "ex_div_date": "",
            "ex_div_days": None,
            "event_flags": [],
            "qoq_rev_pct": None,
            "yoy_rev_pct": None,
            "profit_growth_pct": None,
            "eps_growth_pct": None,
            "ocf_cr": None,
        }

        if not sdf.empty and "Close" in sdf.columns:
            sdf = sdf.dropna(subset=["Close"])
            if len(sdf) >= 2:
                last_row = sdf.iloc[-1]
                prev_row = sdf.iloc[-2]
                c_last = _safe_float(last_row.get("Close", 0.0))
                h_last = _safe_float(last_row.get("High", c_last))
                l_last = _safe_float(last_row.get("Low", c_last))
                o_last = _safe_float(last_row.get("Open", c_last))
                c_prev = _safe_float(prev_row.get("Close", c_last))

                metrics["ltp"] = round(c_last, 2)
                metrics["prev_close"] = round(c_prev, 2)
                metrics["open_today"] = round(o_last, 2)
                if c_prev > 0:
                    metrics["gap_pct"] = round(((o_last - c_prev) / c_prev) * 100.0, 2)
                if l_last > 0:
                    metrics["bar_range_pct"] = round(((h_last - l_last) / l_last) * 100.0, 2)
                if h_last > l_last:
                    metrics["cir"] = round((c_last - l_last) / (h_last - l_last), 2)
                else:
                    metrics["cir"] = 0.50

                if "Volume" in sdf.columns and len(sdf) >= 21:
                    v_last = _safe_float(last_row.get("Volume", 0.0))
                    v_avg20 = _safe_float(sdf["Volume"].iloc[-21:-1].mean(), 0.0)
                    if v_avg20 > 0:
                        metrics["rvol_20d"] = round(v_last / v_avg20, 2)

                if len(sdf) >= 21 and _safe_float(sdf["Close"].iloc[-21], 0.0) > 0:
                    ret_20 = ((c_last / _safe_float(sdf["Close"].iloc[-21])) - 1.0) * 100.0
                    metrics["ret_20d"] = round(ret_20, 2)
                    metrics["rs_vs_nifty_20d"] = round(ret_20 - nifty_20d_ret, 2)

                if "High" in sdf.columns and c_last > 0:
                    prior_highs_60 = sdf["High"].iloc[-61:-1] if len(sdf) > 61 else sdf["High"].iloc[:-1]
                    prior_highs_252 = sdf["High"].iloc[:-1]
                    h60 = _safe_float(prior_highs_60.max(), 0.0) if not prior_highs_60.empty else 0.0
                    h252 = _safe_float(prior_highs_252.max(), 0.0) if not prior_highs_252.empty else 0.0
                    above_levels = [lvl for lvl in [h60, h252] if lvl > c_last * 1.003]
                    if not above_levels:
                        metrics["next_supply_price"] = round(max(h60, h252, c_last), 2)
                        metrics["room_to_run_pct"] = 99.0
                        metrics["clear_sky_tag"] = "BLUE SKY (52W HIGH)"
                    else:
                        nearest_res = min(above_levels)
                        room_pct = ((nearest_res - c_last) / c_last) * 100.0
                        metrics["next_supply_price"] = round(nearest_res, 2)
                        metrics["room_to_run_pct"] = round(room_pct, 2)
                        metrics["clear_sky_tag"] = "CLEAR SKY" if room_pct >= 5.0 else ("MODERATE ROOM" if room_pct >= 2.5 else "OVERHEAD WALL")

        try:
            tk = yf.Ticker(tkr)
            info = tk.info or {}
            metrics["sector"] = str(info.get("sector") or "Unknown")
            metrics["industry"] = str(info.get("industry") or "Unknown")

            if info.get("revenueGrowth") is not None:
                metrics["yoy_rev_pct"] = round(float(info["revenueGrowth"]) * 100.0, 1)
            if info.get("earningsGrowth") is not None:
                metrics["profit_growth_pct"] = round(float(info["earningsGrowth"]) * 100.0, 1)
            if info.get("earningsQuarterlyGrowth") is not None:
                metrics["eps_growth_pct"] = round(float(info["earningsQuarterlyGrowth"]) * 100.0, 1)
            elif metrics["profit_growth_pct"] is not None:
                metrics["eps_growth_pct"] = metrics["profit_growth_pct"]
            if info.get("operatingCashflow") is not None:
                metrics["ocf_cr"] = round(float(info["operatingCashflow"]) / 1e7, 1)

            try:
                qis = tk.quarterly_income_stmt
                if qis is not None and not qis.empty and qis.shape[1] >= 2:
                    rev_row = next((r for r in qis.index if "total revenue" in str(r).lower() or str(r).lower() == "revenue"), None)
                    if rev_row is not None:
                        r0 = _safe_float(qis.loc[rev_row].iloc[0], 0.0)
                        r1 = _safe_float(qis.loc[rev_row].iloc[1], 0.0)
                        if r1 > 0:
                            metrics["qoq_rev_pct"] = round(((r0 - r1) / r1) * 100.0, 1)
            except Exception:
                pass

            cal = None
            try:
                cal = tk.calendar
            except Exception:
                cal = None
            earn_dt_obj = None
            if isinstance(cal, dict) and "Earnings Date" in cal:
                ed_vals = cal.get("Earnings Date")
                if isinstance(ed_vals, (list, tuple)) and ed_vals:
                    cand = ed_vals[0]
                    if hasattr(cand, "date"):
                        earn_dt_obj = cand.date()
                    else:
                        dt_p = pd.to_datetime(cand, errors="coerce")
                        if pd.notna(dt_p):
                            earn_dt_obj = dt_p.date()
            if earn_dt_obj is not None:
                d_diff = (earn_dt_obj - today_dt).days
                metrics["earnings_date"] = earn_dt_obj.strftime("%Y-%m-%d")
                metrics["earnings_days"] = d_diff
                if -1 <= d_diff <= 7:
                    metrics["event_flags"].append(f"EARNINGS IN {d_diff}D ({metrics['earnings_date']})")

            ex_div_ts = info.get("exDividendDate")
            if ex_div_ts:
                try:
                    ex_dt = datetime.fromtimestamp(int(ex_div_ts)).date()
                    d_ex = (ex_dt - today_dt).days
                    metrics["ex_div_date"] = ex_dt.strftime("%Y-%m-%d")
                    metrics["ex_div_days"] = d_ex
                    if -1 <= d_ex <= 7:
                        metrics["event_flags"].append(f"EX-DIV IN {d_ex}D ({metrics['ex_div_date']})")
                except Exception:
                    pass
        except Exception:
            pass

        result[sym] = metrics
    return result


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_social_forum_sentiment(sym: str) -> dict:
    clean_sym = str(sym or "").strip().upper()
    posts: list[dict] = []
    cutoff_dt = datetime.now() - timedelta(days=14)

    try:
        q = urllib.parse.quote(f'"{clean_sym}" (subreddit:IndianStockMarket OR subreddit:IndianStreetBets OR subreddit:IndiaInvestments)')
        r_url = f"https://www.reddit.com/search.json?q={q}&sort=new&t=week&limit=6"
        req = urllib.request.Request(
            r_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; HNRQuantDeepDive/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            rdata = json.loads(resp.read().decode("utf-8", errors="ignore"))
        for child in rdata.get("data", {}).get("children", [])[:5]:
            d = child.get("data", {})
            title = str(d.get("title", "")).strip()
            perm = str(d.get("permalink", "")).strip()
            created_utc = _safe_float(d.get("created_utc", 0.0))
            p_dt = datetime.fromtimestamp(created_utc) if created_utc > 0 else datetime.now()
            if title and p_dt >= cutoff_dt:
                posts.append({
                    "date_tag": p_dt.strftime("%d %b"),
                    "ts": p_dt.timestamp(),
                    "title": title,
                    "url": f"https://www.reddit.com{perm}" if perm else "",
                })
    except Exception:
        pass

    try:
        gq = urllib.parse.quote(f"{clean_sym} NSE stock when:14d")
        g_url = f"https://news.google.com/rss/search?q={gq}&hl=en-IN&gl=IN&ceid=IN:en"
        req = urllib.request.Request(
            g_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; HNRQuantDeepDive/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        for item in root.findall(".//item")[:8]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_raw = (item.findtext("pubDate") or "").strip()
            p_dt = None
            if pub_raw:
                try:
                    p_dt = email.utils.parsedate_to_datetime(pub_raw).replace(tzinfo=None)
                except Exception:
                    p_dt = None
            if p_dt is not None and p_dt < cutoff_dt:
                continue
            dt_lbl = p_dt.strftime("%d %b") if p_dt is not None else "Recent"
            ts_val = p_dt.timestamp() if p_dt is not None else datetime.now().timestamp()
            if title:
                posts.append({
                    "date_tag": dt_lbl,
                    "ts": ts_val,
                    "title": title,
                    "url": link,
                })
    except Exception:
        pass

    posts.sort(key=lambda x: x.get("ts", 0.0), reverse=True)

    bull_hits = 0
    bear_hits = 0
    block_deal_buzz = False
    for p in posts:
        low = p["title"].lower()
        if "block deal" in low or "bulk deal" in low or "promoter" in low:
            block_deal_buzz = True
        words = set(re.findall(r"[a-z]+", low))
        bull_hits += len(words & _BULLISH_LEXICON)
        bear_hits += len(words & _BEARISH_LEXICON)

    total_hits = bull_hits + bear_hits
    if total_hits == 0:
        score = 0
        label = "NEUTRAL"
    else:
        score = int(round(((bull_hits - bear_hits) / total_hits) * 100))
        label = "BULLISH" if score >= 20 else ("BEARISH" if score <= -20 else "MIXED")

    return {
        "score": score,
        "label": label,
        "bull_hits": bull_hits,
        "bear_hits": bear_hits,
        "post_count": len(posts),
        "block_deal_buzz": block_deal_buzz,
        "posts": posts[:4],
    }


def _score_deep_dive_execution(
    ranks: list[int],
    risk_pct: float,
    shares: int,
    q_metrics: dict,
    sector_cluster_cnt: int,
    sentiment: dict,
) -> tuple[int, str, str]:
    score = 0
    best_rk = min(ranks) if ranks else 9
    if best_rk <= 2:
        score += 22
    elif best_rk <= 4:
        score += 18
    elif best_rk <= 7:
        score += 13
    else:
        score += 9
    score += min(8, max(0, (len(ranks) - 1) * 4))

    bar_rng = _safe_float(q_metrics.get("bar_range_pct", 0.0))
    if shares >= 5 and 0.70 <= risk_pct <= 3.00 and bar_rng <= 4.50:
        score += 25
        mandate_fit = "A+ TIGHT FIT"
    elif shares >= 1 and 0.70 <= risk_pct <= 4.50 and bar_rng <= 4.50:
        score += 18
        mandate_fit = "A VALID FIT"
    elif bar_rng > 4.50:
        score += 10
        mandate_fit = "B WIDE BAR (PULLBACK ONLY)"
    else:
        score += 6
        mandate_fit = "C LOW QTY / CAP GUARD"

    room = _safe_float(q_metrics.get("room_to_run_pct", 0.0))
    target_dist = max(2.40, 2.0 * risk_pct)
    if room >= 1.5 * target_dist or room >= 90.0:
        score += 20
    elif room >= target_dist:
        score += 14
    elif room >= 0.6 * target_dist:
        score += 8
    else:
        score += 3

    rs_20 = _safe_float(q_metrics.get("rs_vs_nifty_20d", 0.0))
    if rs_20 >= 5.0:
        score += 10
    elif rs_20 >= 2.0:
        score += 7
    elif rs_20 >= 0.0:
        score += 4
    if sector_cluster_cnt >= 2:
        score += 5
    elif sector_cluster_cnt == 1:
        score += 2

    cir = _safe_float(q_metrics.get("cir", 0.5))
    rvol = _safe_float(q_metrics.get("rvol_20d", 1.0))
    if cir >= 0.75:
        score += 4
    elif cir >= 0.50:
        score += 2
    if rvol >= 1.2:
        score += 4
    elif rvol >= 0.8:
        score += 2
    if sentiment.get("score", 0) >= 20:
        score += 2
    elif sentiment.get("score", 0) <= -20:
        score -= 2

    # Institutional Volume + RS Surge Bonus (+6 pts)
    if rvol >= 2.0 and rs_20 >= 10.0:
        score += 6

    # Overhead Wall Penalty (-10 pts) when room < 2.0%
    if 0.0 < room < 2.0:
        score -= 10

    # Block/Bulk Deal Supply Overhang Penalty (-6 pts)
    if sentiment.get("block_deal_buzz"):
        score -= 6

    # Gap Exhaustion & Event Risk Penalties
    gap_pct = _safe_float(q_metrics.get("gap_pct", 0.0))
    if gap_pct > 2.0:
        score -= 8
    if q_metrics.get("event_flags"):
        score -= 8

    # Hard Laggard Cap (<= 55/100) when 20D RS vs Nifty < 0%
    if rs_20 < 0.0:
        score = min(score, 55)

    score = max(0, min(100, int(score)))

    if rs_20 < 0.0:
        verdict = "VETO: NIFTY LAGGARD (RS < 0%)"
    elif gap_pct > 2.0:
        verdict = "WAIT: GAP EXHAUSTED (> +2.0%)"
    elif q_metrics.get("event_flags"):
        verdict = "CAUTION: IMMINENT EVENT RISK"
    elif 0.0 < room < 2.0:
        verdict = "WAIT: BREAK ABOVE RESISTANCE"
    elif bar_rng > 4.50:
        verdict = "LIMIT ORDER: 50% BAR RETRACE"
    elif score >= 80:
        verdict = "TOP PRIORITY: BUY ON TRIGGER"
    elif score >= 65:
        verdict = "SECONDARY: CONFIRM RVOL AT OPEN"
    else:
        verdict = "WATCH ONLY: SUB-OPTIMAL R:R"

    return score, mandate_fit, verdict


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

st.markdown("## \U0001f4ca Market Signals Hub")

# Hidden WebSocket bridge for zero-reload Watchlist toggles & card header actions
st.text_input(
    "hnr_wl_bridge",
    value="",
    key="hnr_wl_bridge_input",
    label_visibility="collapsed",
    on_change=_handle_wl_bridge_change,
)

# Full-row hover overlay tracker + zero-reload Watchlist chip & card header button bridge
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
          key: "Enter",
          code: "Enter",
          keyCode: 13,
          which: 13,
          bubbles: true
        }));
      }

      if (!parentWin.__hnrWlBridgeInstalled) {
        parentWin.__hnrWlBridgeInstalled = true;
        parentDoc.addEventListener("click", function(e) {
          const link = e.target && e.target.closest ? e.target.closest('a.hnr-wl-round-btn[href^="#wl:"]') : null;
          if (!link) return;
          e.preventDefault();
          e.stopPropagation();
          const href = link.getAttribute("href") || "";
          const sym = href.slice(4).trim().toUpperCase();
          if (!sym) return;

          // Instant optimistic UI flip across all chips for this symbol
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

      if (parentWin.__hnrRowHoverInstalled) return;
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

# Tab order with Icons: Dashboard, Live Stream, Signals, Institutional Swing, Watchlist, Notes
(
    tab_dashboard,
    tab_live_stream,
    tab_signals,
    tab_institutional,
    tab_watchlist,
    tab_deep_dive,
    tab_notes,
) = st.tabs([
    "\U0001f3af Dashboard",
    f"\U0001f4e1 Live Stream ({len(df_live_all)})",
    f"\u26a1 Signals ({len(df_all)})",
    f"\U0001f3db\ufe0f Institutional Swing ({len(df_inst_all)})",
    f"\u2b50 Watchlist ({len(st.session_state.watchlist)})",
    f"\U0001f52c Deep Dive ({len(st.session_state.watchlist)})",
    f"\U0001f4dd Notes ({len(st.session_state.notes)})",
])

# ==============================================================================
# TAB 1: \U0001f3af DASHBOARD (CONFLUENCE & RELAYS LEFT | POWER RANKING RIGHT)
# ==============================================================================
with tab_dashboard:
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

    ctrl_c1, ctrl_c2, ctrl_c3, ctrl_c4, ctrl_c5 = st.columns([1.0, 1.0, 1.2, 0.78, 3.02], gap="small")
    with ctrl_c1:
        selected_summary_date = st.selectbox(
            "Session Date",
            options=available_summary_dates,
            index=default_sum_idx,
            label_visibility="collapsed",
            key="summary_date_combo",
        )
    with ctrl_c2:
        relay_lookback_days = st.selectbox(
            "Relay Lookback",
            options=[5, 10, 15, 20, 30],
            index=1,
            format_func=lambda x: f"Relay Window: {x}D",
            label_visibility="collapsed",
            key="summary_relay_lookback",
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

    with ctrl_c3:
        wl_options = [""] + sorted(set(sym_today_ranks.keys()) | wl_set_upper)
        wl_pick = st.selectbox(
            "Toggle Watchlist",
            options=wl_options,
            format_func=lambda s: "Toggle Watchlist..." if not s else (("\u25cf Remove " if s in wl_set_upper else "\u25cb Add ") + str(s)),
            label_visibility="collapsed",
            key="summary_wl_quick_toggle",
        )
        if wl_pick:
            toggle_watchlist_symbol(wl_pick)
            st.session_state["summary_wl_quick_toggle"] = ""
            st.rerun()

    with ctrl_c4:
        if st.button("\U0001f504 Refresh", use_container_width=True, key="btn_refresh_summary"):
            st.cache_data.clear()
            st.session_state.watchlist = load_watchlist_synced()
            st.session_state.notes = load_notes_synced()
            st.rerun()

    multi_screener_syms = {s for s, rks in sym_today_ranks.items() if len(rks) >= 2}
    tier1_active_syms = {
        s for s, rks in sym_today_ranks.items() if any(r in {1, 2, 3, 4} for r in rks)
    }

    raw_conf_syms = sorted([s for s, rks in sym_today_ranks.items() if len(rks) >= 2])
    dash_quant_gate_map = _fetch_deep_dive_quant_pack(tuple(raw_conf_syms)) if raw_conf_syms else {}

    confluence_records: list[dict] = []
    demoted_conf_records: list[dict] = []
    for sym in raw_conf_syms:
        rks = sym_today_ranks[sym]
        confs = sorted([RANK_META_BY_NUM[r]["confidence"] for r in rks], reverse=True)
        combined_edge = min(99, confs[0] + 2 * (len(confs) - 1))
        qm = dash_quant_gate_map.get(sym, {})
        rs_v = _safe_float(qm.get("rs_vs_nifty_20d", 0.0))
        cir_v = _safe_float(qm.get("cir", 0.50))
        rec_obj = {
            "sym": sym,
            "ranks": rks,
            "count": len(rks),
            "combined_edge": combined_edge,
            "best_rank": min(rks),
            "rs_20d": rs_v,
            "cir": cir_v,
        }
        if qm and (rs_v < 0.0 or cir_v < 0.50):
            demoted_conf_records.append(rec_obj)
        else:
            confluence_records.append(rec_obj)

    confluence_records.sort(
        key=lambda x: (x["combined_edge"], x["count"], -x["best_rank"], x["sym"]),
        reverse=True,
    )
    demoted_conf_records.sort(
        key=lambda x: (x["rs_20d"], x["cir"], x["sym"]),
        reverse=True,
    )

    relay_records: list[dict] = []
    for sym, today_rks in sym_today_ranks.items():
        p_grp = prior_unified[prior_unified["Symbol"] == sym]
        if p_grp.empty:
            continue
        p_grp_valid = p_grp.dropna(subset=["Rank"]).copy()
        if p_grp_valid.empty:
            continue

        p_grp_valid["Stage"] = p_grp_valid["Rank"].apply(
            lambda r: RANK_META_BY_NUM[int(r)]["stage"]
        )
        p_grp_valid = p_grp_valid.sort_values(by=["Stage", "Date"], ascending=[True, False])
        best_prior_row = p_grp_valid.iloc[0]
        prior_rank = int(best_prior_row["Rank"])
        prior_date = str(best_prior_row["Date"])
        prior_stage = int(best_prior_row["Stage"])

        best_today_rank = min(today_rks)
        today_stage = RANK_META_BY_NUM[best_today_rank]["stage"]

        try:
            d_gap = (
                datetime.strptime(selected_summary_date, "%Y-%m-%d").date()
                - datetime.strptime(prior_date, "%Y-%m-%d").date()
            ).days
        except Exception:
            d_gap = 1

        if today_stage > prior_stage:
            relay_type = f"S{prior_stage} -> S{today_stage} UPGRADE"
            priority_key = 3
        elif best_today_rank < prior_rank:
            relay_type = f"#{prior_rank} -> #{best_today_rank} UPGRADE"
            priority_key = 2
        else:
            relay_type = "MULTI-DAY HOLD"
            priority_key = 1

        relay_records.append({
            "sym": sym,
            "prior_rank": prior_rank,
            "prior_date": prior_date,
            "today_rank": best_today_rank,
            "days_gap": max(1, d_gap),
            "relay_type": relay_type,
            "priority": priority_key,
            "today_conf": RANK_META_BY_NUM[best_today_rank]["confidence"],
        })

    relay_records.sort(
        key=lambda x: (x["priority"], x["today_conf"], -x["days_gap"], x["sym"]),
        reverse=True,
    )

    with ctrl_c5:
        st.markdown(
            f"""
            <div class="hnr-kpi-bar">
              <div class="hnr-kpi-group">
                <span class="hnr-kpi-item">\U0001f4c5 <b>{html.escape(selected_summary_date)}</b></span>
                <span class="hnr-kpi-item">Active: <span class="hnr-kpi-num">{len(sym_today_ranks)}</span></span>
                <span class="hnr-kpi-item">Tier-1: <span class="hnr-kpi-green">{len(tier1_active_syms)}</span></span>
                <span class="hnr-kpi-item">\u26a1 Confluence: <span class="hnr-kpi-gold">{len(confluence_records)}</span></span>
                <span class="hnr-kpi-item">\U0001f501 Relays: <span class="hnr-kpi-num">{len(relay_records)}</span></span>
                <span class="hnr-kpi-item">\u2605 WL: <span class="hnr-kpi-green">{len(wl_set_upper)}</span></span>
              </div>
              <div style="font-size:0.74rem;color:#cbd5e1;">
                <span style="background:#fef9c3;color:#854d0e;padding:1px 5px;border-radius:3px;font-weight:700;border:1px solid #eab308;">Gold</span> = 2+ \u00b7 <b>\u25cb/\u25cf</b> = WL
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    left_col, right_col = st.columns([1.0, 1.35], gap="small")

    with left_col:
        if confluence_records:
            conf_trs: list[str] = []
            for rec in confluence_records:
                sym = rec["sym"]
                chip = _render_tv_stock_chip(
                    sym,
                    is_confluence=True,
                    is_watchlist=(sym in wl_set_upper),
                    tooltip=f"Triggered in {rec['count']} screeners today",
                )
                tags_html = "".join(
                    f"<span class='hnr-mini-tag {RANK_META_BY_NUM[r]['tag_cls']}'>{html.escape(RANK_META_BY_NUM[r]['short_label'])}</span>"
                    for r in rec["ranks"]
                )
                conf_trs.append(
                    f"<tr>"
                    f"<td style='width:136px;'>{chip}</td>"
                    f"<td style='width:78px;'><span class='hnr-rank-badge hnr-t1-badge'>{rec['combined_edge']}% ({rec['count']}x)</span></td>"
                    f"<td>{tags_html}</td>"
                    f"</tr>"
                )
            conf_body_html = (
                "<div class='hnr-scroll-box'><table class='hnr-rank-table'>"
                "<thead><tr><th>Stock</th><th>Synergy</th><th>Confirming Screeners Hit Today</th></tr></thead>"
                f"<tbody>{''.join(conf_trs)}</tbody></table></div>"
            )
        else:
            conf_body_html = (
                "<div style='padding:0.5rem 0.2rem;color:#64748b;font-size:0.82rem;'>"
                "No stock triggered in 2+ distinct ranked screeners on this date."
                "</div>"
            )

        demoted_html = ""
        if demoted_conf_records:
            dem_trs: list[str] = []
            for drec in demoted_conf_records:
                dsym = drec["sym"]
                dchip = _render_tv_stock_chip(
                    dsym,
                    is_confluence=False,
                    is_watchlist=(dsym in wl_set_upper),
                    tooltip=f"Demoted: RS {drec['rs_20d']:+.1f}%, CIR {drec['cir']:.2f}",
                )
                reason_bits = []
                if drec["rs_20d"] < 0.0:
                    reason_bits.append(f"RS {drec['rs_20d']:+.1f}%")
                if drec["cir"] < 0.50:
                    reason_bits.append(f"CIR {drec['cir']:.2f}")
                dem_trs.append(
                    f"<tr><td style='width:136px;'>{dchip}</td>"
                    f"<td style='width:110px;'><span class='hnr-rank-badge hnr-t3-badge'>{' | '.join(reason_bits)}</span></td>"
                    f"<td style='color:#64748b;font-size:0.74rem;'>Demoted from Gold ({drec['count']}x) - Watch Only</td></tr>"
                )
            demoted_html = (
                "<div style='margin-top:0.28rem;padding-top:0.22rem;border-top:1px dashed #cbd5e1;'>"
                f"<div style='font-size:0.72rem;font-weight:700;color:#92400e;margin-bottom:0.12rem;'>Weak RS / Faded Close (Watch Only: {len(demoted_conf_records)})</div>"
                "<table class='hnr-rank-table'><tbody>" + "".join(dem_trs) + "</tbody></table></div>"
            )

        st.markdown(
            f"""
            <div class="hnr-panel-card" style="margin-bottom:0.3rem;">
              <div class="hnr-panel-hdr">
                <span>\u26a1 Same-Day Multi-Screener Confluence ({len(confluence_records)})</span>
                <span class="hnr-panel-sub">Gated: 20D RS &gt; 0% &amp; CIR &gt;= 0.50</span>
              </div>
              {conf_body_html}
              {demoted_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

        if relay_records:
            relay_trs: list[str] = []
            for r_item in relay_records:
                sym = r_item["sym"]
                p_meta = RANK_META_BY_NUM[r_item["prior_rank"]]
                t_meta = RANK_META_BY_NUM[r_item["today_rank"]]
                chip = _render_tv_stock_chip(
                    sym,
                    is_confluence=(sym in multi_screener_syms),
                    is_watchlist=(sym in wl_set_upper),
                    tooltip=f"Prior: {p_meta['name']} on {r_item['prior_date']} -> Today: {t_meta['name']}",
                )
                is_upgrade = r_item["priority"] >= 2
                badge_cls = "hnr-t1-badge" if is_upgrade else "hnr-t2-badge"
                flow_html = (
                    f"<span class='hnr-mini-tag {p_meta['tag_cls']}'>{html.escape(p_meta['short_label'])}</span>"
                    f"<span style='color:#64748b;font-size:0.72rem;'>({r_item['prior_date'][5:]})</span>"
                    f"<span class='hnr-relay-arrow'>\u2794</span>"
                    f"<span class='hnr-mini-tag {t_meta['tag_cls']}'>{html.escape(t_meta['short_label'])}</span>"
                )
                relay_trs.append(
                    f"<tr>"
                    f"<td style='width:136px;'>{chip}</td>"
                    f"<td style='width:118px;'><span class='hnr-rank-badge {badge_cls}'>{html.escape(r_item['relay_type'])}</span></td>"
                    f"<td><div class='hnr-relay-flow'>{flow_html}</div></td>"
                    f"</tr>"
                )
            relay_body_html = (
                "<div class='hnr-scroll-box'><table class='hnr-rank-table'>"
                "<thead><tr><th>Stock</th><th>Progression</th><th>Prior Stage \u2794 Today's Trigger</th></tr></thead>"
                f"<tbody>{''.join(relay_trs)}</tbody></table></div>"
            )
        else:
            relay_body_html = (
                "<div style='padding:0.5rem 0.2rem;color:#64748b;font-size:0.82rem;'>"
                f"No multi-day stage relays found within the prior {relay_lookback_days} trading sessions."
                "</div>"
            )

        st.markdown(
            f"""
            <div class="hnr-panel-card">
              <div class="hnr-panel-hdr">
                <span>\U0001f501 Multi-Day Stage Progression &amp; Relays ({len(relay_records)})</span>
                <span class="hnr-panel-sub">Stage 1 (Oversold) \u2794 Stage 2 (Momentum) \u2794 Stage 3/4 (Coil/BO)</span>
              </div>
              {relay_body_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right_col:
        rank_rows_html: list[str] = []
        for item in DEFINITIVE_POWER_RANKING:
            rk = item["rank"]
            matching_syms: list[tuple[str, str]] = []

            if rk == 2 and not df_inst_all.empty:
                inst_day = df_inst_all[df_inst_all["Date"] == selected_summary_date].copy()
                if not inst_day.empty:
                    for _, ir in inst_day.iterrows():
                        s_clean = str(ir.get("_Clean_Symbol", "")).strip().upper()
                        t_lbl = str(ir.get("Tier", "")).strip().upper()
                        if s_clean and t_lbl != "T6":
                            matching_syms.append((s_clean, t_lbl))
            else:
                sub = day_unified[day_unified["Rank"] == rk]
                for s_clean in sorted(sub["Symbol"].unique().tolist()):
                    matching_syms.append((s_clean, ""))

            seen_s = set()
            dedup_syms: list[tuple[str, str]] = []
            for s_clean, suffix in matching_syms:
                if s_clean not in seen_s:
                    seen_s.add(s_clean)
                    dedup_syms.append((s_clean, suffix))

            dedup_syms.sort(
                key=lambda pair: (
                    0 if pair[0] in multi_screener_syms else 1,
                    pair[1] if pair[1] else "ZZ",
                    pair[0],
                )
            )

            if dedup_syms:
                chips_html = "".join(
                    _render_tv_stock_chip(
                        s_clean,
                        is_confluence=(s_clean in multi_screener_syms),
                        is_watchlist=(s_clean in wl_set_upper),
                        badge_suffix=suffix,
                        tooltip=f"{s_clean} | Today: {', '.join(sym_today_cats.get(s_clean, []))}",
                    )
                    for s_clean, suffix in dedup_syms
                )
            else:
                chips_html = "<span style='color:#94a3b8;font-size:0.76rem;font-style:italic;'>No triggers on this date</span>"

            rank_rows_html.append(
                f"<tr>"
                f"<td style='width:60px;'><span class='hnr-rank-badge {item['tier_cls']}'>#{rk} {item['tier'][-2:]}</span></td>"
                f"<td style='width:190px;'>"
                f"<div style='font-weight:700;color:#0f172a;font-size:0.84rem;line-height:1.15;'>{html.escape(item['name'])}</div>"
                f"<div style='font-size:0.72rem;color:#64748b;line-height:1.15;'>{html.escape(item['stage_name'])}</div>"
                f"</td>"
                f"<td style='width:52px;'><span class='hnr-conf-pill'>{item['confidence']}%</span></td>"
                f"<td style='width:38px;text-align:center;font-weight:700;color:#0369a1;font-size:0.84rem;'>{len(dedup_syms)}</td>"
                f"<td>{chips_html}</td>"
                f"</tr>"
            )

        st.markdown(
            f"""
            <div class="hnr-panel-card">
              <div class="hnr-panel-hdr">
                <span>\U0001f3c6 Definitive Power Ranking of All 9 Institutional Screeners (Live-Trade Edge)</span>
                <span class="hnr-panel-sub">Click stock to open TradingView \u00b7 \u25cb/\u25cf Watchlist</span>
              </div>
              <table class="hnr-rank-table">
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Screener &amp; Stage Role</th>
                    <th>Edge</th>
                    <th style="text-align:center;">Cnt</th>
                    <th>Active Stocks on {html.escape(selected_summary_date)} (TradingView Hyperlinks)</th>
                  </tr>
                </thead>
                <tbody>
                  {''.join(rank_rows_html)}
                </tbody>
              </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ==============================================================================
# TAB 2: \U0001f4e1 LIVE STREAM (DEFAULT: TODAY'S DATE ONLY & "MACD" CATEGORY ONLY)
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

        if today_iso_str in live_dates:
            date_options = live_dates + ["All Dates"]
            default_live_date_idx = date_options.index(today_iso_str)
        else:
            date_options = [today_iso_str] + live_dates + ["All Dates"]
            default_live_date_idx = 0

        default_macd_cats = [
            c for c in live_categories if str(c).strip().upper() == "MACD"
        ]
        if not default_macd_cats:
            default_macd_cats = [
                c for c in live_categories if "macd" in str(c).lower()
            ]

        f_col1, f_col2, f_col3 = st.columns([1.4, 2.6, 1.0])
        with f_col1:
            selected_live_date = st.selectbox(
                "Filter by Date",
                options=date_options,
                index=default_live_date_idx,
                key="live_stream_date_filter_v2",
            )
        with f_col2:
            selected_live_categories = st.multiselect(
                "Filter by Category",
                options=live_categories,
                default=default_macd_cats,
                key="live_stream_category_filter_v2",
            )
        with f_col3:
            st.markdown(
                "<div style='height: 1.65rem;'></div>", unsafe_allow_html=True
            )
            if st.button(
                "\U0001f504 Sync Live Stream",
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

        if df_live_view.empty:
            st.info(
                f"No live stream signals match Date **{selected_live_date}** and the selected Category filters."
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
                {str(s).strip().upper() for s in st.session_state.watchlist}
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
                            col, format="\u20b9%.2f"
                        )
                elif "turnover" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(
                        col, format="\u20b9%.1f Cr"
                    )
                elif "mcap" in cl or "market cap" in cl:
                    live_col_config[col] = st.column_config.NumberColumn(
                        col, format="\u20b9%,.0f Cr"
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
                height=640,
                key="live_stream_data_editor",
            )

            updated_live_wl = [str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]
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
                    updated_live_wl = [s for s in updated_live_wl if s != sym]
                    live_wl_changed = True

            if live_wl_changed:
                st.session_state.watchlist = list(dict.fromkeys(updated_live_wl))
                save_watchlist_synced(st.session_state.watchlist)
                st.rerun()

# ==============================================================================
# TAB 3: \u26a1 SIGNALS (COMPACT SINGLE-LINE FILTER BAR)
# ==============================================================================
with tab_signals:
    if not df_all.empty:
        unique_dates = sorted(
            df_all["Date"].replace("", pd.NA).dropna().unique(), reverse=True
        )
        available_strats = [
            s
            for s in dict.fromkeys(ALL_STRATEGIES + sorted(df_all["Strategy"].unique()))
            if s not in REMOVED_STRATEGIES
        ]
        saved_unchecked_strats = load_unchecked_prefs("off_strats", "unchecked_strategies")
        for strat in available_strats:
            w_key = f"chk_strat_{strat}"
            if w_key not in st.session_state:
                st.session_state[w_key] = strat not in saved_unchecked_strats

        readiness_options = ["Ready", "Wait"]
        saved_unchecked_acts = load_unchecked_prefs("off_acts", "unchecked_actions")
        for r_opt in readiness_options:
            w_key = f"chk_readiness_{r_opt}"
            if w_key not in st.session_state:
                st.session_state[w_key] = r_opt not in saved_unchecked_acts

        st.markdown('<div class="sig-compact-row">', unsafe_allow_html=True)
        r1, r2, r3, r4, r5, r6, r7 = st.columns([1.35, 1.35, 0.72, 0.72, 1.45, 1.65, 0.95], gap="small")

        with r1:
            date_period = st.selectbox(
                "Date Period",
                options=["Latest Session", "All Dates", "Custom Date"],
                index=0,
                label_visibility="collapsed",
                key="sig_top_date_period",
            )

        selected_strategies = [
            s for s in available_strats if st.session_state.get(f"chk_strat_{s}", True)
        ]
        with r2:
            with st.popover(f"Strategies ({len(selected_strategies)}/{len(available_strats)})", use_container_width=True):
                for strat in available_strats:
                    st.checkbox(
                        strat,
                        key=f"chk_strat_{strat}",
                        on_change=persist_checkbox_group,
                        args=("strat", available_strats, "chk_strat_"),
                    )
        selected_strategies = [
            s for s in available_strats if st.session_state.get(f"chk_strat_{s}", True)
        ]

        with r3:
            st.checkbox(
                "Ready",
                key="chk_readiness_Ready",
                on_change=persist_checkbox_group,
                args=("act", readiness_options, "chk_readiness_"),
            )
        with r4:
            st.checkbox(
                "Wait",
                key="chk_readiness_Wait",
                on_change=persist_checkbox_group,
                args=("act", readiness_options, "chk_readiness_"),
            )
        selected_readiness = [
            r_opt for r_opt in readiness_options if st.session_state.get(f"chk_readiness_{r_opt}", True)
        ]

        with r5:
            watchlist_only = st.checkbox(
                f"Watchlist ({len(st.session_state.watchlist)})",
                value=False,
                key="sig_top_wl_only",
            )

        with r6:
            min_r2 = st.slider(
                "Min R\u00b2",
                min_value=0.0,
                max_value=1.0,
                value=0.0,
                step=0.05,
                label_visibility="collapsed",
                key="sig_top_min_r2",
            )

        with r7:
            if st.button("\U0001f504 Refresh", use_container_width=True, key="btn_sig_refresh"):
                st.cache_data.clear()
                st.session_state.watchlist = load_watchlist_synced()
                st.session_state.notes = load_notes_synced()
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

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
            d1, d2, d3 = st.columns([1.2, 1.2, 3.6], gap="small")
            with d1:
                from_dt = st.date_input(
                    "From",
                    value=max(min_d, max_d - timedelta(days=7)),
                    min_value=min_d,
                    max_value=max_d,
                    key="sig_custom_from_date",
                )
            with d2:
                to_dt = st.date_input(
                    "To",
                    value=max_d,
                    min_value=min_d,
                    max_value=max_d,
                    key="sig_custom_to_date",
                )
            start_bound, end_bound = (to_dt, from_dt) if from_dt > to_dt else (from_dt, to_dt)
            selected_dates = [
                d for d in unique_dates
                if pd.notna(pd.to_datetime(d, errors="coerce"))
                and start_bound <= pd.to_datetime(d, errors="coerce").date() <= end_bound
            ]
            active_date_label = f"{start_bound.strftime('%Y-%m-%d')} \u2192 {end_bound.strftime('%Y-%m-%d')}"
            with d3:
                st.caption(f"R\u00b2 \u2265 {min_r2:.2f} \u00b7 Active: {active_date_label}")
        else:
            selected_dates = list(unique_dates)
            active_date_label = "All Dates" if date_period == "All Dates" else active_date_label
            st.caption(f"R\u00b2 \u2265 {min_r2:.2f} \u00b7 Active: {active_date_label}")
    else:
        st.info("No signals available.")
        selected_dates, selected_strategies, selected_readiness = [], [], []
        watchlist_only, min_r2 = False, 0.0

    df_view = df_all.copy()
    wl_upper_set = {str(s).strip().upper() for s in st.session_state.watchlist}
    if not df_view.empty:
        if selected_dates:
            df_view = df_view[df_view["Date"].isin(selected_dates)]
        df_view = df_view[df_view["Strategy"].isin(selected_strategies)] if selected_strategies else df_view.iloc[0:0]
        if selected_readiness:
            df_view["_readiness_bucket"] = df_view["Action"].apply(_classify_signal_readiness)
            df_view = df_view[df_view["_readiness_bucket"].isin(selected_readiness)].drop(columns=["_readiness_bucket"])
        else:
            df_view = df_view.iloc[0:0]
        df_view = df_view[df_view["R2"] >= min_r2]
        if watchlist_only:
            df_view = df_view[df_view["Symbol"].str.upper().isin(wl_upper_set)]

    if df_view.empty:
        st.info("No signals match the active filters.")
    else:
        table_df = (
            df_view[SIGNALS_TABLE_COLUMNS]
            .sort_values(by=["Date", "Hits", "R2"], ascending=[False, False, False])
            .copy()
        )
        raw_symbols_order = [str(s).strip().upper() for s in table_df["Symbol"].tolist()]
        table_df["Symbol"] = [_build_tv_link(s) for s in raw_symbols_order]
        table_df["Watchlist"] = [s in wl_upper_set for s in raw_symbols_order]
        table_df["Note"] = [bool(str(st.session_state.notes.get(s, "")).strip()) for s in raw_symbols_order]

        styled_table = style_signal_columns(table_df).format({
            "Vol": lambda v: _format_indian_number_str(str(int(round(_safe_float(v, 0.0))))),
            "1W_Vol": lambda v: _format_indian_number_str(str(int(round(_safe_float(v, 0.0))))),
        })
        disabled_cols = [c for c in table_df.columns if c not in {"Watchlist", "Note"}]

        edited_df = st.data_editor(
            styled_table,
            column_config={
                "Symbol": st.column_config.LinkColumn("Symbol", display_text=r".*symbol=(?:NSE%3A|NSE:)?([^&]+).*"),
                "Hits": st.column_config.NumberColumn("Hits", format="%d"),
                "LTP": st.column_config.NumberColumn("LTP", format="\u20b9%.2f"),
                "SL": st.column_config.NumberColumn("SL", format="\u20b9%.2f"),
                "Risk_Pct": st.column_config.NumberColumn("Risk%", format="%.1f%%"),
                "Dist_Pct": st.column_config.NumberColumn("Dist to 52WH%", format="%.1f%%"),
                "52W_Date": st.column_config.TextColumn("52W Date"),
                "R2": st.column_config.NumberColumn("R\u00b2", format="%.2f"),
                "RSI": st.column_config.NumberColumn("RSI", format="%.0f"),
                "Turnover": st.column_config.NumberColumn("Turnover", format="\u20b9%.1f Cr"),
                "MCap": st.column_config.NumberColumn("MCap", format="\u20b9%,.0f Cr"),
                "Vol": st.column_config.TextColumn("Vol"),
                "1W_Vol": st.column_config.TextColumn("1W Vol"),
                "Watchlist": st.column_config.CheckboxColumn("Watchlist"),
                "Note": st.column_config.CheckboxColumn("Note"),
            },
            disabled=disabled_cols,
            hide_index=True,
            use_container_width=True,
            height=640,
            key="signals_data_editor",
        )

        updated_watchlist = [str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]
        watchlist_changed = False
        for _, erow in edited_df.iterrows():
            sym = _extract_symbol_from_link(erow["Symbol"])
            checked_wl = bool(erow["Watchlist"])
            if checked_wl and sym not in updated_watchlist:
                updated_watchlist.append(sym)
                watchlist_changed = True
            elif not checked_wl and sym in updated_watchlist:
                updated_watchlist = [s for s in updated_watchlist if s != sym]
                watchlist_changed = True

        if watchlist_changed:
            st.session_state.watchlist = list(dict.fromkeys(updated_watchlist))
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
            if st.button("Edit Note", use_container_width=True, key="btn_edit_note_below"):
                st.session_state.editing_note_for = chosen_note_sym

        if chosen_note_sym and (
            st.session_state.editing_note_for == chosen_note_sym
            or st.session_state.notes.get(chosen_note_sym)
        ):
            with st.container(border=True):
                st.markdown(f"**Trade Plan Note \u2014 {chosen_note_sym}**")
                current_trade_note = st.session_state.notes.get(chosen_note_sym, "")
                draft_note = st.text_area(
                    f"Trade plan note for {chosen_note_sym}",
                    value=current_trade_note,
                    height=380,
                    label_visibility="collapsed",
                    key=f"inline_note_area_{chosen_note_sym}",
                )
                b_save, b_clear, b_close = st.columns([1, 1, 1])
                if b_save.button("Save Trade Note", type="primary", key=f"save_inline_note_{chosen_note_sym}"):
                    if draft_note.strip():
                        st.session_state.notes[chosen_note_sym] = draft_note.strip()
                    else:
                        st.session_state.notes.pop(chosen_note_sym, None)
                    save_notes_synced(st.session_state.notes)
                    st.success(f"Saved note for {chosen_note_sym}.")
                    st.rerun()
                if b_clear.button("Clear Note", key=f"clear_inline_note_{chosen_note_sym}"):
                    st.session_state.notes.pop(chosen_note_sym, None)
                    save_notes_synced(st.session_state.notes)
                    st.session_state.editing_note_for = None
                    st.rerun()
                if b_close.button("Close Editor", key=f"close_inline_note_{chosen_note_sym}"):
                    st.session_state.editing_note_for = None
                    st.rerun()

# ==============================================================================
# TAB 4: \U0001f3db\ufe0f INSTITUTIONAL SWING (FROM GOOGLE SHEET TAB "Sector_Quant")
# ==============================================================================
with tab_institutional:
    st.markdown("### \U0001f3db\ufe0f Institutional Swing (Sector_Quant)")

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
                "\U0001f504 Sync Sector_Quant",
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
            clean_inst_syms = [str(s).strip().upper() for s in df_inst_view["_Clean_Symbol"].tolist()]
            wl_upper_set = {str(s).strip().upper() for s in st.session_state.watchlist}

            display_inst_df["Watchlist"] = [s in wl_upper_set for s in clean_inst_syms]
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
                        col, format="\u20b9%,.0f Cr"
                    )
                elif any(k in cl for k in ["ltp", "sl", "tgt", "target", "entry", "price", "close"]):
                    if "pct" not in cl and "%" not in cl:
                        inst_col_config[col] = st.column_config.NumberColumn(
                            col, format="\u20b9%.2f"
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
                height=620,
                key="inst_swing_data_editor",
            )

            updated_inst_wl = [str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]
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
                    updated_inst_wl = [s for s in updated_inst_wl if s != sym]
                    inst_wl_changed = True

            if inst_wl_changed:
                st.session_state.watchlist = list(dict.fromkeys(updated_inst_wl))
                save_watchlist_synced(st.session_state.watchlist)
                st.rerun()

# ==============================================================================
# TAB 5: \u2b50 WATCHLIST (COMPACT 2-COLUMN COMMAND GRID + LIVE TV LTP + \u20b9500 MANDATE)
# ==============================================================================
with tab_watchlist:
    if not st.session_state.watchlist:
        st.info(
            "Your watchlist is empty. Check Watchlist in Dashboard, Signals, Live Stream, or Institutional Swing to shortlist symbols."
        )
    else:
        unique_wl_syms = list(
            dict.fromkeys(
                [str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]
            )
        )

        # Single batch TradingView India Scanner call + cached Deep Dive quant pack for inline Score & RS
        live_tv_quotes = _fetch_live_tv_quotes(tuple(sorted(unique_wl_syms)))
        wl_quant_map = _fetch_deep_dive_quant_pack(tuple(sorted(unique_wl_syms)))

        # Persist / reconcile Discovered_Price, Discovered_Date, Primary_Screener, Latest_LTP
        force_sync_now = bool(st.session_state.pop("wl_force_sync_flag", False))
        wl_meta_map = _ensure_watchlist_discovery_meta(
            unique_wl_syms,
            unified_df,
            live_tv_quotes,
            force_sheet_sync=force_sync_now,
        )

        # Build card models with screener confluence counts & per-screener \u20b9500 Mandate plans
        card_records: list[dict] = []
        in_profit_count = 0
        move_pcts: list[float] = []

        for sym in unique_wl_syms:
            m_info = wl_meta_map.get(sym, {})
            tv_q = live_tv_quotes.get(sym, {})

            disc_px = _safe_float(m_info.get("Discovered_Price", 0.0))
            disc_dt = str(m_info.get("Discovered_Date", "")).strip()
            latest_ltp = _safe_float(
                tv_q.get("ltp", 0.0), _safe_float(m_info.get("Latest_LTP", 0.0))
            )
            if latest_ltp <= 0:
                latest_ltp = disc_px

            delta_rs = (latest_ltp - disc_px) if (disc_px > 0 and latest_ltp > 0) else 0.0
            delta_pct = ((delta_rs / disc_px) * 100.0) if (disc_px > 0 and latest_ltp > 0) else 0.0
            if disc_px > 0 and latest_ltp > 0:
                move_pcts.append(delta_pct)
                if delta_rs > 0:
                    in_profit_count += 1

            # Collect distinct ranked screeners triggered for this symbol + latest structural SL per rank
            sym_ev = (
                unified_df[unified_df["Symbol"] == sym].copy()
                if not unified_df.empty
                else pd.DataFrame()
            )
            rank_to_sl: dict[int, float] = {}
            if not sym_ev.empty:
                sym_ev_sorted = sym_ev.sort_values(by=["Date"], ascending=[False])
                for _, er in sym_ev_sorted.iterrows():
                    rk_val = er.get("Rank")
                    if pd.isna(rk_val):
                        continue
                    rk_int = int(rk_val)
                    sl_v = _safe_float(er.get("SL", 0.0))
                    if rk_int not in rank_to_sl:
                        rank_to_sl[rk_int] = sl_v
                    elif rank_to_sl[rk_int] <= 0 and sl_v > 0:
                        rank_to_sl[rk_int] = sl_v

            triggered_ranks = sorted(rank_to_sl.keys())
            is_gold_confluence = len(triggered_ranks) >= 2

            atr_14 = _safe_float(tv_q.get("atr", 0.0))
            ema_20 = _safe_float(tv_q.get("ema20", 0.0))
            sma_20 = _safe_float(tv_q.get("sma20", 0.0))

            plans: list[dict] = []
            if triggered_ranks:
                for rk in triggered_ranks:
                    lbl = RANK_META_BY_NUM[rk]["compact_label"]
                    plans.append(
                        _compute_screener_mandate_plan(
                            rank=rk,
                            screener_label=lbl,
                            entry_price=latest_ltp,
                            sheet_sl=rank_to_sl.get(rk, 0.0),
                            atr_14=atr_14,
                            sma_20=sma_20,
                            ema_20=ema_20,
                        )
                    )
            else:
                prim_lbl = str(m_info.get("Primary_Screener", "")).strip() or "Manual"
                plans.append(
                    _compute_screener_mandate_plan(
                        rank=None,
                        screener_label=prim_lbl,
                        entry_price=latest_ltp,
                        sheet_sl=0.0,
                        atr_14=atr_14,
                        sma_20=sma_20,
                        ema_20=ema_20,
                    )
                )

            card_records.append({
                "sym": sym,
                "is_gold": is_gold_confluence,
                "screener_count": len(triggered_ranks),
                "best_rank": triggered_ranks[0] if triggered_ranks else 99,
                "disc_px": disc_px,
                "disc_dt": disc_dt,
                "latest_ltp": latest_ltp,
                "delta_rs": delta_rs,
                "delta_pct": delta_pct,
                "tv_q": tv_q,
                "plans": plans,
            })

        # Sort Gold Confluence stocks (2+ screeners) to the top, then by screener count, best rank, and symbol
        card_records.sort(
            key=lambda x: (
                0 if x["is_gold"] else 1,
                -x["screener_count"],
                x["best_rank"],
                x["sym"],
            )
        )

        gold_count = sum(1 for c in card_records if c["is_gold"])
        avg_move_pct = (sum(move_pcts) / len(move_pcts)) if move_pcts else 0.0
        avg_move_cls = "hnr-kpi-green" if avg_move_pct >= 0 else "hnr-kpi-red"
        avg_move_sign = "+" if avg_move_pct > 0 else ""

        # Top Control Row: Global Refresh Button + Executive KPI Bar
        wl_hdr_btn_col, wl_hdr_kpi_col = st.columns([1.45, 3.55], gap="small")
        with wl_hdr_btn_col:
            if st.button(
                "\U0001f504 Refresh Live LTP & Recompute Sizing",
                type="primary",
                use_container_width=True,
                key="btn_wl_refresh_live_sizing",
            ):
                _fetch_live_tv_quotes.clear()
                st.session_state["wl_force_sync_flag"] = True
                st.rerun()

        with wl_hdr_kpi_col:
            st.markdown(
                f"""
                <div class="hnr-kpi-bar">
                  <div class="hnr-kpi-group">
                    <span class="hnr-kpi-item">\u2b50 Shortlisted: <span class="hnr-kpi-num">{len(card_records)}</span></span>
                    <span class="hnr-kpi-item">\u26a1 Gold Confluence (2+): <span class="hnr-kpi-gold">{gold_count}</span></span>
                    <span class="hnr-kpi-item">\U0001f4c8 In Profit vs Discovered: <span class="hnr-kpi-green">{in_profit_count}/{len(card_records)}</span></span>
                    <span class="hnr-kpi-item">\U0001f4ca Avg Move: <span class="{avg_move_cls}">{avg_move_sign}{avg_move_pct:.2f}%</span></span>
                  </div>
                  <div style="font-size:0.74rem;color:#cbd5e1;">
                    \u20b9500 Mandate: \u20b9450 Risk + \u20b950 Buffer
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Render 2-Column Side-by-Side Command Card Grid
        for row_start in range(0, len(card_records), 2):
            grid_cols = st.columns(2, gap="small")
            for col_offset in range(2):
                rec_idx = row_start + col_offset
                if rec_idx >= len(card_records):
                    break
                rec = card_records[rec_idx]
                sym = rec["sym"]
                tv_q = rec["tv_q"]
                tv_url = _build_tv_link(sym)
                has_existing_note = bool(str(st.session_state.notes.get(sym, "")).strip())
                is_editing_this = st.session_state.wl_editing_note_for == sym

                card_cls = "wl-cmd-card wl-cmd-card-gold" if rec["is_gold"] else "wl-cmd-card"
                gold_badge_html = (
                    f"<span class='wl-gold-badge'>\u26a1 {rec['screener_count']}x</span>"
                    if rec["is_gold"]
                    else ""
                )
                w_qm = wl_quant_map.get(sym, {})
                w_rs = _safe_float(w_qm.get("rs_vs_nifty_20d", 0.0))
                w_bar = _safe_float(w_qm.get("bar_range_pct", 0.0))
                w_plan0 = rec["plans"][0] if rec["plans"] else {"risk_pct": 2.0, "shares": 1, "entry": rec["latest_ltp"], "sl": 0.0}
                w_score, _, _ = _score_deep_dive_execution(
                    ranks=([rec["best_rank"]] if rec["best_rank"] < 99 else []),
                    risk_pct=w_plan0["risk_pct"],
                    shares=w_plan0["shares"],
                    q_metrics=w_qm,
                    sector_cluster_cnt=1,
                    sentiment={"score": 0, "block_deal_buzz": False},
                )
                w_sc_cls = "dd-b-green" if w_score >= 70 else ("dd-b-amber" if w_score >= 56 else "dd-b-red")
                w_rs_cls = "dd-b-green" if w_rs >= 0 else "dd-b-red"
                gold_badge_html += f" <span class='dd-badge {w_sc_cls}' style='margin:0;'>Score {w_score}</span> <span class='dd-badge {w_rs_cls}' style='margin:0;'>RS {w_rs:+.1f}%</span>"
                if rec["latest_ltp"] >= 4500.0 or w_bar > 4.50:
                    retrace_px = round((rec["latest_ltp"] + w_plan0["sl"]) / 2.0, 2) if w_plan0["sl"] > 0 else round(rec["latest_ltp"] * 0.98, 2)
                    gold_badge_html += f" <span class='dd-badge dd-b-amber' style='margin:0;'>HALF-BAR LIMIT Rs.{retrace_px:,.1f}</span>"

                # Compact header action buttons centered in header row
                note_lbl = "\U0001f4dd Edit Note" if has_existing_note else "\U0001f4dd Note"
                note_active_cls = " is-active" if is_editing_this else ""
                hdr_actions_html = (
                    f"<div class='wl-hdr-actions'>"
                    f"<a class='wl-hdr-btn wl-hdr-btn-note{note_active_cls}' href='#wlnote:{html.escape(sym, quote=True)}' "
                    f"title='Add or edit trade note for {html.escape(sym, quote=True)}'>{note_lbl}</a>"
                    f"<a class='wl-hdr-btn wl-hdr-btn-del' href='#wldel:{html.escape(sym, quote=True)}' "
                    f"title='Remove {html.escape(sym, quote=True)} from Watchlist'>\U0001f5d1\ufe0f Del</a>"
                    f"</div>"
                )

                # Compact live technical indicators pill (Intraday %, RSI, Dist to 52WH, ATR)
                tech_bits: list[str] = []
                if tv_q:
                    day_chg = _safe_float(tv_q.get("change_pct", 0.0))
                    day_clr = "#15803d" if day_chg >= 0 else "#b91c1c"
                    day_sgn = "+" if day_chg > 0 else ""
                    tech_bits.append(f"<span style='color:{day_clr};'>1D {day_sgn}{day_chg:.1f}%</span>")
                    rsi_v = _safe_float(tv_q.get("rsi", 0.0))
                    if rsi_v > 0:
                        tech_bits.append(f"RSI {rsi_v:.0f}")
                    h52 = _safe_float(tv_q.get("high_52w", 0.0))
                    if h52 > 0 and rec["latest_ltp"] > 0:
                        dist_52 = abs(((rec["latest_ltp"] - h52) / h52) * 100.0)
                        tech_bits.append(f"52WH -{dist_52:.1f}%")
                    atr_v = _safe_float(tv_q.get("atr", 0.0))
                    if atr_v > 0:
                        tech_bits.append(f"ATR {atr_v:.1f}")
                tech_html = " \u00b7 ".join(tech_bits)

                # Price & Performance Strip
                disc_mmdd = rec["disc_dt"][5:10] if len(rec["disc_dt"]) >= 10 else (rec["disc_dt"] or "--")
                disc_px_str = f"\u20b9{rec['disc_px']:,.2f}" if rec["disc_px"] > 0 else "\u2014"
                ltp_str = f"\u20b9{rec['latest_ltp']:,.2f}" if rec["latest_ltp"] > 0 else "\u2014"
                d_rs = rec["delta_rs"]
                d_pct = rec["delta_pct"]
                if d_rs > 0.005:
                    delta_cls = "wl-delta-pill wl-delta-pos"
                    delta_txt = f"\u0394 +{d_rs:,.2f} (+{d_pct:.2f}%)"
                elif d_rs < -0.005:
                    delta_cls = "wl-delta-pill wl-delta-neg"
                    delta_txt = f"\u0394 {d_rs:,.2f} ({d_pct:.2f}%)"
                else:
                    delta_cls = "wl-delta-pill wl-delta-flat"
                    delta_txt = "\u0394 0.00 (0.00%)"

                # 8-Column Per-Screener \u20b9500 Mandate Position Sizing Mini-Table
                sizing_rows_html: list[str] = []
                for pl in rec["plans"]:
                    cap_str = f"\u20b9{_format_indian_number_str(str(int(round(pl['cap_req']))))}" if pl["cap_req"] > 0 else "\u2014"
                    max_loss_str = f"\u20b9{pl['max_loss']:,.0f}" if pl["max_loss"] > 0 else "\u2014"
                    gain_2r_str = f"\u20b9{pl['gain_2r']:,.0f}" if pl["gain_2r"] > 0 else "\u2014"
                    sizing_rows_html.append(
                        f"<tr>"
                        f"<td style='font-weight:700;'>{html.escape(pl['screener'])}</td>"
                        f"<td>\u20b9{pl['entry']:,.2f}</td>"
                        f"<td class='wl-sl-txt'>\u20b9{pl['sl']:,.2f} ({pl['risk_pct']:.2f}%)</td>"
                        f"<td class='wl-tgt-txt'>\u20b9{pl['target']:,.2f}</td>"
                        f"<td class='wl-qty-txt'>{pl['shares']}</td>"
                        f"<td>{cap_str}</td>"
                        f"<td class='wl-sl-txt'>{max_loss_str}</td>"
                        f"<td class='wl-tgt-txt'>{gain_2r_str}</td>"
                        f"</tr>"
                    )

                note_preview_html = ""
                if has_existing_note and not is_editing_this:
                    first_line = str(st.session_state.notes.get(sym, "")).splitlines()[0]
                    note_preview_html = (
                        f"<div class='wl-note-preview'>\U0001f4dd {html.escape(first_line[:95])}</div>"
                    )

                with grid_cols[col_offset]:
                    st.markdown(
                        f"""
                        <div class="{card_cls}">
                          <div class="wl-cmd-top">
                            <div style="display:flex;align-items:center;gap:0.35rem;flex-wrap:wrap;">
                              <a class="wl-sym-link" href="{html.escape(tv_url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(sym)} \u2197</a>
                              {gold_badge_html}
                            </div>
                            {hdr_actions_html}
                            <div class="wl-meta-pills">{tech_html}</div>
                          </div>
                          <div class="wl-price-strip">
                            <span>\U0001f4cc Discovered ({html.escape(disc_mmdd)}): <b>{disc_px_str}</b> \u2192 \U0001f4e1 Latest LTP: <b>{ltp_str}</b></span>
                            <span class="{delta_cls}">{html.escape(delta_txt)}</span>
                          </div>
                          <table class="wl-sizing-table">
                            <thead>
                              <tr>
                                <th>Screener Logic</th>
                                <th>Entry</th>
                                <th>SL (Risk%)</th>
                                <th>2R Target</th>
                                <th>Shares</th>
                                <th>Cap Req</th>
                                <th>Max Loss</th>
                                <th>2R Gain</th>
                              </tr>
                            </thead>
                            <tbody>
                              {''.join(sizing_rows_html)}
                            </tbody>
                          </table>
                          {note_preview_html}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    if is_editing_this:
                        existing_txt = st.session_state.notes.get(sym, "")
                        wl_note_draft = st.text_area(
                            f"Note for {sym}",
                            value=existing_txt,
                            height=130,
                            placeholder="Enter trade plan, entry trigger, SL, target, or thesis...",
                            label_visibility="collapsed",
                            key=f"wl_note_textarea_{rec_idx}_{sym}",
                        )
                        n_save, n_clear, n_cancel = st.columns([1, 1, 1], gap="small")
                        if n_save.button(
                            "Save Note",
                            type="primary",
                            key=f"wl_save_note_{rec_idx}_{sym}",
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
                            key=f"wl_clear_note_{rec_idx}_{sym}",
                            use_container_width=True,
                        ):
                            st.session_state.notes.pop(sym, None)
                            save_notes_synced(st.session_state.notes)
                            st.session_state.wl_editing_note_for = None
                            st.rerun()
                        if n_cancel.button(
                            "Close",
                            key=f"wl_close_note_{rec_idx}_{sym}",
                            use_container_width=True,
                        ):
                            st.session_state.wl_editing_note_for = None
                            st.rerun()

# ==============================================================================
# TAB 6: DEEP DIVE (EXECUTION SCORECARD, FUNDAMENTALS, EVENT RISK & SENTIMENT)
# ==============================================================================
with tab_deep_dive:
    shortlisted_syms = list(
        dict.fromkeys(
            [str(s).strip().upper() for s in st.session_state.watchlist if str(s).strip()]
        )
    )
    if not shortlisted_syms:
        st.info(
            "No shortlisted stocks yet. Add stocks to your Watchlist from Dashboard, Signals, Live Stream, or Institutional Swing to run Deep Dive analytics."
        )
    else:
        dd_top1, dd_top2 = st.columns([1.4, 3.6], gap="small")
        with dd_top1:
            if st.button(
                "Refresh Deep Dive Analytics",
                type="primary",
                use_container_width=True,
                key="btn_refresh_deep_dive",
            ):
                _fetch_deep_dive_quant_pack.clear()
                _fetch_tv_sector_industry_ranks.clear()
                _fetch_social_forum_sentiment.clear()
                _fetch_live_tv_quotes.clear()
                st.rerun()

        with st.spinner("Computing Execution Scorecards, Sector Ranks, Fundamentals & Latest 14D Sentiment..."):
            dd_tv_quotes = _fetch_live_tv_quotes(tuple(sorted(shortlisted_syms)))
            dd_quant_map = _fetch_deep_dive_quant_pack(tuple(sorted(shortlisted_syms)))
            dd_rank_map = _fetch_tv_sector_industry_ranks(tuple(sorted(shortlisted_syms)))
            dd_sent_map = {s: _fetch_social_forum_sentiment(s) for s in shortlisted_syms}

        sector_counts: dict[str, int] = {}
        for s in shortlisted_syms:
            sec = dd_rank_map.get(s, {}).get("sector") or dd_quant_map.get(s, {}).get("sector", "Unknown")
            if sec and sec != "Unknown":
                sector_counts[sec] = sector_counts.get(sec, 0) + 1

        dd_cards_data: list[dict] = []
        for sym in shortlisted_syms:
            qm = dd_quant_map.get(sym, {})
            rm = dd_rank_map.get(sym, {})
            tv_q = dd_tv_quotes.get(sym, {})
            sent = dd_sent_map.get(sym, {"score": 0, "label": "NEUTRAL", "post_count": 0, "posts": [], "block_deal_buzz": False})

            sym_ev = unified_df[unified_df["Symbol"] == sym].copy() if not unified_df.empty else pd.DataFrame()
            ranks_hit = sorted({int(r) for r in sym_ev["Rank"].dropna().tolist()}) if not sym_ev.empty else []
            best_sl = 0.0
            if not sym_ev.empty:
                sl_vals = [_safe_float(v, 0.0) for v in sym_ev.sort_values(by=["Date"], ascending=[False])["SL"].tolist() if _safe_float(v, 0.0) > 0]
                if sl_vals:
                    best_sl = sl_vals[0]

            ltp_val = _safe_float(tv_q.get("ltp", 0.0)) or _safe_float(qm.get("ltp", 0.0))
            plan = _compute_screener_mandate_plan(
                rank=(ranks_hit[0] if ranks_hit else None),
                screener_label=(RANK_META_BY_NUM[ranks_hit[0]]["compact_label"] if ranks_hit else "Manual"),
                entry_price=ltp_val,
                sheet_sl=best_sl,
                atr_14=_safe_float(tv_q.get("atr", 0.0)),
                sma_20=_safe_float(tv_q.get("sma20", 0.0)),
                ema_20=_safe_float(tv_q.get("ema20", 0.0)),
            )

            sec_name = rm.get("sector") or qm.get("sector", "Unknown")
            sec_cnt = sector_counts.get(sec_name, 0)
            exec_score, mandate_fit, verdict = _score_deep_dive_execution(
                ranks=ranks_hit,
                risk_pct=plan["risk_pct"],
                shares=plan["shares"],
                q_metrics=qm,
                sector_cluster_cnt=sec_cnt,
                sentiment=sent,
            )

            dd_cards_data.append({
                "sym": sym,
                "score": exec_score,
                "mandate_fit": mandate_fit,
                "verdict": verdict,
                "ranks": ranks_hit,
                "plan": plan,
                "qm": qm,
                "rm": rm,
                "tv_q": tv_q,
                "sent": sent,
                "sec_cnt": sec_cnt,
            })

        dd_cards_data.sort(key=lambda x: (x["score"], len(x["ranks"]), x["sym"]), reverse=True)
        top_pick = dd_cards_data[0]["sym"] if dd_cards_data else "N/A"
        top_score = dd_cards_data[0]["score"] if dd_cards_data else 0
        event_warn_cnt = sum(1 for c in dd_cards_data if c["qm"].get("event_flags") or c["sent"].get("block_deal_buzz"))

        with dd_top2:
            st.markdown(
                f"""
                <div class="hnr-kpi-bar">
                  <div class="hnr-kpi-group">
                    <span class="hnr-kpi-item">Shortlisted: <span class="hnr-kpi-num">{len(dd_cards_data)}</span></span>
                    <span class="hnr-kpi-item">#1 Ranked Pick: <span class="hnr-kpi-green">{html.escape(top_pick)} ({top_score}/100)</span></span>
                    <span class="hnr-kpi-item">Event / Deal Alerts: <span class="hnr-kpi-gold">{event_warn_cnt}</span></span>
                  </div>
                  <div style="font-size:0.78rem;color:#cbd5e1;">
                    100-Pt Execution Scorecard | Ranked Highest to Lowest
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        for row_idx in range(0, len(dd_cards_data), 2):
            dd_cols = st.columns(2, gap="small")
            for c_off in range(2):
                idx_c = row_idx + c_off
                if idx_c >= len(dd_cards_data):
                    break
                c = dd_cards_data[idx_c]
                sym = c["sym"]
                qm = c["qm"]
                rm = c["rm"]
                pl = c["plan"]
                sent = c["sent"]
                tv_url = _build_tv_link(sym)

                score_v = c["score"]
                card_cls = "dd-card dd-card-aplus" if score_v >= 80 else ("dd-card dd-card-warn" if (qm.get("event_flags") or _safe_float(qm.get("gap_pct", 0.0)) > 2.0) else "dd-card")
                score_cls = "dd-score-hi" if score_v >= 80 else ("dd-score-md" if score_v >= 65 else "dd-score-lo")

                sec_lbl = rm.get("sector") or qm.get("sector", "Unknown")
                ind_lbl = rm.get("industry") or qm.get("industry", "Unknown")
                sec_rk = rm.get("sector_rank", "N/A")
                ind_rk = rm.get("industry_rank", "N/A")
                idx_tags = _get_index_membership(sym, _safe_float(rm.get("mcap_cr", 0.0)))
                idx_pills_html = "".join(f"<span class='dd-idx-pill'>{html.escape(t)}</span>" for t in idx_tags)

                badges: list[str] = []
                mf_cls = "dd-b-green" if c["mandate_fit"].startswith("A") else ("dd-b-amber" if c["mandate_fit"].startswith("B") else "dd-b-red")
                badges.append(f"<span class='dd-badge {mf_cls}'>{html.escape(c['mandate_fit'])}</span>")

                cs_tag = str(qm.get("clear_sky_tag", "N/A"))
                cs_cls = "dd-b-green" if ("BLUE" in cs_tag or "CLEAR" in cs_tag) else ("dd-b-amber" if "MOD" in cs_tag else "dd-b-red")
                badges.append(f"<span class='dd-badge {cs_cls}'>{html.escape(cs_tag)}</span>")

                gap_v = _safe_float(qm.get("gap_pct", 0.0))
                if gap_v > 2.0:
                    badges.append(f"<span class='dd-badge dd-b-red'>GAP EXHAUSTED +{gap_v:.1f}%</span>")
                else:
                    badges.append(f"<span class='dd-badge dd-b-blue'>GAP {gap_v:+.1f}% OK</span>")

                for ef in qm.get("event_flags", []):
                    badges.append(f"<span class='dd-badge dd-b-red'>{html.escape(ef)}</span>")
                if sent.get("block_deal_buzz"):
                    badges.append("<span class='dd-badge dd-b-amber'>BLOCK/BULK DEAL BUZZ</span>")
                if not qm.get("event_flags") and not sent.get("block_deal_buzz"):
                    badges.append("<span class='dd-badge dd-b-slate'>NO IMMINENT EVENT RISK</span>")

                room_v = _safe_float(qm.get("room_to_run_pct", 0.0))
                room_str = "Blue Sky" if room_v >= 90.0 else f"+{room_v:.1f}% (Rs.{_safe_float(qm.get('next_supply_price', 0.0)):,.1f})"
                rs_v = _safe_float(qm.get("rs_vs_nifty_20d", 0.0))
                cir_v = _safe_float(qm.get("cir", 0.0))
                rvol_v = _safe_float(qm.get("rvol_20d", 0.0))
                bar_v = _safe_float(qm.get("bar_range_pct", 0.0))
                earn_str = qm.get("earnings_date") or "None < 7D"
                exdiv_str = qm.get("ex_div_date") or "None < 7D"

                qoq_r = qm.get("qoq_rev_pct")
                yoy_r = qm.get("yoy_rev_pct")
                prof_g = qm.get("profit_growth_pct")
                eps_g = qm.get("eps_growth_pct")
                ocf_v = qm.get("ocf_cr")

                fund_html = (
                    f"<div class='dd-fund-row'>"
                    f"<span class='dd-fund-item'>{_traffic_dot(qoq_r, 5.0, 0.0)} QoQ Rev: {f'{qoq_r:+.1f}%' if qoq_r is not None else 'N/A'}</span>"
                    f"<span class='dd-fund-item'>{_traffic_dot(yoy_r, 10.0, 0.0)} YoY Rev: {f'{yoy_r:+.1f}%' if yoy_r is not None else 'N/A'}</span>"
                    f"<span class='dd-fund-item'>{_traffic_dot(prof_g, 10.0, 0.0)} Profit: {f'{prof_g:+.1f}%' if prof_g is not None else 'N/A'}</span>"
                    f"<span class='dd-fund-item'>{_traffic_dot(eps_g, 10.0, 0.0)} EPS: {f'{eps_g:+.1f}%' if eps_g is not None else 'N/A'}</span>"
                    f"<span class='dd-fund-item'>{_traffic_dot(ocf_v, 100.0, 0.0)} Cashflow: {f'Rs.{ocf_v:,.0f} Cr' if ocf_v is not None else 'N/A'}</span>"
                    f"</div>"
                )

                s_lbl = sent.get("label", "NEUTRAL")
                s_scr = sent.get("score", 0)
                s_cls = "dd-b-green" if s_lbl == "BULLISH" else ("dd-b-red" if s_lbl == "BEARISH" else "dd-b-slate")
                post_rows = []
                for p in sent.get("posts", [])[:3]:
                    p_title = html.escape(p["title"][:88])
                    p_dt_tag = html.escape(p.get("date_tag", "Recent"))
                    if p.get("url"):
                        post_rows.append(
                            f"<div class='dd-post-item'><b>[{p_dt_tag}]</b> "
                            f"<a class='dd-post-link' href='{html.escape(p['url'], quote=True)}' target='_blank' rel='noopener noreferrer'>{p_title}</a></div>"
                        )
                    else:
                        post_rows.append(f"<div class='dd-post-item'><b>[{p_dt_tag}]</b> {p_title}</div>")
                if not post_rows:
                    post_rows.append("<div class='dd-post-item' style='color:#64748b;'>No news or forum chatter in the last 14 days.</div>")

                with dd_cols[c_off]:
                    st.markdown(
                        f"""
                        <div class="{card_cls}">
                          <div class="dd-hdr">
                            <div>
                              <div>
                                <a class="dd-sym" href="{html.escape(tv_url, quote=True)}" target="_blank" rel="noopener noreferrer">#{idx_c + 1} {html.escape(sym)} \u2197</a>
                                {idx_pills_html}
                              </div>
                              <div style="font-size:0.8rem;color:#475569;margin-top:0.1rem;">
                                Sector: <b>{html.escape(sec_lbl)} ({html.escape(sec_rk)})</b> | Industry: <b>{html.escape(ind_lbl)} ({html.escape(ind_rk)})</b>
                              </div>
                            </div>
                            <span class="dd-score-pill {score_cls}">Score: {score_v}/100</span>
                          </div>
                          <div style="margin-bottom:0.34rem;">{''.join(badges)}</div>
                          <div class="dd-grid">
                            <div class="dd-metric-box">
                              <div class="dd-m-lbl">Rs.500 Mandate Fit</div>
                              <div class="dd-m-val">Qty {pl['shares']} @ Rs.{pl['entry']:,.2f}</div>
                              <div class="dd-m-sub">SL Rs.{pl['sl']:,.2f} ({pl['risk_pct']:.1f}%) | Bar {bar_v:.1f}%</div>
                            </div>
                            <div class="dd-metric-box">
                              <div class="dd-m-lbl">Clear Sky to 2R</div>
                              <div class="dd-m-val">{html.escape(room_str)}</div>
                              <div class="dd-m-sub">2R Tgt: Rs.{pl['target']:,.2f}</div>
                            </div>
                            <div class="dd-metric-box">
                              <div class="dd-m-lbl">RS vs Nifty (20D)</div>
                              <div class="dd-m-val" style="color:{'#15803d' if rs_v >= 0 else '#b91c1c'};">{rs_v:+.1f}%</div>
                              <div class="dd-m-sub">CIR: {cir_v:.2f} | RVOL: {rvol_v:.2f}x</div>
                            </div>
                          </div>
                          <div class="dd-sec-box">
                            <div class="dd-sec-title">
                              <span>Corporate Action, Fundamentals &amp; Event-Risk Audit</span>
                              <span style="color:#64748b;font-weight:600;">Earnings: {html.escape(earn_str)} | Ex-Div: {html.escape(exdiv_str)}</span>
                            </div>
                            {fund_html}
                          </div>
                          <div class="dd-sec-box">
                            <div class="dd-sec-title">
                              <span>Latest 14D Trader Forum &amp; News Sentiment ({sent.get('post_count', 0)} mentions)</span>
                              <span class="dd-badge {s_cls}" style="margin:0;">{s_lbl} ({s_scr:+d})</span>
                            </div>
                            {''.join(post_rows)}
                          </div>
                          <div class="dd-verdict-bar">
                            <span>EXECUTION VERDICT: {html.escape(c['verdict'])}</span>
                            <span style="color:#38bdf8;">Engines: {len(c['ranks'])}x</span>
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

# ==============================================================================
# TAB 6: \U0001f4dd NOTES
# ==============================================================================
with tab_notes:
    st.markdown("### \U0001f4dd Saved Signal Notes")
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
                            (("\u25b8 " if is_sel1 else "") + str(sym1)),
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
                                (("\u25b8 " if is_sel2 else "") + str(sym2)),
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
                        f'<a class="notes-sym-link" href="{tv_href}" target="_blank" rel="noopener noreferrer">{active_note_sym} \u2197</a>',
                        unsafe_allow_html=True,
                    )
                with del_col:
                    if st.button(
                        "\U0001f5d1\ufe0f Delete Note",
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
                    m_sig = df_all[df_all["Symbol"].str.upper() == active_note_sym]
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
