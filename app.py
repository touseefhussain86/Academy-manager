import streamlit as st
import pandas as pd
import altair as alt
from datetime import date, datetime
import io, os, urllib.parse, html as _html
import db

# Build: 2026-12-06 — professional UI/UX upgrade (design system, responsive tables/charts,
# attendance presentation). Presentation only: no DB or calculation changes.
APP_BUILD = "2026-12-06-brandfix"
try:
    import pdfgen
    PDF_OK = True
except Exception:
    pdfgen = None
    PDF_OK = False

try:
    from logo_data import logo_bytes as _logo_bytes, LOGO_B64
    LOGO = _logo_bytes()
except Exception:
    LOGO = None
    LOGO_B64 = None

# AVELLO maker's mark (product brand). Embedded like the academy logo; if the
# module is ever missing, credits gracefully fall back to text only.
try:
    from avello_data import AVELLO_ICON_B64
except Exception:
    AVELLO_ICON_B64 = None

def _avello_icon_img(size=20):
    """Inline AVELLO icon as a small rounded badge; '' when asset unavailable."""
    if not AVELLO_ICON_B64:
        return ""
    return (f'<img class="avello-ic" src="data:image/png;base64,{AVELLO_ICON_B64}" '
            f'alt="AVELLO" style="width:{size}px;height:{size}px"/>')

st.set_page_config(page_title="Campus Manager Pro", page_icon=LOGO if LOGO else "🎓", layout="wide")

# ---------- Theme (light theme is forced in .streamlit/config.toml — keep text dark-on-light) ----------
st.markdown("""<style>
.stApp{background:#f7fafc;color:#0f2a44;font-family:"Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0f2a44 0%,#123a5c 100%)}
section[data-testid="stSidebar"] *{color:#fff !important}
section[data-testid="stSidebar"] .stRadio label{color:#fff !important}
h1,h2,h3,p,span,label{color:#0f2a44}
.stButton>button{background:#0e9a8b;color:#fff;border:none;border-radius:10px;padding:.55rem 1rem;font-weight:600;transition:all .15s ease;box-shadow:0 2px 6px rgba(14,154,139,.25);min-height:44px}
.stButton>button:hover{background:#0b7d70;transform:translateY(-1px);box-shadow:0 4px 10px rgba(14,154,139,.35)}
.stButton>button:active{transform:translateY(0)}
.stDownloadButton>button{background:#0f2a44;color:#fff;border:none;border-radius:10px;font-weight:600;transition:all .15s ease}
.stDownloadButton>button:hover{background:#1a456e;transform:translateY(-1px)}
/* Button labels render inside <p>/<span> markdown — force them white so the
   global dark-text rule above can't make them navy-on-navy (invisible). */
.stButton>button *,.stDownloadButton>button *{color:#fff !important}
a[data-testid="stLinkButton"]{border-radius:10px !important;font-weight:600}
.metric-card{background:#fff;border-radius:12px;padding:16px;box-shadow:0 2px 8px rgba(0,0,0,.08)}
.login-banner{background:linear-gradient(120deg,#0f2a44 0%,#0e9a8b 100%);border-radius:18px;padding:28px 24px;text-align:center;box-shadow:0 8px 24px rgba(15,42,68,.25);max-width:1200px;margin:0 auto 18px auto}
.login-banner h1{color:#fff !important;margin:0;font-size:2rem}
.login-banner p{color:#d7f3ef !important;margin:6px 0 0 0}
.login-banner .ur{color:#bfe9e2 !important;font-size:1.05rem}
.login-banner .tag{color:#fff !important;font-weight:600;font-size:1rem;margin-top:4px}
/* AVELLO maker's mark: icon badge + credit lines (login banner, sidebar, page head, footer) */
.avello-ic{border-radius:5px;vertical-align:middle;object-fit:cover;flex:0 0 auto}
.login-banner .avello-line{color:#fff !important;font-weight:700;font-size:1rem;margin-top:16px;display:flex;align-items:center;justify-content:center;gap:8px}
.login-banner .avello-line b{letter-spacing:.06em}
section[data-testid="stSidebar"] .sb-brand .sb-avello{display:flex;align-items:center;gap:6px;font-size:.74rem;font-weight:700;color:#9fdcd2 !important;margin-top:5px}
.ph-right{text-align:right}
.ph-brand{display:flex;align-items:center;justify-content:flex-end;gap:5px;color:#8aa0b5;font-size:.78rem;font-weight:700;margin-top:3px}
@media (max-width:640px){.ph-right{text-align:left}.ph-brand{justify-content:flex-start}}
.app-footer .avello-ic{margin:0 1px}
.feature-card{background:#fff;border-radius:14px;padding:16px 12px;text-align:center;box-shadow:0 3px 10px rgba(15,42,68,.08);border-top:4px solid #0e9a8b;height:100%}
.feature-card .ic{font-size:1.7rem;line-height:1}
.feature-card .t{font-weight:700;color:#0f2a44;margin-top:6px}
.feature-card .d{color:#5a6b7d;font-size:.85rem;margin-top:2px}
.login-box{background:#fff;border-radius:16px;padding:20px 18px;box-shadow:0 4px 16px rgba(15,42,68,.10);border:1px solid #e3edf5}
/* Login screen: centered logo (padded so the emblem never touches the edge),
   responsive feature-card grid, centered login card, bilingual title that
   wraps as whole phrases (no orphan Urdu word). */
.login-logo{text-align:center;margin:4px auto 12px auto}
.login-logo img{width:150px;max-width:44vw;height:auto;object-fit:contain;padding:10px;box-sizing:border-box;display:block;margin:0 auto}
.feature-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;max-width:1200px;margin:0 auto}
.st-key-login_card{max-width:440px;margin:0 auto;width:100%}
.st-key-login_card [data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:16px;box-shadow:0 4px 16px rgba(15,42,68,.10);border:1px solid #e3edf5 !important;padding:10px 8px}
.login-title{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:center;column-gap:.4em;row-gap:2px;font-size:1.35rem;font-weight:700;color:#0f2a44;margin:2px 0 10px 0;text-align:center}
.login-title .en,.login-title .ur{white-space:nowrap}
@media (max-width:900px){.feature-row{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:640px){.login-title{font-size:1.15rem}.login-banner{padding:22px 16px}.feature-card{padding:14px 8px}}
/* Dashboard responsive: let column rows wrap on small screens instead of
   squeezing. KPI cards 2x2, quick actions 3/2 per row with full labels,
   charts + notice/low-attendance + bottom sections stack full-width. */
.st-key-kpi_row [data-testid="stHorizontalBlock"],.st-key-quick_actions [data-testid="stHorizontalBlock"],.st-key-dash_charts [data-testid="stHorizontalBlock"],.st-key-dash_nb [data-testid="stHorizontalBlock"],.st-key-dash_bottom [data-testid="stHorizontalBlock"]{flex-wrap:wrap !important}
.kpi-card .lbl{overflow-wrap:break-word}
.st-key-quick_actions .stButton>button{white-space:normal !important;height:auto !important;min-height:44px;line-height:1.25}
.st-key-quick_actions .stButton>button p{white-space:normal !important}
@media (max-width:900px){
.st-key-kpi_row [data-testid="stColumn"],.st-key-kpi_row [data-testid="column"]{flex:1 1 calc(50% - 8px) !important;min-width:calc(50% - 8px) !important}
.st-key-quick_actions [data-testid="stColumn"],.st-key-quick_actions [data-testid="column"]{flex:1 1 calc(33.333% - 8px) !important;min-width:calc(33.333% - 8px) !important}
.st-key-dash_charts [data-testid="stColumn"],.st-key-dash_charts [data-testid="column"],.st-key-dash_nb [data-testid="stColumn"],.st-key-dash_nb [data-testid="column"],.st-key-dash_bottom [data-testid="stColumn"],.st-key-dash_bottom [data-testid="column"]{flex:1 1 100% !important;min-width:100% !important}
}
@media (max-width:640px){
[data-testid="stMainBlockContainer"]{padding-left:1rem !important;padding-right:1rem !important}
.st-key-quick_actions [data-testid="stColumn"],.st-key-quick_actions [data-testid="column"]{flex:1 1 calc(50% - 8px) !important;min-width:calc(50% - 8px) !important}
.kpi-card{padding:12px 12px 10px 12px}
h3{font-size:1.15rem !important}
}
.kpi-card{background:#fff;border-radius:14px;padding:16px 16px 12px 16px;box-shadow:0 3px 10px rgba(15,42,68,.08);border-left:6px solid #0e9a8b;height:100%}
.kpi-card .ic{font-size:1.4rem}
.kpi-card .lbl{color:#5a6b7d;font-size:.82rem;font-weight:600;text-transform:uppercase;letter-spacing:.03em}
.kpi-card .val{color:#0f2a44;font-size:1.55rem;font-weight:800;line-height:1.15;margin-top:2px}
.kpi-card .sub{color:#5a6b7d;font-size:.85rem;margin-top:2px}
.kpi-teal{border-left-color:#0e9a8b}.kpi-navy{border-left-color:#0f2a44}.kpi-green{border-left-color:#22a06b}.kpi-amber{border-left-color:#e8a13a}
.chip{display:inline-block;padding:6px 14px;border-radius:999px;font-weight:700;font-size:.9rem;margin-right:6px;margin-bottom:6px}
.chip-p{background:#e3f6ef;color:#0b7d4f !important;border:1px solid #a9e3c8}
.chip-a{background:#fdecec;color:#b42318 !important;border:1px solid #f5b5b0}
.chip-l{background:#fff4e0;color:#9a6200 !important;border:1px solid #f2d492}
.soft-card{background:#fff;border-radius:14px;padding:16px;box-shadow:0 3px 10px rgba(15,42,68,.07);border:1px solid #e8f0f6;margin-bottom:12px}
/* HTML tables: wrap reliably at phone widths (st.dataframe clips).
   .scroll variant: wide page tables swipe sideways instead of squeezing. */
.dash-table-wrap{background:#fff;border-radius:12px;border:1px solid #e8f0f6;box-shadow:0 3px 10px rgba(15,42,68,.07);overflow:hidden;margin-bottom:10px}
.dash-table-wrap.scroll{overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch}
.dash-table-wrap.scroll .dash-table{min-width:720px}
.dash-table{width:100%;border-collapse:collapse;font-size:.92rem;color:#0f2a44}
.dash-table th{background:#0f2a44;color:#fff !important;text-align:left;padding:8px 10px;font-size:.8rem;text-transform:uppercase;letter-spacing:.03em;overflow-wrap:break-word}
.dash-table td{padding:7px 10px;border-bottom:1px solid #eef3f8;vertical-align:middle;overflow-wrap:break-word}
.dash-table tr:last-child td{border-bottom:none}
.dash-table tr:nth-child(even) td{background:#f6fafc}
.dash-table th.num,.dash-table td.num{text-align:right;white-space:nowrap}
.dash-table td.pct{min-width:86px}
.dash-table .pct-txt{font-weight:700;font-size:.85rem;margin-bottom:3px}
.att-bar{height:8px;background:#e8f0f6;border-radius:99px;overflow:hidden}
.att-bar>div{height:100%;border-radius:99px}
@media (max-width:640px){.dash-table{font-size:.8rem}.dash-table th{padding:6px 7px;font-size:.72rem}.dash-table td{padding:6px 7px}}
.def-card{background:#fff;border-radius:14px;padding:14px 16px;box-shadow:0 3px 10px rgba(15,42,68,.07);border-left:6px solid #e8a13a;margin-bottom:10px}
.def-card .nm{font-weight:800;color:#0f2a44;font-size:1.02rem}
.def-card .meta{color:#5a6b7d;font-size:.9rem}
.def-card .bal{color:#b42318;font-weight:800}
.notice-card{background:#fff;border-radius:14px;padding:14px 16px;box-shadow:0 3px 10px rgba(15,42,68,.07);border-left:6px solid #0e9a8b;margin-bottom:10px}
.notice-card .nt{font-weight:800;color:#0f2a44;font-size:1.02rem}
.notice-card .nm2{color:#5a6b7d;font-size:.82rem;margin:2px 0 6px 0}
.notice-card .nb{color:#0f2a44;font-size:.95rem;white-space:pre-wrap}
.print-doc{background:#fff;border:2px solid #0e9a8b;border-radius:12px;padding:22px;max-width:640px;margin:0 auto}
.print-doc h2{color:#0f2a44 !important;text-align:center;margin:4px 0}
.print-doc table{width:100%;border-collapse:collapse;margin-top:10px}
.print-doc td{padding:6px 8px;border:1px solid #cfe3d4;color:#0f2a44 !important;font-size:.95rem}
.print-doc td.lb{font-weight:700;color:#5a6b7d !important;background:#eaf5ec;width:34%}
.print-doc .amt{font-weight:800}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.78rem;font-weight:700}
.badge-active{background:#e3f6ef;color:#0b7d4f !important}
.badge-left{background:#eef2f6;color:#5a6b7d !important}
.app-footer{text-align:center;color:#8aa0b5;font-size:.82rem;padding:18px 8px 6px 8px;border-top:1px solid #e3edf5;margin-top:22px}
.app-footer *{color:#8aa0b5 !important}
.stTabs [data-baseweb="tab"]{font-weight:600}
div[data-testid="stExpander"]{border-radius:12px;border:1px solid #e3edf5;background:#fff}
div[data-testid="stDataFrame"]{border-radius:12px;overflow:hidden}
/* Result sheet (printable, green-header style) */
.result-sheet{width:100%;border-collapse:collapse;background:#fff;font-size:.95rem}
.result-sheet th{background:#14532d;color:#fff !important;padding:8px 10px;text-align:left;border:1px solid #14532d}
.result-sheet td{padding:7px 10px;border:1px solid #cfe3d4;color:#0f2a44 !important}
.result-sheet tr:nth-child(even) td{background:#eaf5ec}
.result-sheet tr.top3 td{background:#fff7d6 !important;font-weight:700}
.result-title{background:#14532d;color:#fff !important;text-align:center;padding:10px;font-weight:800;font-size:1.05rem;border-radius:10px 10px 0 0}
/* Attendance register header (paper-register style) */
.reg-title{background:#0e9a8b;color:#fff !important;text-align:center;padding:10px;font-weight:800;font-size:1.05rem;border-radius:10px 10px 0 0;margin-bottom:6px}
/* Dark-mode safety: if a user switches Streamlit's theme to dark, keep widgets
   light-styled like the rest of this design (prevents dark-on-dark text). */
[data-testid="stAlert"]{background:#eef6fb !important;border:1px solid #cfe0ef !important}
[data-testid="stAlert"] *{color:#0f2a44 !important}
[data-testid="stToast"]{background:#0f2a44 !important}
[data-testid="stToast"] *{color:#fff !important}
.stTextInput input,.stTextArea textarea,.stNumberInput input,.stDateInput input{background:#fff !important;color:#0f2a44 !important;border-color:#c9d8e6 !important}
[data-baseweb="select"]>div{background:#fff !important;color:#0f2a44 !important;border-color:#c9d8e6 !important}
[data-baseweb="popover"],[data-baseweb="popover"] [role="listbox"],[data-baseweb="menu"]{background:#fff !important}
[data-baseweb="popover"] *,[data-baseweb="menu"] *{color:#0f2a44 !important}
[data-testid="stTable"]{background:#fff !important}
[data-testid="stTable"] *{color:#0f2a44 !important}
[data-testid="stFileUploader"] section{background:#fff !important;border-color:#c9d8e6 !important}
[data-testid="stFileUploader"] *{color:#0f2a44 !important}
a[data-testid="stLinkButton"]{background:#fff !important;border-color:#c9d8e6 !important}
a[data-testid="stLinkButton"] *{color:#0f2a44 !important}
/* ---- Sidebar redesign: prominent expand control, brand header, nav menu ---- */
button[data-testid="stExpandSidebarButton"]{background:#0e9a8b !important;color:#fff !important;width:auto !important;min-width:48px !important;height:46px !important;padding:0 16px !important;border-radius:12px !important;border:none !important;box-shadow:0 6px 18px rgba(14,154,139,.5) !important;display:inline-flex !important;align-items:center !important;gap:6px !important;margin:6px 0 0 8px !important}
button[data-testid="stExpandSidebarButton"] svg{fill:#fff !important;width:24px !important;height:24px !important}
button[data-testid="stExpandSidebarButton"]::after{content:"Menu";font-weight:800;font-size:.92rem;color:#fff;letter-spacing:.02em}
/* When the sidebar is collapsed, the floating "» Menu" pill sits in the fixed
   header over the top of the main area — push page content down so headings
   start below the pill instead of underneath it. Keyed off the pill's presence
   (and the sidebar's aria-expanded state) so open-sidebar layout is untouched. */
[data-testid="stAppViewContainer"]:has(button[data-testid="stExpandSidebarButton"]) [data-testid="stMainBlockContainer"],[data-testid="stAppViewContainer"]:has(section[data-testid="stSidebar"][aria-expanded="false"]) [data-testid="stMainBlockContainer"]{padding-top:5rem !important}
[data-testid="stSidebarCollapseButton"] button{background:rgba(255,255,255,.12) !important;border-radius:8px !important;color:#fff !important}
[data-testid="stSidebarCollapseButton"] button svg{fill:#fff !important}
@media (min-width:768px){section[data-testid="stSidebar"]{min-width:288px !important;max-width:288px !important}[data-testid="stSidebarContent"]{width:288px !important}}
.sb-brand{display:flex;align-items:center;gap:12px;padding:4px 2px 14px 2px;border-bottom:1px solid rgba(255,255,255,.14);margin-bottom:14px}
.sb-brand img{width:46px;height:46px;border-radius:12px;object-fit:contain;padding:3px;box-sizing:border-box;background:#fff;flex:0 0 auto}
.sb-brand .sb-ic{width:46px;height:46px;border-radius:12px;background:#0e9a8b;display:flex;align-items:center;justify-content:center;font-size:1.4rem;flex:0 0 auto}
section[data-testid="stSidebar"] .sb-brand .sb-name{font-weight:800;font-size:1.02rem;line-height:1.15;color:#fff !important}
section[data-testid="stSidebar"] .sb-brand .sb-sub{font-size:.72rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#7fd8cc !important;margin-top:3px}
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:.72rem !important;font-weight:800 !important;letter-spacing:.12em;text-transform:uppercase;color:#9fdcd2 !important}
section[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.14) !important}
.st-key-sb_mode [data-testid="stRadioGroup"] > *,.st-key-sb_nav [data-testid="stRadioGroup"] > *{border-radius:10px !important;padding:10px 12px !important;margin-bottom:3px !important;cursor:pointer !important;transition:background .15s ease !important}
.st-key-sb_mode [data-testid="stRadioGroup"] > *:hover,.st-key-sb_nav [data-testid="stRadioGroup"] > *:hover{background:rgba(255,255,255,.10) !important}
.st-key-sb_mode [data-testid="stRadioGroup"] :has(> [data-testid="stMarkdownContainer"]) > :first-child,.st-key-sb_nav [data-testid="stRadioGroup"] :has(> [data-testid="stMarkdownContainer"]) > :first-child{display:none !important}
.st-key-sb_mode [data-testid="stRadioGroup"] > [data-selected],.st-key-sb_nav [data-testid="stRadioGroup"] > [data-selected],.st-key-sb_mode [data-testid="stRadioGroup"] > *:has([data-selected]),.st-key-sb_nav [data-testid="stRadioGroup"] > *:has([data-selected]),.st-key-sb_mode [data-testid="stRadioGroup"] > *:has(input:checked),.st-key-sb_nav [data-testid="stRadioGroup"] > *:has(input:checked){background:#0e9a8b !important;box-shadow:0 3px 10px rgba(14,154,139,.4) !important}
.st-key-sb_mode [data-testid="stRadioGroup"] > [data-selected] p,.st-key-sb_nav [data-testid="stRadioGroup"] > [data-selected] p,.st-key-sb_mode [data-testid="stRadioGroup"] > *:has([data-selected]) p,.st-key-sb_nav [data-testid="stRadioGroup"] > *:has([data-selected]) p,.st-key-sb_mode [data-testid="stRadioGroup"] > *:has(input:checked) p,.st-key-sb_nav [data-testid="stRadioGroup"] > *:has(input:checked) p{font-weight:800 !important}
.st-key-sb_nav [data-testid="stMarkdownContainer"] p{font-size:.95rem !important}
.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(1),.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(2),.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(8){flex-wrap:wrap !important}
.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(2),.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(8){margin-top:10px !important}
.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(1)::before{content:"MAIN"}
.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(2)::before{content:"RECORDS"}
.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(8)::before{content:"SYSTEM"}
.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(1)::before,.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(2)::before,.st-key-sb_nav [data-testid="stRadioGroup"] > *:nth-child(8)::before{display:block;flex:0 0 100%;width:100%;font-size:.66rem;font-weight:800;letter-spacing:.14em;color:#7fd8cc;margin:2px 2px 8px 2px}
.st-key-sb_nav [data-testid="stRadioGroup"] > [data-selected]::before,.st-key-sb_nav [data-testid="stRadioGroup"] > *:has([data-selected])::before,.st-key-sb_nav [data-testid="stRadioGroup"] > *:has(input:checked)::before{color:#d7f3ef}
section[data-testid="stSidebar"] .sb-footer{margin-top:18px;padding-top:12px;border-top:1px solid rgba(255,255,255,.14);font-size:.74rem;line-height:1.55}
section[data-testid="stSidebar"] .sb-footer *{color:#9fb6c9 !important}
@media print{section[data-testid="stSidebar"],header,.stButton,.stDownloadButton{display:none !important}.print-doc{overflow:visible !important}}
@media (max-width:640px){.login-banner h1{font-size:1.5rem}.kpi-card .val{font-size:1.3rem}}
/* ---- UI upgrade design system (2026-12-06): page headers, section cards,
   empty states, mini stats, metric cards, clickable KPI cards ---- */
.page-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 16px;margin:2px 0 14px 0;padding-bottom:10px;border-bottom:2px solid #e3edf5}
.page-head h1{font-size:1.9rem;font-weight:800;color:#0f2a44;margin:0;line-height:1.2}
.page-head .ph-meta{color:#5a6b7d;font-size:.92rem;font-weight:600}
@media (max-width:640px){.page-head h1{font-size:1.45rem}.page-head .ph-meta{font-size:.85rem}}
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border:1px solid #e8f0f6 !important;border-radius:14px;box-shadow:0 3px 10px rgba(15,42,68,.07);padding:6px 14px 10px 14px}
[data-testid="stVerticalBlockBorderWrapper"] h3{margin-top:4px}
.empty-state{border:2px dashed #c9d8e6;border-radius:14px;background:#fbfdfe;text-align:center;padding:22px 16px;margin:6px 0 10px 0}
.empty-state .es-ic{font-size:1.8rem;line-height:1}
.empty-state .es-t{font-weight:800;color:#0f2a44;margin-top:6px;font-size:1rem}
.empty-state .es-d{color:#5a6b7d;font-size:.88rem;margin-top:3px}
.mini-stat{background:#f6fafc;border:1px solid #e8f0f6;border-radius:12px;padding:10px 12px;text-align:center;height:100%}
.mini-stat .ms-lbl{color:#5a6b7d;font-size:.74rem;font-weight:700;text-transform:uppercase;letter-spacing:.04em}
.mini-stat .ms-val{color:#0f2a44;font-size:1.18rem;font-weight:800;margin-top:2px;white-space:nowrap}
.mini-stat.ms-green .ms-val{color:#0b7d4f}
.mini-stat.ms-amber .ms-val{color:#9a6200}
[data-testid="stMetric"]{background:#fff;border:1px solid #e8f0f6;border-radius:12px;padding:12px 14px;box-shadow:0 2px 6px rgba(15,42,68,.06)}
[data-testid="stMetricLabel"] p{color:#5a6b7d !important;font-weight:700;font-size:.78rem;text-transform:uppercase;letter-spacing:.03em}
[data-testid="stMetricValue"]{color:#0f2a44;font-weight:800}
.kpi-card{transition:transform .15s ease,box-shadow .15s ease;min-height:126px}
/* KPI cards (2026-12-06-uiupgrade3): the card HTML is display-only; a real
   visible full-width button sits directly beneath it in the same container.
   The invisible-overlay approach was abandoned — too fragile in Streamlit. */
.st-key-kpi_students [data-testid="stVerticalBlock"],.st-key-kpi_attendance [data-testid="stVerticalBlock"],.st-key-kpi_collected [data-testid="stVerticalBlock"],.st-key-kpi_pending [data-testid="stVerticalBlock"]{gap:.3rem}
.st-key-kpi_students .stButton>button,.st-key-kpi_attendance .stButton>button,.st-key-kpi_collected .stButton>button,.st-key-kpi_pending .stButton>button{background:transparent !important;color:#0e9a8b !important;border:none !important;box-shadow:none !important;min-height:40px;width:100%;font-weight:700;border-radius:10px}
.st-key-kpi_students .stButton>button *,.st-key-kpi_attendance .stButton>button *,.st-key-kpi_collected .stButton>button *,.st-key-kpi_pending .stButton>button *{color:#0e9a8b !important}
.st-key-kpi_students .stButton>button:hover,.st-key-kpi_attendance .stButton>button:hover,.st-key-kpi_collected .stButton>button:hover,.st-key-kpi_pending .stButton>button:hover{background:rgba(14,154,139,.10) !important;transform:none;box-shadow:none !important}
.st-key-kpi_students:hover .kpi-card,.st-key-kpi_attendance:hover .kpi-card,.st-key-kpi_collected:hover .kpi-card,.st-key-kpi_pending:hover .kpi-card{transform:translateY(-2px);box-shadow:0 6px 16px rgba(15,42,68,.14)}
.table-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch;border-radius:10px;margin-bottom:8px}
.result-sheet{min-width:600px}
.print-doc{overflow-x:auto}
.stTabs [data-baseweb="tab-list"]{overflow-x:auto;scrollbar-width:none}
.stTabs [data-baseweb="tab-list"]::-webkit-scrollbar{display:none}
div[data-testid="stDataEditor"]{border-radius:12px;overflow:hidden}
</style>""", unsafe_allow_html=True)

try:
    db.init_db()
except Exception:
    st.error("Database could not be started. Please restart the app or restore from a backup (Backup page).")
    st.stop()

academy = db.get_setting("academy_name", "Raza Science Academy")

# ---------- White-label branding (Settings page) ----------
# Each academy can set its own name / tagline / city / logo. Stored in the existing
# settings key-value table (no schema change). Defaults = Raza Science Academy +
# the embedded crest from logo_data.py, so the demo is unchanged out of the box.
# The product identity is "Campus Manager Pro by AVELLO" (login + sidebar footer).
ACADEMY_TAGLINE = db.get_setting("academy_tagline", "")
ACADEMY_CITY = db.get_setting("academy_city", "")
try:
    _custom_logo_b64 = db.get_setting("academy_logo_b64", "")
    if _custom_logo_b64:
        import base64 as _b64
        LOGO = _b64.b64decode(_custom_logo_b64)
        LOGO_B64 = _custom_logo_b64
except Exception:
    pass  # corrupt/absent custom logo -> keep the default crest

PAGES = ["📊 Dashboard", "👥 Students / طلباء", "✅ Attendance / حاضری", "💰 Fees / فیس",
         "📝 Results / نتائج", "🗓️ Timetable / ٹائم ٹیبل", "📢 Notices / نوٹس",
         "📄 Reports / رپورٹس", "💾 Backup / بیک اپ", "⚙️ Settings / سیٹنگز"]

MODES = ["🌙 Academy (Evening)", "🏫 School (Morning)", "📊 Both (Overview)"]
MODE_TO_SESSION = {"🌙 Academy (Evening)": "Academy", "🏫 School (Morning)": "School", "📊 Both (Overview)": None}

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "nav_page" not in st.session_state:
    st.session_state.nav_page = PAGES[0]
if "nav_radio" not in st.session_state:
    st.session_state["nav_radio"] = st.session_state.nav_page
if "mode" not in st.session_state:
    st.session_state.mode = MODES[0]
if "mode_radio" not in st.session_state:
    st.session_state["mode_radio"] = st.session_state.mode

def go_to(page_name, tab_key=None, tab_label=None):
    """Button callback: switch pages by setting the sidebar radio's OWN session-state key.
    (Setting nav_page alone does NOT work: once a keyed widget exists, Streamlit ignores
    its `index` argument and the radio snaps back to its stored value.) Callbacks run
    before the rerun, so writing widget state here is allowed; no st.rerun() needed.
    Optional tab_key/tab_label pre-selects an inner tab: the target page's st.tabs must
    use that key with on_change="rerun" so session_state[key] holds the active tab label."""
    st.session_state["nav_radio"] = page_name
    st.session_state.nav_page = page_name
    if tab_key and tab_label:
        st.session_state[tab_key] = tab_label

def _open_profile(sid):
    st.session_state["profile_student_id_sel"] = sid
    go_to("📝 Results / نتائج", "results_tabs", "👤 Student Profile")

def safe(fn, fallback_msg="Something went wrong. Please try again."):
    """Run a DB operation; show a friendly error instead of a traceback."""
    try:
        return fn()
    except ValueError as e:
        st.error(str(e))
    except Exception:
        st.error(fallback_msg)
    return None

def process_logo_upload(file_bytes, max_bytes=2_000_000, max_px=512):
    """Validate an uploaded logo image and return it as a base64 PNG string
    (normalized to <=512px so the settings table stays small).
    Raises ValueError with a friendly message on bad input."""
    import base64 as _b64
    if not file_bytes:
        raise ValueError("No file received. Please choose a PNG or JPG image.")
    if len(file_bytes) > max_bytes:
        raise ValueError("Logo image is too large (max 2 MB). Please use a smaller image.")
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(file_bytes))
        img.verify()
        img = Image.open(io.BytesIO(file_bytes)).convert("RGBA")
        img.thumbnail((max_px, max_px))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return _b64.b64encode(buf.getvalue()).decode("ascii")
    except ImportError:
        # Pillow unavailable: accept raw PNG/JPEG by magic bytes.
        if file_bytes[:8] == b"\x89PNG\r\n\x1a\n" or file_bytes[:3] == b"\xff\xd8\xff":
            return _b64.b64encode(file_bytes).decode("ascii")
        raise ValueError("That file is not a PNG or JPG image.")
    except ValueError:
        raise
    except Exception:
        raise ValueError("That file could not be read as an image. Please use a PNG or JPG logo.")

# Login
if not st.session_state.logged_in:
    st.markdown("<style>button[data-testid='stExpandSidebarButton']{display:none !important}</style>", unsafe_allow_html=True)
    if LOGO_B64:
        st.markdown(f'<div class="login-logo"><img src="data:image/png;base64,{LOGO_B64}" alt="Academy logo"/></div>', unsafe_allow_html=True)
    elif LOGO:
        _c1, _c2, _c3 = st.columns([1, 1, 1])
        with _c2:
            st.image(LOGO, width=150)
    # Build the banner as ONE unbroken HTML string: a blank line inside a
    # Markdown HTML block ends the block and the indented <p> lines after it
    # render as a literal code block (raw tags visible). The tagline line is
    # omitted entirely when unset, so no empty line can ever appear.
    _tag_parts = [_html.escape(p) for p in [ACADEMY_TAGLINE, ACADEMY_CITY] if p]
    _banner_parts = [f"<h1>{_html.escape(academy)}</h1>"]
    if _tag_parts:
        _banner_parts.append(f'<p class="tag">{" • ".join(_tag_parts)}</p>')
    _banner_parts.append("<p>Campus Manager Pro — School &amp; Academy Management System</p>")
    _banner_parts.append('<p class="ur">حاضری، فیس اور نتائج کا رجسٹر</p>')
    _banner_parts.append(f'<p class="avello-line">{_avello_icon_img(24)}<span>Campus Manager Pro by <b>AVELLO</b></span></p>')
    st.markdown('<div class="login-banner">' + "".join(_banner_parts) + "</div>", unsafe_allow_html=True)

    st.markdown("""<div class="feature-row">
        <div class="feature-card"><div class="ic">✅</div><div class="t">Attendance / حاضری</div><div class="d">Daily marking, monthly register &amp; % reports</div></div>
        <div class="feature-card"><div class="ic">💰</div><div class="t">Fees / فیس</div><div class="d">Collection, defaulters &amp; WhatsApp reminders</div></div>
        <div class="feature-card"><div class="ic">📝</div><div class="t">Results / نتائج</div><div class="d">Tests, marks, ranks &amp; printable result sheets</div></div>
        <div class="feature-card"><div class="ic">💾</div><div class="t">Backup / بیک اپ</div><div class="d">Daily auto-backups + one-tap restore</div></div>
    </div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    with st.container(border=True, key="login_card"):
        st.markdown('<div class="login-title"><span class="en">🔐 Admin Login</span><span class="sep">/</span><span class="ur" dir="rtl" lang="ur">ایڈمن لاگ ان</span></div>', unsafe_allow_html=True)
        pw = st.text_input("Admin Password / پاس ورڈ", type="password", placeholder="Enter password")
        if st.button("Login / لاگ ان ➜", use_container_width=True):
            if db.check_password(pw):
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Wrong password. Default: admin123 (change in Settings)")
        st.caption("Demo login: admin123 — please change after first login.")
    st.markdown(f'<div class="app-footer">🎓 {_html.escape(academy)} • {_avello_icon_img(16)} Campus Manager Pro by AVELLO — School &amp; Academy Management System</div>', unsafe_allow_html=True)
    st.stop()

# Sidebar
with st.sidebar:
    _logo_html = (f'<img src="data:image/png;base64,{LOGO_B64}" alt="logo"/>' if LOGO_B64
                  else '<div class="sb-ic">🎓</div>')
    st.markdown(
        f'<div class="sb-brand">{_logo_html}<div>'
        f'<div class="sb-name">{_html.escape(academy)}</div>'
        f'<div class="sb-sub">Campus Manager Pro</div>'
        f'<div class="sb-avello">{_avello_icon_img(18)}<span>by AVELLO</span></div>'
        f'</div></div>', unsafe_allow_html=True)
    if st.session_state.get("mode_radio") not in MODES:
        st.session_state["mode_radio"] = MODES[0]
    with st.container(key="sb_mode"):
        mode = st.radio("Mode / موڈ", MODES, key="mode_radio")
    st.session_state.mode = mode
    st.markdown("---")
    if st.session_state.get("nav_radio") not in PAGES:
        st.session_state["nav_radio"] = PAGES[0]
    with st.container(key="sb_nav"):
        page = st.radio("Menu / مینو", PAGES, key="nav_radio")
    st.session_state.nav_page = page
    st.markdown("---")
    st.markdown("**🔍 Search Student / طالب علم تلاش کریں**")
    _gs_query = st.text_input("Name or phone", key="global_search", placeholder="Type name…")
    if _gs_query.strip():
        _gs_results = db.get_students(search=_gs_query.strip(), status_filter="All")
        if _gs_results:
            _gs_pick = st.selectbox("Matches", _gs_results,
                                    format_func=lambda s: f"{s['name']} — {s['class_name']} ({s['session_type']})",
                                    key="global_search_pick")
            st.button("👤 Open Profile", use_container_width=True,
                      on_click=_open_profile, args=(_gs_pick["id"],))
        else:
            st.caption("No student found.")
    st.markdown("---")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()
    st.markdown(
        f'<div class="sb-footer">'
        f'<div>{_avello_icon_img(14)} Campus Manager Pro by AVELLO</div>'
        f'<div>{st.session_state.mode} • {date.today().strftime("%d %b %Y")}</div>'
        f'<div>Build {APP_BUILD}</div></div>', unsafe_allow_html=True)

SESSION = MODE_TO_SESSION[st.session_state.mode]  # 'Academy' | 'School' | None (Both)
MODE_LABEL = {"Academy": "🌙 Academy (Evening)", "School": "🏫 School (Morning)", None: "📊 Both (School + Academy)"}[SESSION]

today = date.today()
cur_month = today.strftime("%Y-%m")

# Database health banner
_db_ok, _db_msg = db.integrity_check()
if not _db_ok:
    st.error(f"⚠️ Database health check failed: {_db_msg}. Please restore from a backup on the Backup page.")

def excel_download(df, filename, label):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False)
    st.download_button(label, buf.getvalue(), file_name=filename, mime="application/vnd.openxmlformats-officedocument.spreadsheetml-officedocument.spreadsheetml.sheet")

def kpi_card(col, css_class, icon, label, value, sub="", target=None, tab_key=None, tab_label=None, btn_key=None, btn_label=None):
    """Stat card (display-only HTML). With target+btn_key, a real visible
    full-width button is rendered directly beneath the card inside the same
    keyed container; it calls the existing go_to() navigation."""
    card_html = f"""<div class="kpi-card {css_class}">
        <div class="ic">{icon}</div>
        <div class="lbl">{label}</div>
        <div class="val">{value}</div>
        <div class="sub">{sub}</div>
    </div>"""
    with col:
        if target and btn_key:
            with st.container(key=f"kpi_{btn_key}"):
                st.markdown(card_html, unsafe_allow_html=True)
                st.button(btn_label or "View →", key=f"kpi_btn_{btn_key}", on_click=go_to,
                          args=(target, tab_key, tab_label), use_container_width=True)
        else:
            st.markdown(card_html, unsafe_allow_html=True)

def page_head(title, meta=""):
    """Consistent page header: title left, meta (mode/date) + AVELLO credit
    right; wraps on mobile. The credit keeps the maker's mark visible on
    every page without scrolling."""
    meta_html = f'<div class="ph-meta">{meta}</div>' if meta else ""
    brand_html = f'<div class="ph-brand">{_avello_icon_img(16)}<span>Campus Manager Pro by AVELLO</span></div>'
    st.markdown(f'<div class="page-head"><h1>{title}</h1><div class="ph-right">{meta_html}{brand_html}</div></div>', unsafe_allow_html=True)

def empty_state(icon, title, msg=""):
    """Consistent empty-state placeholder (dashed card) for no-data sections."""
    msg_html = f'<div class="es-d">{msg}</div>' if msg else ""
    st.markdown(f'<div class="empty-state"><div class="es-ic">{icon}</div>'
                f'<div class="es-t">{title}</div>{msg_html}</div>', unsafe_allow_html=True)

def fee_trio(due, collected, pending):
    """Due / Collected / Pending mini-stat cards (values come from existing calcs)."""
    t1, t2, t3 = st.columns(3)
    for col, cls, lbl, val in (
            (t1, "", "Total Due", due), (t2, "ms-green", "Collected", collected),
            (t3, "ms-amber", "Pending", pending)):
        with col:
            st.markdown(f'<div class="mini-stat {cls}"><div class="ms-lbl">{lbl}</div>'
                        f'<div class="ms-val">Rs {val:,.0f}</div></div>', unsafe_allow_html=True)

def dash_table(headers, rows, num_cols=(), pct_col=None, scroll=False):
    """Responsive HTML table — wraps at phone widths where st.dataframe clips
    columns. num_cols: right-aligned; pct_col: % + inline bar. scroll=True:
    wide page tables swipe horizontally instead of squeezing columns."""
    import html as _html
    ths = "".join(
        f'<th class="{"num" if i in num_cols else ""}">{_html.escape(str(h))}</th>'
        for i, h in enumerate(headers))
    body = []
    for r in rows:
        tds = []
        for i, v in enumerate(r):
            if pct_col is not None and i == pct_col:
                p = max(0.0, min(100.0, float(v)))
                color = "#b42318" if p < 75 else "#0b7d4f"
                tds.append(f'<td class="pct"><div class="pct-txt">{p:.1f}%</div>'
                           f'<div class="att-bar"><div style="width:{p:.0f}%;background:{color}"></div></div></td>')
            elif i in num_cols:
                tds.append(f'<td class="num">{_html.escape(str(v))}</td>')
            else:
                tds.append(f'<td>{_html.escape(str(v))}</td>')
        body.append("<tr>" + "".join(tds) + "</tr>")
    wrap_cls = "dash-table-wrap scroll" if scroll else "dash-table-wrap"
    st.markdown(f'<div class="{wrap_cls}"><table class="dash-table"><thead><tr>'
                + ths + '</tr></thead><tbody>' + "".join(body) + '</tbody></table></div>',
                unsafe_allow_html=True)

def footer():
    st.markdown(f'<div class="app-footer">🎓 {_html.escape(academy)} • {_avello_icon_img(16)} Campus Manager Pro by AVELLO — School &amp; Academy Management System • حاضری، فیس اور نتائج</div>', unsafe_allow_html=True)

def class_selectbox(label, current="", key=None):
    """Standard class dropdown (Playgroup–Class 12) + any custom classes already in DB + custom text option."""
    existing = db.get_classes()
    options = list(dict.fromkeys(db.CLASS_OPTIONS + [c for c in existing if c not in db.CLASS_OPTIONS]))
    if current and current not in options:
        options.append(current)
    options = options + ["✏️ Custom (type below)"]
    idx = options.index(current) if current in options else 0
    choice = st.selectbox(label, options, index=idx, key=key)
    if choice == "✏️ Custom (type below)":
        return st.text_input("Custom class name", current if current not in db.CLASS_OPTIONS else "", key=(key or "cls") + "_custom")
    return choice

def board_filter_selectbox(key):
    return st.selectbox("Filter by Board / بورڈ", ["All"] + list(db.BOARDS), key=key)

# DASHBOARD
if page.startswith("📊"):
    page_head("📊 Dashboard", f"{academy} • {MODE_LABEL} • {today.strftime('%A, %d %B %Y')}")
    s = db.dashboard_stats(session_type=SESSION)
    # Attendance presentation: distinguish present / absent / leave / unmarked.
    # today_total = students MARKED today (existing calc); unmarked = active - marked.
    counts_today = db.attendance_counts_for_date(today.isoformat(), session_type=SESSION)
    marked_today = s["today_total"]
    unmarked_today = max(s["total_students"] - marked_today, 0)
    if marked_today:
        att_value = f"{s['today_pct']}%"
        att_sub = (f"{counts_today['Present']} present · {counts_today['Absent']} absent · "
                   f"{counts_today['Leave']} leave<br>marked {marked_today} of {s['total_students']}")
    else:
        att_value = "Not marked"
        att_sub = f"0 of {s['total_students']} students marked today"
    with st.container(key="kpi_row"):
        c1, c2, c3, c4 = st.columns(4)
        kpi_card(c1, "kpi-navy", "👥", "Total Students / کل طلباء", s["total_students"], "active students",
                 target="👥 Students / طلباء", btn_key="students", btn_label="View Students →")
        kpi_card(c2, "kpi-teal", "✅", "Today's Attendance", att_value, att_sub,
                 target="✅ Attendance / حاضری", btn_key="attendance", btn_label="View Attendance →")
        kpi_card(c3, "kpi-green", "💰", "Collected This Month", f"Rs {s['month_collected']:,.0f}", f"of Rs {s['month_due']:,.0f} due",
                 target="💰 Fees / فیس", tab_key="fees_tabs", tab_label="Monthly Fees", btn_key="collected",
                 btn_label="View Fees →")
        kpi_card(c4, "kpi-amber", "⏳", "Pending This Month", f"Rs {s['month_pending']:,.0f}", "yet to collect",
                 target="💰 Fees / فیس", tab_key="fees_tabs", tab_label="📲 Reminders / یاددہانی", btn_key="pending",
                 btn_label="View Reminders →")

    if SESSION is None:
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        st.subheader("🏫 School vs 🌙 Academy — Comparison")
        comp = db.session_comparison()
        dash_table(["Session", "Students", "Today's Attendance %", "Due (Rs)", "Collected (Rs)", "Pending (Rs)"],
                   [[f"{icon} {sess}", comp[sess]["total_students"], f"{comp[sess]['today_pct']}%",
                     f"Rs {comp[sess]['month_due']:,.0f}", f"Rs {comp[sess]['month_collected']:,.0f}",
                     f"Rs {comp[sess]['month_pending']:,.0f}"]
                    for sess, icon in (("School", "🏫"), ("Academy", "🌙"))],
                   num_cols={1, 2, 3, 4, 5})

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    st.markdown("**⚡ Quick Actions / فوری اقدامات**")
    with st.container(key="quick_actions"):
        q1, q2, q3, q4, q5 = st.columns(5)
        with q1:
            st.button("✅ Mark Attendance", use_container_width=True,
                      on_click=go_to, args=("✅ Attendance / حاضری",))
        with q2:
            st.button("➕ Add Student", use_container_width=True,
                      on_click=go_to, args=("👥 Students / طلباء", "students_tabs", "Add / Edit Student"))
        with q3:
            st.button("💰 Record Fee", use_container_width=True,
                      on_click=go_to, args=("💰 Fees / فیس", "fees_tabs", "Record Fee"))
        with q4:
            st.button("📝 Enter Marks", use_container_width=True,
                      on_click=go_to, args=("📝 Results / نتائج", "results_tabs", "✍️ Enter Marks"))
        with q5:
            st.button("⚠️ View Defaulters", use_container_width=True,
                      on_click=go_to, args=("💰 Fees / فیس", "fees_tabs", "📲 Reminders / یاددہانی"))

    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    with st.container(key="dash_charts"):
        ch1, ch2 = st.columns(2)
        with ch1:
            with st.container(border=True):
                st.subheader("📈 Attendance % — Last 14 Days")
                att14 = db.attendance_last_n_days(14, session_type=SESSION)
                marked_days = sum(1 for r in att14 if r["total"] > 0) if att14 else 0
                if att14 and marked_days:
                    adf = pd.DataFrame(att14)
                    adf["date"] = pd.to_datetime(adf["date"])
                    # Days with no marks (holiday / not yet marked) become gaps,
                    # not 0% — presentation only, the underlying % calc is unchanged.
                    adf["pct"] = [r["pct"] if r["total"] > 0 else None for r in att14]
                    att_line = alt.Chart(adf).mark_line(
                        color="#0e9a8b", invalid="break-paths-filter-domains",
                        point=alt.OverlayMarkDef(color="#0e9a8b", size=28)).encode(
                        x=alt.X("date:T", title=None,
                                axis=alt.Axis(format="%b %d", tickCount=7, labelAngle=0, labelFontSize=11)),
                        y=alt.Y("pct:Q", title="Attendance %", scale=alt.Scale(domain=[0, 100]),
                                axis=alt.Axis(labelFontSize=11, titleFontSize=12)),
                        tooltip=[alt.Tooltip("date:T", title="Date", format="%b %d, %Y"),
                                 alt.Tooltip("pct:Q", title="Attendance %", format=".1f"),
                                 alt.Tooltip("present:Q", title="Present"),
                                 alt.Tooltip("total:Q", title="Marked")],
                    )
                    st.altair_chart(att_line.properties(height=260).configure_view(strokeWidth=0),
                                    use_container_width=True)
                    st.caption(f"Daily present % of marked students · marked on {marked_days} of last 14 days. "
                               "Gaps = no attendance marked (holiday / not yet marked), not 0%.")
                else:
                    empty_state("📈", "No attendance marked in the last 14 days",
                                "Mark attendance from the Attendance page to see the trend here.")
        with ch2:
            with st.container(border=True):
                st.subheader("💵 Fee Collection — Last 6 Months")
                fee6 = db.fee_collection_last_n_months(6, session_type=SESSION)
                if fee6 and any(f["due"] > 0 for f in fee6):
                    # Horizontal stacked bars: month labels stay horizontal/readable on
                    # small screens (no rotated labels), amounts read left-to-right.
                    fdf = pd.DataFrame(fee6)
                    fdf["Month"] = pd.to_datetime(fdf["month"]).dt.strftime("%b %Y")
                    month_order = fdf["Month"].tolist()
                    long = fdf.melt(id_vars=["Month"], value_vars=["collected", "pending"],
                                    var_name="kind", value_name="amount")
                    long["Type"] = long["kind"].map({"collected": "Collected (Rs)", "pending": "Pending (Rs)"})
                    cents = []
                    for _, r in fdf.iterrows():
                        cents.append({"Month": r["Month"], "Type": "Collected (Rs)",
                                      "amount": r["collected"], "xc": r["collected"] / 2})
                        cents.append({"Month": r["Month"], "Type": "Pending (Rs)",
                                      "amount": r["pending"], "xc": r["collected"] + r["pending"] / 2})
                    cdf = pd.DataFrame(cents)
                    max_total = float((fdf["collected"] + fdf["pending"]).max() or 0)
                    def _fmt_rs(v):
                        if v >= 1000:
                            return f"{v / 1000:.1f}k".replace(".0k", "k")
                        return f"{v:,.0f}"
                    cdf["label"] = [_fmt_rs(v) if v > 0 and v >= max_total * 0.08 else "" for v in cdf["amount"]]
                    fee_bars = alt.Chart(long).mark_bar().encode(
                        # labelOverlap=False: Vega's default overlap strategy thins alternate
                        # month labels (Aug/Oct/Dec vanished) — force every month to render.
                        y=alt.Y("Month:N", sort=month_order, title=None,
                                axis=alt.Axis(labelFontSize=12, labelOverlap=False)),
                        x=alt.X("amount:Q", stack="zero", title="Rs",
                                axis=alt.Axis(format="~s", grid=True, tickCount=5)),
                        color=alt.Color("Type:N",
                                        scale=alt.Scale(domain=["Collected (Rs)", "Pending (Rs)"],
                                                        range=["#0e9a8b", "#e8a13a"]),
                                        legend=alt.Legend(title=None, orient="bottom")),
                        tooltip=[alt.Tooltip("Month:N", title="Month"),
                                 alt.Tooltip("Type:N", title=""),
                                 alt.Tooltip("amount:Q", title="Rs", format=",.0f")],
                    )
                    fee_labels = alt.Chart(cdf).mark_text(fontSize=10, fontWeight="bold").encode(
                        y=alt.Y("Month:N", sort=month_order),
                        x=alt.X("xc:Q"),
                        text="label:N",
                        color=alt.Color("Type:N",
                                        scale=alt.Scale(domain=["Collected (Rs)", "Pending (Rs)"],
                                                        range=["#ffffff", "#0f2a44"]),
                                        legend=None),
                    )
                    st.altair_chart((fee_bars + fee_labels).resolve_scale(color="independent").properties(height=260),
                                    use_container_width=True)
                    st.caption("Collected vs pending per month.")
                else:
                    empty_state("💵", "No fee data yet",
                                "Record fees from the Fees page to see collection trends here.")

    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    with st.container(key="dash_nb"):
        nb1, nb2 = st.columns(2)
        with nb1:
            with st.container(border=True):
                st.subheader("📢 Notice Board / نوٹس بورڈ")
                dash_notices = db.get_notices(session_type=SESSION, limit=5)
                if dash_notices:
                    for n in dash_notices:
                        aud_icon = {"All": "🌐 All", "School": "🏫 School", "Academy": "🌙 Academy"}.get(n["audience"], n["audience"])
                        st.markdown(f"""<div class="notice-card">
                            <div class="nt">📌 {n['title']}</div>
                            <div class="nm2">{aud_icon} • {n['notice_date']}</div>
                            <div class="nb">{n['body']}</div>
                        </div>""", unsafe_allow_html=True)
                    st.button("📢 Manage Notices", use_container_width=True,
                              on_click=go_to, args=("📢 Notices / نوٹس",))
                else:
                    empty_state("📢", "No notices yet", "Post the first announcement from the Notices page.")
        with nb2:
            with st.container(border=True):
                st.subheader("⚠️ Low Attendance Alerts / کم حاضری")
                st.caption(f"Students below 75% attendance in {cur_month} (% = present ÷ recorded days)")
                low_att = db.low_attendance_students(cur_month, threshold=75.0, session_type=SESSION)
                if low_att:
                    st.markdown(f'<span class="chip chip-a">⚠️ {len(low_att)} student(s) below 75%</span>', unsafe_allow_html=True)
                    ladf_full = pd.DataFrame(low_att)[["name", "class_name", "session_type", "pct", "present", "total_days", "phone"]]
                    ladf_full.columns = ["Name", "Class", "Session", "Attendance %", "Present", "Days", "Phone"]
                    dash_table(["Name", "Class", "Attendance %", "Present", "Days"],
                               [[r["name"], r["class_name"], r["pct"], r["present"], r["total_days"]] for r in low_att],
                               num_cols={3, 4}, pct_col=2)
                    excel_download(ladf_full, f"low_attendance_{cur_month}.xlsx", "⬇ Export Low-Attendance List")
                    st.button("📊 Open Attendance % Report", use_container_width=True, key="dash_lowatt_report_btn",
                              on_click=go_to, args=("✅ Attendance / حاضری", "att_tabs", "Student % Report"))
                else:
                    st.success("✅ No student below 75% attendance this month.")

    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    with st.container(key="dash_bottom"):
        colA, colB = st.columns(2)
        with colA:
            with st.container(border=True):
                st.subheader("Fee Collection / فیس وصولی")
                if s["month_due"]:
                    fee_trio(s["month_due"], s["month_collected"], s["month_pending"])
                    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
                    pct = s["month_collected"] / s["month_due"] * 100
                    st.progress(min(pct / 100, 1.0))
                    st.write(f"**{pct:.1f}% collected** — Rs {s['month_collected']:,.0f} of Rs {s['month_due']:,.0f}")
                else:
                    empty_state("💰", "No fee target this month yet",
                                "Record fees from the Fees page to track collection here.")
                st.subheader("Defaulters This Month")
                defs = db.get_defaulters(cur_month, session_type=SESSION)
                st.write(f"{len(defs)} student(s) pending")
                if defs:
                    dash_table(["Name", "Class", "Amount Due"],
                               [[d["name"], d["class_name"], f"Rs {d['due']:,.0f}"] for d in defs],
                               num_cols={2})
                    st.caption("Full details (phone, paid) on the Fees page.")
                    st.button("📲 Send Fee Reminders", use_container_width=True, key="dash_send_reminders_btn",
                              on_click=go_to, args=("💰 Fees / فیس", "fees_tabs", "📲 Reminders / یاددہانی"))
        with colB:
            with st.container(border=True):
                st.subheader("Recent Fee Payments")
                if s["recent_fees"]:
                    dash_table(["Student", "Amount", "Date"],
                               [[r["name"], f"Rs {r['amount_paid']:,.0f}", r["paid_date"]] for r in s["recent_fees"]],
                               num_cols={1})
                    st.caption("Full details (month, method, receipt) on the Fees page.")
                else:
                    empty_state("🧾", "No payments recorded yet",
                                "Record a fee from the Fees page and it will appear here.")
                st.subheader("Today's Attendance")
                st.markdown(
                    f'<span class="chip chip-p">✅ Present: {counts_today["Present"]}</span>'
                    f'<span class="chip chip-a">❌ Absent: {counts_today["Absent"]}</span>'
                    f'<span class="chip chip-l">📝 Leave: {counts_today["Leave"]}</span>'
                    f'<span class="chip chip-l">⏳ Unmarked: {unmarked_today}</span>',
                    unsafe_allow_html=True)
                att = db.get_attendance(att_date=today.isoformat(), session_type=SESSION)
                if att:
                    dash_table(["Name", "Class", "Status"],
                               [[a["name"], a["class_name"], a["status"]] for a in att])
                    if unmarked_today:
                        st.caption(f"{unmarked_today} student(s) not marked yet today.")
                else:
                    empty_state("✅", "Attendance not marked yet today",
                                f"0 of {s['total_students']} students marked. Open the Attendance page to mark the register.")
                    st.button("✅ Mark Attendance", use_container_width=True, key="dash_today_mark_btn",
                              on_click=go_to, args=("✅ Attendance / حاضری",))

# STUDENTS
elif page.startswith("👥"):
    page_head("👥 Students / طلباء", f"Mode: {MODE_LABEL}")
    by_class = db.students_by_class(session_type=SESSION)
    if by_class:
        with st.expander("📊 Students by Class / کلاس کے مطابق طلباء", expanded=False):
            cdf = pd.DataFrame(by_class)
            class_order = cdf["class_name"].tolist()
            bars = alt.Chart(cdf).mark_bar(color="#0f2a44", cornerRadiusEnd=4).encode(
                y=alt.Y("class_name:N", sort=class_order, title=None,
                        axis=alt.Axis(labelFontSize=12, labelOverlap=False)),
                x=alt.X("count:Q", title="Students", axis=alt.Axis(labelFontSize=11, titleFontSize=12, tickMinStep=1)),
                tooltip=[alt.Tooltip("class_name:N", title="Class"), alt.Tooltip("count:Q", title="Students")],
            )
            labels = alt.Chart(cdf).mark_text(align="left", dx=4, fontSize=11, fontWeight="bold", color="#0f2a44").encode(
                y=alt.Y("class_name:N", sort=class_order), x="count:Q", text="count:Q")
            st.altair_chart((bars + labels).properties(height=max(160, 30 * len(cdf))).configure_view(strokeWidth=0),
                            use_container_width=True)

    tab1, tab2, tab3 = st.tabs(["Student List", "Add / Edit Student", "📥 Import from CSV"],
                               key="students_tabs", on_change="rerun")
    with tab1:
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            search = st.text_input("🔍 Search name / phone")
        with sc2:
            classes = ["All"] + db.get_classes(session_type=SESSION)
            cf = st.selectbox("Filter by Class", classes)
        with sc3:
            bf = board_filter_selectbox("stu_board_filter")
        students = db.get_students(search=search, class_filter=cf, status_filter="All", session_type=SESSION, board_filter=bf)
        st.caption(f"{len(students)} student(s) found")
        if students:
            rows = []
            for srow in students:
                badge = "🟢 Active" if srow.get("status") == "active" else "⚪ Left"
                sess_icon = "🏫 School" if srow.get("session_type") == "School" else "🌙 Academy"
                rows.append({
                    "ID": srow["id"], "Name": srow["name"], "Father": srow.get("father_name", ""),
                    "Class": srow.get("class_name", ""), "Section": srow.get("section", ""),
                    "Session": sess_icon, "Board": srow.get("board", "Punjab Board"),
                    "Phone / WhatsApp": srow.get("phone", ""), "Monthly Fee (Rs)": srow.get("monthly_fee", 0),
                    "Admission": srow.get("admission_date", ""), "Status": badge,
                })
            dash_table(
                ["ID", "Name", "Father", "Class", "Section", "Session", "Board",
                 "Phone / WhatsApp", "Monthly Fee", "Admission", "Status"],
                [[r["ID"], r["Name"], r["Father"], r["Class"], r["Section"], r["Session"], r["Board"],
                  r["Phone / WhatsApp"], f"Rs {float(r['Monthly Fee (Rs)'] or 0):,.0f}", r["Admission"], r["Status"]]
                 for r in rows],
                num_cols={0, 8}, scroll=True)
            st.caption("Tip: on small screens, swipe the table sideways to see all columns.")
            excel_download(pd.DataFrame(students)[["id", "name", "father_name", "class_name", "section", "session_type", "board", "phone", "monthly_fee", "admission_date", "status"]], "students.xlsx", "⬇ Export Students to Excel")
        else:
            st.info("No students found.")
    with tab2:
        with st.expander("➕ Add / Edit Student — tap to open form", expanded=True):
            students_all = db.get_students(status_filter="All", session_type=SESSION)
            edit_id = st.selectbox("Edit existing (or leave New)", [None] + [s["id"] for s in students_all], format_func=lambda x: "➕ New Student" if x is None else f"{x} - {[s['name'] for s in students_all if s['id']==x][0]}")
            cur = next((s for s in students_all if s["id"] == edit_id), {})
            default_sess = cur.get("session_type") or (SESSION if SESSION in db.SESSION_TYPES else "Academy")
            default_board = cur.get("board") if cur.get("board") in db.BOARDS else "Punjab Board"
            with st.form("student_form"):
                fc1, fc2 = st.columns(2)
                with fc1:
                    name = st.text_input("Student Name *", cur.get("name", ""))
                    cls = class_selectbox("Class / Grade", cur.get("class_name", ""), key="stu_class")
                    phone = st.text_input("Phone / WhatsApp", cur.get("phone", ""))
                    adm = st.date_input("Admission Date", value=date.fromisoformat(cur["admission_date"]) if cur.get("admission_date") else today)
                with fc2:
                    father = st.text_input("Father Name", cur.get("father_name", ""))
                    sec = st.text_input("Section (A/B/C)", cur.get("section", ""))
                    fee = st.number_input("Monthly Fee (Rs)", min_value=0.0, value=float(cur.get("monthly_fee", 0) or 0))
                    sess_sel = st.selectbox("Session / سیشن", list(db.SESSION_TYPES), index=list(db.SESSION_TYPES).index(default_sess),
                                            format_func=lambda x: "🏫 School (Morning)" if x == "School" else "🌙 Academy (Evening)")
                    board_sel = st.selectbox("Board / بورڈ", list(db.BOARDS), index=list(db.BOARDS).index(default_board))
                    status = st.selectbox("Status", ["active", "left"], index=0 if cur.get("status", "active") == "active" else 1)
                if st.form_submit_button("💾 Save Student", use_container_width=True):
                    if not name.strip():
                        st.error("Name is required")
                    elif fee < 0:
                        st.error("Monthly fee cannot be negative")
                    elif not db.valid_phone(phone):
                        st.error("Phone number looks invalid — use 10–15 digits, or leave it empty.")
                    elif edit_id:
                        safe(lambda: db.update_student(edit_id, name, father, cls, sec, phone, fee, adm.isoformat(), status, sess_sel, board_sel))
                        st.success("Updated!")
                        st.rerun()
                    else:
                        safe(lambda: db.add_student(name, father, cls, sec, phone, fee, adm.isoformat(), status, sess_sel, board_sel))
                        st.success("Student added!")
                        st.rerun()
            if edit_id and st.button("🗑 Delete Student", type="secondary"):
                safe(lambda: db.delete_student(edit_id))
                st.success("Deleted")
                st.rerun()
    with tab3:
        st.markdown("**Bulk-add students from a CSV file.** Columns: `name,class_name,section,session_type,board,monthly_fee,phone` (father_name optional). session_type must be `Academy` or `School`; board must be `Punjab Board`, `Federal Board` or `Other` (blank = Punjab Board).")
        up = st.file_uploader("Upload students CSV", type=["csv"], key="csv_import")
        if up is not None:
            if st.button("📥 Import Students", use_container_width=True):
                result = safe(lambda: db.import_students_csv(up.getvalue()))
                if result:
                    added, skipped, errors = result
                    st.success(f"Imported {added} student(s). Skipped {skipped}.")
                    for e in errors[:20]:
                        st.warning(e)
                    if added:
                        st.rerun()
        sample_csv = "name,class_name,section,session_type,board,monthly_fee,phone\nExample Student,Class 9,A,Academy,Punjab Board,3000,03001234567\n"
        st.download_button("⬇ Download sample CSV template", sample_csv, file_name="students_template.csv", mime="text/csv")

# ATTENDANCE
elif page.startswith("✅"):
    page_head("✅ Attendance / حاضری", f"Mode: {MODE_LABEL}")
    tab1, tab2, tab3 = st.tabs(["Mark Today", "Monthly Register", "Student % Report"],
                               key="att_tabs", on_change="rerun")
    with tab1:
        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            att_date = st.date_input("Date", today)
        with ac2:
            classes = db.get_classes(session_type=SESSION)
            sel_class = st.selectbox("Class", classes if classes else ["No classes"])
        with ac3:
            mark_board = board_filter_selectbox("mark_board_filter")
        students = db.get_students(class_filter=sel_class, status_filter="active", session_type=SESSION, board_filter=mark_board)
        students = db.sort_students_by_roll(students)
        existing = {a["student_id"]: a["status"] for a in db.get_attendance(att_date=att_date.isoformat(), session_type=SESSION)}
        if students:
            st.markdown(f'<div class="reg-title">📒 Class Register — {sel_class} • {att_date.strftime("%d %b %Y")}</div>', unsafe_allow_html=True)
            st.caption("Tick ONE box per student — P ✓ Present, A ✗ Absent, L Leave (just like a paper register). Ticking another box moves the tick. Summary updates live — then tap Save.")
            # Register state lives in session_state so "Mark all Present" + one-tick-per-row work.
            reg_ctx = f"{att_date.isoformat()}|{sel_class}|{mark_board}|{SESSION}"
            student_ids = [s["id"] for s in students]
            if (st.session_state.get("reg_ctx") != reg_ctx
                    or [r["student_id"] for r in st.session_state.get("reg_rows", [])] != student_ids):
                st.session_state["reg_ctx"] = reg_ctx
                st.session_state["reg_ver"] = 0
                st.session_state["reg_rows"] = [
                    {"student_id": s["id"], "roll_no": s.get("roll_no") or "", "name": s["name"],
                     "section": s.get("section", ""),
                     "present": existing.get(s["id"], "Present") == "Present",
                     "absent": existing.get(s["id"]) == "Absent",
                     "leave": existing.get(s["id"]) == "Leave"}
                    for s in students]
            rb1, rb2, _rb3 = st.columns([1, 1, 2])
            with rb1:
                if st.button("✅ Mark all Present", use_container_width=True):
                    for r in st.session_state["reg_rows"]:
                        r.update(present=True, absent=False, leave=False)
                    st.session_state["reg_ver"] += 1
                    st.rerun()
            with rb2:
                if st.button("🧹 Clear all", use_container_width=True):
                    for r in st.session_state["reg_rows"]:
                        r.update(present=False, absent=False, leave=False)
                    st.session_state["reg_ver"] += 1
                    st.rerun()
            reg_df = pd.DataFrame(st.session_state["reg_rows"]).rename(
                columns={"roll_no": "Roll No", "name": "Name", "section": "Section",
                         "present": "P ✓", "absent": "A ✗", "leave": "L"})
            edited = st.data_editor(
                reg_df[["Roll No", "Name", "Section", "P ✓", "A ✗", "L"]],
                key=f"reg_editor_{reg_ctx}_{st.session_state['reg_ver']}",
                hide_index=True, use_container_width=True, num_rows="fixed",
                disabled=["Roll No", "Name", "Section"],
                column_config={
                    "Roll No": st.column_config.TextColumn("Roll No", width="small"),
                    "Name": st.column_config.TextColumn("Name", width="large"),
                    "Section": st.column_config.TextColumn("Section", width="small"),
                    "P ✓": st.column_config.CheckboxColumn("P ✓ Present", width="small"),
                    "A ✗": st.column_config.CheckboxColumn("A ✗ Absent", width="small"),
                    "L": st.column_config.CheckboxColumn("L Leave", width="small"),
                })
            st.caption("On small screens, swipe the register sideways if needed. Unmarked = no box ticked (not counted as absent).")
            new_rows = []
            for i, r in enumerate(st.session_state["reg_rows"]):
                er = edited.iloc[i]
                new_rows.append({**r, "present": bool(er["P ✓"]), "absent": bool(er["A ✗"]), "leave": bool(er["L"])})
            enforced = db.enforce_single_status(st.session_state["reg_rows"], new_rows)
            if enforced != new_rows:
                st.session_state["reg_rows"] = enforced
                st.session_state["reg_ver"] += 1
                st.rerun()
            st.session_state["reg_rows"] = new_rows
            live_counts = db.register_counts(new_rows)
            total_sel = max(len(new_rows), 1)
            live_pct = round(live_counts["Present"] / total_sel * 100, 1)
            st.markdown(
                f'<span class="chip chip-p">✅ Present: {live_counts["Present"]}</span>'
                f'<span class="chip chip-a">❌ Absent: {live_counts["Absent"]}</span>'
                f'<span class="chip chip-l">📝 Leave: {live_counts["Leave"]}</span>'
                f'<span class="chip chip-p">📊 {live_pct}% present</span>',
                unsafe_allow_html=True,
            )
            if st.button("💾 Save Attendance", use_container_width=True):
                result = safe(lambda: db.save_register(att_date.isoformat(), new_rows),
                              "Attendance could not be saved. Please try again.")
                if result is not None:
                    saved, unmarked, _multi = result
                    msg = f"Attendance saved for {saved} student(s)!"
                    if unmarked:
                        msg += f" {unmarked} student(s) left unmarked (no box ticked)."
                    st.success(msg)
                    st.rerun()
        else:
            st.info("No active students in this class.")
        st.markdown("---")
        st.subheader("📊 Class-wise Attendance % (this month)")
        month_of_date = att_date.strftime("%Y-%m")
        cap = db.class_attendance_percent(month_of_date, session_type=SESSION)
        if cap:
            capdf = pd.DataFrame(cap)
            cap_order = capdf["class_name"].tolist()
            cap_bars = alt.Chart(capdf).mark_bar(color="#0e9a8b", cornerRadiusEnd=4).encode(
                y=alt.Y("class_name:N", sort=cap_order, title=None,
                        axis=alt.Axis(labelFontSize=12, labelOverlap=False)),
                x=alt.X("pct:Q", title="Attendance %", scale=alt.Scale(domain=[0, 100]),
                        axis=alt.Axis(labelFontSize=11, titleFontSize=12)),
                tooltip=[alt.Tooltip("class_name:N", title="Class"),
                         alt.Tooltip("pct:Q", title="Attendance %", format=".1f"),
                         alt.Tooltip("present:Q", title="Present marks"),
                         alt.Tooltip("total:Q", title="Total marks")],
            )
            cap_labels = alt.Chart(capdf).mark_text(align="left", dx=4, fontSize=11, fontWeight="bold", color="#0f2a44").encode(
                y=alt.Y("class_name:N", sort=cap_order), x="pct:Q",
                text=alt.Text("pct:Q", format=".1f"))
            st.altair_chart((cap_bars + cap_labels).properties(height=max(160, 30 * len(capdf))).configure_view(strokeWidth=0),
                            use_container_width=True)
            st.caption("Class % = present marks ÷ all recorded marks this month.")
        else:
            empty_state("📊", "No attendance data for this month yet",
                        "Mark attendance above and class percentages will appear here.")
    with tab2:
        rc1, rc2, rc3 = st.columns(3)
        with rc1:
            month = st.selectbox("Month", db.recent_month_options(6), index=0, key="regmonth")
        with rc2:
            sheet_classes = ["All Classes"] + db.get_classes(session_type=SESSION)
            sheet_class = st.selectbox("Class", sheet_classes, key="sheet_class")
        with rc3:
            reg_board = board_filter_selectbox("reg_board_filter")
        class_filter = "All" if sheet_class == "All Classes" else sheet_class
        sheet_students, sheet_marks, ndays = db.monthly_attendance_sheet(
            month, session_type=SESSION, board_filter=reg_board, class_filter=class_filter)
        if sheet_students:
            st.markdown(f'<div class="reg-title">📒 Attendance Sheet — {sheet_class} • {month}</div>', unsafe_allow_html=True)
            st.caption("Excel-register style: type **P** (Present), **A** (Absent) or **L** (Leave) in any day cell to correct it; "
                       "clear a cell to remove the mark. Sundays / holidays stay blank. Total Attendance counts the P days. Then tap Save.")
            day_cols = [str(d) for d in range(1, ndays + 1)]
            # Sheet cells live in session_state (like the daily register) so edits + live totals work.
            sheet_ctx = f"{month}|{sheet_class}|{reg_board}|{SESSION}"
            sheet_ids = [s["id"] for s in sheet_students]
            if (st.session_state.get("sheet_ctx") != sheet_ctx
                    or st.session_state.get("sheet_ids") != sheet_ids):
                st.session_state["sheet_ctx"] = sheet_ctx
                st.session_state["sheet_ids"] = sheet_ids
                st.session_state["sheet_cells"] = dict(sheet_marks)
            cells = st.session_state["sheet_cells"]
            base_rows = []
            for s in sheet_students:
                row = {"ID": s.get("roll_no") or s["id"], "Name": s["name"]}
                for d in range(1, ndays + 1):
                    row[str(d)] = cells.get((s["id"], d), "")
                row["Total Attendance"] = db.sheet_present_total(cells, s["id"])
                base_rows.append(row)
            sheet_df = pd.DataFrame(base_rows, index=sheet_ids)
            sheet_config = {
                "ID": st.column_config.TextColumn("ID", width="small"),
                "Name": st.column_config.TextColumn("Name", width="large"),
                "Total Attendance": st.column_config.NumberColumn("Total Attendance", width="medium"),
            }
            for dc in day_cols:
                sheet_config[dc] = st.column_config.TextColumn(dc, width="small")
            edited_sheet = st.data_editor(
                sheet_df, key=f"sheet_editor_{sheet_ctx}",
                hide_index=True, use_container_width=True, num_rows="fixed",
                disabled=["ID", "Name", "Total Attendance"], column_config=sheet_config)
            new_cells = {}
            for i, s in enumerate(sheet_students):
                er = edited_sheet.iloc[i]
                for d in range(1, ndays + 1):
                    v = er[str(d)]
                    v = "" if (v is None or (isinstance(v, float) and pd.isna(v))) else str(v).strip().upper()
                    if v:
                        new_cells[(s["id"], d)] = v
            if new_cells != cells:
                st.session_state["sheet_cells"] = new_cells
                st.rerun()
            p_total = sum(1 for v in cells.values() if v == "P")
            a_total = sum(1 for v in cells.values() if v == "A")
            l_total = sum(1 for v in cells.values() if v == "L")
            st.markdown(
                f'<span class="chip chip-p">✅ Present marks: {p_total}</span>'
                f'<span class="chip chip-a">❌ Absent marks: {a_total}</span>'
                f'<span class="chip chip-l">📝 Leave marks: {l_total}</span>',
                unsafe_allow_html=True,
            )
            if st.button("💾 Save Sheet", use_container_width=True):
                rows_to_save = [
                    {"student_id": s["id"], "name": s["name"],
                     "cells": {d: cells.get((s["id"], d), "") for d in range(1, ndays + 1)}}
                    for s in sheet_students]
                result = safe(lambda: db.save_monthly_sheet(month, rows_to_save),
                              "Attendance sheet could not be saved. Please try again.")
                if result is not None:
                    saved_n, cleared_n = result
                    st.success(f"Sheet saved: {saved_n} mark(s) written, {cleared_n} cleared.")
                    st.session_state["sheet_ctx"] = None  # force reload from DB
                    st.rerun()
            export_rows = []
            for s in sheet_students:
                erow = {"ID": s.get("roll_no") or s["id"], "Name": s["name"]}
                for d in range(1, ndays + 1):
                    erow[str(d)] = cells.get((s["id"], d), "")
                erow["Total Attendance"] = db.sheet_present_total(cells, s["id"])
                export_rows.append(erow)
            excel_download(pd.DataFrame(export_rows), f"attendance_sheet_{month}.xlsx", "⬇ Export Sheet to Excel")
        else:
            st.info("No active students match these filters.")
    with tab3:
        pc1, pc2 = st.columns(2)
        with pc1:
            month2 = st.selectbox("Month for %", db.recent_month_options(6), index=0, key="pctmonth")
        with pc2:
            pct_board = board_filter_selectbox("pct_board_filter")
        students = db.get_students(status_filter="active", session_type=SESSION, board_filter=pct_board)
        report = []
        for srow in students:
            pct, total, present = db.attendance_percent(srow["id"], month2)
            report.append({"Name": srow["name"], "Class": srow["class_name"], "Session": srow.get("session_type", ""), "Board": srow.get("board", ""), "Present": present, "Total Days": total, "Attendance %": pct})
        if report:
            rdf = pd.DataFrame(report)
            st.caption("Attendance % = present days ÷ recorded days in the selected month.")
            dash_table(["Name", "Class", "Session", "Board", "Present", "Total Days", "Attendance %"],
                       [[r["Name"], r["Class"], r["Session"], r["Board"], r["Present"], r["Total Days"], r["Attendance %"]]
                        for r in report],
                       num_cols={4, 5}, pct_col=6, scroll=True)
            excel_download(rdf, f"attendance_percent_{month2}.xlsx", "⬇ Export % Report to Excel")
        else:
            empty_state("📊", "No active students match these filters",
                        "Add students from the Students page to see attendance percentages.")

# FEES
elif page.startswith("💰"):
    page_head("💰 Fees / فیس", f"Mode: {MODE_LABEL}")
    tab1, tab2, tab3, tab4 = st.tabs(["Record Fee", "Monthly Fees", "🧾 Receipts / رسید", "📲 Reminders / یاددہانی"],
                                     key="fees_tabs", on_change="rerun")
    with tab1:
        students = db.get_students(status_filter="active", session_type=SESSION)
        if students:
            sel = st.selectbox("Student", students, format_func=lambda s: f"{s['name']} — {s['class_name']} (Rs {s['monthly_fee']:,.0f})")
            with st.form("fee_form"):
                ff1, ff2 = st.columns(2)
                with ff1:
                    month = st.text_input("Month (YYYY-MM)", cur_month)
                    due = st.number_input("Amount Due (Rs)", min_value=0.0, value=float(sel["monthly_fee"]))
                    pdate = st.date_input("Paid Date", today)
                with ff2:
                    paid = st.number_input("Amount Paid (Rs)", min_value=0.0, value=float(sel["monthly_fee"]))
                    method = st.selectbox("Method", ["Cash", "Bank", "Easypaisa", "JazzCash"])
                    note = st.text_input("Note (optional)")
                if st.form_submit_button("💾 Record Fee", use_container_width=True):
                    if due < 0 or paid < 0:
                        st.error("Fee amounts cannot be negative.")
                    else:
                        safe(lambda: db.record_fee(sel["id"], month, due, paid, pdate.isoformat(), method, note))
                        st.success("Fee recorded!")
        else:
            st.info("No active students.")
    with tab2:
        fc1, fc2 = st.columns(2)
        with fc1:
            month = st.selectbox("Month", db.recent_month_options(6), index=0, key="feemonth")
        with fc2:
            fee_board = board_filter_selectbox("fee_board_filter")
        fees = db.get_fees(month, session_type=SESSION, board_filter=fee_board)
        if fees:
            total_due = sum(float(f["amount_due"] or 0) for f in fees)
            total_paid = sum(float(f["amount_paid"] or 0) for f in fees)
        else:
            total_due = total_paid = 0
        st.subheader("🎯 Collection Progress / وصولی کی پیش رفت")
        if total_due > 0:
            fee_trio(total_due, total_paid, total_due - total_paid)
            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
            cpct = total_paid / total_due
            st.progress(min(cpct, 1.0))
            st.write(f"**{cpct*100:.1f}%** collected — Rs {total_paid:,.0f} of Rs {total_due:,.0f} target • Pending Rs {total_due-total_paid:,.0f}")
        else:
            empty_state("🎯", "No fee target for this month yet",
                        "Record a fee in the Record Fee tab to start tracking collection.")
        if fees:
            df = pd.DataFrame(fees)[["name", "class_name", "session_type", "board", "month", "amount_due", "amount_paid", "paid_date", "method"]]
            df["Balance"] = df["amount_due"] - df["amount_paid"]
            dash_table(
                ["Name", "Class", "Session", "Board", "Month", "Due", "Paid", "Balance", "Paid Date", "Method"],
                [[r["name"], r["class_name"], r["session_type"], r["board"], r["month"],
                  f"Rs {float(r['amount_due'] or 0):,.0f}", f"Rs {float(r['amount_paid'] or 0):,.0f}",
                  f"Rs {float(r['amount_due'] or 0) - float(r['amount_paid'] or 0):,.0f}",
                  r["paid_date"] or "—", r["method"] or "—"] for r in fees],
                num_cols={5, 6, 7}, scroll=True)
            st.caption("Tip: on small screens, swipe the table sideways to see all columns.")
            excel_download(df, f"fees_{month}.xlsx", "⬇ Export Fees to Excel")
        else:
            empty_state("💰", "No fee records for this month",
                        "Record fees in the Record Fee tab and they will be listed here.")
    with tab3:
        st.subheader("🧾 Fee Receipt / فیس رسید")
        st.caption("Pick a recorded payment to view a printable receipt and download it as PDF.")
        rc1, rc2 = st.columns(2)
        with rc1:
            rmonth = st.selectbox("Month", db.recent_month_options(6), index=0, key="receiptmonth")
        with rc2:
            rboard = board_filter_selectbox("receipt_board_filter")
        paid_fees = [f for f in db.get_fees(rmonth, session_type=SESSION, board_filter=rboard) if float(f.get("amount_paid") or 0) > 0]
        if not paid_fees:
            st.info("No payments recorded for this month/filter yet. Record a fee first (Record Fee tab).")
        else:
            sel_fee = st.selectbox("Select Payment", paid_fees,
                                   format_func=lambda f: f"{f['name']} — {f['class_name']} • Rs {float(f['amount_paid']):,.0f} • {f.get('paid_date') or ''} • {f.get('method') or ''}",
                                   key="receipt_pick")
            rec = db.get_fee_record(sel_fee["id"])
            if rec:
                due_r = float(rec["amount_due"] or 0); paid_r = float(rec["amount_paid"] or 0)
                sess_r = "🏫 School (Morning)" if rec["session_type"] == "School" else "🌙 Academy (Evening)"
                st.markdown(f"""<div class="print-doc">
                    <h2>{academy}</h2>
                    <h2 style="font-size:1.1rem">🧾 FEE RECEIPT / فیس رسید</h2>
                    <table>
                        <tr><td class="lb">Receipt No</td><td>RCPT-{int(rec['id']):05d}</td><td class="lb">Date</td><td>{rec.get('paid_date') or today.isoformat()}</td></tr>
                        <tr><td class="lb">Student / طالب علم</td><td>{rec['name']}</td><td class="lb">Father / والد</td><td>{rec.get('father_name') or '-'}</td></tr>
                        <tr><td class="lb">Class / کلاس</td><td>{rec['class_name']} {rec.get('section') or ''}</td><td class="lb">Session</td><td>{sess_r}</td></tr>
                        <tr><td class="lb">Board / بورڈ</td><td>{rec.get('board') or '-'}</td><td class="lb">Fee Month / مہینہ</td><td>{rec['month']}</td></tr>
                        <tr><td class="lb">Amount Due</td><td>Rs {due_r:,.0f}</td><td class="lb">Method</td><td>{rec.get('method') or '-'}</td></tr>
                        <tr><td class="lb">Amount Paid</td><td class="amt">Rs {paid_r:,.0f}</td><td class="lb">Balance</td><td class="amt">Rs {due_r-paid_r:,.0f}</td></tr>
                    </table>
                    <p style="margin-top:10px">In words: <b>{pdfgen.amount_in_words(paid_r) if PDF_OK else ''}</b></p>
                    <p>Received by: ______________________ &nbsp;&nbsp;&nbsp; Signature: ______________________</p>
                    <p style="color:#5a6b7d;font-size:.85rem">Thank you! Please keep this receipt for your record. • شکریہ! براہ کرم یہ رسید سنبھال کر رکھیں۔</p>
                </div>""", unsafe_allow_html=True)
                st.caption("🖨️ To print: use your browser's Print (Ctrl+P) — sidebar and buttons are hidden automatically.")
                if PDF_OK:
                    receipt_pdf = safe(lambda: pdfgen.fee_receipt_pdf(academy, rec, LOGO), "Receipt PDF could not be generated.")
                    if receipt_pdf:
                        st.download_button("⬇ Download Receipt (PDF)", receipt_pdf,
                                           file_name=f"receipt_{rec['name'].replace(' ', '_')}_{rec['month']}.pdf",
                                           mime="application/pdf", use_container_width=True)
                else:
                    st.warning("PDF generator unavailable (reportlab not installed). The printable view above still works with Ctrl+P.")
    with tab4:
        st.subheader("📲 Fee Reminders / فیس یاددہانی")
        st.caption("Defaulters with WhatsApp numbers — send one by one, copy all messages, or export the list to Excel.")
        dc1, dc2 = st.columns(2)
        with dc1:
            month = st.selectbox("Month", db.recent_month_options(6), index=0, key="defmonth")
        with dc2:
            def_board = board_filter_selectbox("def_board_filter")
        defs = db.get_defaulters(month, session_type=SESSION, board_filter=def_board)
        st.markdown(f'<span class="chip chip-l">⚠️ {len(defs)} defaulter(s) for {month}</span>', unsafe_allow_html=True)
        if defs:
            all_msgs = []
            for d in defs:
                bal = d["due"] - d["paid"]
                all_msgs.append(f"— {d['name']} ({d['class_name']}) • 📞 {d['phone']}\n"
                                f"Assalam o Alaikum! This is a reminder from {academy}. Fee for {d['name']} ({d['class_name']}) for {month} is pending: Rs {bal:,.0f}. Please pay at your earliest convenience. Thank you!")
            with st.expander("📋 Copy ALL reminder messages", expanded=False):
                st.text_area("All messages (copy & paste)", "\n\n".join(all_msgs), height=180, key="copy_all_msgs")
            excel_download(pd.DataFrame(defs), f"defaulters_{month}.xlsx", "⬇ Export Defaulters + WhatsApp Numbers (Excel)")
        for d in defs:
            balance = d["due"] - d["paid"]
            sess_icon = "🏫" if d.get("session_type") == "School" else "🌙"
            st.markdown(f"""<div class="def-card">
                <div class="nm">👤 {d['name']} {sess_icon}</div>
                <div class="meta">{d['class_name']} {d['section']} • 📞 {d['phone']}</div>
                <div>Balance: <span class="bal">Rs {balance:,.0f}</span> <span class="meta">(Due Rs {d['due']:,.0f} • Paid Rs {d['paid']:,.0f})</span></div>
            </div>""", unsafe_allow_html=True)
            msg_en = f"Assalam o Alaikum! This is a reminder from {academy}. Fee for {d['name']} ({d['class_name']}) for {month} is pending: Rs {balance:,.0f}. Please pay at your earliest convenience. Thank you!"
            msg_ur = f"السلام علیکم! {academy} کی طرف سے یاددہانی: {d['name']} ({d['class_name']}) کی {month} کی فیس بقایا ہے: Rs {balance:,.0f}۔ براہ کرم جلد ادائیگی کریں۔ شکریہ!"
            with st.expander(f"✉️ Reminder messages for {d['name']}", expanded=False):
                st.text_area("English reminder", msg_en, key=f"en{d['id']}", height=70)
                st.text_area("Urdu reminder / اردو", msg_ur, key=f"ur{d['id']}", height=70)
            phone_clean = "".join(ch for ch in (d["phone"] or "") if ch.isdigit())
            if phone_clean.startswith("0"):
                phone_clean = "92" + phone_clean[1:]
            if phone_clean:
                link = f"https://wa.me/{phone_clean}?text={urllib.parse.quote(msg_en)}"
                st.link_button(f"📲 WhatsApp {d['name']}", link, use_container_width=True)
            st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

# RESULTS
elif page.startswith("📝"):
    page_head("📝 Results / نتائج", f"Mode: {MODE_LABEL} • Pass = {db.PASS_PERCENT:.0f}% • Ties share the same rank (dense ranking)")
    rtab1, rtab2, rtab3, rtab4 = st.tabs(["➕ Create Test", "✍️ Enter Marks", "🏆 Result Sheet", "👤 Student Profile"],
                                         key="results_tabs", on_change="rerun")

    with rtab1:
        with st.form("test_form"):
            tc1, tc2 = st.columns(2)
            with tc1:
                t_sess = st.selectbox("Session / سیشن", list(db.SESSION_TYPES),
                                      index=list(db.SESSION_TYPES).index(SESSION) if SESSION in db.SESSION_TYPES else 0,
                                      format_func=lambda x: "🏫 School (Morning)" if x == "School" else "🌙 Academy (Evening)")
                t_class = class_selectbox("Class", "Class 9", key="test_class")
                t_subject = st.text_input("Subject (e.g. Mathematics)", "Mathematics")
            with tc2:
                t_name = st.text_input("Test Name (e.g. Grip Test)", "Grip Test")
                t_total = st.number_input("Total Marks", min_value=1.0, value=45.0, step=1.0)
                t_date = st.date_input("Test Date", today)
            if st.form_submit_button("➕ Create Test", use_container_width=True):
                if not t_class.strip() or not t_subject.strip() or not t_name.strip():
                    st.error("Class, subject and test name are required.")
                else:
                    tid = safe(lambda: db.create_test(t_sess, t_class.strip(), t_subject.strip(), t_name.strip(), t_total, t_date.isoformat()))
                    if tid:
                        st.success(f"Test created (ID {tid}). Now go to Enter Marks.")
                        st.rerun()
        tests = db.get_tests(session_type=SESSION)
        if tests:
            st.subheader("Existing Tests")
            dash_table(["ID", "Session", "Class", "Subject", "Test", "Total Marks", "Date"],
                       [[t["id"], t["session_type"], t["class_name"], t["subject"], t["test_name"],
                         f"{float(t['total_marks']):g}", t["test_date"]] for t in tests],
                       num_cols={0, 5}, scroll=True)
            del_id = st.selectbox("Delete a test (and its marks)", [None] + [t["id"] for t in tests],
                                  format_func=lambda x: "— select —" if x is None else f"{x}: {[t['subject'] for t in tests if t['id']==x][0]} — {[t['test_name'] for t in tests if t['id']==x][0]}")
            if del_id and st.button("🗑 Delete Selected Test", type="secondary"):
                safe(lambda: db.delete_test(del_id))
                st.success("Test deleted.")
                st.rerun()

    tests_all = db.get_tests(session_type=SESSION)

    with rtab2:
        if not tests_all:
            st.info("No tests yet. Create one in the Create Test tab.")
        else:
            sel_test = st.selectbox("Select Test", tests_all,
                                    format_func=lambda t: f"{t['subject']} — {t['test_name']} • {t['class_name']} • Total {t['total_marks']:g} • {t['test_date']}",
                                    key="marks_test")
            class_students = db.get_students(class_filter=sel_test["class_name"], status_filter="active", session_type=sel_test["session_type"])
            existing_marks = db.get_marks_map(sel_test["id"])
            if not class_students:
                st.info(f"No active students in {sel_test['class_name']} ({sel_test['session_type']}).")
            else:
                st.caption(f"Enter obtained marks (0 – {sel_test['total_marks']:g}). Leave a student blank to skip / clear.")
                with st.form("marks_form"):
                    marks_input = {}
                    for srow in class_students:
                        cur_val = existing_marks.get(srow["id"])
                        marks_input[srow["id"]] = st.number_input(
                            f"{srow['name']}", min_value=0.0, max_value=float(sel_test["total_marks"]),
                            value=float(cur_val) if cur_val is not None else None, step=1.0,
                            key=f"mark_{sel_test['id']}_{srow['id']}",
                        )
                    if st.form_submit_button("💾 Save Marks", use_container_width=True):
                        ok = safe(lambda: db.set_marks(sel_test["id"], marks_input))
                        if ok is not None:
                            st.success("Marks saved! See the Result Sheet tab.")
                            st.rerun()

    with rtab3:
        if not tests_all:
            st.info("No tests yet. Create one in the Create Test tab.")
        else:
            sel_test2 = st.selectbox("Select Test", tests_all,
                                     format_func=lambda t: f"{t['subject']} — {t['test_name']} • {t['class_name']} • Total {t['total_marks']:g} • {t['test_date']}",
                                     key="sheet_test")
            results = db.get_test_results(sel_test2["id"])
            summary = db.test_summary(sel_test2["id"])
            if not results:
                st.info("No marks entered for this test yet.")
            else:
                sc1, sc2, sc3, sc4, sc5 = st.columns(5)
                sc1.metric("Class Average", f"{summary['average']}%")
                sc2.metric("Highest", f"{summary['highest']}%")
                sc3.metric("Lowest", f"{summary['lowest']}%")
                sc4.metric("Pass % (≥33%)", f"{summary['pass_percent']}%")
                sc5.metric("Students", summary["count"])
                sess_icon = "🏫" if sel_test2["session_type"] == "School" else "🌙"
                st.markdown(f'<div class="result-title">{sess_icon} {academy} — {sel_test2["subject"]} {sel_test2["class_name"]} • {sel_test2["test_name"]} (Total Marks {sel_test2["total_marks"]:g}) • {sel_test2["test_date"]}</div>', unsafe_allow_html=True)
                medals = {1: "🥇", 2: "🥈", 3: "🥉"}
                html_rows = ""
                for i, r in enumerate(results, start=1):
                    cls = ' class="top3"' if r["rank"] <= 3 else ""
                    rank_label = f"{medals.get(r['rank'], '')} {r['rank']}".strip()
                    pass_label = "✅ Pass" if r["percentage"] >= db.PASS_PERCENT else "❌ Fail"
                    html_rows += f"<tr{cls}><td>{i}</td><td>{r['name']}</td><td>{r.get('board','')}</td><td>{r['obtained']:g} / {r['total']:g}</td><td>{r['percentage']:.1f}%</td><td>{rank_label}</td><td>{pass_label}</td></tr>"
                # Never leave an empty line inside the HTML block (Markdown would
                # end the block and show the rest as literal code text).
                if not html_rows:
                    html_rows = "<tr><td colspan='7'>No results yet.</td></tr>"
                st.markdown('<div class="table-scroll"><table class="result-sheet">'
                            '<tr><th>Sr.</th><th>Student Name</th><th>Board</th><th>Marks</th><th>% Age</th><th>Rank</th><th>Result</th></tr>'
                            + html_rows + '</table></div>', unsafe_allow_html=True)
                st.caption("🖨️ To print: use your browser's Print (Ctrl+P) — sidebar and buttons are hidden automatically. Top-3 ranks are highlighted.")
                rdf = pd.DataFrame(results)[["name", "class_name", "board", "obtained", "total", "percentage", "rank"]]
                rdf.columns = ["Student Name", "Class", "Board", "Obtained", "Total", "% Age", "Rank"]
                excel_download(rdf, f"result_{sel_test2['subject']}_{sel_test2['class_name']}.xlsx", "⬇ Export Result Sheet to Excel")

    with rtab4:
        prof_board = board_filter_selectbox("profile_board_filter")
        all_students = db.get_students(status_filter="All", session_type=SESSION, board_filter=prof_board)
        if not all_students:
            st.info("No students match this mode/board filter yet.")
        else:
            _by_id = {s["id"]: s for s in all_students}
            _ids = [s["id"] for s in all_students]
            _default_id = st.session_state.get("profile_student_id_sel")
            _sel_id = st.selectbox("Select Student", _ids,
                                   index=_ids.index(_default_id) if _default_id in _ids else 0,
                                   format_func=lambda i: f"{_by_id[i]['name']} — {_by_id[i]['class_name']} {_by_id[i]['section']} ({_by_id[i]['session_type']} • {_by_id[i].get('board','')})",
                                   key="profile_student_id_sel")
            sel_stu = _by_id[_sel_id]
            pct_all, total_days, present_days = db.attendance_percent(sel_stu["id"])
            fee_status = db.student_fee_status(sel_stu["id"])
            stu_results = db.student_results(sel_stu["id"])
            pc1, pc2, pc3, pc4 = st.columns(4)
            pc1.metric("Attendance % (all time)", f"{pct_all}%", f"{present_days}/{total_days} days")
            pc2.metric(f"Fee {fee_status['month']}", fee_status["status"], f"Balance Rs {fee_status['balance']:,.0f}")
            pc3.metric("Tests Taken", len(stu_results))
            if stu_results:
                avg_pct = round(sum(r["percentage"] for r in stu_results) / len(stu_results), 1)
                pc4.metric("Average % (tests)", f"{avg_pct}%")
            else:
                pc4.metric("Average % (tests)", "—")
            st.markdown(f"**{sel_stu['name']}** • {sel_stu['class_name']} {sel_stu['section']} • {sel_stu['session_type']} • 📚 {sel_stu.get('board','Punjab Board')} • 📞 {sel_stu.get('phone','')} • Monthly Fee Rs {sel_stu.get('monthly_fee',0):,.0f}")
            if stu_results:
                st.subheader("Test History")
                hist = pd.DataFrame(stu_results)[["test_date", "subject", "test_name", "obtained", "total", "percentage", "rank", "class_size"]]
                hist.columns = ["Date", "Subject", "Test", "Obtained", "Total", "% Age", "Rank", "Class Size"]
                dash_table(["Date", "Subject", "Test", "Obtained", "Total", "% Age", "Rank", "Class Size"],
                           [[r["test_date"], r["subject"], r["test_name"], f"{float(r['obtained']):g}",
                             f"{float(r['total']):g}", r["percentage"], r["rank"], r["class_size"]]
                            for r in stu_results],
                           num_cols={3, 4, 6, 7}, pct_col=5, scroll=True)
                if len(stu_results) >= 2:
                    st.subheader("📈 Performance Trend")
                    trend = pd.DataFrame(stu_results)
                    trend["test_date"] = pd.to_datetime(trend["test_date"])
                    trend_chart = alt.Chart(trend).mark_line(
                        color="#0e9a8b", point=alt.OverlayMarkDef(color="#0e9a8b", size=36)).encode(
                        x=alt.X("test_date:T", title=None,
                                axis=alt.Axis(format="%b %d", labelAngle=0, labelFontSize=11)),
                        y=alt.Y("percentage:Q", title="% Age", scale=alt.Scale(domain=[0, 100]),
                                axis=alt.Axis(labelFontSize=11, titleFontSize=12)),
                        tooltip=[alt.Tooltip("test_date:T", title="Date", format="%b %d, %Y"),
                                 alt.Tooltip("subject:N", title="Subject"),
                                 alt.Tooltip("test_name:N", title="Test"),
                                 alt.Tooltip("percentage:Q", title="% Age", format=".1f")],
                    )
                    st.altair_chart(trend_chart.properties(height=220).configure_view(strokeWidth=0),
                                    use_container_width=True)
                excel_download(hist, f"profile_{sel_stu['name'].replace(' ', '_')}.xlsx", "⬇ Export Student Profile to Excel")
            else:
                st.info("No test results for this student yet.")
            st.markdown("---")
            st.subheader("📋 Monthly Report Card / ماہانہ رپورٹ کارڈ")
            rc_month = st.selectbox("Report Card Month", db.recent_month_options(6), index=0, key="rc_month")
            card = db.student_report_card(sel_stu["id"], rc_month)
            if card:
                am = card["attendance_month"]; ao = card["attendance_overall"]; fs = card["fee_status"]
                sess_rc = "🏫 School (Morning)" if sel_stu["session_type"] == "School" else "🌙 Academy (Evening)"
                result_rows = ""
                for r in card["results"]:
                    result_rows += (f"<tr><td>{r['test_date']}</td><td>{r['subject']}</td><td>{r['test_name']}</td>"
                                    f"<td>{r['obtained']:g} / {r['total']:g}</td><td>{r['percentage']:.1f}%</td>"
                                    f"<td>{r['rank']} of {r['class_size']}</td><td>{db.grade_for_percentage(r['percentage'])}</td></tr>")
                if not result_rows:
                    result_rows = "<tr><td colspan='7'>No test results yet.</td></tr>"
                avg_txt = f"{card['average_percentage']}%" if card["average_percentage"] is not None else "—"
                st.markdown(f"""<div class="print-doc" style="max-width:760px">
                    <h2>{academy}</h2>
                    <h2 style="font-size:1.1rem">📋 REPORT CARD — {rc_month} / رپورٹ کارڈ</h2>
                    <table>
                        <tr><td class="lb">Student / طالب علم</td><td>{sel_stu['name']}</td><td class="lb">Father / والد</td><td>{sel_stu.get('father_name') or '-'}</td></tr>
                        <tr><td class="lb">Class / کلاس</td><td>{sel_stu['class_name']} {sel_stu.get('section') or ''}</td><td class="lb">Session</td><td>{sess_rc}</td></tr>
                        <tr><td class="lb">Board / بورڈ</td><td>{sel_stu.get('board') or '-'}</td><td class="lb">Phone</td><td>{sel_stu.get('phone') or '-'}</td></tr>
                        <tr><td class="lb">Attendance (Month)</td><td>{am['pct']}% ({am['present']}/{am['total']} days)</td><td class="lb">Attendance (Overall)</td><td>{ao['pct']}% ({ao['present']}/{ao['total']} days)</td></tr>
                    </table>
                    <table>
                        <tr><td class="lb">Date</td><td class="lb">Subject</td><td class="lb">Test</td><td class="lb">Marks</td><td class="lb">% Age</td><td class="lb">Rank</td><td class="lb">Grade</td></tr>
                        {result_rows}
                    </table>
                    <p style="margin-top:8px">Average: <b>{avg_txt}</b> &nbsp;&nbsp; Overall Grade: <b>{card['grade']}</b></p>
                    <table>
                        <tr><td class="lb">Fee Month</td><td>{fs['month']}</td><td class="lb">Due</td><td>Rs {fs['due']:,.0f}</td><td class="lb">Paid</td><td>Rs {fs['paid']:,.0f}</td><td class="lb">Balance</td><td class="amt">Rs {fs['balance']:,.0f} ({fs['status']})</td></tr>
                    </table>
                    <p style="margin-top:14px">Class Teacher: ______________________ &nbsp;&nbsp;&nbsp; Principal: ______________________</p>
                </div>""", unsafe_allow_html=True)
                st.caption("🖨️ To print: use your browser's Print (Ctrl+P).")
                if PDF_OK:
                    card_pdf = safe(lambda: pdfgen.report_card_pdf(academy, card, LOGO), "Report card PDF could not be generated.")
                    if card_pdf:
                        st.download_button("⬇ Download Report Card (PDF)", card_pdf,
                                           file_name=f"report_card_{sel_stu['name'].replace(' ', '_')}_{rc_month}.pdf",
                                           mime="application/pdf", use_container_width=True)

# TIMETABLE
elif page.startswith("🗓️"):
    page_head("🗓️ Timetable / ٹائم ٹیبل", f"Mode: {MODE_LABEL}")
    ttab1, ttab2 = st.tabs(["📅 Weekly Grid", "➕ Add / Manage Periods"])
    with ttab1:
        gc1, gc2 = st.columns(2)
        with gc1:
            grid_classes = db.get_classes(session_type=SESSION)
            grid_class = st.selectbox("Class", grid_classes if grid_classes else ["No classes"], key="tt_grid_class")
        with gc2:
            grid_section = st.text_input("Section (blank = all)", "", key="tt_grid_section")
        entries = db.get_timetable(session_type=SESSION, class_name=grid_class, section=grid_section or None)
        if entries:
            grid = {}
            for e in entries:
                slot = f"{e['start_time']}–{e['end_time']}"
                grid.setdefault(slot, {})[e["day"]] = f"{e['subject']}\n({e['teacher']})" if e["teacher"] else e["subject"]
            gdf = pd.DataFrame.from_dict(grid, orient="index")
            for d in db.DAYS:
                if d not in gdf.columns:
                    gdf[d] = ""
            gdf = gdf[db.DAYS].fillna("")
            gdf.index.name = "Time"
            dash_table(["Time"] + list(db.DAYS),
                       [[slot] + [str(gdf.loc[slot, d]).replace("\n", " ") for d in db.DAYS]
                        for slot in gdf.index],
                       scroll=True)
            st.caption("Weekly timetable grid. On small screens, swipe sideways to see all days. Add or remove periods in the next tab.")
            excel_download(gdf.reset_index(), f"timetable_{grid_class}.xlsx", "⬇ Export Timetable to Excel")
        else:
            st.info("No timetable entries for this class yet. Add periods in the next tab.")
    with ttab2:
        with st.form("timetable_form"):
            tf1, tf2 = st.columns(2)
            with tf1:
                tt_sess = st.selectbox("Session / سیشن", list(db.SESSION_TYPES),
                                       index=list(db.SESSION_TYPES).index(SESSION) if SESSION in db.SESSION_TYPES else 0,
                                       format_func=lambda x: "🏫 School (Morning)" if x == "School" else "🌙 Academy (Evening)", key="tt_sess")
                tt_class = class_selectbox("Class", "Class 9", key="tt_class")
                tt_section = st.text_input("Section (A/B/C)", "A", key="tt_section")
                tt_day = st.selectbox("Day / دن", db.DAYS, key="tt_day")
            with tf2:
                from datetime import time as _time
                tt_start = st.time_input("Start Time", value=_time(16, 0), key="tt_start")
                tt_end = st.time_input("End Time", value=_time(16, 45), key="tt_end")
                tt_subject = st.text_input("Subject *", key="tt_subject", placeholder="e.g. Mathematics")
                tt_teacher = st.text_input("Teacher", key="tt_teacher", placeholder="e.g. Sir Ahmed")
            if st.form_submit_button("➕ Add Period", use_container_width=True):
                new_id = safe(lambda: db.add_timetable_entry(tt_sess, tt_class, tt_section, tt_day,
                                                             tt_start.strftime("%H:%M"), tt_end.strftime("%H:%M"),
                                                             tt_subject, tt_teacher))
                if new_id:
                    st.success("Period added!")
                    st.rerun()
        st.subheader("All Periods")
        all_entries = db.get_timetable(session_type=SESSION)
        if all_entries:
            dash_table(["ID", "Session", "Class", "Section", "Day", "Start", "End", "Subject", "Teacher"],
                       [[e["id"], e["session_type"], e["class_name"], e["section"], e["day"],
                         e["start_time"], e["end_time"], e["subject"], e["teacher"] or "—"]
                        for e in all_entries],
                       num_cols={0}, scroll=True)
            del_tt = st.selectbox("Delete a period", [None] + [e["id"] for e in all_entries],
                                  format_func=lambda x: "— select —" if x is None else f"{x}: {[e['day'] for e in all_entries if e['id']==x][0]} {[e['start_time'] for e in all_entries if e['id']==x][0]} — {[e['subject'] for e in all_entries if e['id']==x][0]} ({[e['class_name'] for e in all_entries if e['id']==x][0]})",
                                  key="tt_delete")
            if del_tt and st.button("🗑 Delete Selected Period", type="secondary"):
                safe(lambda: db.delete_timetable_entry(del_tt))
                st.success("Period deleted.")
                st.rerun()
        else:
            st.info("No periods yet.")

# NOTICES
elif page.startswith("📢"):
    page_head("📢 Notices / نوٹس", f"Mode: {MODE_LABEL} • Notices appear on the Dashboard notice board.")
    ntab1, ntab2 = st.tabs(["📌 Notice Board", "➕ Post Notice"])
    with ntab1:
        notices = db.get_notices(session_type=SESSION)
        if notices:
            for n in notices:
                aud_icon = {"All": "🌐 All", "School": "🏫 School", "Academy": "🌙 Academy"}.get(n["audience"], n["audience"])
                st.markdown(f"""<div class="notice-card">
                    <div class="nt">📌 {n['title']}</div>
                    <div class="nm2">{aud_icon} • {n['notice_date']}</div>
                    <div class="nb">{n['body']}</div>
                </div>""", unsafe_allow_html=True)
            del_n = st.selectbox("Delete a notice", [None] + [n["id"] for n in notices],
                                 format_func=lambda x: "— select —" if x is None else f"{x}: {[n['title'] for n in notices if n['id']==x][0]}",
                                 key="notice_delete")
            if del_n and st.button("🗑 Delete Selected Notice", type="secondary"):
                safe(lambda: db.delete_notice(del_n))
                st.success("Notice deleted.")
                st.rerun()
        else:
            st.info("No notices yet. Post the first one in the next tab.")
    with ntab2:
        with st.form("notice_form"):
            n_title = st.text_input("Title *", placeholder="e.g. Monthly Test Schedule")
            n_body = st.text_area("Notice Text / تفصیل", height=120, placeholder="Write the announcement…")
            nc1, nc2 = st.columns(2)
            with nc1:
                n_aud = st.selectbox("Audience / سامعین", list(db.NOTICE_AUDIENCES),
                                     format_func=lambda x: {"All": "🌐 All (School + Academy)", "School": "🏫 School only", "Academy": "🌙 Academy only"}[x])
            with nc2:
                n_date = st.date_input("Date", today)
            if st.form_submit_button("📢 Post Notice", use_container_width=True):
                new_nid = safe(lambda: db.add_notice(n_title, n_body, n_aud, n_date.isoformat()))
                if new_nid:
                    st.success("Notice posted! It now shows on the Dashboard.")
                    st.rerun()

# REPORTS
elif page.startswith("📄"):
    page_head("📄 Reports / رپورٹس", f"Mode: {MODE_LABEL}")
    st.subheader("Export All Students")
    students = db.get_students(status_filter="All", session_type=SESSION)
    if students:
        excel_download(pd.DataFrame(students), "all_students.xlsx", "⬇ Students Excel")
    st.subheader("Export Attendance (Month)")
    m1 = st.selectbox("Month (YYYY-MM)", db.recent_month_options(6), index=0, key="repatt")
    rows = db.get_attendance(month=m1, session_type=SESSION)
    if rows:
        excel_download(pd.DataFrame(rows), f"attendance_{m1}.xlsx", "⬇ Attendance Excel")
    st.subheader("Export Fees (Month)")
    fees = db.get_fees(m1, session_type=SESSION)
    if fees:
        excel_download(pd.DataFrame(fees), f"fees_{m1}.xlsx", "⬇ Fees Excel")
    st.subheader("Fee Collection Summary")
    s = db.dashboard_stats(session_type=SESSION)
    rc1, rc2, rc3 = st.columns(3)
    rc1.metric("Due (this month)", f"Rs {s['month_due']:,.0f}")
    rc2.metric("Collected", f"Rs {s['month_collected']:,.0f}")
    rc3.metric("Pending", f"Rs {s['month_pending']:,.0f}")
    if s["month_due"]:
        st.progress(min(s["month_collected"] / s["month_due"], 1.0))
    st.markdown("---")
    st.subheader("🏫 Class-wise Student List / کلاس کی فہرست")
    st.caption("Student list for one class with board, fee status and attendance % — export as PDF or Excel.")
    cl1, cl2, cl3 = st.columns(3)
    with cl1:
        rep_classes = db.get_classes(session_type=SESSION)
        rep_class = st.selectbox("Class", rep_classes if rep_classes else ["No classes"], key="rep_class")
    with cl2:
        rep_board = board_filter_selectbox("rep_board_filter")
    with cl3:
        rep_month = st.selectbox("Month", db.recent_month_options(6), index=0, key="rep_class_month")
    class_rows = db.class_student_list(rep_class, session_type=SESSION, board_filter=rep_board, month=rep_month)
    if class_rows:
        cldf = pd.DataFrame(class_rows)
        show = cldf[["name", "father_name", "board", "phone", "monthly_fee", "fee_status", "fee_balance", "attendance_pct"]].copy()
        show.columns = ["Student Name", "Father Name", "Board", "Phone / WhatsApp", "Monthly Fee (Rs)", "Fee Status", "Balance (Rs)", "Attendance %"]
        dash_table(["Student Name", "Father Name", "Board", "Phone / WhatsApp", "Monthly Fee", "Fee Status", "Balance", "Attendance %"],
                   [[r["name"], r["father_name"], r["board"], r["phone"],
                     f"Rs {float(r['monthly_fee'] or 0):,.0f}", r["fee_status"],
                     f"Rs {float(r['fee_balance'] or 0):,.0f}", r["attendance_pct"]]
                    for r in class_rows],
                   num_cols={4, 6}, pct_col=7, scroll=True)
        st.write(f"**{len(class_rows)} student(s)** • Total pending balance: **Rs {sum(float(r['fee_balance']) for r in class_rows):,.0f}**")
        excel_download(show, f"class_list_{rep_class}_{rep_month}.xlsx", "⬇ Export Class List to Excel")
        if PDF_OK:
            sess_lbl = {"Academy": "(Academy)", "School": "(School)", None: ""}[SESSION]
            class_pdf = safe(lambda: pdfgen.class_list_pdf(academy, class_rows, rep_class, rep_month, sess_lbl, LOGO),
                             "Class list PDF could not be generated.")
            if class_pdf:
                st.download_button("⬇ Download Class List (PDF)", class_pdf,
                                   file_name=f"class_list_{rep_class}_{rep_month}.pdf", mime="application/pdf", use_container_width=True)
    else:
        st.info("No active students in this class/filter.")

# BACKUP
elif page.startswith("💾"):
    page_head("💾 Backup & Data Safety / بیک اپ")
    st.markdown("Your data is protected three ways: **daily auto-backups** (last 7 kept), **one-tap full backup download**, and **safe restore** (checks the file first and keeps a safety copy of current data).")

    st.subheader("🩺 Database Health")
    ok, msg = db.integrity_check()
    if ok:
        st.success("✅ Database integrity check passed — data is healthy.")
    else:
        st.error(f"⚠️ Database integrity check failed: {msg}. Restore from a backup below.")

    st.subheader("⬇ Download Full Backup")
    st.caption("ZIP containing the database + CSV copies of students, attendance, fees, tests and marks. Keep this file somewhere safe (USB / Google Drive).")
    backup_bytes = safe(lambda: db.create_backup_zip(), "Backup could not be created. Please try again.")
    if backup_bytes:
        st.download_button("💾 Download Full Backup (ZIP)", backup_bytes,
                           file_name=f"academy_backup_{datetime.now().strftime('%Y%m%d_%H%M')}.zip", mime="application/zip", use_container_width=True)

    st.subheader("📊 Download All Data as Excel")
    st.caption("One workbook with a sheet per table (students, attendance, fees, tests, marks).")
    all_tables = safe(lambda: db.export_all_tables())
    if all_tables:
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            for tname, trows in all_tables.items():
                pd.DataFrame(trows).to_excel(w, sheet_name=tname, index=False)
        st.download_button("📊 Download All Data (Excel)", buf.getvalue(),
                           file_name=f"academy_all_data_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml-officedocument.spreadsheetml-officedocument.spreadsheetml.sheet",
                           use_container_width=True)

    st.subheader("🕐 Automatic Daily Backups")
    backups = db.list_auto_backups()
    if backups:
        for b in backups:
            bc1, bc2 = st.columns([3, 1])
            with bc1:
                st.write(f"🗄️ **{b['name']}** — {b['size_kb']} KB")
            with bc2:
                try:
                    with open(b["path"], "rb") as fh:
                        st.download_button("⬇ Download", fh.read(), file_name=b["name"], mime="application/octet-stream", key=f"dl_{b['name']}")
                except OSError:
                    st.caption("unavailable")
    else:
        st.info("No auto-backups yet — one is created automatically each day the app runs.")

    st.subheader("♻️ Restore from Backup")
    st.warning("Restoring replaces ALL current data with the backup. A safety copy of current data is saved automatically before restoring.")
    restore_file = st.file_uploader("Upload backup ZIP (or .db file)", type=["zip", "db"], key="restore_up")
    confirm = st.checkbox("I understand this will replace all current data", key="restore_confirm")
    if restore_file is not None and confirm:
        if st.button("♻️ Restore Now", use_container_width=True):
            ok_r, msg_r = db.restore_from_bytes(restore_file.getvalue(), restore_file.name)
            if ok_r:
                st.success(msg_r + " Reloading…")
                st.rerun()
            else:
                st.error(msg_r)

# SETTINGS
elif page.startswith("⚙️"):
    page_head("⚙️ Settings / سیٹنگز")
    with st.container(border=True):
        st.subheader("🎨 Branding / برانڈنگ")
        st.caption("Your academy's own identity — shown on the login screen, sidebar, dashboard and printed receipts/report cards. "
                   "The software itself is Campus Manager Pro by AVELLO.")
        new_name = st.text_input("Academy / School Name", academy, key="brand_name")
        bc1, bc2 = st.columns(2)
        with bc1:
            new_tagline = st.text_input("Tagline (optional)", ACADEMY_TAGLINE, key="brand_tagline",
                                        placeholder="e.g. Quality education since 2015")
        with bc2:
            new_city = st.text_input("City (optional)", ACADEMY_CITY, key="brand_city",
                                     placeholder="e.g. Multan")
        if st.button("💾 Save Branding", use_container_width=True):
            if not new_name.strip():
                st.error("Academy name cannot be empty.")
            else:
                db.set_setting("academy_name", new_name.strip())
                db.set_setting("academy_tagline", new_tagline.strip())
                db.set_setting("academy_city", new_city.strip())
                st.success("Branding saved!")
                st.rerun()
        st.markdown("---")
        st.markdown("**Academy Logo / لوگو**")
        _has_custom_logo = bool(db.get_setting("academy_logo_b64", ""))
        lc1, lc2 = st.columns([1, 2])
        with lc1:
            if LOGO:
                st.image(LOGO, width=110)
            st.caption("Custom logo in use." if _has_custom_logo else "Default logo in use.")
        with lc2:
            logo_up = st.file_uploader("Upload logo (PNG or JPG, max 2 MB)", type=["png", "jpg", "jpeg"],
                                       key="brand_logo_up")
            if logo_up is not None and st.button("⬆ Set as Logo", use_container_width=True):
                logo_b64 = safe(lambda: process_logo_upload(logo_up.getvalue()))
                if logo_b64:
                    db.set_setting("academy_logo_b64", logo_b64)
                    st.success("Logo updated! It now appears on the login screen, sidebar and PDFs.")
                    st.rerun()
            if _has_custom_logo and st.button("↩ Restore Default Logo", use_container_width=True):
                db.set_setting("academy_logo_b64", "")
                st.success("Default logo restored.")
                st.rerun()
    with st.container(border=True):
        st.subheader("🔐 Change Password / پاس ورڈ تبدیل کریں")
        old = st.text_input("Current Password", type="password")
        new1 = st.text_input("New Password", type="password")
        new2 = st.text_input("Confirm New Password", type="password")
        if st.button("Change Password"):
            if not db.check_password(old):
                st.error("Current password wrong")
            elif new1 != new2 or len(new1) < 6:
                st.error("Passwords must match and be 6+ characters")
            else:
                db.set_setting("admin_password", db.hash_pw(new1))
                st.success("Password changed!")
    st.info("Default password was admin123. Change it before selling/giving to a client. Tip: download a full backup from the Backup page every week and keep it on USB/Google Drive.")

footer()
