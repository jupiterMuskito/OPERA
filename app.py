from __future__ import annotations

import base64
import io
import uuid
import zipfile
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st
from pandas.io.formats.style import Styler

from opera import auth, config, dashboard, dcs_connector, exports, formula, operational, pipelines, risk_store, storage
from opera.risk_engine import collect_hazards, make_serial
from opera.risk_pdf import build_pdf
from opera.version import get_version, version_badge_html

APP_ICON = Path(__file__).resolve().parent / "assets" / "opera_x_icon.png"
DANGOTE_LOGO = Path(__file__).resolve().parent / "assets" / "dangote_group_logo.webp"
VISION_2030_LOGO = Path(__file__).resolve().parent / "assets" / "dangote_vision_2030.webp"
VISION_2030_COMPACT = Path(__file__).resolve().parent / "assets" / "dangote_vision_2030_compact.webp"
st.set_page_config(page_title="OPERA-X", page_icon=str(APP_ICON), layout="wide", initial_sidebar_state="collapsed")
PAGES = [
    "OPERA-X Home", "Plant Overview", "Equipment Overview", "Operations Dashboard", "Operating Parameters",
    "Operational Data Pipeline", "Process Optimization", "Event Log", "Lesson Bank", "Job Risk Assessment", "Admin / Super Admin",
]
NAV_LABELS = {
    "OPERA-X Home": "Home",
    "Plant Overview": "Plant",
    "Equipment Overview": "Equipment",
    "Operations Dashboard": "KPI's",
    "Operating Parameters": "Parameters",
    "Operational Data Pipeline": "Data Pipeline",
    "Process Optimization": "Optimization",
    "Event Log": "Event Log",
    "Lesson Bank": "Lessons",
    "Job Risk Assessment": "Risk Assessment",
    "Admin / Super Admin": "Admin",
}
MODULE_CATEGORIES = {
    "Operational Data": [
        "Plant Overview", "Equipment Overview", "Operations Dashboard", "Operating Parameters",
        "Operational Data Pipeline", "Process Optimization",
    ],
    "Operational Knowledge": ["Event Log", "Lesson Bank", "Job Risk Assessment"],
}


@lru_cache(maxsize=8)
def asset_data_uri(path: Path) -> str:
    """Encode a packaged brand asset for reliable display behind either proxy."""
    mime = {
        ".webp": "image/webp",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
    }.get(path.suffix.lower(), "application/octet-stream")
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def styles() -> None:
    st.markdown(
        """
<style id="operax-app-styles">
:root{
  --blue:#1857C9;--blue-dark:#174A9B;--red:#CF3430;--text:#152238;--muted:#48597A;
  --bg:#EEF3FA;--panel:#FFFFFF;--panel-alt:#F7F9FD;--border:#C9D8EC;--border-soft:#DCE7F4;
}
html,body,[class*="css"]{font-family:"IBM Plex Sans","Segoe UI",Arial,sans-serif;color:var(--text)}
.stApp{background:var(--bg)}
[data-testid="stHeader"]{height:0;background:transparent}
[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none}
[data-testid="stSidebar"]{display:none}
.block-container{padding:0 .35rem 3rem;max-width:none}
.block-container>[data-testid="stVerticalBlock"]>[data-testid="stElementContainer"]:has(#operax-app-styles){display:none}
.block-container [data-testid="stElementContainer"]:has([data-testid="operax-page-marker"]){display:none}
.block-container [data-testid="stElementContainer"]:has([data-testid="risk-generation-marker"]){display:none}
.st-key-brand_ribbon{position:sticky;top:0;z-index:1003;min-height:68px;background:#fff;border:0;border-bottom:1px solid #E4E8EF;border-radius:0!important;box-shadow:0 2px 7px rgba(20,32,46,.06);overflow:visible!important;pointer-events:none}
.opera-brandbar{height:68px;display:flex;align-items:center;justify-content:space-between;gap:1.25rem;padding:0 1.1rem;background:#fff;box-sizing:border-box}
.opera-brand-left{min-width:0;display:flex;align-items:center;gap:1rem}.opera-dangote-logo{width:58px;height:48px;object-fit:contain}.opera-wordmark{font-size:1.55rem;font-weight:900;letter-spacing:-.035em;white-space:nowrap}.opera-wordmark .opera{color:var(--blue)}.opera-wordmark .x{color:#D7262F}.opera-brand-divider{height:32px;width:1px;background:#CDD3DE}.opera-tagline{color:#4C566B;font-size:.88rem;font-weight:650;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.opera-vision-block{width:145px;min-width:145px;height:64px;display:flex;flex-direction:column;align-items:center;justify-content:center;padding-top:2px}.opera-vision-block img{width:132px;height:43px;object-fit:contain}.opera-vision-block .version{font-size:.66rem;line-height:1;color:#7B8391;font-weight:650;letter-spacing:.02em;margin-top:-1px}
.st-key-primary_navigation{position:sticky;top:68px;z-index:1002;background:var(--blue);height:52px;min-height:52px;box-sizing:border-box;padding:0 .65rem;margin-top:-16px;border:0;border-radius:0!important;box-shadow:0 3px 8px rgba(24,87,201,.20);overflow:visible!important}
.st-key-primary_navigation>[data-testid="stLayoutWrapper"],.st-key-primary_navigation>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]{height:52px;min-height:52px}
.st-key-primary_navigation [data-testid="stHorizontalBlock"]{gap:.18rem;align-items:center;flex-wrap:nowrap}
.st-key-primary_navigation [data-testid="stColumn"]>[data-testid="stVerticalBlock"]{gap:0;justify-content:center}
.st-key-desktop_navigation{display:block;height:52px!important;min-height:52px;padding:0!important;margin:0!important;overflow:visible!important}
.st-key-desktop_navigation [data-testid="stRadio"]{height:52px;min-height:52px;margin:0;padding:0}
.st-key-desktop_navigation [role="radiogroup"]{display:flex;flex-flow:row nowrap;align-items:center;gap:0;height:52px;min-height:52px;background:transparent}
.st-key-desktop_navigation label[data-testid="stRadioOption"]{position:relative;display:flex;align-items:center;justify-content:center;flex:0 0 auto;height:52px;min-height:52px;width:auto;padding:0 13px;margin:0;border:0;border-radius:0;background:transparent;color:#E8E9F2;font-size:14px;font-weight:700;white-space:nowrap;box-sizing:border-box;cursor:pointer}
.st-key-desktop_navigation label[data-testid="stRadioOption"]>div>div:first-child{display:none!important}
.st-key-desktop_navigation label[data-testid="stRadioOption"] p{font-size:14px;font-weight:700;color:inherit;white-space:nowrap}
.st-key-desktop_navigation label[data-testid="stRadioOption"]:hover{background:rgba(255,255,255,.08);color:#fff}
.st-key-desktop_navigation label[data-testid="stRadioOption"]:has(input:checked){background:transparent;color:#fff;border-bottom:4px solid #D7262F}
.st-key-desktop_navigation label[data-testid="stRadioOption"]:nth-child(2),.st-key-desktop_navigation label[data-testid="stRadioOption"]:nth-child(8),.st-key-desktop_navigation label[data-testid="stRadioOption"]:nth-child(11){border-left:1px solid rgba(255,255,255,.28)}
.st-key-mobile_navigation{display:none}
.st-key-notifications_menu button,.st-key-user_menu [data-testid="stPopoverButton"]{height:38px;min-height:38px;border:0;background:transparent;color:#fff;box-shadow:none;white-space:nowrap;position:relative}
.st-key-notifications_menu button:hover,.st-key-user_menu [data-testid="stPopoverButton"]:hover{background:rgba(255,255,255,.10);color:#fff}
.st-key-notifications_menu button{width:36px;padding:0}.st-key-notifications_menu button p{font-size:0}
.st-key-user_menu [data-testid="stPopoverButton"]{width:38px;padding:0;border-radius:50%;background:#D7262F;border:2px solid #fff;color:#fff;font-size:.72rem;font-weight:850}
.st-key-user_menu [data-testid="stPopoverButton"] p{font-size:.72rem;font-weight:850;color:#fff}.st-key-user_menu [data-testid="stPopoverButton"] [data-testid="stIconMaterial"]{display:none}
.st-key-header_mobile_panel,.st-key-header_notice_panel{background:#fff;border:1px solid var(--border);border-radius:8px;padding:.65rem .75rem;box-shadow:0 8px 20px rgba(21,34,56,.14);position:relative;z-index:1004}
.header-popover-title{font-size:.96rem;font-weight:850;color:var(--blue-dark)}.header-popover-meta{font-size:.78rem;color:#606A7C;line-height:1.45;margin:.1rem 0 .6rem}.header-help{font-size:.79rem;line-height:1.45;color:#48556A;background:#F3F5F9;border-left:3px solid var(--blue);padding:.55rem .65rem;margin:.25rem 0 .5rem}.header-version{font-size:.7rem;color:#7B8391;text-align:center;margin-top:.45rem}
.account-menu-card{width:236px;padding:.15rem .15rem 0}.account-menu-card .header-popover-title{font-size:.9rem}.account-menu-card .header-popover-meta{margin-bottom:.35rem}.account-menu-divider{height:1px;background:#E4E9F1;margin:.2rem 0 .3rem}
div[data-testid="stPopoverBody"]:has(.account-menu-card){width:260px!important;min-width:260px!important;padding:.45rem!important;border:1px solid var(--border);border-radius:10px;box-shadow:0 10px 28px rgba(21,34,56,.18)}
div[data-testid="stPopoverBody"]:has(.account-menu-card) .stButton>button{min-height:2.1rem;height:2.1rem;border:0;border-radius:6px;justify-content:flex-start;padding:0 .55rem;background:#fff;color:#26364F;box-shadow:none;font-size:.8rem}
div[data-testid="stPopoverBody"]:has(.account-menu-card) .stButton>button:hover{background:#F1F5FB;color:var(--blue-dark)}
div[data-testid="stPopoverBody"]:has(.account-menu-card) .st-key-user_sign_out button{color:#B51F2A!important}div[data-testid="stPopoverBody"]:has(.account-menu-card) .st-key-user_sign_out button:hover{color:#941923!important;background:#FFF2F3!important}
.st-key-breadcrumb_strip{position:sticky;top:120px;z-index:1001;background:#F8FAFD;border:0;border-bottom:1px solid #E0E5EC;border-radius:0!important;height:40px;min-height:40px;box-sizing:border-box;margin-top:-16px;box-shadow:0 2px 7px rgba(20,32,46,.04);overflow:visible!important;gap:0!important}
.st-key-breadcrumb_strip>[data-testid="stElementContainer"],.st-key-breadcrumb_strip [data-testid="stMarkdown"],.st-key-breadcrumb_strip [data-testid="stMarkdownContainer"]{height:40px;min-height:40px;overflow:visible!important}
.opera-breadcrumb{height:40px;min-height:40px;box-sizing:border-box;display:flex;align-items:center;gap:.55rem;padding:0 1.1rem;color:#566174;font-size:.78rem;line-height:1.2;font-weight:650;white-space:nowrap;overflow:visible}.opera-bu-badge{display:inline-flex;align-items:center;border-radius:999px;background:var(--blue);color:#fff;padding:.2rem .62rem;font-size:.67rem;line-height:1.2;font-weight:850;letter-spacing:.055em}.opera-breadcrumb .chevron{color:#A0A7B3}.opera-breadcrumb .page{color:var(--blue-dark);font-weight:800;overflow:hidden;text-overflow:ellipsis}
.login-brand{min-height:410px;border-radius:18px;padding:3.1rem;background:linear-gradient(145deg,#0F3F9C 0%,#1857C9 70%,#2F7DE1 100%);color:#fff;box-shadow:0 24px 64px rgba(15,63,156,.24);display:flex;flex-direction:column;justify-content:space-between}
.login-title{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}.login-title img{width:118px;height:auto;object-fit:contain;background:#fff;border-radius:12px;padding:.35rem .5rem;box-shadow:0 10px 24px rgba(0,0,0,.12)}
.login-brand h1{font-size:3rem;line-height:1;margin:.8rem 0 .6rem;letter-spacing:-.04em}.login-brand p{font-size:1.05rem;color:#DCE9FF;max-width:34rem}.login-brand .route{font-size:1.2rem;line-height:1.3;color:#fff;border-top:1px solid rgba(255,255,255,.25);padding-top:1rem;font-weight:800}
.login-heading{margin:.35rem 0 1.2rem}.login-heading-row{display:flex;align-items:center;justify-content:space-between;gap:1rem}.login-heading-row img{width:148px;height:auto;max-height:58px;object-fit:contain}.login-heading h2{margin:0;color:var(--text);font-size:1.7rem}.login-heading p{color:var(--muted);margin:.35rem 0 0}
.panel-note{background:#fff;border:1px solid var(--border);border-radius:10px;padding:.75rem 1rem;color:#334E68}
.badge-good,.badge-bad,.badge-neutral{display:inline-block;padding:.18rem .55rem;border-radius:999px;font-weight:700;font-size:.75rem;margin-top:.35rem}.badge-good{background:#E4ECF9;color:var(--blue-dark)}.badge-bad{background:#FBE5E5;color:#9F1F2A}.badge-neutral{background:#EDF1F5;color:#44576B}
.small-note{color:#60758A;font-size:.82rem;margin-top:.2rem}
.stButton>button,.stDownloadButton>button{border-radius:8px;border:1px solid var(--blue);font-weight:650;min-height:2.45rem}
.stButton>button[kind="primary"]{background:var(--blue);color:#fff}.stButton>button[kind="primary"]:hover{background:var(--blue-dark);color:#fff}
/* Content controls: keep header rules isolated and restore an explicit,
   accessible boundary even when browser/theme defaults differ. */
.stApp [data-testid="stMainBlockContainer"] :is([data-testid="stSelectbox"],[data-testid="stMultiSelect"],[data-testid="stDateInput"],[data-testid="stTextInput"],[data-testid="stNumberInput"],[data-testid="stTimeInput"]) [data-baseweb="select"],
.stApp [data-testid="stMainBlockContainer"] :is([data-testid="stSelectbox"],[data-testid="stMultiSelect"],[data-testid="stDateInput"],[data-testid="stTextInput"],[data-testid="stNumberInput"],[data-testid="stTimeInput"]) [data-baseweb="input"]{
  border:1px solid #8195B3!important;border-radius:7px!important;background:#fff!important;box-shadow:0 1px 2px rgba(21,34,56,.05)!important;
}
.stApp [data-testid="stMainBlockContainer"] :is([data-testid="stSelectbox"],[data-testid="stMultiSelect"]) [data-rac][role="group"],
.stApp [data-testid="stMainBlockContainer"] :is([data-testid="stDateInputField"],[data-testid="stTimeInputField"],[data-testid="stTextInputRootElement"],[data-testid="stNumberInputContainer"]){
  border:1px solid #8195B3!important;border-radius:7px!important;background:#fff!important;box-shadow:0 1px 2px rgba(21,34,56,.05)!important;
}
.stApp [data-testid="stMainBlockContainer"] :is([data-testid="stTextInput"],[data-testid="stNumberInput"]) input{background:#fff!important}
.stApp [data-testid="stMainBlockContainer"] :is([data-testid="stSelectbox"],[data-testid="stMultiSelect"],[data-testid="stDateInput"],[data-testid="stTextInput"],[data-testid="stNumberInput"],[data-testid="stTimeInput"]):focus-within :is([data-baseweb],[data-rac][role="group"],[data-testid="stDateInputField"],[data-testid="stTimeInputField"],[data-testid="stTextInputRootElement"],[data-testid="stNumberInputContainer"]){
  border-color:var(--blue)!important;box-shadow:0 0 0 3px rgba(24,87,201,.18)!important;
}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stFileUploaderDropzone"]{border:1px dashed #8195B3!important;border-radius:8px!important;background:#fff!important}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stFileUploaderDropzone"]:focus-within{border-color:var(--blue)!important;box-shadow:0 0 0 3px rgba(24,87,201,.18)!important}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stExpander"] details{border:1px solid #8195B3!important;border-radius:8px!important;background:#fff!important}
.stApp [data-testid="stMainBlockContainer"] :is(.stButton,.stDownloadButton)>button:focus-visible{outline:3px solid rgba(24,87,201,.28)!important;outline-offset:2px}
div[data-testid="stForm"],div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-color:var(--border)!important;border-radius:12px}
div[data-testid="stMetric"]{background:#fff;border:1px solid var(--border);padding:1rem 1.1rem;border-radius:10px;min-height:110px;display:flex;justify-content:center}
[data-testid="stDataFrame"]{background:#fff;border:1px solid var(--border-soft);border-radius:10px;overflow:hidden}
div[data-testid="stPlotlyChart"]{background:#fff;border:1px solid var(--border-soft);border-radius:10px;overflow:hidden;box-shadow:0 2px 8px rgba(21,34,56,.04)}
.metric-card{border:1px solid var(--border);border-top:4px solid var(--blue);background:#fff;border-radius:10px;padding:1.2rem 1.15rem;min-height:180px;height:180px;box-sizing:border-box;box-shadow:0 2px 8px rgba(21,34,56,.04);display:flex;flex-direction:column;justify-content:flex-start}
.metric-card.bad{border-top-color:var(--red)}.metric-value{font-size:1.65rem;font-weight:750;color:var(--blue-dark);line-height:1.15;margin:.55rem 0 .35rem}.metric-title{font-size:.84rem;color:var(--muted);font-weight:700;min-height:2.35rem;line-height:1.35}.metric-meta{font-size:.8rem;color:var(--muted);line-height:1.35}
.kpi-field-selector{margin-bottom:.3rem}.home-card{height:124px;box-sizing:border-box;background:#fff;border:1px solid var(--border);border-top:4px solid var(--blue);border-radius:10px;padding:1rem 1.05rem .85rem;box-shadow:0 2px 8px rgba(21,34,56,.04)}.home-card h4{margin:0 0 .45rem;color:var(--blue-dark);font-size:1rem}.home-card p{margin:0;color:var(--muted);font-size:.84rem;line-height:1.35}
.st-key-home_metric_cards .stButton>button{min-height:86px;width:100%;background:#fff;border:1px solid var(--border);border-top:4px solid var(--blue);color:var(--blue-dark);font-size:1rem;font-weight:800;white-space:pre-line;line-height:1.5;box-shadow:0 2px 8px rgba(21,34,56,.04)}
.st-key-risk_assessment_controls{max-width:1180px;margin:0 auto .7rem}.st-key-risk_assessment_controls>[data-testid="stVerticalBlockBorderWrapper"]{box-shadow:0 2px 8px rgba(21,34,56,.04)}
.risk-hazard-summary{display:flex;align-items:center;gap:.55rem;min-height:38px;box-sizing:border-box;padding:.5rem .75rem;border:1px solid #C8D6EA;border-radius:8px;background:#F1F6FC;color:#30336A;font-size:14px;line-height:1.35}.risk-hazard-summary .icon{display:inline-flex;align-items:center;justify-content:center;width:17px;height:17px;border:1.5px solid #30336A;border-radius:50%;font-size:11px;font-weight:850;line-height:1}.risk-hazard-summary strong{font-size:16px;font-weight:850;color:#30336A}.risk-hazard-summary .register{margin-left:auto;color:#53627B;font-size:14px;font-weight:650}
.module-group{margin:.25rem 0 .65rem;color:var(--blue-dark);font-size:1.05rem;font-weight:800}
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:.35rem}[data-testid="stTabs"] [data-baseweb="tab"]{border-radius:8px;padding:.45rem .8rem}
h1,h2,h3,h4{color:var(--text);letter-spacing:-.015em}
hr{border-color:var(--border-soft)}
@media(min-width:1100px) and (max-width:1365px){.st-key-desktop_navigation label[data-testid="stRadioOption"]{padding-left:8px;padding-right:8px;font-size:14px}.st-key-primary_navigation [data-testid="stHorizontalBlock"]{gap:.1rem}}
@media(max-width:1099px){.st-key-desktop_navigation{display:none}.st-key-mobile_navigation{display:flex;align-items:center;justify-content:flex-start!important;align-self:flex-start;width:40px!important;height:52px;min-height:52px;padding:0!important;margin:0!important}.st-key-mobile_navigation .stButton{width:40px!important}.st-key-mobile_navigation button{width:40px;height:38px;min-height:38px;padding:0;background:transparent;border:0;color:#fff;white-space:nowrap;font-size:1.15rem}.st-key-mobile_navigation button:hover{background:rgba(255,255,255,.1);color:#fff;border-color:#fff}}
@media(max-width:900px){.login-brand{min-height:260px;padding:2rem}.login-brand h1{font-size:2.2rem}.login-title img{width:92px}.login-heading-row img{width:112px}.metric-card{height:auto;min-height:150px}.home-card{height:auto;min-height:112px}.opera-brandbar{padding:0 .7rem;gap:.6rem}.opera-dangote-logo{width:46px}.opera-brand-divider,.opera-tagline{display:none}.opera-wordmark{font-size:1.25rem}.opera-vision-block{width:118px;min-width:118px}.opera-vision-block img{width:110px}.opera-breadcrumb{padding:0 .7rem}}
</style>
""",
        unsafe_allow_html=True,
    )


def secret_users() -> dict[str, Any]:
    try:
        return dict(st.secrets.get("users", {}))
    except Exception:
        return {}


def do_login() -> None:
    dangote_logo = asset_data_uri(DANGOTE_LOGO)
    vision_logo = asset_data_uri(VISION_2030_LOGO)
    st.markdown("<div style='height:1.2rem'></div>", unsafe_allow_html=True)
    brand, sign_in = st.columns([1.08, .92], gap="large", vertical_alignment="center")
    with brand:
        st.markdown(
            f"""
<div class="login-brand">
  <div><div class="login-title"><img src="{dangote_logo}" alt="Dangote Group"><h1>OPERA-X</h1></div><p>Operational Excellence and Reliability Assistant</p></div>
  <div class="route">One Platform for All Plant Operational Data</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with sign_in:
        with st.container(border=True):
            st.markdown(
                f'<div class="login-heading"><div class="login-heading-row"><h2>Sign In</h2><img src="{vision_logo}" alt="Dangote Vision 2030"></div><p>Use your OPERA-X account to continue.</p></div>',
                unsafe_allow_html=True,
            )
            with st.form("login"):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                submitted = st.form_submit_button("Sign In", type="primary", width="stretch")
            if submitted:
                user, message = auth.authenticate(username, password, secret_users())
                if not user:
                    st.error(message)
                else:
                    st.session_state.user = user
                    storage.audit("shared", user.username, "login", {"role": user.role})
                    st.rerun()
    st.stop()


def choose_bu(user: auth.User) -> None:
    bus = config.business_units(active_only=True)
    bus = bus[bus["id"].map(lambda value: auth.can_access_bu(user, value))]
    st.title("Select Business Unit")
    st.caption(f"Signed in as {user.display_name} · {user.role}")
    if bus.empty:
        st.error("No active business unit is assigned to this account.")
        st.stop()
    labels = {row["name"]: row["id"] for _, row in bus.iterrows()}
    left, right = st.columns([3, 1], vertical_alignment="bottom")
    selected = left.selectbox("Business Unit", labels)
    if right.button("Open OPERA-X", type="primary", width="stretch"):
        st.session_state.bu = labels[selected]
        st.rerun()
    st.stop()


def password_change_gate(user: auth.User) -> None:
    if not user.must_change_password:
        return
    st.title("Password Change Required")
    st.caption("Replace the temporary password before OPERA-X opens.")
    with st.form("force_password"):
        old = st.text_input("Current Password", type="password")
        new = st.text_input("New Password", type="password")
        confirm = st.text_input("Confirm New Password", type="password")
        go = st.form_submit_button("Change Password", type="primary")
    if go:
        if new != confirm:
            st.error("The new passwords do not match.")
        else:
            ok, message = auth.change_password(user.username, old, new)
            if ok:
                st.success(message + " Sign in again.")
                st.session_state.clear()
                st.rerun()
            st.error(message)
    st.stop()


def _page_category(page: str) -> str:
    if page in MODULE_CATEGORIES["Operational Data"]:
        return "Operational Data"
    if page in MODULE_CATEGORIES["Operational Knowledge"]:
        return "Operational Knowledge"
    if page == "Admin / Super Admin":
        return "Administration"
    return "Home"


def _user_initials(display_name: str) -> str:
    words = [word for word in display_name.replace("-", " ").split() if word]
    return "".join(word[0] for word in words[:2]).upper() or "OX"


def _select_mobile_page(widget_key: str) -> None:
    selected = st.session_state.get(widget_key)
    if selected in PAGES:
        st.session_state.top_navigation = selected


def top_navigation(user: auth.User, bu: str) -> str:
    bus = config.business_units()
    name = bus.loc[bus["id"] == bu, "name"].iloc[0] if (bus["id"] == bu).any() else bu
    unread = storage.unread_notifications(bu, user.username)
    available = PAGES if auth.is_risk_assessor(user) else [
        page for page in PAGES if page != "Admin / Super Admin" or auth.allowed(user, "configure")
    ]
    requested = st.session_state.pop("requested_page", None)
    if requested in available:
        st.session_state.top_navigation = requested
    current = st.session_state.get("top_navigation")
    if current not in available:
        current = available[0]
        st.session_state.top_navigation = current

    badge = str(len(unread)) if len(unread) < 100 else "99+"
    with st.container(key="brand_ribbon"):
        st.markdown(
            f"""
<style>.st-key-notifications_menu button:after{{content:'{badge}';position:absolute;top:-2px;right:-1px;min-width:15px;height:15px;padding:0 3px;border-radius:999px;background:#D7262F;color:#fff;border:1px solid #fff;font-size:9px;font-weight:850;line-height:14px;box-sizing:border-box;z-index:2}}</style>
<div class="opera-brandbar">
  <div class="opera-brand-left">
    <img class="opera-dangote-logo" src="{asset_data_uri(DANGOTE_LOGO)}" alt="Dangote Group">
    <div class="opera-wordmark"><span class="opera">OPERA</span><span class="x">-X</span></div>
    <div class="opera-brand-divider" aria-hidden="true"></div>
    <div class="opera-tagline">One Platform for All Plant Operational Data</div>
  </div>
  <div class="opera-vision-block">
    <img src="{asset_data_uri(VISION_2030_COMPACT)}" alt="Dangote Vision 2030">
    {version_badge_html()}
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

    with st.container(key="primary_navigation"):
        menu, notice, account = st.columns([12, .5, .5], gap="small", vertical_alignment="center")
        with menu:
            with st.container(key="desktop_navigation"):
                desktop_key = "desktop_navigation_page"
                if st.session_state.get(desktop_key) not in available or st.session_state.get(desktop_key) != current:
                    st.session_state[desktop_key] = current
                st.radio(
                    "Navigation", available, key=desktop_key, format_func=lambda page: NAV_LABELS[page],
                    horizontal=True, label_visibility="collapsed",
                    on_change=_select_mobile_page, args=(desktop_key,),
                )
            with st.container(key="mobile_navigation"):
                if st.button("☰", key="mobile_menu", help="Open navigation menu"):
                    st.session_state.header_mobile_open = not st.session_state.get("header_mobile_open", False)
        with notice:
            if st.button(
                f"Notifications, {len(unread)} unread", key="notifications_menu",
                icon=":material/notifications:",
            ):
                st.session_state.header_notifications_open = not st.session_state.get("header_notifications_open", False)
        with account:
            with st.container(key="user_menu"):
                with st.popover(_user_initials(user.display_name), width="content"):
                    st.markdown(
                        f'<div class="account-menu-card"><div class="header-popover-title">{escape(user.display_name)}</div>'
                        f'<div class="header-popover-meta">{escape(user.role)}<br>{escape(name)}</div>'
                        f'<div class="account-menu-divider"></div></div>',
                        unsafe_allow_html=True,
                    )
                    if auth.default_business_unit(user):
                        st.caption("Business unit access is fixed for this account.")
                    elif st.button("Change Business Unit", key="user_change_bu", width="stretch", icon=":material/swap_horiz:"):
                        st.session_state.pop("bu", None)
                        st.rerun()
                    if st.button("Help", key="user_help", width="stretch", icon=":material/help:"):
                        st.session_state.header_help = not st.session_state.get("header_help", False)
                    if st.session_state.get("header_help"):
                        st.markdown(
                            '<div class="header-help">Use the menu to change modules. Your current business unit and full page path remain visible in the breadcrumb.</div>',
                            unsafe_allow_html=True,
                        )
                    with st.container(key="user_sign_out"):
                        if st.button("Sign Out", key="user_sign_out_button", width="stretch", icon=":material/logout:"):
                            storage.audit(bu, user.username, "logout")
                            st.session_state.clear()
                            st.rerun()
                    st.markdown(f'<div class="header-version">OPERA-X v{escape(get_version())}</div>', unsafe_allow_html=True)

    if st.session_state.get("header_mobile_open"):
        with st.container(key="header_mobile_panel"):
            st.markdown('<div class="header-popover-title">Navigate</div>', unsafe_allow_html=True)
            mobile_key = "mobile_navigation_page"
            if st.session_state.get(mobile_key) not in available or st.session_state.get(mobile_key) != current:
                st.session_state[mobile_key] = current
            st.selectbox(
                "Page", available, key=mobile_key, format_func=lambda page: NAV_LABELS[page],
                on_change=_select_mobile_page, args=(mobile_key,),
            )
    if st.session_state.get("header_notifications_open"):
        with st.container(key="header_notice_panel"):
            st.markdown('<div class="header-popover-title">Notifications</div>', unsafe_allow_html=True)
            if unread.empty:
                st.caption("No unread notifications.")
            else:
                for _, row in unread.head(10).iterrows():
                    (st.error if row["level"] == "error" else st.success)(row["message"])
                if st.button("Mark All as Read", key="top_mark_notifications", width="stretch"):
                    storage.mark_notifications_read(bu, user.username)
                    st.rerun()
    category = _page_category(current)
    with st.container(key="breadcrumb_strip"):
        st.markdown(
            f'<div class="opera-breadcrumb"><span class="opera-bu-badge">{escape(name.upper())}</span>'
            f'<span>{escape(category)}</span><span class="chevron">›</span>'
            f'<span class="page">{escape(current)}</span></div>',
            unsafe_allow_html=True,
        )
    return current


def source_frame(bu: str, source: str, field_ids: list[str] | None = None) -> pd.DataFrame:
    if field_ids is None:
        registry = storage.registry(bu)
        field_ids = registry.loc[
            (registry["source"] == source) & (registry["active"].str.lower() == "true"), "field_id"
        ].astype(str).tolist()
    frame = storage.source_data(bu, source, field_ids)
    if not frame.empty:
        frame["Timestamp"] = pd.to_datetime(frame["Date"] + " " + frame["Time"], errors="coerce")
    return frame


def active_registry(bu: str, source: str | None = None) -> pd.DataFrame:
    registry = storage.registry(bu)
    registry = registry[registry["active"].str.lower() == "true"]
    return registry if source is None else registry[registry["source"] == source]


def mapped_registry(
    bu: str,
    source: str | None = None,
    equipment_id: str | None = None,
    template_id: str | None = None,
) -> pd.DataFrame:
    """Return active fields mapped to the selected equipment/template context."""
    registry = active_registry(bu, source)
    mapped = dashboard.mapped_field_ids(bu, registry, equipment_id, template_id)
    return registry[registry["field_id"].astype(str).isin(mapped)]


def grouped_field_selector(
    bu: str,
    key: str,
    available_ids: set[str] | None = None,
    default_ids: list[str] | None = None,
) -> list[str]:
    groups = operational.grouped_registry(active_registry(bu), available_ids)
    defaults = set(default_ids or [])
    selected: list[str] = []
    columns = st.columns(4, gap="small")
    for column, (group_name, group) in zip(columns, groups.items()):
        label_map = dashboard.field_label_map(group)
        labels = list(label_map.values())
        default_labels = [label_map[field] for field in label_map if field in defaults]
        with column:
            chosen = st.multiselect(group_name, labels, default=default_labels, key=f"{key}_{group_name.lower()}")
        selected.extend(label.split(" — ", 1)[0] for label in chosen)
    registry = active_registry(bu).set_index("field_id")
    readable = [f"{field} — {registry.at[field, 'field_name']}" for field in selected if field in registry.index]
    st.caption("Selected data fields: " + (" · ".join(readable) if readable else "None"))
    return list(dict.fromkeys(selected))


def field_multiselect(
    bu: str,
    label: str,
    available_ids: set[str],
    default_ids: list[str],
    key: str,
) -> list[str]:
    registry = active_registry(bu)
    registry = registry[registry["field_id"].astype(str).isin(available_ids)]
    label_map = dashboard.field_label_map(registry)
    reverse = {readable: field_id for field_id, readable in label_map.items()}
    defaults = [label_map[field] for field in default_ids if field in label_map]
    selected = st.multiselect(label, list(reverse), default=defaults, key=key)
    return [reverse[item] for item in selected]


def safe_dataframe(data: Any, **kwargs: Any) -> None:
    """Keep pages usable if a host supplies an incompatible optional PyArrow build."""
    try:
        st.dataframe(data, **kwargs)
    except ImportError as exc:
        frame = data.data if isinstance(data, Styler) else pd.DataFrame(data)
        limit = min(len(frame), 500)
        st.warning(f"Interactive table rendering is unavailable on this host ({exc}). Showing a static preview of {limit:,} row(s).")
        st.markdown(frame.head(limit).to_html(index=not bool(kwargs.get("hide_index", False)), escape=True), unsafe_allow_html=True)


def safe_data_editor(frame: pd.DataFrame, **kwargs: Any) -> pd.DataFrame:
    try:
        return st.data_editor(frame, **kwargs)
    except ImportError as exc:
        st.warning(f"Editable table rendering is unavailable on this host ({exc}). Install the deployment-pinned NumPy/PyArrow versions to edit this table.")
        st.markdown(frame.to_html(index=not bool(kwargs.get("hide_index", False)), escape=True), unsafe_allow_html=True)
        return frame.copy()


def display_data_table(frame: pd.DataFrame, bu: str, **kwargs: Any) -> None:
    calculated = storage.read_csv(storage.bu_dir(bu) / "calculated_fields.csv")
    safe_dataframe(operational.target_styler(frame, storage.registry(bu), calculated), **kwargs)


def long_data(
    bu: str,
    sources: list[str] | None = None,
    plant: str | None = None,
    equipment_id: str | None = None,
) -> pd.DataFrame:
    items: list[pd.DataFrame] = []
    registry = active_registry(bu).set_index("field_id")
    for source in sources or list(storage.SOURCES):
        frame = source_frame(bu, source)
        if frame.empty:
            continue
        if plant is not None and "Plant" in frame:
            frame = frame[frame["Plant"] == plant]
        if equipment_id is not None and "Equipment" in frame:
            frame = frame[frame["Equipment"] == equipment_id]
        if frame.empty:
            continue
        fields = [column for column in frame.columns if column in registry.index]
        if not fields:
            continue
        identifiers = [column for column in storage.BASE_COLUMNS if column in frame.columns] + ["Timestamp"]
        view = frame.melt(id_vars=identifiers, value_vars=fields, var_name="field_id", value_name="value")
        view["value"] = pd.to_numeric(view["value"], errors="coerce")
        view["source"] = source
        view["field_name"] = view["field_id"].map(registry["field_name"])
        view["uom"] = view["field_id"].map(registry["uom"])
        view["target"] = pd.to_numeric(view["field_id"].map(registry["target"]), errors="coerce")
        items.append(view.dropna(subset=["value"]))
    return pd.concat(items, ignore_index=True) if items else pd.DataFrame()


def calculated_data(bu: str) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    dcs, field, lab = source_frame(bu, "DCS"), source_frame(bu, "Field"), source_frame(bu, "Lab")
    if dcs.empty:
        return pd.DataFrame(), pd.DataFrame(), []
    keys = [column for column in ["Date", "Time", "Business unit", "Plant", "Unit/Section", "Equipment", "Timestamp"] if column in dcs.columns]
    base = dcs.drop(columns=[column for column in ["Recorded by", "Recorded at"] if column in dcs.columns])
    if not field.empty:
        base = base.merge(field.drop(columns=[column for column in ["Recorded by", "Recorded at"] if column in field.columns]), on=keys, how="left")
    if not lab.empty:
        lab_daily = lab.drop(columns=[column for column in ["Time", "Unit/Section", "Equipment", "Recorded by", "Recorded at", "Timestamp"] if column in lab.columns])
        lab_keys = [column for column in ["Date", "Business unit", "Plant"] if column in base.columns and column in lab_daily.columns]
        base = base.merge(lab_daily, on=lab_keys, how="left")
    definitions = storage.read_csv(storage.bu_dir(bu) / "calculated_fields.csv")
    constants = storage.json_setting(storage.bu_dir(bu) / "constants.json", {})
    out, errors = formula.apply_ordered(base, definitions.to_dict("records"), constants)
    return out, definitions, errors


def period_filter(frame: pd.DataFrame, key: str) -> pd.DataFrame:
    if frame.empty or "Timestamp" not in frame.columns:
        return frame
    valid = frame["Timestamp"].dropna()
    if valid.empty:
        return frame
    low, high = valid.min().date(), valid.max().date()
    first, second = st.columns(2)
    default_start = max(low, high - timedelta(days=30))
    start = first.date_input("Start Date", default_start, min_value=low, max_value=high, key=f"{key}_start")
    end = second.date_input("End Date", high, min_value=low, max_value=high, key=f"{key}_end")
    return frame[(frame["Timestamp"].dt.date >= start) & (frame["Timestamp"].dt.date <= end)]


def export_panel(frame: pd.DataFrame, title: str, bu: str, user: auth.User, key: str) -> None:
    if not auth.allowed(user, "export"):
        return
    with st.expander("Export", expanded=False):
        fmt = st.selectbox("Export Format", ["Excel", "CSV", "PDF"], key=f"{key}_fmt")
        if st.button("Prepare Export", key=f"{key}_prepare"):
            data, extension, mime = exports.build_export(fmt, title, frame, bu, user.username)
            st.session_state[f"{key}_export"] = (data, extension, mime, fmt)
            st.success("Export prepared and recorded in the audit log.")
        if f"{key}_export" in st.session_state:
            data, extension, mime, saved_fmt = st.session_state[f"{key}_export"]
            st.download_button(f"Download {saved_fmt}", data, f"{title.lower().replace(' ', '_')}.{extension}", mime, key=f"{key}_download")


def template_selector(bu: str, module: str, key: str) -> dict[str, Any]:
    templates = dashboard.load_templates(bu)[module]
    labels = [template["name"] for template in templates]
    selected = st.selectbox("Dashboard Template", labels, key=f"{key}_template")
    return next(template for template in templates if template["name"] == selected)


def chart_controls(default_chart: str, key: str) -> tuple[str, str]:
    first, second = st.columns(2)
    chart_type = first.selectbox("Chart Type", dashboard.CHART_TYPES, index=dashboard.CHART_TYPES.index(default_chart) if default_chart in dashboard.CHART_TYPES else 0, key=f"{key}_chart_type")
    axis_mode = second.selectbox("Axis Layout", dashboard.AXIS_MODES, key=f"{key}_axis_mode", help="Split uses one chart and y-axis per field. Same axis overlays fields for direct comparison.")
    return chart_type, axis_mode


def kpi_cards(
    frame: pd.DataFrame,
    definitions: pd.DataFrame,
    period: bool = False,
    field_ids: list[str] | None = None,
    key: str = "kpi",
) -> list[str]:
    if frame.empty or definitions.empty:
        st.info("No calculated KPI data is available.")
        return []
    active = definitions[(definitions["status"].str.lower() != "disabled") & (definitions["dashboard"].str.lower() == "true")]
    if field_ids is not None:
        active = active[active["field_id"].astype(str).isin({str(field) for field in field_ids})]
    if active.empty:
        st.info("No calculated KPI fields are active for this dashboard.")
        return []
    requested = [field for field in (field_ids or active["field_id"].tolist()) if field in set(active["field_id"])]
    requested = requested[:8] or active["field_id"].head(8).tolist()
    records = list(active.iterrows())
    label_map = {str(item["field_id"]): f'{item["field_name"]} ({item["uom"]})' for _, item in records}
    reverse = {label: field_id for field_id, label in label_map.items()}
    selected_ids: list[str] = []
    for start in range(0, len(requested), 4):
        columns = st.columns(4, gap="medium")
        for offset, (column, default_id) in enumerate(zip(columns, requested[start:start + 4])):
            slot = start + offset
            with column:
                selected_label = st.selectbox(
                    "KPI Card Name / Data Field",
                    list(reverse),
                    index=list(reverse).index(label_map[default_id]),
                    key=f"{key}_field_{slot}",
                    help="Select the card name to change the KPI data field shown.",
                    label_visibility="collapsed",
                )
            selected_id = reverse[selected_label]
            selected_ids.append(selected_id)
            item = active[active["field_id"] == selected_id].iloc[0]
            method = item["aggregation"] if period else "Latest"
            value = formula.aggregate(frame[item["field_id"]], method) if item["field_id"] in frame else None
            target_key = "period_target" if period else "daily_target"
            target = pd.to_numeric(item[target_key], errors="coerce")
            status, variance = formula.target_status(value, None if pd.isna(target) else float(target), item["target_direction"])
            bad = status == "Off Target"
            with column:
                st.markdown(
                    f'<div class="metric-card {"bad" if bad else ""}"><div class="metric-title">{item["field_name"]}</div>'
                    f'<div class="metric-value">{"—" if value is None else f"{value:,.2f}"}</div>'
                    f'<div class="metric-meta">{item["uom"]} · Target {"—" if pd.isna(target) else f"{target:,.2f}"}</div>'
                    f'<span class="badge-{"bad" if bad else "good" if status == "On Target" else "neutral"}">{status}</span>'
                    f'<div class="small-note">Variance {"—" if variance is None else f"{variance:+,.2f}"}</div></div>',
                    unsafe_allow_html=True,
                )
        st.markdown("<div style='height:.75rem'></div>", unsafe_allow_html=True)
    return selected_ids


def home_detail_sheets(bu: str, username: str, detail: str) -> dict[str, pd.DataFrame]:
    """Return complete Super Admin home-card drill-down tables."""
    if detail == "Readings":
        groups = {
            "Digital Data": ("DCS",),
            "Raw Field Data": ("Field",),
            "QAQC": ("Lab",),
            "Other TA": ("TA",),
            "Other TB": ("TB",),
            "Other TC": ("TC",),
            "Other TD": ("TD",),
            "Other TE": ("TE",),
            "Other TF": ("TF",),
            "Other TG": ("TG",),
        }
        sheets: dict[str, pd.DataFrame] = {}
        for sheet_name, sources in groups.items():
            frames: list[pd.DataFrame] = []
            for source in sources:
                frame = storage.read_csv(storage.source_path(bu, source))
                if frame.empty:
                    continue
                frame.insert(0, "Source", storage.source_label(source))
                frames.append(frame)
            sheets[sheet_name] = pd.concat(frames, ignore_index=True, sort=False) if frames else pd.DataFrame()
        return sheets
    if detail == "Open Flags":
        frame = storage.read_csv(storage.bu_dir(bu) / "flags.csv")
        if not frame.empty and "status" in frame:
            frame = frame[frame["status"].astype(str).str.lower() == "open"]
        return {"Open Flags": frame}
    if detail == "Events":
        return {"Events": storage.read_csv(storage.bu_dir(bu) / "events.csv")}
    if detail == "Lessons":
        return {"Lessons": storage.load_lessons(bu)}
    if detail == "Notifications":
        return {"Notifications": storage.unread_notifications(bu, username)}
    raise ValueError(f"Unknown home detail: {detail}")


def page_home(bu: str, user: auth.User) -> None:
    events = storage.read_csv(storage.bu_dir(bu) / "events.csv")
    flags = storage.read_csv(storage.bu_dir(bu) / "flags.csv")
    lessons = storage.load_lessons(bu)
    values = [
        storage.reading_count(bu), len(flags[flags.get("status", "").astype(str).str.lower() == "open"]) if not flags.empty and "status" in flags else 0,
        len(events), len(lessons), len(storage.unread_notifications(bu, user.username)),
    ]
    with st.container(key="home_metric_cards"):
        columns = st.columns(5)
        for column, label, value in zip(columns, ["Readings", "Open Flags", "Events", "Lessons", "Notifications"], values):
            if column.button(f"{label}\n{value:,}", key=f"home_detail_{label}", width="stretch"):
                if not auth.allowed(user, "home_drilldown"):
                    st.warning("Your role does not allow opening the detailed operational register.")
                else:
                    st.session_state.home_detail = label
                    storage.audit(bu, user.username, "home_detail_opened", {"detail": label})
    detail = st.session_state.get("home_detail")
    if detail and auth.allowed(user, "home_drilldown"):
        st.markdown(f"### {detail} — Operational Data")
        sheets = home_detail_sheets(bu, user.username, detail)
        if detail == "Readings":
            tabs = st.tabs(list(sheets))
            for tab, (sheet_name, frame) in zip(tabs, sheets.items()):
                with tab:
                    st.caption(f"{len(frame):,} source row(s)")
                    safe_dataframe(frame, width="stretch", hide_index=True)
        else:
            frame = next(iter(sheets.values()))
            st.caption(f"{len(frame):,} row(s)")
            safe_dataframe(frame, width="stretch", hide_index=True)
        export_name = detail.lower().replace(" ", "_")
        st.download_button(
            f"Download {detail} Excel",
            exports.excel_bytes(sheets),
            f"{bu}_{export_name}.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"home_download_{export_name}",
        )
        if st.button("Close Data Table", key="home_close_detail"):
            st.session_state.pop("home_detail", None)
            st.rerun()
    descriptions = {
        "Plant Overview": "Plant-level trends, conditions and period reports",
        "Equipment Overview": "Equipment trends using configurable dashboard templates",
        "Operations Dashboard": "Aligned KPI cards, targets, period views and chart grids",
        "Operational Data Pipeline": "Manual Entry, Automatic Upload, Bulk Upload, Derived Data and Analyze Data in one ribbon",
        "Operating Parameters": "Process and QAQC trends across configured equipment",
        "Event Log": "Events, Raw Field Data updates, pictures and notifications",
        "Lesson Bank": "Searchable lessons, files and PDF downloads",
        "Process Optimization": "Bounded decision support using aligned historical readings",
        "Job Risk Assessment": "Register-backed deterministic job hazard assessment",
    }
    for category, pages in MODULE_CATEGORIES.items():
        st.markdown(f'<div class="module-group">{category}</div>', unsafe_allow_html=True)
        for start in range(0, len(pages), 3):
            cols = st.columns(3, gap="medium")
            for col, title in zip(cols, pages[start:start + 3]):
                with col:
                    st.markdown(f'<div class="home-card"><h4>{title}</h4><p>{descriptions[title]}</p></div>', unsafe_allow_html=True)
                    if st.button(f"Open {title}", key=f"home_{title}", width="stretch"):
                        st.session_state.requested_page = title
                        st.rerun()
            st.markdown("<div style='height:.8rem'></div>", unsafe_allow_html=True)


def page_plant(bu: str, user: auth.User) -> None:
    equipment = storage.equipment(bu)
    plants = sorted(equipment[equipment["placeholder"].str.lower() != "true"]["plant"].dropna().unique())
    if not plants:
        st.info("No plants are configured.")
        return
    plant = st.selectbox("Plant", plants)
    template = template_selector(bu, "Plant Overview", "plant")
    data = long_data(bu, plant=plant)
    if data.empty:
        st.info("No operational data is available.")
        return
    mapped_ids = dashboard.mapped_field_ids(bu, active_registry(bu), template_id=template["id"])
    view = period_filter(data[(data["Plant"] == plant) & data["field_id"].astype(str).isin(mapped_ids)], "plant")
    if view.empty:
        st.info("This plant is configured, but it has no readings in the selected period.")
        return
    available = set(view["field_id"].astype(str))
    chart_fields = [field for field in template.get("chart_fields", []) if field in available]
    if not chart_fields:
        chart_fields = list(view.groupby("field_id")["value"].count().sort_values(ascending=False).head(6).index)
    chart_type, axis_mode = chart_controls(template.get("chart_type", "Line"), "plant")
    st.markdown("### Charts")
    chart_catalog = active_registry(bu)
    chart_catalog = chart_catalog[chart_catalog["field_id"].astype(str).isin(mapped_ids)]
    chart_fields = dashboard.render_selectable_chart_grid(view, chart_fields, chart_type, axis_mode, "plant", chart_catalog)
    table_fields = [field for field in template.get("table_fields", []) if field in available] or chart_fields
    table_fields = field_multiselect(bu, "Data Table Fields", available, table_fields, "plant_table_fields")
    summary = view[view["field_id"].isin(table_fields)].groupby(["field_id", "field_name", "uom"], as_index=False).agg(Average=("value", "mean"), Minimum=("value", "min"), Maximum=("value", "max"), Readings=("value", "count"))
    summary["Target"] = summary["field_id"].map(active_registry(bu).set_index("field_id")["target"])
    st.markdown("### Data Table")
    display_data_table(summary, bu, width="stretch", hide_index=True)
    export_panel(summary, f"{plant} Plant Overview", bu, user, "plant")


def page_equipment(bu: str, user: auth.User) -> None:
    equipment = storage.equipment(bu)
    equipment = equipment[(equipment["active"].str.lower() == "true") & (equipment["placeholder"].str.lower() != "true")]
    if equipment.empty:
        st.info("No active equipment is configured.")
        return
    plant = st.selectbox("Plant", sorted(equipment["plant"].unique()), key="equipment_plant")
    section = st.selectbox("Unit / Section", sorted(equipment[equipment["plant"] == plant]["unit_section"].unique()), key="equipment_section")
    options = equipment[(equipment["plant"] == plant) & (equipment["unit_section"] == section)]
    label = st.selectbox("Equipment", options.apply(lambda row: f"{row['equipment_id']} — {row['equipment_name']}", axis=1))
    equipment_id = label.split(" — ", 1)[0]
    template = template_selector(bu, "Equipment Overview", "equipment")
    data = long_data(bu, equipment_id=equipment_id)
    if data.empty:
        st.info("No operational data is available.")
        return
    mapped_ids = dashboard.mapped_field_ids(
        bu,
        active_registry(bu),
        equipment_id=equipment_id,
        template_id=template["id"],
    )
    view = period_filter(
        data[(data["Equipment"] == equipment_id) & data["field_id"].astype(str).isin(mapped_ids)],
        "equipment",
    )
    if view.empty:
        st.info("No readings are assigned to this equipment in the selected period.")
        return
    equipment_record = options[options["equipment_id"] == equipment_id].iloc[0]
    available = set(view["field_id"].astype(str))
    configured_chart, configured_table = dashboard.equipment_overview_fields(template, equipment_record, active_registry(bu), available)
    chart_fields = [field for field in configured_chart if field in available]
    if not chart_fields:
        chart_fields = list(view.groupby("field_id")["value"].count().sort_values(ascending=False).head(6).index)
    st.caption("The selected equipment and dashboard template automatically filter every data-field control. Admins can update these maps in Field Mappings.")
    with st.expander("Data Field Selection Tool — Digital Data · Raw Field Data · QAQC · Others", expanded=False):
        selected_fields = grouped_field_selector(bu, f"equipment_fields_{equipment_id}", available, chart_fields)
    if selected_fields:
        chart_fields = selected_fields
    chart_type, axis_mode = chart_controls(template.get("chart_type", "Line"), "equipment")
    st.markdown("### Charts")
    chart_catalog = active_registry(bu)
    chart_catalog = chart_catalog[chart_catalog["field_id"].astype(str).isin(mapped_ids)]
    chart_fields = dashboard.render_selectable_chart_grid(view, chart_fields, chart_type, axis_mode, f"equipment_{equipment_id}", chart_catalog)
    table_fields = [field for field in configured_table if field in available] or chart_fields
    table_fields = field_multiselect(bu, "Data Table Fields", available, table_fields, f"equipment_table_{equipment_id}")
    summary = view[view["field_id"].isin(table_fields)].groupby(["field_id", "field_name", "uom"], as_index=False).agg(
        Average=("value", "mean"), Minimum=("value", "min"), Maximum=("value", "max"), **{"Standard Deviation": ("value", "std")}
    ).rename(columns={"field_id": "Field ID", "field_name": "Data Field", "uom": "UOM"})
    st.markdown("### Data Table")
    display_data_table(summary, bu, width="stretch", hide_index=True)
    export_panel(summary, f"{equipment_id} {template['name']}", bu, user, "equipment")


def operations_long(view: pd.DataFrame, definitions: pd.DataFrame, field_ids: list[str], granularity: str) -> pd.DataFrame:
    fields = [field for field in field_ids if field in view.columns]
    if not fields:
        return pd.DataFrame()
    rule = dashboard.TREND_RULES[granularity]
    trend = view[["Timestamp"] + fields].copy().set_index("Timestamp").apply(pd.to_numeric, errors="coerce")
    trend = trend.resample(rule).mean().reset_index().melt("Timestamp", var_name="field_id", value_name="value")
    metadata = definitions.set_index("field_id")
    trend["field_name"] = trend["field_id"].map(metadata["field_name"])
    trend["uom"] = trend["field_id"].map(metadata["uom"])
    return trend.dropna(subset=["value"])


def _operations_data_signature(bu: str) -> tuple[tuple[str, int, int], ...]:
    """Return a deterministic cache key that changes with every dashboard input."""
    folder = storage.bu_dir(bu)
    paths = [storage.source_path(bu, source) for source in storage.SOURCES]
    paths += [folder / "fields.csv", folder / "calculated_fields.csv", folder / "constants.json"]
    signature = []
    for path in paths:
        try:
            stat = path.stat()
            signature.append((str(path), stat.st_mtime_ns, stat.st_size))
        except FileNotFoundError:
            signature.append((str(path), 0, 0))
    return tuple(signature)


@lru_cache(maxsize=24)
def _operations_dashboard_data_cached(
    bu: str,
    signature: tuple[tuple[str, int, int], ...],
) -> tuple[pd.DataFrame, pd.DataFrame, tuple[str, ...]]:
    """Build an immutable Operations Dashboard snapshot for an exact file state."""
    del signature
    inputs = long_data(bu)
    if inputs.empty:
        input_wide = pd.DataFrame(columns=["Timestamp"])
    else:
        input_wide = (
            inputs.pivot_table(index="Timestamp", columns="field_id", values="value", aggfunc="mean")
            .reset_index()
            .rename_axis(None, axis=1)
        )
    calculated, _, errors = calculated_data(bu)
    definitions = dashboard.operations_field_catalog(bu)
    calculated_ids = [field for field in definitions.loc[definitions["source"] == "Calculated", "field_id"] if field in calculated]
    if not calculated.empty and "Timestamp" in calculated and calculated_ids:
        calculated_wide = calculated[["Timestamp"] + calculated_ids].copy()
        calculated_wide[calculated_ids] = calculated_wide[calculated_ids].apply(pd.to_numeric, errors="coerce")
        calculated_wide = calculated_wide.groupby("Timestamp", as_index=False)[calculated_ids].mean()
        view = input_wide.merge(calculated_wide, on="Timestamp", how="outer")
    else:
        view = input_wide
    if "Timestamp" in view:
        view["Timestamp"] = pd.to_datetime(view["Timestamp"], errors="coerce")
        view = view.sort_values("Timestamp")
    return view, definitions, tuple(errors)


def operations_dashboard_data(bu: str) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Align dashboard data, reusing it until an input file actually changes."""
    view, definitions, errors = _operations_dashboard_data_cached(bu, _operations_data_signature(bu))
    return view.copy(deep=True), definitions.copy(deep=True), list(errors)


def page_operations(bu: str, user: auth.User) -> None:
    frame, definitions, errors = operations_dashboard_data(bu)
    if errors:
        st.warning("Formula warnings: " + " | ".join(errors))
    if frame.empty:
        st.info("No Digital Data, Raw Field Data, QAQC or calculated data is available.")
        return
    template = template_selector(bu, "Operations Dashboard", "operations")
    view = period_filter(frame, "operations")
    mode = template.get("period_mode", template.get("name", "Selected Period"))
    if mode == "Month-to-Date" and not view.empty:
        last = view["Timestamp"].max()
        view = view[(view["Timestamp"].dt.year == last.year) & (view["Timestamp"].dt.month == last.month)]
    elif mode == "Year-to-Date" and not view.empty:
        last = view["Timestamp"].max()
        view = view[view["Timestamp"].dt.year == last.year]
    period = mode in {"Period Total", "Month-to-Date", "Year-to-Date"}
    st.markdown("### Key Performance Indicators")
    kpi_fields = [field for field in template.get("kpi_fields", template.get("table_fields", [])) if field in view.columns]
    kpi_cards(view, definitions, period, kpi_fields, key=f"operations_{template['id']}")
    granularity = st.selectbox("Trend Granularity", list(dashboard.TREND_RULES))
    chart_type, axis_mode = chart_controls(template.get("chart_type", "Line"), "operations")
    chart_fields = [field for field in template.get("chart_fields", []) if field in view.columns]
    trend = operations_long(view, definitions, chart_fields, granularity)
    st.markdown("### Charts")
    dashboard.render_selectable_chart_grid(trend, chart_fields, chart_type, axis_mode, "operations")
    table_fields = [field for field in template.get("table_fields", []) if field in view.columns]
    if not table_fields:
        table_fields = [field for field in definitions["field_id"] if field in view.columns][:8]
    records = []
    for field_id in table_fields:
        row = definitions[definitions["field_id"] == field_id].iloc[0]
        method = row.get("mtd_aggregation", row["aggregation"]) if mode == "Month-to-Date" else row.get("ytd_aggregation", row["aggregation"]) if mode == "Year-to-Date" else row["aggregation"]
        records.append({"KPI": row["field_name"], "Value": formula.aggregate(view[field_id], method), "Target": row["period_target"], "UOM": row["uom"], "Status": row["status"]})
    report = pd.DataFrame(records)
    st.markdown("### Data Table")
    display_data_table(report, bu, width="stretch", hide_index=True)
    st.markdown("#### Report Sign-Off")
    first, second, third = st.columns(3)
    prepared = first.text_input("Prepared By", user.display_name)
    reviewed = second.text_input("Reviewed By")
    remarks = third.text_input("Remarks")
    report["Prepared By"], report["Reviewed By"], report["Remarks"] = prepared, reviewed, remarks
    export_panel(report, f"{template['name']} Operations Report", bu, user, "operations")
    with st.expander("Save Dashboard Preset"):
        name = st.text_input("Preset Name", key="ops_preset_name")
        if st.button("Save Preset", key="ops_save_preset") and name:
            config.save_preset(bu, name, {"module": "Operations Dashboard", "template": template["id"], "granularity": granularity, "axis_mode": axis_mode}, user.username)
            st.success("Preset saved.")


def manual_entry_panel(bu: str, user: auth.User) -> None:
    if not auth.allowed(user, "manual_input"):
        st.warning("Your role does not allow manual data entry.")
        return
    equipment = storage.equipment(bu)
    equipment = equipment[(equipment["active"].str.lower() == "true") & (equipment["placeholder"].str.lower() != "true")]
    if equipment.empty:
        st.info("No active equipment is configured.")
        return
    equipment_label = st.selectbox(
        "Equipment",
        equipment.apply(lambda row: f"{row['equipment_id']} — {row['equipment_name']}", axis=1),
        key="manual_equipment",
    )
    equipment_id = equipment_label.split(" — ", 1)[0]
    equipment_row = equipment[equipment["equipment_id"] == equipment_id].iloc[0]
    source = st.selectbox("Source", list(storage.SOURCES), index=2, format_func=storage.source_label, key="manual_source")
    registry = mapped_registry(bu, source, equipment_id=equipment_id)
    if registry.empty:
        st.info("No active data fields are mapped to this equipment and source. An Admin can update Field Mappings.")
        return
    field_options = {f"{row.field_id} — {row.field_name} ({row.uom})": row.field_id for row in registry.itertuples()}
    selected = st.multiselect("Data Fields", list(field_options), default=list(field_options)[:3], key="manual_fields")
    with st.form("manual_input"):
        first, second = st.columns(2)
        day = first.date_input("Date", date.today())
        time_value = second.time_input("Time", datetime.now().replace(minute=0, second=0, microsecond=0).time())
        values = {field_options[label]: st.number_input(label, value=None, placeholder="Enter value") for label in selected}
        save = st.form_submit_button("Validate and Save", type="primary")
    if save:
        row = {"Date": day.isoformat(), "Time": time_value.strftime("%H:%M"), "Business unit": bu, "Plant": equipment_row["plant"], "Unit/Section": equipment_row["unit_section"], "Equipment": equipment_id, **values}
        clean, issues, flags = storage.validate_rows(bu, source, pd.DataFrame([row]))
        if not issues.empty:
            st.error("Validation failed.")
            safe_dataframe(issues, hide_index=True)
        else:
            count, flag_count = storage.save_validated_input(bu, source, clean, user.username)
            storage.notify(bu, f"{count} {storage.source_label(source)} row saved ({flag_count} flags).", "error" if flag_count else "success", created_by=user.username)
            st.success(f"Saved {count} row; {flag_count} validation flag(s).")


def bulk_upload_panel(bu: str, user: auth.User) -> None:
    if not auth.allowed(user, "bulk_input"):
        st.warning("Your role does not allow bulk data upload.")
        return
    equipment = storage.equipment(bu)
    equipment = equipment[(equipment["active"].str.lower() == "true") & (equipment["placeholder"].str.lower() != "true")]
    if equipment.empty:
        st.info("No active equipment is configured.")
        return
    equipment_options = {f"{row.equipment_id} — {row.equipment_name}": row.equipment_id for row in equipment.itertuples()}
    equipment_label = st.selectbox("1. Select Equipment Mapping Scope", list(equipment_options), key="bulk_equipment")
    equipment_id = equipment_options[equipment_label]
    source = st.selectbox("2. Select Source", list(storage.SOURCES), key="bulk_source", format_func=storage.source_label)
    registry = mapped_registry(bu, source, equipment_id=equipment_id)
    field_options = {f"{row.field_id} — {row.field_name} ({row.uom})": row.field_id for row in registry.itertuples()}
    selected_labels = st.multiselect("3. Select Mapped Data Fields to Upload", list(field_options), key="bulk_fields")
    selected_ids = [field_options[label] for label in selected_labels]
    st.caption(f"The template will contain the six identification columns plus only {len(selected_ids)} mapped data field(s).")
    st.download_button(
        "4. Download Tailored CSV Template",
        storage.template_bytes(bu, source, selected_ids, equipment_id=equipment_id),
        f"{bu}_{storage.source_label(source).lower().replace(' ', '_')}_{equipment_id}_selected_template.csv",
        "text/csv",
        disabled=not selected_ids,
    )
    upload = st.file_uploader("5. Upload Completed CSV or Excel", type=["csv", "xlsx"], key="bulk_file", disabled=not selected_ids)
    if upload:
        try:
            frame = pd.read_csv(upload, dtype=str, keep_default_na=False) if upload.name.lower().endswith(".csv") else pd.read_excel(upload, dtype=str).fillna("")
            clean, issues, flags = storage.validate_rows(bu, source, frame)
            uploaded_fields = [column for column in frame.columns if column in set(registry["field_id"])]
            selection_issues = []
            for field in sorted(set(selected_ids) - set(uploaded_fields)):
                selection_issues.append({"row": 0, "field": field, "severity": "Error", "message": "Selected field is missing from the uploaded template"})
            for field in sorted(set(uploaded_fields) - set(selected_ids)):
                selection_issues.append({"row": 0, "field": field, "severity": "Error", "message": "Field was not selected for this upload"})
            if selection_issues:
                issues = pd.concat([issues, pd.DataFrame(selection_issues)], ignore_index=True)
            st.markdown("#### Validation Report")
            if issues.empty:
                st.success(f"{len(clean)} rows passed structural validation for the selected fields.")
            else:
                safe_dataframe(issues, width="stretch", hide_index=True)
            if not flags.empty:
                st.warning(f"{len(flags)} value(s) will be flagged but may still be saved.")
                safe_dataframe(flags, hide_index=True)
            if st.button("Save Validated Rows", disabled=not issues.empty, type="primary"):
                count, flag_count = storage.save_validated_input(bu, source, clean, user.username)
                storage.audit(bu, user.username, "bulk_upload", {"source": source, "equipment_scope": equipment_id, "fields": selected_ids, "rows": count, "flags": flag_count})
                st.success(f"Saved {count} rows.")
        except Exception as exc:
            st.error(f"Upload could not be read: {exc}")


def automatic_upload_panel(bu: str, user: auth.User) -> None:
    visible_bus = None if auth.allowed(user, "all_bu") else [bu]
    safe_dataframe(pipelines.status_frame(visible_bus), width="stretch", hide_index=True)
    if st.button("Refresh Pipeline Health", key="refresh_pipeline_health"):
        st.rerun()
    st.caption("Use Admin → Configure Data Pipeline to update source settings and schedules.")


def page_operational_data(bu: str, user: auth.User) -> None:
    sections = ["Manual Entry", "Automatic Upload", "Bulk Upload", "Derived Data", "Analyze Data"]
    section = st.radio("Operational Data Pipeline View", sections, horizontal=True, label_visibility="collapsed", key="operational_data_view")
    if section == "Manual Entry":
        manual_entry_panel(bu, user)
    elif section == "Automatic Upload":
        automatic_upload_panel(bu, user)
    elif section == "Bulk Upload":
        bulk_upload_panel(bu, user)
    elif section == "Derived Data":
        page_output(bu, user)
    else:
        page_analysis(bu, user)

def page_events(bu: str, user: auth.User) -> None:
    events = storage.read_csv(storage.bu_dir(bu) / "events.csv")
    view_tab, input_tab = st.tabs(["View Event Log", "Input Event"])
    with view_tab:
        if events.empty:
            st.info("No events have been logged.")
        else:
            types = sorted(set(";".join(events["event_types"]).split(";")))
            selected = st.multiselect("Event Type", [item for item in types if item])
            view = events if not selected else events[events["event_types"].apply(lambda value: any(item in value.split(";") for item in selected))]
            first, second = st.columns(2)
            start = first.date_input("From", pd.to_datetime(view["event_date"]).min().date(), key="event_from")
            end = second.date_input("To", pd.to_datetime(view["event_date"]).max().date(), key="event_to")
            dates = pd.to_datetime(view["event_date"], errors="coerce").dt.date
            view = view[(dates >= start) & (dates <= end)]
            safe_dataframe(view, width="stretch", hide_index=True)
            export_panel(view, "Event Log", bu, user, "events")
    with input_tab:
        if not auth.allowed(user, "events"):
            st.warning("Your role cannot create events.")
        else:
            event_types = ["Safety", "Process Deviation", "Equipment Failure", "Quality", "Environmental", "Shutdown", "Other"]
            selected_types = st.multiselect("Event Type(s)", event_types)
            event_format = st.radio("Event Format", ["Report", "Data Table", "Picture"], horizontal=True)
            equipment = storage.equipment(bu)
            equipment = equipment[equipment["active"].str.lower() == "true"]
            equipment_label = st.selectbox("Equipment", equipment.apply(lambda row: f"{row['equipment_id']} — {row['equipment_name']}", axis=1), key="event_eq")
            equipment_id = equipment_label.split(" — ", 1)[0]
            equipment_row = equipment[equipment["equipment_id"] == equipment_id].iloc[0]
            picture = st.file_uploader("Picture Attachment", type=["png", "jpg", "jpeg", "webp"], disabled=event_format != "Picture")
            send_field_update = st.checkbox("Send a Raw Field Data Update With This Event", value=False)
            field_registry = mapped_registry(bu, "Field", equipment_id=equipment_id)
            field_options = {f"{row.field_id} — {row.field_name} ({row.uom})": row.field_id for row in field_registry.itertuples()}
            selected_fields = st.multiselect("Raw Field Data Fields", list(field_options), disabled=not send_field_update, help="Choose an active F field mapped to this equipment for later comparison with Digital Data.")
            with st.form("event_input"):
                first, second = st.columns(2)
                day = first.date_input("Event Date", date.today())
                time_value = second.time_input("Event Time", datetime.now().replace(second=0, microsecond=0).time())
                title = st.text_input("Title")
                details = st.text_area("Report / Table Data / Observations")
                field_values = {field_options[label]: st.number_input(label, value=None, placeholder="Enter Raw Field Data reading") for label in selected_fields}
                send_notification = st.checkbox("Send Notification", value=True)
                submit = st.form_submit_button("Save Event", type="primary")
            if submit:
                if not selected_types or not title.strip():
                    st.error("Select an event type and enter a title.")
                elif send_field_update and (not selected_fields or not any(value is not None for value in field_values.values())):
                    st.error("Select at least one Raw Field Data field and enter a value.")
                else:
                    update_frame = pd.DataFrame()
                    if send_field_update:
                        update_frame = pd.DataFrame([{"Date": day.isoformat(), "Time": time_value.strftime("%H:%M"), "Business unit": bu, "Plant": equipment_row["plant"], "Unit/Section": equipment_row["unit_section"], "Equipment": equipment_id, **field_values}])
                        clean, issues, _ = storage.validate_rows(bu, "Field", update_frame)
                        if not issues.empty:
                            st.error("The Raw Field Data update was not saved because validation failed.")
                            safe_dataframe(issues, hide_index=True)
                            return
                        storage.save_validated_input(bu, "Field", clean, user.username)
                    picture_path = storage.save_attachment(bu, picture.name, picture.getvalue()) if picture else ""
                    event_id = f"EVT-{uuid.uuid4().hex[:8].upper()}"
                    row = {"event_id": event_id, "timestamp": storage.utcnow(), "event_date": day.isoformat(), "event_time": time_value.strftime("%H:%M"), "event_types": ";".join(selected_types), "format": event_format, "plant": equipment_row["plant"], "unit_section": equipment_row["unit_section"], "equipment": equipment_id, "title": title, "details": details, "picture_path": picture_path, "reported_by": user.display_name, "notification_sent": str(send_notification).lower(), "field_update_sent": str(send_field_update).lower(), "field_update_ids": ";".join(field_values)}
                    storage.append_rows(storage.bu_dir(bu) / "events.csv", [row])
                    storage.audit(bu, user.username, "event_created", {"event_id": event_id, "types": selected_types, "field_update": list(field_values)})
                    if send_notification:
                        critical = any(item in selected_types for item in ["Safety", "Equipment Failure", "Shutdown"])
                        storage.notify(bu, f"New event {event_id}: {title}", "error" if critical else "success", created_by=user.username)
                    st.success(f"Event {event_id} saved" + (" with a Raw Field Data update." if send_field_update else "."))


def page_analysis(bu: str, user: auth.User) -> None:
    data = long_data(bu)
    compare, dcs_tab = st.tabs(["Compare Any Data Field", "Instrument Check"])
    with compare:
        if data.empty:
            st.info("No data is available.")
        else:
            available_ids = set(data["field_id"].astype(str))
            defaults = list(data[data["source"].isin(["DCS", "Field"])]["field_id"].drop_duplicates().head(2))
            selected_ids = grouped_field_selector(bu, "analysis_compare", available_ids, defaults)
            analysis = st.selectbox("Analysis Type", ["Trend", "Prediction", "Mean", "Average", "Standard Deviation", "Minimum / Maximum"])
            chart_type, axis_mode = chart_controls("Line", "analysis")
            view = period_filter(data[data["field_id"].isin(selected_ids)], "analysis") if selected_ids else pd.DataFrame()
            if len(selected_ids) < 2:
                st.info("Select two or more fields across Digital Data, Raw Field Data, QAQC or Others.")
            elif view.empty:
                st.info("No readings are available for the selected fields and period.")
            else:
                dashboard.render_chart_grid(view, selected_ids, chart_type, axis_mode, "analysis")
                summary = view.groupby(["field_id", "field_name", "uom"], as_index=False).agg(count=("value", "count"), mean=("value", "mean"), std=("value", "std"), min=("value", "min"), max=("value", "max"))
                if analysis == "Prediction":
                    horizon = st.slider("Forecast Horizon (Periods)", 1, 30, 7)
                    forecasts = []
                    for (field_id, name), group in view.groupby(["field_id", "field_name"]):
                        values = group.sort_values("Timestamp")["value"].dropna().to_numpy()
                        x = np.arange(len(values))
                        if len(values) >= 2:
                            slope, intercept = np.polyfit(x, values, 1)
                            forecasts.append({"Field ID": field_id, "Data Field": name, "Trend Slope": slope, "Forecast End": intercept + slope * (len(values) + horizon - 1)})
                    display_data_table(pd.DataFrame(forecasts), bu, hide_index=True)
                display_data_table(summary, bu, width="stretch", hide_index=True)
                export_panel(summary, f"Operational Data Pipeline {analysis} Analysis", bu, user, "analysis")
    with dcs_tab:
        field_registry = active_registry(bu, "Field")
        dcs_registry = active_registry(bu, "DCS")
        recorded_pairs = dashboard.instrument_check_pairs(bu)
        field_options = field_registry.apply(lambda row: f"{row['field_id']} — {row['field_name']}", axis=1).tolist()
        paired_field_ids = [field_id for field_id in recorded_pairs if field_id in set(field_registry["field_id"].astype(str))]
        paired_default = paired_field_ids[0] if paired_field_ids else ""
        field_index = next((index for index, label in enumerate(field_options) if label.startswith(paired_default + " — ")), 0)
        field_label = st.selectbox("Raw Field Data Reading", field_options, index=field_index)
        selected_field_id = field_label.split(" — ", 1)[0]
        paired_dcs_ids = recorded_pairs.get(selected_field_id, [])
        dcs_options = dcs_registry.apply(lambda row: f"{row['field_id']} — {row['field_name']}", axis=1).tolist()
        paired_dcs_default = paired_dcs_ids[0] if paired_dcs_ids else ""
        dcs_index = next((index for index, label in enumerate(dcs_options) if label.startswith(paired_dcs_default + " — ")), 0)
        dcs_label = st.selectbox("Digital Data Reading", dcs_options, index=dcs_index)
        if paired_dcs_ids:
            st.caption("A saved default pair is selected. You can choose another Digital Data reading for this check.")
        monitor = st.number_input("Monitor Difference", min_value=0.0, value=5.0)
        critical = st.number_input("Critical Difference", min_value=monitor, value=max(10.0, monitor))
        exclude_shutdown = st.checkbox("Exclude Shutdown Days", value=True)
        field_id, dcs_id = field_label.split(" — ", 1)[0], dcs_label.split(" — ", 1)[0]
        field_frame, dcs_frame = source_frame(bu, "Field"), source_frame(bu, "DCS")
        keys = ["Date", "Time", "Equipment"]
        comparison = field_frame[keys + [field_id]].merge(dcs_frame[keys + [dcs_id]], on=keys, how="inner") if field_id in field_frame and dcs_id in dcs_frame else pd.DataFrame()
        if exclude_shutdown and not comparison.empty:
            events = storage.read_csv(storage.bu_dir(bu) / "events.csv")
            shutdown = set(events[events["event_types"].str.contains("Shutdown", case=False, na=False)]["event_date"]) if not events.empty else set()
            comparison = comparison[~comparison["Date"].isin(shutdown)]
        if not comparison.empty:
            comparison["Difference"] = (pd.to_numeric(comparison[field_id], errors="coerce") - pd.to_numeric(comparison[dcs_id], errors="coerce")).abs()
            comparison["Status"] = np.select([comparison["Difference"] >= critical, comparison["Difference"] >= monitor], ["Critical", "Monitor"], default="Normal")
            comparison["Timestamp"] = pd.to_datetime(comparison["Date"] + " " + comparison["Time"], errors="coerce")
            chart = comparison.melt(id_vars=["Timestamp"], value_vars=[field_id, dcs_id], var_name="field_id", value_name="value")
            names = {field_id: field_label.split(" — ", 1)[1], dcs_id: dcs_label.split(" — ", 1)[1]}
            units = pd.concat([field_registry, dcs_registry]).set_index("field_id")["uom"].to_dict()
            chart["field_name"] = chart["field_id"].map(names)
            chart["uom"] = chart["field_id"].map(units)
            chart_type, axis_mode = chart_controls("Line", "field_dcs")
            dashboard.render_chart_grid(chart, [field_id, dcs_id], chart_type, axis_mode, "field_dcs")
            display_data_table(comparison, bu, width="stretch", hide_index=True)
            export_panel(comparison, "Operational Data Pipeline Instrument Check", bu, user, "instrument_check")
        else:
            st.info("No paired readings are available for this selection.")


def page_process_optimization(bu: str, user: auth.User) -> None:
    """Process Optimization module within the Operational Data group."""
    data = long_data(bu)
    if data.empty:
        st.info("No data is available for optimization.")
        return
    available_ids = set(data["field_id"].astype(str))
    default_decisions = list(data[data["source"] == "DCS"]["field_id"].drop_duplicates().head(2))
    decision_ids = grouped_field_selector(bu, "optimization_decisions", available_ids, default_decisions)
    label_map = dashboard.field_label_map(active_registry(bu))
    outcome_options = [label_map[field] for field in data["field_id"].astype(str).drop_duplicates() if field in label_map and field not in decision_ids]
    if not outcome_options:
        st.info("Select fewer decision fields so an outcome remains available.")
        return
    outcome_label = st.selectbox("Outcome Data Field", outcome_options)
    outcome_id = outcome_label.split(" — ", 1)[0]
    objective = st.selectbox("Optimization Goal", ["Maximize outcome", "Minimize outcome", "Match target outcome"])
    target_value = st.number_input("Target Outcome", value=0.0, disabled=objective != "Match target outcome")
    aligned = operational.prepare_optimization_frame(data, decision_ids, outcome_id)
    bounds = {}
    if decision_ids:
        st.markdown("##### Decision Bounds")
        for field_id in decision_ids:
            observed = pd.to_numeric(aligned.get(field_id, pd.Series(dtype=float)), errors="coerce").dropna()
            low_default = float(observed.min()) if not observed.empty else 0.0
            high_default = float(observed.max()) if not observed.empty else 0.0
            left, right = st.columns(2)
            bounds[field_id] = (left.number_input(f"{field_id} Minimum", value=low_default, key=f"opt_low_{field_id}"), right.number_input(f"{field_id} Maximum", value=high_default, key=f"opt_high_{field_id}"))
    if st.button("Run Optimization", type="primary", disabled=not decision_ids):
        try:
            result = operational.optimize_linear_response(aligned, decision_ids, outcome_id, objective, target_value, bounds)
            st.session_state.optimization_result = (outcome_id, result)
            storage.audit(bu, user.username, "process_optimization_run", {"outcome": outcome_id, "decisions": decision_ids, "objective": objective})
        except Exception as exc:
            st.error(f"Optimization could not be completed: {exc}")
    if "optimization_result" in st.session_state:
        saved_outcome, result = st.session_state.optimization_result
        st.metric(f"Predicted {saved_outcome}", f"{result['predicted_outcome']:,.3f}", delta=f"{result['predicted_outcome'] - result['baseline_outcome']:+,.3f} vs model baseline")
        st.caption(f"Model fit: {result['rows']} aligned readings · R² {result['r_squared']:.3f}")
        recommendations = pd.DataFrame([{"Data Field": field, "Recommended Setting": value, "Model Coefficient": result["coefficients"][field]} for field, value in result["recommendation"].items()])
        display_data_table(recommendations, bu, width="stretch", hide_index=True)


def page_output(bu: str, user: auth.User) -> None:
    frame, definitions, errors = calculated_data(bu)
    if errors:
        st.warning(" | ".join(errors))
    if frame.empty:
        st.info("No data is available.")
        return
    view = period_filter(frame, "output")
    choices = definitions.apply(lambda row: f"{row['field_id']} — {row['field_name']}", axis=1).tolist()
    selected = st.multiselect("Calculated Fields", choices, default=choices[:4])
    method = st.selectbox("Calculate", ["Average", "Maximum", "Minimum"])
    rows = []
    for label in selected:
        field_id = label.split(" — ", 1)[0]
        metadata = definitions[definitions["field_id"] == field_id].iloc[0]
        value = formula.aggregate(view[field_id], method) if field_id in view else None
        target = float(metadata["period_target"]) if metadata["period_target"] else None
        status, variance = formula.target_status(value, target, metadata["target_direction"])
        rows.append({"Business Unit": bu, "Calculated Field": field_id, "Name": metadata["field_name"], method: value, "UOM": metadata["uom"], "Target": metadata["period_target"], "Variance": variance, "Status": status})
    result = pd.DataFrame(rows)
    display_data_table(result, bu, width="stretch", hide_index=True)
    export_panel(result, "Operational Data Pipeline Calculated Data Output", bu, user, "output")
    if auth.allowed(user, "export"):
        st.markdown("#### Complete Excel Workbooks")
        if st.button("Prepare Input, Calculated and Merged Excel"):
            inputs = storage.input_data(bu, list(storage.SOURCES))
            calculated_columns = [column for column in definitions["field_id"] if column in frame.columns]
            payload = exports.excel_bytes({"Input": inputs, "Calculated": frame[[column for column in storage.BASE_COLUMNS if column in frame] + calculated_columns], "Merged": frame})
            storage.audit(bu, user.username, "export_prepared", {"title": "Input Calculated Merged", "format": "Excel"})
            st.session_state.full_excel = payload
        if "full_excel" in st.session_state:
            st.download_button("Download Complete Excel", st.session_state.full_excel, f"{bu}_input_calculated_merged.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def page_parameters(bu: str, user: auth.User) -> None:
    equipment = storage.equipment(bu)
    equipment = equipment[(equipment["active"].str.lower() == "true") & (equipment["placeholder"].str.lower() != "true")]
    if equipment.empty:
        st.info("No active equipment is configured.")
        return
    equipment_labels = {f"{row.equipment_id} — {row.equipment_name} ({row.plant} / {row.unit_section})": row.equipment_id for row in equipment.itertuples()}
    equipment_label = st.selectbox("Equipment", list(equipment_labels), key="parameters_equipment")
    equipment_id = equipment_labels[equipment_label]
    all_data = long_data(bu, equipment_id=equipment_id)
    base = all_data[all_data["Equipment"] == equipment_id] if not all_data.empty else pd.DataFrame()
    available_ids = set(base["field_id"].astype(str)) if not base.empty else set()
    registry = mapped_registry(bu, equipment_id=equipment_id)
    defaults = []
    for sources in [("DCS",), ("Field",), ("Lab",)]:
        defaults.extend(registry[registry["source"].isin(sources) & registry["field_id"].isin(available_ids)]["field_id"].head(2).tolist())
    mapped_ids = set(registry["field_id"].astype(str))
    selected_ids = grouped_field_selector(bu, "parameters_fields", mapped_ids, defaults)
    process, quality = st.tabs(["Process", "Quality / QAQC"])
    with process:
        process_ids = [field for field in selected_ids if not field.startswith("L")]
        view = base[base["field_id"].isin(process_ids)] if not base.empty and process_ids else pd.DataFrame()
        if view.empty:
            st.info("This equipment has no readings for the selected process fields.")
        else:
            view = period_filter(view, "process_params")
            view_format = st.selectbox("View Format", ["Trend", "Table", "Summary"], key="proc_view")
            if view_format == "Trend":
                chart_type, axis_mode = chart_controls("Line", "process_params")
                dashboard.render_chart_grid(view, process_ids, chart_type, axis_mode, "process_params")
            elif view_format == "Table":
                display_data_table(view, bu, width="stretch", hide_index=True)
            else:
                summary = view.groupby(["field_id", "field_name", "uom"], as_index=False).agg(mean=("value", "mean"), min=("value", "min"), max=("value", "max"))
                display_data_table(summary, bu, hide_index=True)
            export_panel(view, "Process Operating Parameters", bu, user, "proc_params")
    with quality:
        qa_ids = [field for field in selected_ids if field.startswith("L")]
        view = base[base["field_id"].isin(qa_ids)] if not base.empty and qa_ids else pd.DataFrame()
        if view.empty:
            st.info("This equipment has no readings for the selected QAQC fields.")
        else:
            view = period_filter(view, "quality_params")
            view_format = st.selectbox("View Format", ["Trend", "Table", "Distribution"], key="qual_view")
            if view_format in {"Trend", "Distribution"}:
                chart_type, axis_mode = chart_controls("Line" if view_format == "Trend" else "Box Plot", "quality_params")
                dashboard.render_chart_grid(view, qa_ids, chart_type, axis_mode, "quality_params")
            else:
                display_data_table(view, bu, width="stretch", hide_index=True)
            export_panel(view, "QAQC Operating Parameters", bu, user, "qual_params")


MANUAL_RISK_MODE = "Manual / no preset"


def _risk_form_signature(values: dict[str, Any]) -> tuple[Any, ...]:
    return (
        values.get("mode", ""), values.get("description", ""), tuple(values.get("tags", [])),
        values.get("location", ""), values.get("equipment_type", ""), values.get("equipment", ""),
        values.get("motion", ""), values.get("status", ""), values.get("assessed_by", ""),
        values.get("department", ""),
    )


def _audit_risk_pdf_download(bu: str, username: str, serial: str, included: int, excluded: int) -> None:
    storage.audit(
        bu,
        username,
        "job_risk_assessment_exported",
        {"serial": serial, "format": "PDF", "hazards_included": included, "hazards_excluded": excluded},
    )


def risk_assessment_register(bu: str, department: str = "All") -> pd.DataFrame:
    """Load the live assessment log with a backward-compatible department column."""
    frame = storage.read_csv(storage.bu_dir(bu) / "risk_assessments.csv")
    if "department" not in frame:
        frame["department"] = ""
    if "account" not in frame:
        frame["account"] = ""
    if department and department != "All":
        frame = frame[frame["department"].astype(str).str.casefold() == department.casefold()]
    return frame.reset_index(drop=True)


def page_risk(bu: str, user: auth.User) -> None:
    if not auth.allowed(user, "risk"):
        st.warning("Your role does not allow creating job risk assessments.")
        return
    register, source, problem = risk_store.resolve(bu)
    if not register:
        st.warning(problem or "Job Risk Assessment register update required.")
        return

    preset_names = {f"{preset['id']} — {preset['n']}": preset for preset in register.presets}
    mode_options = [MANUAL_RISK_MODE] + list(preset_names)
    scope = f"{bu}:{register.fingerprint}"
    if st.session_state.get("risk_form_scope") != scope:
        for key in [
            "risk_mode", "risk_description", "risk_tags", "risk_location", "risk_equipment_type",
            "risk_equipment", "risk_motion", "risk_status", "risk_hazards", "risk_context",
            "risk_assessed_by", "risk_serial", "risk_generated_signature",
        ]:
            st.session_state.pop(key, None)
        st.session_state.risk_form_scope = scope

    defaults = {
        "risk_mode": MANUAL_RISK_MODE,
        "risk_description": "",
        "risk_tags": [],
        "risk_location": "",
        "risk_equipment_type": "",
        "risk_equipment": "",
        "risk_motion": register.motions[0],
        "risk_status": register.statuses[0],
        "risk_assessed_by": "",
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)

    def apply_risk_mode() -> None:
        selected = st.session_state.get("risk_mode", MANUAL_RISK_MODE)
        preset = preset_names.get(selected)
        if preset is None:
            values = defaults
        else:
            values = {
                "risk_description": preset.get("d", ""),
                "risk_tags": [tag for tag in preset.get("tags", []) if tag in register.tag_names],
                "risk_location": preset.get("loc", "") if preset.get("loc", "") in {item["n"] for item in register.locations} else "",
                "risk_equipment_type": preset.get("et", "") if preset.get("et", "") in register.equipment_types else "",
                "risk_equipment": preset.get("ref", "") if register.equip(preset.get("ref", "")) else "",
                "risk_motion": preset.get("mo", "") if preset.get("mo", "") in register.motions else register.motions[0],
                "risk_status": preset.get("st", "") if preset.get("st", "") in register.statuses else register.statuses[0],
            }
        for key, value in values.items():
            if key != "risk_mode":
                st.session_state[key] = value
        st.session_state.pop("risk_hazards", None)
        st.session_state.pop("risk_context", None)
        st.session_state.pop("risk_generated_signature", None)

    def sync_risk_equipment_type() -> None:
        record = register.equip(st.session_state.get("risk_equipment", ""))
        if record:
            st.session_state.risk_equipment_type = record["t"]

    with st.container(border=True, key="risk_assessment_controls"):
        register_label = f"{bu.title()} register"
        st.markdown(
            f'<div class="risk-hazard-summary" data-testid="risk-hazard-summary"><span class="icon" aria-hidden="true">i</span>'
            f'<strong>{register.hazard_count:,}</strong><span>approved hazards available for assessment</span>'
            f'<span class="register">{escape(register_label)}</span></div>',
            unsafe_allow_html=True,
        )
        st.selectbox("Assessment Mode / Preset", mode_options, key="risk_mode", on_change=apply_risk_mode)
        st.text_area("Job Description", key="risk_description", placeholder="Describe the work, tools and method")
        st.multiselect("Job Type / Activities", register.tag_names, key="risk_tags", placeholder="Select one or more activities")

        location_options = [""] + [item["n"] for item in register.locations]
        type_options = [""] + list(register.equipment_types)
        if st.session_state.risk_location not in location_options:
            st.session_state.risk_location = ""
        if st.session_state.risk_equipment_type not in type_options:
            st.session_state.risk_equipment_type = ""
        first, second = st.columns(2)
        location = first.selectbox(
            "Location", location_options, key="risk_location",
            format_func=lambda value: "Select location" if not value else value,
        )
        equipment_type = second.selectbox(
            "Equipment Type", type_options, key="risk_equipment_type",
            format_func=lambda value: "Select equipment type" if not value else value,
        )
        available = [
            item for item in register.equipment
            if register.available(item, location) and (not equipment_type or item["t"] == equipment_type)
        ]
        equipment_options = [""] + [item["n"] for item in available]
        if st.session_state.risk_equipment not in equipment_options:
            st.session_state.risk_equipment = ""
        equipment = st.selectbox(
            "Equipment", equipment_options, key="risk_equipment", on_change=sync_risk_equipment_type,
            format_func=lambda value: "Select equipment" if not value else value,
        )
        third, fourth = st.columns(2)
        motion = third.selectbox("Equipment Motion", register.motions, key="risk_motion")
        status = fourth.selectbox("Equipment Status", register.statuses, key="risk_status")
        assessed_by = st.text_input(
            "Assessed By *",
            key="risk_assessed_by",
            placeholder="Enter assessor's full name / staff ID",
            help="Required. This field intentionally starts empty for every new assessment.",
        )
        if user.department:
            st.caption(f"Department tag: {user.department}")

        form_values = {
            "mode": st.session_state.risk_mode,
            "description": st.session_state.risk_description.strip(),
            "tags": list(st.session_state.risk_tags),
            "location": location,
            "equipment_type": st.session_state.risk_equipment_type,
            "equipment": equipment,
            "motion": motion,
            "status": status,
            "assessed_by": assessed_by.strip(),
            "department": user.department,
        }
        if st.button("Generate Job Risk Assessment", type="primary", width="stretch"):
            missing = [
                label for label, value in (
                    ("Job Type / Activities", form_values["tags"]), ("Location", location),
                    ("Equipment Type", form_values["equipment_type"]), ("Equipment", equipment),
                    ("Assessed By", form_values["assessed_by"]),
                ) if not value
            ]
            if missing:
                st.error("Complete: " + ", ".join(missing) + ".")
            else:
                now = datetime.now(timezone.utc)
                hazards = collect_hazards(register, form_values["tags"], form_values["equipment_type"], motion, status)
                serial = make_serial(now, equipment, form_values["equipment_type"])
                st.session_state.risk_hazards = hazards
                st.session_state.risk_context = {**form_values, "generated": now.isoformat(timespec="seconds")}
                st.session_state.risk_serial = serial
                st.session_state.risk_generated_signature = _risk_form_signature(form_values)
                storage.append_rows(
                    storage.bu_dir(bu) / "risk_assessments.csv",
                    [{
                        "serial": serial, "timestamp": storage.utcnow(), "preset": form_values["mode"],
                        "job_type": ";".join(form_values["tags"]), "location": location,
                        "equipment": equipment, "hazard_count": len(hazards),
                        "assessed_by": form_values["assessed_by"], "department": user.department,
                        "account": user.username,
                    }],
                )
                storage.audit(
                    bu, user.username, "job_risk_assessment_generated",
                    {"mode": form_values["mode"], "hazards": len(hazards), "serial": serial,
                     "assessed_by": form_values["assessed_by"], "department": user.department},
                )

    with st.expander("Risk Assessment Register", expanded=False):
        full_register = risk_assessment_register(bu)
        departments = sorted({item for item in full_register["department"].astype(str) if item})
        options = ["All"] + departments
        default_department = user.department if user.department in departments else "All"
        selected_department = st.selectbox(
            "Filter by Department", options, index=options.index(default_department), key="risk_department_filter",
        )
        register_view = risk_assessment_register(bu, selected_department)
        st.caption(f"{len(register_view):,} assessment(s)")
        safe_dataframe(register_view, width="stretch", hide_index=True)

    hazards = st.session_state.get("risk_hazards", [])
    context = st.session_state.get("risk_context", {})
    if not hazards:
        return
    if st.session_state.get("risk_generated_signature") != _risk_form_signature(form_values):
        st.warning("The assessment fields changed after generation. Generate the assessment again to review and export the updated selection.")
        return

    st.markdown(
        f'<div data-testid="risk-generation-marker" data-mode="{escape(str(context.get("mode", "")))}" data-hazards="{len(hazards)}" aria-hidden="true"></div>',
        unsafe_allow_html=True,
    )

    table = pd.DataFrame([
        {"ID": hazard["uid"], "Category": hazard["cat"], "Hazard": hazard["hz"], "Initial": hazard["lv"], "Controls": hazard["ct"], "Residual": hazard["rd"], "Responsible": hazard["rp"]}
        for hazard in hazards
    ])
    safe_dataframe(table, width="stretch", hide_index=True)
    excluded = st.multiselect(
        "Review: Exclude Risks That Are Not Applicable",
        [hazard["uid"] for hazard in hazards],
        key=f"risk_excluded_{st.session_state.risk_serial}",
    )
    if auth.allowed(user, "export"):
        serial = st.session_state.risk_serial
        payload = {
            "serial": serial, "bu": bu.title(), "company": "OPERA-X — DANGOTE INDUSTRIES",
            "form_title": "JOB RISK ASSESSMENT FORM", "register_status": "Approved",
            "register_source": source, "fingerprint": register.fingerprint,
            "header": [
                ("Assessment No.", serial), ("Mode / Preset", context.get("mode")),
                ("Description", context.get("description")), ("Activities", ", ".join(context.get("tags", []))),
                ("Location", context.get("location")), ("Equipment Type", context.get("equipment_type")),
                ("Equipment", context.get("equipment")),
                ("Motion / Status", f"{context.get('motion')} / {context.get('status')}"),
                ("Department", context.get("department") or "-"),
            ],
            "hazards": hazards, "excluded": set(excluded), "categories": register.categories,
            "erp": [
                "Raise alarm and stop work.", "Make the area safe without personal exposure.",
                "Notify the control room and emergency response team.",
                "Provide first aid only when trained and safe.",
            ],
            "assessed_by": context.get("assessed_by", ""), "reviewed_by": "", "generated": context.get("generated", ""),
        }
        pdf = build_pdf(payload)
        st.download_button(
            "Print / Download Job Risk Assessment PDF",
            pdf,
            f"job_risk_assessment_{serial}.pdf",
            "application/pdf",
            type="primary",
            width="stretch",
            on_click=lambda: _audit_risk_pdf_download(bu, user.username, serial, len(hazards) - len(excluded), len(excluded)),
        )
    export_panel(table, "Job Risk Assessment Hazards", bu, user, "risk_table")


def page_lessons(bu: str, user: auth.User) -> None:
    path = storage.bu_dir(bu) / "lessons.csv"
    lessons = storage.load_lessons(bu)
    required = storage.LESSON_COLUMNS
    configured_categories = dashboard.hierarchy_options(bu)["lesson_categories"]
    saved_categories = [item for item in lessons["category"].astype(str).unique() if item]
    categories = list(dict.fromkeys(configured_categories + sorted(saved_categories)))
    events = storage.read_csv(storage.bu_dir(bu) / "events.csv")
    review, entry = st.tabs(["Review Lessons", "Input Lesson"])
    with review:
        if lessons.empty:
            st.info("No lessons have been recorded.")
        else:
            first, second, third, fourth = st.columns(4)
            category_filter = first.selectbox("Category", ["All"] + categories, key="lesson_category_filter")
            units = sorted([item for item in lessons["unit_section"].unique() if item])
            equipment_items = sorted([item for item in lessons["equipment"].unique() if item])
            unit = second.selectbox("Unit / Section", ["All"] + units)
            equipment_filter = third.selectbox("Equipment", ["All"] + equipment_items)
            order = fourth.selectbox("Sort", ["Newest", "Most Read"])
            view = lessons.copy()
            if category_filter != "All":
                view = view[view["category"] == category_filter]
            if unit != "All":
                view = view[view["unit_section"] == unit]
            if equipment_filter != "All":
                view = view[view["equipment"] == equipment_filter]
            if order == "Most Read":
                view = view.assign(_reads=pd.to_numeric(view["read_count"], errors="coerce").fillna(0)).sort_values(["_reads", "timestamp"], ascending=[False, False]).drop(columns="_reads")
            else:
                view = view.sort_values("timestamp", ascending=False)
            display_columns = ["lesson_id", "lesson_title", "category", "unit_section", "equipment", "event_id", "read_count", "entered_by", "timestamp"]
            safe_dataframe(view[display_columns], width="stretch", hide_index=True)
            if auth.allowed(user, "export"):
                st.download_button(
                    "Download Filtered Lessons Excel",
                    exports.excel_bytes({"Lessons": view[required]}),
                    f"{bu}_lesson_bank.xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="lesson_excel_download",
                )
            labels = {f"{row.lesson_id} — {row.lesson_title or 'Untitled lesson'}": row.lesson_id for row in view.itertuples()}
            if labels:
                selected_label = st.selectbox("Saved Lesson", list(labels))
                if st.button("View Selected Lesson", type="primary"):
                    lesson_id = labels[selected_label]
                    index = lessons[lessons["lesson_id"] == lesson_id].index[0]
                    reads = pd.to_numeric(lessons.at[index, "read_count"], errors="coerce")
                    lessons.at[index, "read_count"] = str(int(0 if pd.isna(reads) else reads) + 1)
                    storage.atomic_write_csv(path, lessons[required])
                    st.session_state.viewed_lesson_id = lesson_id
                lesson_id = st.session_state.get("viewed_lesson_id")
                selected_rows = lessons[lessons["lesson_id"] == lesson_id] if lesson_id else pd.DataFrame()
                if not selected_rows.empty:
                    row = selected_rows.iloc[0]
                    with st.container(border=True):
                        st.markdown(f"### {row['lesson_title'] or 'Untitled lesson'}")
                        st.caption(f"{row['category']} · {row['unit_section']} · {row['equipment'] or 'No equipment'} · Event {row['event_id'] or 'Unlinked'} · {row['read_count']} read(s)")
                        st.write(row["lesson"])
                        metadata = {"Lesson ID": row["lesson_id"], "Category": row["category"], "Unit / Section": row["unit_section"], "Equipment": row["equipment"], "Event": row["event_id"], "Entered By": row["entered_by"], "Recorded": row["timestamp"], "Attachment": row["attachment_name"]}
                        if auth.allowed(user, "export"):
                            pdf = exports.lesson_pdf_bytes(row["lesson_title"] or row["lesson_id"], metadata, row["lesson"])
                            st.download_button("Download Lesson as PDF", pdf, f"{row['lesson_id']}.pdf", "application/pdf")
                        if row["attachment_path"]:
                            try:
                                payload = storage.attachment_bytes(row["attachment_path"])
                                mime = row["attachment_type"] or storage.attachment_mime(row["attachment_name"])
                                if str(mime).startswith("image/"):
                                    st.image(payload, caption=row["attachment_name"])
                                elif str(mime).startswith("video/"):
                                    st.video(payload)
                                if auth.allowed(user, "export"):
                                    st.download_button("Download Supporting File", payload, row["attachment_name"], mime)
                            except Exception as exc:
                                st.warning(f"Supporting file is unavailable: {exc}")
    with entry:
        if not auth.allowed(user, "lessons"):
            st.warning("Your role cannot add lessons.")
        else:
            category = st.selectbox("Lesson Category", categories, key="lesson_category")
            link_event = st.checkbox("Link This Lesson to an Event", value=False, disabled=events.empty)
            event_row = None
            equipment_id = ""
            unit_section = ""
            if link_event and not events.empty:
                event_labels = {f"{row.event_id} — {row.title}": row for row in events.itertuples()}
                label = st.selectbox("Event", list(event_labels))
                event_row = event_labels[label]
                unit_section = event_row.unit_section
                if category == "Equipment":
                    equipment_id = event_row.equipment
                else:
                    keep_event_equipment = st.checkbox("Associate the linked event's equipment", value=False)
                    equipment_id = event_row.equipment if keep_event_equipment else ""
                st.caption(f"Unit / Section: {unit_section} · Equipment: {equipment_id or 'Not associated'}")
            else:
                equipment = storage.equipment(bu)
                equipment = equipment[(equipment["active"].str.lower() == "true") & (equipment["placeholder"].str.lower() != "true")]
                equipment_labels = {f"{row.equipment_id} — {row.equipment_name}": row for row in equipment.itertuples()}
                if category == "Equipment":
                    if equipment_labels:
                        equipment_label = st.selectbox("Equipment", list(equipment_labels))
                        equipment_row = equipment_labels[equipment_label]
                        equipment_id, unit_section = equipment_row.equipment_id, equipment_row.unit_section
                    else:
                        st.warning("No active equipment is configured. Add equipment before recording an Equipment lesson.")
                else:
                    units = dashboard.hierarchy_options(bu)["units"] or ["Plant-wide"]
                    unit_section = st.selectbox("Unit / Section", units, key="lesson_unit_section")
                    matching = {
                        label: row for label, row in equipment_labels.items()
                        if str(row.unit_section) == str(unit_section)
                    }
                    optional_label = st.selectbox("Equipment (Optional)", ["No equipment"] + list(matching), key="lesson_optional_equipment")
                    if optional_label != "No equipment":
                        equipment_id = matching[optional_label].equipment_id
            title = st.text_input("Lesson Title")
            lesson = st.text_area("Lesson Learned")
            attachment = st.file_uploader("Supporting File (Word, text, image, PDF or video)", type=[suffix.lstrip(".") for suffix in storage.ATTACHMENT_TYPES])
            if st.button("Save Lesson", type="primary"):
                if category == "Equipment" and not equipment_id:
                    st.error("Select equipment for an Equipment lesson.")
                elif not title.strip() or not lesson.strip():
                    st.error("Enter a lesson title and lesson details.")
                else:
                    try:
                        lesson_id = f"LES-{uuid.uuid4().hex[:8].upper()}"
                        event_id = event_row.event_id if event_row else ""
                        attachment_path = storage.save_attachment(bu, attachment.name, attachment.getvalue()) if attachment else ""
                        attachment_name = attachment.name if attachment else ""
                        attachment_type = storage.attachment_mime(attachment_name) if attachment else ""
                        row = {"lesson_id": lesson_id, "timestamp": storage.utcnow(), "event_id": event_id, "category": category, "unit_section": unit_section, "equipment": equipment_id, "lesson_title": title.strip(), "lesson": lesson, "attachment_path": attachment_path, "attachment_name": attachment_name, "attachment_type": attachment_type, "read_count": "0", "entered_by": user.username}
                        storage.append_rows(path, [row], required)
                        storage.audit(bu, user.username, "lesson_created", {"lesson_id": lesson_id, "category": category, "event_id": event_id or None, "attachment": attachment_name})
                        st.success(f"Lesson {lesson_id} saved" + (f" and linked to {event_id}." if event_id else " without an event link."))
                    except Exception as exc:
                        st.error(f"Lesson could not be saved: {exc}")


def add_user_form(current: auth.User) -> None:
    with st.form("add_user"):
        username = st.text_input("Username").strip().lower()
        name = st.text_input("Display Name")
        role = st.selectbox("Role", list(auth.SUPPORTED_ROLES))
        business_units = st.multiselect(
            "Business Units",
            config.business_units()["id"].tolist(),
            max_selections=1 if role in auth.SINGLE_BU_ROLES else None,
            disabled=role == "Super Admin",
            help="Managers, Operators, Patrollers and Risk Assessors are limited to one business unit.",
        )
        department = st.text_input("Department (required for Risk Assessor accounts)")
        password = st.text_input("Temporary Password", type="password")
        submit = st.form_submit_button("Create User")
    if submit:
        try:
            auth.create_user(username, name, role, business_units, password, department=department)
            storage.audit("shared", current.username, "user_created", {"username": username, "role": role})
            st.success("User created. The account can sign in immediately.")
        except Exception as exc:
            st.error(str(exc))


def manage_user_form(current: auth.User) -> None:
    users = storage.read_csv(storage.DATA_ROOT / "shared" / "users.csv")
    if users.empty:
        return
    st.markdown("#### Manage User Access")
    username = st.selectbox("Existing User", users["username"].tolist(), key="manage_username")
    index = users[users["username"] == username].index[0]
    row = users.loc[index]
    display_name = st.text_input("Display Name", row["display_name"], key="manage_display_name")
    roles = list(auth.SUPPORTED_ROLES)
    role = st.selectbox("Role", roles, index=roles.index(row["role"]) if row["role"] in roles else roles.index("Viewer"), key="manage_role")
    available_bus = config.business_units()["id"].tolist()
    assigned = [item for item in str(row["business_units"]).split(";") if item in available_bus]
    if role in auth.SINGLE_BU_ROLES:
        assigned = assigned[:1]
    business_units = st.multiselect(
        "Business Units", available_bus, default=assigned, disabled=role == "Super Admin",
        max_selections=1 if role in auth.SINGLE_BU_ROLES else None, key="manage_bus",
        help="Managers, Operators, Patrollers and Risk Assessors must be assigned to exactly one business unit.",
    )
    department = st.text_input("Department", str(row.get("department", "")), key="manage_department")
    active = st.checkbox("Active Account", value=str(row["active"]).lower() == "true", key="manage_active")
    if st.button("Save User Access", type="primary", key="save_user_access"):
        try:
            auth.update_user_access(username, display_name, role, business_units, active, department=department)
            storage.audit("shared", current.username, "user_access_changed", {"username": username, "role": role, "business_units": business_units, "active": active})
            st.success("User access updated.")
        except Exception as exc:
            st.error(str(exc))


def template_admin(bu: str, user: auth.User) -> None:
    templates = dashboard.load_templates(bu)
    module = st.selectbox("Dashboard", list(templates))
    module_templates = templates[module]
    labels = [template["name"] for template in module_templates]
    selected_name = st.selectbox("Template", labels)
    index = labels.index(selected_name)
    selected = module_templates[index]
    if module == "Operations Dashboard":
        registry = dashboard.operations_field_catalog(bu)[["field_id", "field_name", "uom"]]
    else:
        registry = active_registry(bu)[["field_id", "field_name", "uom"]]
    label_map = dashboard.field_label_map(registry)
    reverse = {label: field_id for field_id, label in label_map.items()}
    name = st.text_input("Template Name", selected["name"])
    scope_id = ""
    defaults_chart, defaults_table = selected.get("chart_fields", []), selected.get("table_fields", [])
    defaults_kpi = selected.get("kpi_fields", selected.get("table_fields", []))
    if module == "Equipment Overview":
        equipment = storage.equipment(bu)
        equipment = equipment[(equipment["active"].str.lower() == "true") & (equipment["placeholder"].str.lower() != "true")]
        scope_options = {"Template Default (all equipment without an override)": ""}
        scope_options.update({f"{row.equipment_id} — {row.equipment_name}": row.equipment_id for row in equipment.itertuples()})
        scope_label = st.selectbox("Key Parameter Mapping Scope", list(scope_options), help="Choose an equipment record to replace OPERA-X's intelligent default key-parameter mapping for that equipment.")
        scope_id = scope_options[scope_label]
        if scope_id:
            defaults_chart, defaults_table = dashboard.fields_for_equipment(selected, scope_id)
    if module == "Operations Dashboard":
        kpi_labels = st.multiselect("KPI Card Fields", list(reverse), default=[label_map[field] for field in defaults_kpi if field in label_map], key=f"admin_kpi_{module}_{selected['id']}")
    else:
        kpi_labels = []
    chart_label = "Key Parameters Shown on Charts" if module == "Equipment Overview" else "Data Fields Shown on Charts"
    chart_labels = st.multiselect(chart_label, list(reverse), default=[label_map[field] for field in defaults_chart if field in label_map][:12], max_selections=12, key=f"admin_chart_{module}_{selected['id']}_{scope_id}")
    table_labels = st.multiselect("Data Fields Shown in the Table", list(reverse), default=[label_map[field] for field in defaults_table if field in label_map][:12], max_selections=12, key=f"admin_table_{module}_{selected['id']}_{scope_id}")
    st.caption(f"Template panel defaults: {len(chart_labels)} of 12 chart fields · {len(table_labels)} of 12 table fields.")
    chart_type = st.selectbox("Chart Type", dashboard.CHART_TYPES, index=dashboard.CHART_TYPES.index(selected.get("chart_type", "Line")) if selected.get("chart_type", "Line") in dashboard.CHART_TYPES else 0, key="admin_template_chart")
    if st.button("Save Dashboard Template", type="primary"):
        if not name.strip():
            st.error("Enter a template name.")
        elif len(chart_labels) != 12 or len(table_labels) != 12:
            st.error("Select exactly 12 chart fields and 12 table fields so every dashboard template has 12 configurable panels.")
        else:
            selected["name"] = name.strip()
            chart_ids, table_ids = [reverse[label] for label in chart_labels], [reverse[label] for label in table_labels]
            if module == "Operations Dashboard":
                selected["kpi_fields"] = [reverse[label] for label in kpi_labels]
            if module == "Equipment Overview" and scope_id:
                selected.setdefault("equipment_fields", {})[scope_id] = {"chart_fields": chart_ids, "table_fields": table_ids}
            else:
                selected["chart_fields"], selected["table_fields"] = chart_ids, table_ids
            selected["chart_type"] = chart_type
            module_templates[index] = selected
            templates[module] = module_templates
            dashboard.save_templates(bu, templates)
            storage.audit(bu, user.username, "dashboard_template_changed", {"module": module, "template": selected["id"], "equipment": scope_id or "default"})
            st.success("Dashboard template saved.")


def field_mapping_admin(bu: str, user: auth.User) -> None:
    business_units = config.business_units()
    business_units = business_units[business_units["id"].map(lambda value: auth.can_access_bu(user, value))]
    bu_labels = {f"{row['name']} ({row['id']})": row["id"] for _, row in business_units.iterrows()}
    current_label = next((label for label, value in bu_labels.items() if value == bu), next(iter(bu_labels), ""))
    selected_bu_label = st.selectbox(
        "Business Unit",
        list(bu_labels),
        index=list(bu_labels).index(current_label) if current_label in bu_labels else 0,
        key="mapping_business_unit",
    )
    mapping_bu = bu_labels[selected_bu_label]
    mappings = dashboard.field_mapping_table(mapping_bu)
    if mappings.empty:
        st.info("No data fields are configured for this business unit.")
        return

    st.markdown("##### Excel review and bulk update")
    st.caption(
        "Download the controlled update template for bulk changes, or download the current mappings workbook for review. "
        "In the update template, Field Catalogue places Dashboard Template ID and Dashboard Template "
        "beside the equipment columns; add one row per additional equipment/template relationship. Bulk uploads validate "
        "every Field ID, Equipment ID and Dashboard Template ID before saving."
    )
    prepare_template_col, prepare_database_col = st.columns(2)
    if prepare_template_col.button("Prepare Excel Mapping Update Template", key=f"prepare_mapping_update_template_{mapping_bu}"):
        # Never leave an older, pre-upgrade workbook available if fresh
        # generation fails while a live mapping database is being migrated.
        st.session_state.pop("mapping_update_template", None)
        st.session_state.pop("mapping_update_template_bu", None)
        try:
            st.session_state.mapping_update_template = dashboard.mapping_update_template_bytes(mapping_bu)
            st.session_state.mapping_update_template_bu = mapping_bu
            storage.audit(mapping_bu, user.username, "field_mapping_update_template_prepared")
        except Exception as exc:
            st.error(f"The Excel Mapping Update Template could not be prepared: {exc}")
    if prepare_database_col.button("Prepare Current Mappings Workbook", key=f"prepare_mapping_database_{mapping_bu}"):
        st.session_state.pop("mapping_database_download", None)
        st.session_state.pop("mapping_database_download_bu", None)
        try:
            st.session_state.mapping_database_download = dashboard.mapping_database_bytes(mapping_bu)
            st.session_state.mapping_database_download_bu = mapping_bu
            storage.audit(mapping_bu, user.username, "field_mapping_database_prepared")
        except Exception as exc:
            st.error(f"The current mappings workbook could not be prepared: {exc}")

    download_template_col, download_database_col = st.columns(2)
    if st.session_state.get("mapping_update_template_bu") == mapping_bu and "mapping_update_template" in st.session_state:
        download_template_col.download_button(
            "Download Excel Update Template",
            st.session_state.mapping_update_template,
            f"{mapping_bu}_field_mapping_update_template.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"download_mapping_update_template_{mapping_bu}",
        )
    if st.session_state.get("mapping_database_download_bu") == mapping_bu and "mapping_database_download" in st.session_state:
        download_database_col.download_button(
            "Download Current Mappings Workbook",
            st.session_state.mapping_database_download,
            f"{mapping_bu}_field_mappings_database.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"download_mapping_database_{mapping_bu}",
        )

    uploaded_mapping = st.file_uploader(
        "Bulk upload mapping update (.xlsx)",
        type=["xlsx"],
        key=f"mapping_bulk_upload_{mapping_bu}",
        help="Use the OPERA-X Excel Mapping Update Template. The upload updates only Field IDs present in the editable mapping sheets.",
    )
    if uploaded_mapping is not None:
        st.caption(f"Selected: {uploaded_mapping.name} · {uploaded_mapping.size:,} bytes")
        if st.button("Validate and Apply Bulk Mapping Update", type="primary", key=f"apply_mapping_bulk_upload_{mapping_bu}"):
            try:
                summary = dashboard.bulk_update_field_mappings(mapping_bu, uploaded_mapping.getvalue())
                storage.audit(
                    mapping_bu,
                    user.username,
                    "field_mapping_bulk_updated",
                    {"file": uploaded_mapping.name, **summary},
                )
                st.success(
                    f"Bulk update applied and audited: {summary['fields_updated']:,} field(s), "
                    f"{summary['equipment_relationships']:,} equipment relationship(s), and "
                    f"{summary['template_relationships']:,} dashboard-template relationship(s)."
                )
                mappings = dashboard.field_mapping_table(mapping_bu)
            except Exception as exc:
                st.error(str(exc))

    equipment = storage.equipment(mapping_bu)
    equipment = equipment[
        (equipment["active"].astype(str).str.lower() == "true")
        & (equipment["placeholder"].astype(str).str.lower() != "true")
    ]
    equipment_labels = {
        f"{row.equipment_id} — {row.equipment_name}": str(row.equipment_id)
        for row in equipment.itertuples()
    }
    template_labels = {name: template_id for template_id, name in dashboard.MAPPING_TEMPLATES.items()}

    st.markdown("##### Filters and search")
    first, second, third = st.columns(3)
    source_filter = first.multiselect(
        "Source",
        [item for item in ["Digital Data", "Raw Field Data", "QAQC", "Others", "Calculated"] if item in set(mappings["Source"])],
        key="mapping_source_filter",
    )
    status_filter = second.multiselect(
        "Status",
        sorted(mappings["Status"].astype(str).unique()),
        key="mapping_status_filter",
    )
    search = third.text_input("Search Field ID or Name", key="mapping_search").strip().lower()
    fourth, fifth, sixth, seventh = st.columns(4)
    plant_filter = fourth.multiselect("Plant", sorted(item for item in equipment["plant"].astype(str).unique() if item), key="mapping_plant_filter")
    unit_filter = fifth.multiselect("Unit / Section", sorted(item for item in equipment["unit_section"].astype(str).unique() if item), key="mapping_unit_filter")
    equipment_filter_labels = sixth.multiselect("Equipment", list(equipment_labels), key="mapping_equipment_filter")
    template_filter_labels = seventh.multiselect("Dashboard Template", list(template_labels), key="mapping_template_filter")

    view = mappings.copy()
    if source_filter:
        view = view[view["Source"].isin(source_filter)]
    if status_filter:
        view = view[view["Status"].isin(status_filter)]
    if search:
        view = view[
            view["Field ID"].astype(str).str.lower().str.contains(search, regex=False)
            | view["Data Field"].astype(str).str.lower().str.contains(search, regex=False)
        ]
    if plant_filter:
        selected = set(plant_filter)
        view = view[view["_plants"].map(lambda values: bool(selected.intersection(values)))]
    if unit_filter:
        selected = set(unit_filter)
        view = view[view["_units"].map(lambda values: bool(selected.intersection(values)))]
    if equipment_filter_labels:
        selected = {equipment_labels[label] for label in equipment_filter_labels}
        view = view[view["_equipment_ids"].map(lambda values: bool(selected.intersection(values)))]
    if template_filter_labels:
        selected = {template_labels[label] for label in template_filter_labels}
        view = view[view["_template_ids"].map(lambda values: bool(selected.intersection(values)))]

    placeholders = int((mappings["Field Type"] == "Placeholder").sum())
    calculated = int((mappings["Field Type"] == "Calculated").sum())
    overrides = int((mappings["Mapping Type"] == "Admin Override").sum())
    st.caption(
        f"Showing {len(view):,} of {len(mappings):,} fields · {placeholders:,} placeholders · "
        f"{calculated:,} calculated fields · {overrides:,} Admin override(s)."
    )

    field_tab, equipment_tab, template_tab, edit_tab = st.tabs(
        ["Field View", "Equipment Reverse View", "Template Reverse View", "Edit Mapping"]
    )
    public_columns = [column for column in mappings.columns if not column.startswith("_")]
    with field_tab:
        safe_dataframe(view[public_columns], width="stretch", hide_index=True)

    equipment_reverse, template_reverse = dashboard.mapping_reverse_views(mapping_bu, view)
    with equipment_tab:
        st.caption("One row per equipment/data-field relationship. Filter Equipment, Plant or Unit above to review a specific item.")
        if equipment_reverse.empty:
            st.info("No equipment mappings match the current filters.")
        else:
            summary = (
                equipment_reverse.groupby(["Plant", "Unit / Section", "Equipment ID", "Equipment"], as_index=False)
                .agg(**{"Mapped Fields": ("Field ID", "nunique")})
                .sort_values(["Plant", "Unit / Section", "Equipment ID"])
            )
            safe_dataframe(summary, width="stretch", hide_index=True)
            safe_dataframe(equipment_reverse, width="stretch", hide_index=True)
    with template_tab:
        st.caption("One row per dashboard-template/data-field relationship. Filter Dashboard Template above to review one template.")
        if template_reverse.empty:
            st.info("No dashboard-template mappings match the current filters.")
        else:
            summary = (
                template_reverse.groupby(["Template ID", "Dashboard Template"], as_index=False)
                .agg(**{"Mapped Fields": ("Field ID", "nunique")})
                .sort_values("Dashboard Template")
            )
            safe_dataframe(summary, width="stretch", hide_index=True)
            safe_dataframe(template_reverse, width="stretch", hide_index=True)
    with edit_tab:
        if view.empty:
            st.info("No fields match the current filters. Clear or change the filters to edit a mapping.")
        else:
            field_options = {
                f"{row['Field ID']} — {row['Data Field']} ({row['Source']} · {row['Status']})": str(row["Field ID"])
                for _, row in view.iterrows()
            }
            field_label = st.selectbox("Data Field", list(field_options), key="mapping_field_editor")
            field_id = field_options[field_label]
            selected_row = mappings[mappings["Field ID"].astype(str) == field_id].iloc[0]
            current_equipment_ids = list(selected_row["_equipment_ids"])
            current_template_ids = list(selected_row["_template_ids"])
            equipment_reverse_labels = {value: label for label, value in equipment_labels.items()}
            template_reverse_labels = {value: label for label, value in template_labels.items()}
            selected_equipment_labels = st.multiselect(
                "Mapped Equipment",
                list(equipment_labels),
                default=[equipment_reverse_labels[item] for item in current_equipment_ids if item in equipment_reverse_labels],
                key=f"mapping_edit_equipment_{mapping_bu}_{field_id}",
            )
            selected_template_labels = st.multiselect(
                "Mapped Dashboard Templates",
                list(template_labels),
                default=[template_reverse_labels[item] for item in current_template_ids if item in template_reverse_labels],
                key=f"mapping_edit_templates_{mapping_bu}_{field_id}",
            )
            save_col, reset_col = st.columns(2)
            if save_col.button("Save Data Field Mapping", type="primary", key="save_data_field_mapping"):
                try:
                    equipment_ids = [equipment_labels[label] for label in selected_equipment_labels]
                    template_ids = [template_labels[label] for label in selected_template_labels]
                    dashboard.save_field_mapping(mapping_bu, field_id, equipment_ids, template_ids)
                    storage.audit(
                        mapping_bu,
                        user.username,
                        "field_mapping_changed",
                        {
                            "field_id": field_id,
                            "previous_equipment_ids": current_equipment_ids,
                            "previous_template_ids": current_template_ids,
                            "equipment_ids": equipment_ids,
                            "template_ids": template_ids,
                        },
                    )
                    st.success("Mapping saved, audited and applied to equipment/template-aware data-field dropdowns.")
                except Exception as exc:
                    st.error(str(exc))
            if reset_col.button("Reset to Computed Default", key="reset_data_field_mapping"):
                if dashboard.reset_field_mapping(mapping_bu, field_id):
                    storage.audit(mapping_bu, user.username, "field_mapping_reset", {"field_id": field_id})
                    st.success("The saved change was removed. The default mapping is active again.")
                else:
                    st.info("This field already uses its default mapping.")

    if st.button("Prepare Complete Mapping Workbook", key="prepare_mapping_workbook"):
        st.session_state.mapping_workbook = exports.excel_bytes(dashboard.mapping_export_sheets(mapping_bu, mappings))
        st.session_state.mapping_workbook_bu = mapping_bu
        storage.audit(mapping_bu, user.username, "field_mapping_workbook_prepared", {"fields": len(mappings)})
    if "mapping_workbook" in st.session_state and st.session_state.get("mapping_workbook_bu") == mapping_bu:
        st.download_button(
            "Download Complete Mapping Workbook (Excel)",
            st.session_state.mapping_workbook,
            f"{mapping_bu}_complete_field_mappings.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="download_mapping_workbook",
        )


def equipment_admin(bu: str, user: auth.User) -> None:
    records_tab, lists_tab = st.tabs(["Equipment Records", "Validation Lists"])
    with lists_tab:
        options = dashboard.hierarchy_options(bu)
        plants_text = st.text_area("Plants (One per Line)", "\n".join(options["plants"]), height=140)
        units_text = st.text_area("Units / Sections (One per Line)", "\n".join(options["units"]), height=180)
        types_text = st.text_area("Equipment Types (One per Line)", "\n".join(options["equipment_types"]), height=180)
        categories_text = st.text_area("Lesson Categories (One per Line)", "\n".join(options["lesson_categories"]), height=140)
        if st.button("Save Validation Lists", type="primary"):
            categories = [item.strip() for item in categories_text.splitlines() if item.strip()]
            if not {"Equipment", "General"}.issubset(categories):
                st.error("Lesson Categories must retain Equipment and General for compatibility with existing lessons.")
            else:
                dashboard.save_hierarchy_options(bu, {"plants": plants_text.splitlines(), "units": units_text.splitlines(), "equipment_types": types_text.splitlines(), "lesson_categories": categories})
                storage.audit(bu, user.username, "validation_lists_changed", {"lesson_categories": categories})
                st.success("Validation lists saved. Equipment and Lesson Bank dropdowns now use these values.")
    with records_tab:
        equipment = storage.equipment(bu)
        mode = st.radio("Record Set", ["Spare Placeholders", "All Equipment"], horizontal=True)
        candidates = equipment[equipment["placeholder"].str.lower() == "true"] if mode == "Spare Placeholders" else equipment
        if candidates.empty:
            st.info("No equipment records are available for this selection.")
            return
        labels = candidates.apply(lambda row: f"{row['equipment_id']} — {row['equipment_name']}", axis=1).tolist()
        selected_label = st.selectbox("Equipment Record", labels)
        selected_id = selected_label.split(" — ", 1)[0]
        index = equipment[equipment["equipment_id"] == selected_id].index[0]
        row = equipment.loc[index]
        options = dashboard.hierarchy_options(bu)
        plants = sorted(set(options["plants"] + [row["plant"]]))
        units = sorted(set(options["units"] + [row["unit_section"]]))
        types = sorted(set(options["equipment_types"] + [row["equipment_type"]]))
        name = st.text_input("Equipment Name", row["equipment_name"])
        first, second, third = st.columns(3)
        plant = first.selectbox("Plant", plants, index=plants.index(row["plant"]))
        unit = second.selectbox("Unit / Section", units, index=units.index(row["unit_section"]))
        equipment_type = third.selectbox("Equipment Type", types, index=types.index(row["equipment_type"]))
        active = st.checkbox("Active", value=row["active"].lower() == "true")
        keep_placeholder = st.checkbox("Keep as Spare Placeholder", value=row["placeholder"].lower() == "true" and mode != "Spare Placeholders", help="Clear this when converting a spare into normal equipment.")
        if st.button("Save Equipment Record", type="primary") and name.strip():
            equipment.loc[index, ["equipment_name", "plant", "unit_section", "equipment_type", "active", "placeholder"]] = [name.strip(), plant, unit, equipment_type, str(active).lower(), str(keep_placeholder).lower()]
            storage.atomic_write_csv(storage.bu_dir(bu) / "equipment.csv", equipment)
            storage.audit(bu, user.username, "equipment_configuration_changed", selected_id)
            st.success("Equipment record saved with validated hierarchy values.")
        safe_dataframe(equipment.head(100), width="stretch", hide_index=True)


def pipeline_admin(bu: str, user: auth.User) -> None:
    business_units = config.business_units(active_only=True)
    all_bu_ids = business_units["id"].astype(str).tolist()
    all_bu_labels = {str(row["id"]): str(row["name"]) for _, row in business_units.iterrows()}
    if auth.allowed(user, "all_bu"):
        visible_bus = None
        editable_bus = all_bu_ids
    else:
        editable_bus = [item for item in all_bu_ids if auth.can_access_bu(user, item)]
        visible_bus = editable_bus
    configurations = pipelines.configurations_for_business_units(visible_bus)
    states = pipelines.load_state()
    summary = pipelines.status_frame(visible_bus)
    safe_dataframe(summary, width="stretch", hide_index=True)
    if not configurations:
        st.info("No automatic data sources are assigned to your business units.")
        return
    labels = {
        f"{row['name']} — {', '.join(pipelines.pipeline_targets(row)) or 'Business unit column'}": row["id"]
        for row in configurations
    }
    selected_label = st.selectbox("Pipeline", list(labels), key="pipeline_admin_selected")
    selected_id = labels[selected_label]
    selected = next(row for row in configurations if row["id"] == selected_id)
    state = states.get(selected_id, {})
    st.caption(f"Current state: {state.get('last_status', 'never run')} · Last synced: {state.get('last_synced', 'Never')}")
    target_options = {"Route by Business unit column": pipelines.ROUTE_BY_COLUMN}
    target_options.update({f"{all_bu_labels.get(item, item)} ({item})": item for item in editable_bus})
    current_target = pipelines.ROUTE_BY_COLUMN if selected.get("target_mode") == "row" else str(selected.get("target_bu", ""))
    current_target_label = next((label for label, value in target_options.items() if value == current_target), next(iter(target_options)))
    target_label = st.selectbox("Target Business Unit", list(target_options), index=list(target_options).index(current_target_label), key=f"pipeline_target_{selected_id}")
    target_value = target_options[target_label]
    target_mode = "row" if target_value == pipelines.ROUTE_BY_COLUMN else "fixed"
    existing_allowed = [item for item in selected.get("allowed_business_units", []) if item in editable_bus]
    if target_mode == "row":
        default_allowed = existing_allowed or editable_bus
        allowed_business_units = st.multiselect(
            "Allowed Business Units",
            editable_bus,
            default=default_allowed,
            key=f"pipeline_allowed_bus_{selected_id}",
            help="Rows are routed by their Business unit value and accepted only for the selected business units.",
        )
    else:
        allowed_business_units = []
    shared_targets = set(pipelines.pipeline_targets(selected)) - set(editable_bus)
    shared_route_locked = bool(shared_targets) and not auth.allowed(user, "all_bu")
    if shared_route_locked:
        st.info("This source also serves another business unit. A Super Admin must change its shared routing.")
    enabled = st.checkbox("Enabled", value=bool(selected.get("enabled")), key=f"pipeline_enabled_{selected_id}")
    source_labels = {"api": "Source Endpoint", "script": "Source Location or Endpoint", "live_excel": "Watched Folder or Excel File"}
    source = st.text_input(
        source_labels.get(selected["kind"], "Source"),
        value=str(selected.get("source", "")),
        key=f"pipeline_source_{selected_id}",
        help="Enter the approved source location or endpoint for this data source.",
    )
    first, second = st.columns(2)
    interval = first.number_input(
        "Sync Interval (seconds)", min_value=1, max_value=86_400,
        value=int(selected.get("interval_seconds", 60)), step=1, key=f"pipeline_interval_{selected_id}",
    )
    secret_name = second.text_input(
        "Credential Reference (Optional)", value=str(selected.get("secret_name", "")),
        key=f"pipeline_secret_{selected_id}",
    )
    notes = st.text_area("Configuration Notes", value=str(selected.get("notes", "")), key=f"pipeline_notes_{selected_id}")
    if not selected.get("implemented"):
        st.warning("This source is not connected yet. Its status will remain Not Connected until setup is completed.")
    if st.button("Save Pipeline Configuration", type="primary", key=f"save_pipeline_{selected_id}", disabled=shared_route_locked):
        if target_mode == "row" and not allowed_business_units:
            st.error("Select at least one allowed business unit.")
            return
        updated = []
        for row in pipelines.load_configurations():
            if row["id"] == selected_id:
                row = {
                    **row,
                    "enabled": enabled,
                    "source": source.strip(),
                    "interval_seconds": int(interval),
                    "secret_name": secret_name.strip(),
                    "notes": notes.strip(),
                    "target_mode": target_mode,
                    "target_bu": target_value if target_mode == "fixed" else "",
                    "allowed_business_units": allowed_business_units if target_mode == "row" else [],
                }
            updated.append(row)
        pipelines.save_configurations(updated)
        if selected["kind"] == "live_excel" and source.strip():
            pipelines.ensure_source_folder({**selected, "source": source.strip()})
        configured_row = next(row for row in updated if row["id"] == selected_id)
        if selected_id == "refinery_dcs" and configured_row.get("target_mode") == "fixed":
            storage.save_json(storage.bu_dir(configured_row["target_bu"]) / "pipeline.json", {"url": source.strip(), "token_secret_name": secret_name.strip()})
        for target_bu in pipelines.pipeline_targets(configured_row):
            storage.audit(target_bu, user.username, "data_pipeline_configured", {"pipeline": selected_id, "target_bu": target_bu, "enabled": enabled, "interval_seconds": int(interval)})
        st.success("Pipeline configuration saved for future automatic updates.")
    if selected["kind"] == "live_excel":
        source_path = pipelines.source_file({**selected, "source": source}) if source.strip() else None
        if st.button("Run Live Excel Sync Now", disabled=not enabled or not source_path or not source_path.is_file(), key=f"run_pipeline_{selected_id}"):
            try:
                count, flag_count = pipelines.sync_live_excel(selected_id, user.username)
                st.success(f"Sync completed: {count} new row(s), {flag_count} flag(s).")
            except Exception as exc:
                st.error(f"Live Excel sync failed: {exc}")
    elif selected_id == "refinery_dcs":
        fixed_target = str(selected.get("target_bu", "")) if selected.get("target_mode") == "fixed" else ""
        if st.button("Pull Digital Data Now", disabled=not enabled or not source.strip() or not fixed_target, key="admin_pull_dcs"):
            try:
                token = str(st.secrets.get("dcs", {}).get(secret_name, "")) if secret_name else ""
                count, flag_count = dcs_connector.ingest(fixed_target, source.strip(), token, user.username)
                pipelines.record_external_status(selected_id, True, f"Ingested {count} row(s); {flag_count} flag(s).", target_bu=fixed_target)
                st.success(f"Ingested {count} rows; {flag_count} flags.")
            except Exception as exc:
                pipelines.record_external_status(selected_id, False, str(exc), target_bu=fixed_target or None)
                st.error(f"Digital Data pull failed: {exc}")


def page_admin(bu: str, user: auth.User) -> None:
    if not auth.allowed(user, "configure"):
        st.warning("Administrator role required.")
        return
    sections = ["Fields & Formulas", "Field Mappings", "Dashboard Templates", "Equipment", "Job Risk Assessment Registers", "Configure Data Pipeline", "Saved Views", "Audit & Backup"]
    if auth.allowed(user, "users"):
        sections.insert(0, "Users & Roles")
    if auth.allowed(user, "manage_business_units"):
        sections.insert(0, "Business Units")
    section = st.radio("Administration Area", sections, horizontal=True, label_visibility="collapsed", key="admin_area")
    if section == "Business Units":
        safe_dataframe(config.business_units(), width="stretch", hide_index=True)
        if auth.allowed(user, "manage_business_units"):
            st.markdown("#### Clone a Business Unit")
            source = st.selectbox("Template Business Unit", config.business_units()["id"].tolist())
            name = st.text_input("New Business Unit Name")
            active = st.checkbox("Activate Immediately")
            if st.button("Clone Business Unit") and name:
                try:
                    new = config.clone_business_unit(source, name, active, user.username)
                    st.success(f"Created {new}.")
                except Exception as exc:
                    st.error(str(exc))
            st.markdown("#### Name or Activate a Placeholder")
            target = st.selectbox("Business Unit", config.business_units()["id"].tolist(), key="edit_bu")
            new_name = st.text_input("Display Name", key="edit_bu_name")
            enabled = st.checkbox("Active", key="edit_bu_active")
            if st.button("Save Business Unit Configuration") and new_name:
                config.set_business_unit(target, new_name, enabled, user.username)
                st.success("Business unit updated.")
    elif section == "Users & Roles":
        users = storage.read_csv(storage.DATA_ROOT / "shared" / "users.csv")
        safe_dataframe(users.drop(columns=["password_hash"]), width="stretch", hide_index=True)
        if auth.allowed(user, "users"):
            add_user_form(user)
            manage_user_form(user)
    elif section == "Fields & Formulas":
        registry = storage.registry(bu)
        source_filter = st.selectbox("Source Registry", list(storage.SOURCES), key="admin_field_source", format_func=storage.source_label)
        candidates = registry[registry["source"] == source_filter]
        field_label = st.selectbox("Input Field", candidates.apply(lambda row: f"{row['field_id']} — {row['field_name']}", axis=1))
        field_id = field_label.split(" — ", 1)[0]
        metadata = candidates[candidates["field_id"] == field_id].iloc[0]
        field_name = st.text_input("Data Field Name", metadata["field_name"])
        first, second, third, fourth = st.columns(4)
        uom = first.text_input("UOM", metadata["uom"])
        low = second.text_input("Minimum", metadata["min_value"])
        high = third.text_input("Maximum", metadata["max_value"])
        target = fourth.text_input("Target", metadata["target"])
        direction = st.selectbox("Target Interpretation", ["High", "Low"], index=0 if metadata["target_direction"] == "High" else 1)
        is_active = st.checkbox("Active Field", value=metadata["active"].lower() == "true", help="Activate TA–TG fields here before manual entry, calculation or export.")
        if st.button("Save Input Field"):
            index = registry[registry["field_id"] == field_id].index[0]
            registry.loc[index, ["field_name", "uom", "min_value", "max_value", "target", "target_direction", "active"]] = [field_name, uom, low, high, target, direction, str(is_active).lower()]
            storage.atomic_write_csv(storage.bu_dir(bu) / "fields.csv", registry)
            storage.audit(bu, user.username, "field_configuration_changed", field_id)
            st.success("Input field updated.")
        st.markdown("#### Calculated Fields")
        definitions = storage.read_csv(storage.bu_dir(bu) / "calculated_fields.csv")
        safe_dataframe(definitions, width="stretch", hide_index=True)
        if not definitions.empty:
            calculated_field = st.selectbox("Calculated Field", definitions["field_id"])
            row = definitions[definitions["field_id"] == calculated_field].iloc[0]
            calculated_name = st.text_input("Calculated Field Name", row["field_name"])
            st.info("Use field IDs in square brackets, such as [DP1] or [CF1]. You can use standard arithmetic, comparisons, IF, MIN, MAX, ABS, MOD and ROUND. Saved baseline constants can also be used by name.")
            expression = st.text_input("Formula", row["formula"])
            status = st.selectbox("Status", ["active", "on hold", "disabled"], index=["active", "on hold", "disabled"].index(row["status"]) if row["status"] in ["active", "on hold", "disabled"] else 0)
            if st.button("Save Calculated Field"):
                index = definitions[definitions["field_id"] == calculated_field].index[0]
                definitions.loc[index, ["field_name", "formula", "status"]] = [calculated_name, expression, status]
                storage.atomic_write_csv(storage.bu_dir(bu) / "calculated_fields.csv", definitions)
                storage.audit(bu, user.username, "formula_configuration_changed", calculated_field)
                st.success("Calculated field updated.")
        st.markdown("#### Baseline Constants")
        st.caption("Baseline constants are reusable numeric assumptions—such as design capacity or standard efficiency—that can be referenced by name in calculated-field formulas. Edit the name/value table below; leave a row blank to ignore it.")
        constants = storage.json_setting(storage.bu_dir(bu) / "constants.json", {})
        constant_rows = pd.DataFrame([{"Constant Name": key, "Numeric Value": value} for key, value in constants.items()] + [{"Constant Name": "", "Numeric Value": None}])
        edited_constants = safe_data_editor(constant_rows, num_rows="dynamic", width="stretch", hide_index=True, key="baseline_constants_editor")
        if st.button("Save Baseline Constants"):
            try:
                parsed = {}
                for _, item in edited_constants.iterrows():
                    key = str(item["Constant Name"]).strip()
                    if not key:
                        continue
                    if not key.replace("_", "").isalnum() or key[0].isdigit():
                        raise ValueError(f"'{key}' is not a valid constant name. Use letters, numbers and underscores, starting with a letter.")
                    value = pd.to_numeric(item["Numeric Value"], errors="coerce")
                    if pd.isna(value):
                        raise ValueError(f"Enter a numeric value for {key}.")
                    parsed[key] = float(value)
                storage.save_json(storage.bu_dir(bu) / "constants.json", parsed)
                storage.audit(bu, user.username, "baseline_constants_changed", {"keys": list(parsed)})
                st.success("Baseline constants saved.")
            except Exception as exc:
                st.error(str(exc))
    elif section == "Field Mappings":
        field_mapping_admin(bu, user)
    elif section == "Dashboard Templates":
        template_admin(bu, user)
    elif section == "Equipment":
        equipment_admin(bu, user)
    elif section == "Job Risk Assessment Registers":
        register, source, problem = risk_store.resolve(bu)
        st.write("Current register: Approved and available" if register else f"Current register: {problem}")
        upload = st.file_uploader("Upload Approved Excel Job Risk Assessment Register", type=["xlsx"], key="risk_upload")
        note = st.text_input("Change Note")
        if upload and st.button("Validate and Activate Register"):
            try:
                risk_store.activate(bu, upload.getvalue(), user.username, note)
                st.success("Register validated and activated.")
            except Exception as exc:
                st.error(f"Register was not changed: {exc}")
        try:
            github = dict(st.secrets.get("github", {}))
        except Exception:
            github = {}
        if upload and github and st.button("Save Approved Register to Shared Repository"):
            try:
                url = risk_store.github_commit(bu, upload.getvalue(), user.username, github)
                st.success("The approved register was saved to the shared repository.")
            except Exception as exc:
                st.error(str(exc))
    elif section == "Configure Data Pipeline":
        pipeline_admin(bu, user)
    elif section == "Saved Views":
        presets = config.load_presets(bu)
        preset_summary = pd.DataFrame([{"Name": name, "Page": values.get("module", ""), "Template": values.get("template", "")} for name, values in presets.items()])
        safe_dataframe(preset_summary, width="stretch", hide_index=True)
        st.download_button("Download Saved Views", config.export_presets(bu), f"{bu}_saved_views.json", "application/json")
        upload = st.file_uploader("Upload Saved Views File", type=["json"], key="preset_upload")
        if upload and st.button("Import Saved Views"):
            try:
                count = config.import_presets(bu, upload.getvalue(), user.username)
                st.success(f"Imported {count} preset(s).")
            except Exception as exc:
                st.error(str(exc))
    elif section == "Audit & Backup":
        audit = storage.read_csv(storage.bu_dir(bu) / "audit_log.csv")
        audit_view = audit.copy()
        if not audit_view.empty and "action" in audit_view:
            audit_view["action"] = audit_view["action"].replace(
                {
                    "risk_assessment_generated": "job_risk_assessment_generated",
                    "risk_assessment_exported": "job_risk_assessment_exported",
                    "risk_register_activated": "job_risk_assessment_register_activated",
                    "dcs_connector_configured": "digital_data_connector_configured",
                    "data_input_saved": "operational_data_pipeline_input_saved",
                    "bulk_upload": "operational_data_pipeline_bulk_upload",
                }
            )
        safe_dataframe(audit_view.sort_values("timestamp", ascending=False) if not audit_view.empty else audit_view, width="stretch", hide_index=True)
        if st.button("Prepare Business Unit Backup ZIP"):
            output = io.BytesIO()
            with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
                for path in storage.bu_dir(bu).rglob("*"):
                    if path.is_file() and not path.name.endswith(".lock"):
                        archive.write(path, path.relative_to(storage.bu_dir(bu)))
            storage.audit(bu, user.username, "backup_prepared")
            st.session_state.backup_zip = output.getvalue()
        if "backup_zip" in st.session_state:
            st.download_button("Download Backup", st.session_state.backup_zip, f"{bu}_backup.zip", "application/zip")


def main() -> None:
    styles()
    if "user" not in st.session_state:
        do_login()
    user: auth.User = st.session_state.user
    configured_secret_users = secret_users()
    secret_usernames = {str(name).strip().lower() for name in configured_secret_users}
    refreshed = auth.get_secret_user(user.username, configured_secret_users) if user.username in secret_usernames else auth.get_user(user.username)
    if refreshed is None:
        st.session_state.clear()
        st.rerun()
    user = refreshed or user
    st.session_state.user = user
    password_change_gate(user)
    if "bu" not in st.session_state:
        direct_bu = auth.default_business_unit(user)
        if direct_bu:
            st.session_state.bu = direct_bu
        else:
            choose_bu(user)
    bu = st.session_state.bu
    if not auth.can_access_bu(user, bu):
        st.session_state.pop("bu", None)
        st.rerun()
    start_page = auth.default_page(user)
    if start_page and "top_navigation" not in st.session_state:
        st.session_state.top_navigation = start_page
    page = top_navigation(user, bu)
    routes = {
        "OPERA-X Home": page_home, "Plant Overview": page_plant, "Equipment Overview": page_equipment,
        "Operations Dashboard": page_operations, "Operational Data Pipeline": page_operational_data, "Event Log": page_events,
        "Operating Parameters": page_parameters, "Process Optimization": page_process_optimization,
        "Job Risk Assessment": page_risk, "Lesson Bank": page_lessons,
        "Admin / Super Admin": page_admin,
    }
    if auth.can_access_page(user, page):
        routes[page](bu, user)
    else:
        st.warning("This account is restricted to the Risk Assessment Generator for Okpella / Cement.")
    # Emitted after the route so browser tests can wait for the complete page,
    # not merely the earlier breadcrumb update during a Streamlit rerun.
    st.markdown(
        f'<div data-testid="operax-page-marker" data-page="{escape(page)}" aria-hidden="true"></div>',
        unsafe_allow_html=True,
    )




if __name__ == "__main__":
    main()
