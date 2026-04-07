"""
Global CSS injected into every page.
Call inject_styles() at the top of each page after set_page_config.
"""

import streamlit as st

CSS = """
<style>
/* ─── Layout & spacing ──────────────────────────────────────────── */
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1280px;
}

/* ─── Top nav bar page title ────────────────────────────────────── */
[data-testid="stAppViewContainer"] > .main { background-color: #0F1117; }

/* ─── Hide Streamlit default header decoration ──────────────────── */
[data-testid="stDecoration"] { display: none; }

/* ─── Sidebar ───────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background-color: #141720;
    border-right: 1px solid #2D3148;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    font-size: 0.82rem;
    color: #94A3B8;
}

/* ─── Metric cards ──────────────────────────────────────────────── */
[data-testid="stMetric"] {
    background: linear-gradient(135deg, #1A1D27 0%, #1E2235 100%);
    border: 1px solid #2D3148;
    border-radius: 10px;
    padding: 1rem 1.25rem;
    transition: border-color 0.2s;
}
[data-testid="stMetric"]:hover { border-color: #3B82F6; }
[data-testid="stMetricLabel"] { font-size: 0.75rem !important; color: #94A3B8 !important; letter-spacing: 0.05em; text-transform: uppercase; }
[data-testid="stMetricValue"] { font-size: 1.5rem !important; font-weight: 700 !important; color: #E2E8F0 !important; }
[data-testid="stMetricDelta"] { font-size: 0.8rem !important; }

/* ─── Section headers ───────────────────────────────────────────── */
h1 { font-size: 1.75rem !important; font-weight: 800 !important; letter-spacing: -0.02em; color: #F1F5F9 !important; }
h2 { font-size: 1.25rem !important; font-weight: 700 !important; color: #E2E8F0 !important; border-bottom: 1px solid #2D3148; padding-bottom: 0.4rem; margin-top: 1.5rem !important; }
h3 { font-size: 1rem !important; font-weight: 600 !important; color: #CBD5E1 !important; }

/* ─── Dividers ──────────────────────────────────────────────────── */
hr { border-color: #2D3148 !important; margin: 1.5rem 0 !important; }

/* ─── Dataframes ────────────────────────────────────────────────── */
[data-testid="stDataFrame"] { border-radius: 8px; overflow: hidden; }
iframe[title="st_aggrid.agGrid"] { border-radius: 8px; }

/* ─── Buttons ───────────────────────────────────────────────────── */
[data-testid="stDownloadButton"] button,
[data-testid="stButton"] button {
    background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.45rem 1.2rem !important;
    transition: opacity 0.2s !important;
}
[data-testid="stDownloadButton"] button:hover,
[data-testid="stButton"] button:hover { opacity: 0.9 !important; }

/* ─── Info / success / warning boxes ───────────────────────────── */
[data-testid="stAlert"] {
    border-radius: 8px !important;
    border-left-width: 4px !important;
}

/* ─── Tabs ──────────────────────────────────────────────────────── */
[data-baseweb="tab-list"] { background-color: #1A1D27 !important; border-radius: 8px; padding: 4px; gap: 4px; }
[data-baseweb="tab"] { border-radius: 6px !important; font-weight: 600 !important; }
[aria-selected="true"][data-baseweb="tab"] { background-color: #3B82F6 !important; color: white !important; }

/* ─── Selectbox / inputs ────────────────────────────────────────── */
[data-baseweb="select"] > div,
[data-baseweb="input"] > div {
    background-color: #1A1D27 !important;
    border-color: #2D3148 !important;
    border-radius: 8px !important;
}

/* ─── Expanders ─────────────────────────────────────────────────── */
[data-testid="stExpander"] {
    background-color: #1A1D27;
    border: 1px solid #2D3148;
    border-radius: 8px;
}

/* ─── Number input ──────────────────────────────────────────────── */
input[type=number] { background-color: #1A1D27 !important; color: #E2E8F0 !important; }

/* ─── Caption text ──────────────────────────────────────────────── */
[data-testid="stCaptionContainer"] { color: #64748B !important; font-size: 0.78rem !important; }

/* ─── Page nav in sidebar ───────────────────────────────────────── */
[data-testid="stSidebarNav"] a {
    border-radius: 6px;
    padding: 0.35rem 0.75rem;
    margin: 1px 0;
    transition: background 0.15s;
}
[data-testid="stSidebarNav"] a:hover { background: rgba(59,130,246,0.15); }
[data-testid="stSidebarNav"] a[aria-current="page"] {
    background: rgba(59,130,246,0.2) !important;
    border-left: 3px solid #3B82F6;
}

/* ─── Plotly chart container ────────────────────────────────────── */
[data-testid="stPlotlyChart"] {
    border: 1px solid #2D3148;
    border-radius: 10px;
    overflow: hidden;
    background: #141720;
}

/* ─── Badge/pill helper ─────────────────────────────────────────── */
.badge {
    display: inline-block;
    padding: 0.2em 0.6em;
    font-size: 0.72rem;
    font-weight: 600;
    border-radius: 999px;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.badge-blue   { background: rgba(59,130,246,0.2);  color: #93C5FD; }
.badge-green  { background: rgba(34,197,94,0.2);   color: #86EFAC; }
.badge-red    { background: rgba(239,68,68,0.2);   color: #FCA5A5; }
.badge-yellow { background: rgba(234,179,8,0.2);   color: #FDE047; }

/* ─── Stat card helper ──────────────────────────────────────────── */
.stat-card {
    background: linear-gradient(135deg, #1A1D27 0%, #1E2235 100%);
    border: 1px solid #2D3148;
    border-radius: 10px;
    padding: 1rem 1.25rem;
}

/* ─── Hero section ──────────────────────────────────────────────── */
.hero {
    background: linear-gradient(135deg, #1E2235 0%, #1A1D27 50%, #141720 100%);
    border: 1px solid #2D3148;
    border-radius: 12px;
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
    position: relative;
    overflow: hidden;
}
.hero::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -10%;
    width: 400px;
    height: 400px;
    background: radial-gradient(circle, rgba(59,130,246,0.07) 0%, transparent 70%);
    border-radius: 50%;
}
</style>
"""

PLOTLY_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="#141720",
    plot_bgcolor="#141720",
    font=dict(family="Inter, system-ui, sans-serif", color="#CBD5E1", size=12),
    xaxis=dict(gridcolor="#1E2235", zeroline=False, showline=True, linecolor="#2D3148"),
    yaxis=dict(gridcolor="#1E2235", zeroline=False, showline=True, linecolor="#2D3148"),
    margin=dict(l=48, r=16, t=48, b=40),
    hoverlabel=dict(bgcolor="#1E2235", bordercolor="#3B82F6", font_size=12),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="#2D3148"),
)


def inject_styles():
    """Call once per page after st.set_page_config."""
    st.markdown(CSS, unsafe_allow_html=True)


def badge(text: str, color: str = "blue") -> str:
    """Return HTML for a colored pill badge."""
    return f'<span class="badge badge-{color}">{text}</span>'


def stat_card(label: str, value: str, sub: str = "") -> str:
    """Return HTML for a stat card (use with st.markdown unsafe_allow_html)."""
    sub_html = f'<div style="font-size:0.75rem;color:#64748B;margin-top:0.2rem">{sub}</div>' if sub else ""
    return f"""
    <div class="stat-card">
        <div style="font-size:0.72rem;color:#94A3B8;text-transform:uppercase;letter-spacing:0.05em">{label}</div>
        <div style="font-size:1.4rem;font-weight:700;color:#E2E8F0;margin-top:0.2rem">{value}</div>
        {sub_html}
    </div>"""
