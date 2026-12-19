from __future__ import annotations

import streamlit as st

EMSI_CSS = """
<style>

:root {
    --emsi-green: #007665;
    --emsi-green-dark: #00584f;
    --emsi-green-deep: #07381f;
    --emsi-green-soft: #e9f6ee;
    --emsi-green-border: #bfe3cc;
    --emsi-orange: #e84e1b;
    --emsi-orange-soft: #fff1ec;
    --emsi-blue: #1d5b96;
    --emsi-blue-soft: #edf4fc;
    --emsi-amber: #b45309;
    --emsi-amber-soft: #fef3c7;
    --emsi-bg: #f3f6fa;
    --emsi-surface: #ffffff;
    --emsi-surface-alt: #f8fbf9;
    --emsi-border: #dce4ec;
    --emsi-border-strong: #c9d6ce;
    --emsi-text: #122945;
    --emsi-text-soft: #3b5245;
    --emsi-muted: #50657a;
    --emsi-radius-sm: 10px;
    --emsi-radius: 16px;
    --emsi-radius-lg: 22px;
    --emsi-shadow-xs: 0 2px 6px rgba(16, 35, 25, 0.03);
    --emsi-shadow-sm: 0 6px 20px rgba(16, 35, 25, 0.05);
    --emsi-shadow-md: 0 16px 40px rgba(16, 35, 25, 0.08);
}

html, body, .stApp, [class*="css"] {
    font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    -webkit-font-smoothing: antialiased;
}

.stApp {
    background:
        var(--emsi-bg) !important;
    color: var(--emsi-text) !important;
}

/* Masquer la chrome Streamlit */
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stHeader"],
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="StyledFullScreenButton"],
#MainMenu,
footer {
    display: none !important;
}

[data-testid="stMainBlockContainer"] {
    max-width: 1460px !important;
    margin: 0 auto !important;
    padding: 1.05rem 1.75rem 2.2rem !important;
}

/* Scrollbar discrète */
::-webkit-scrollbar { width: 7px; height: 7px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #c5d3ca; border-radius: 999px; }
::-webkit-scrollbar-thumb:hover { background: #9db3a5; }

/* ============================================================
   NAVBAR SUPÉRIEURE — STYLE SAAS PROFESSIONNEL
   ============================================================ */
.st-key-top_navigation {
    background: rgba(255, 255, 255, 0.94) !important;
    backdrop-filter: blur(12px) !important;
    border: 1px solid var(--emsi-border) !important;
    border-radius: 18px !important;
    box-shadow: var(--emsi-shadow-sm) !important;
    padding: 10px 18px !important;
    margin: 0 0 1.45rem 0 !important;
}

.st-key-top_navigation [data-testid="stHorizontalBlock"] {
    align-items: center !important;
    gap: 0.45rem !important;
}

.nav-brand-wrap {
    display: flex;
    align-items: center;
    gap: 11px;
    padding: 2px 0;
}

.nav-brand-logo {
    height: 36px;
    width: auto;
    object-fit: contain;
    display: block;
    flex-shrink: 0;
}

.nav-brand-divider {
    width: 1px;
    height: 26px;
    background: var(--emsi-border);
    flex-shrink: 0;
}

.nav-brand-title {
    font-size: 14.5px;
    font-weight: 800;
    color: var(--emsi-text);
    letter-spacing: -0.02em;
    line-height: 1.15;
}

.nav-brand-sub {
    font-size: 10.5px;
    font-weight: 700;
    color: var(--emsi-green);
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin-top: 2px;
}

/* Liens de routes (st.page_link) */
.st-key-top_navigation [data-testid="stPageLink-NavLink"] {
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    gap: 6px !important;
    border-radius: 11px !important;
    padding: 0.5rem 0.9rem !important;
    min-height: 40px !important;
    text-decoration: none !important;
    font-size: 13.5px !important;
    font-weight: 600 !important;
    color: var(--emsi-text-soft) !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    transition: all 0.16s ease !important;
    white-space: nowrap !important;
}

.st-key-top_navigation [data-testid="stPageLink-NavLink"]:hover {
    background: var(--emsi-green-soft) !important;
    color: var(--emsi-green-dark) !important;
    border-color: rgba(0, 132, 61, 0.12) !important;
}

.st-key-top_navigation [class*="st-key-nav_route_active_"] [data-testid="stPageLink-NavLink"],
.st-key-top_navigation [data-testid="stPageLink-NavLink"][aria-current="page"] {
    background: linear-gradient(135deg, #007665 0%, #00584f 100%) !important;
    color: #ffffff !important;
    border-color: #00584f !important;
    box-shadow: 0 6px 16px rgba(0, 132, 61, 0.25) !important;
}

.st-key-top_navigation [class*="st-key-nav_route_active_"] [data-testid="stPageLink-NavLink"] p,
.st-key-top_navigation [class*="st-key-nav_route_active_"] [data-testid="stPageLink-NavLink"] span,
.st-key-top_navigation [data-testid="stPageLink-NavLink"][aria-current="page"] p,
.st-key-top_navigation [data-testid="stPageLink-NavLink"][aria-current="page"] span {
    color: #ffffff !important;
}

/* Profil navbar */
.nav-user-card {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 10px;
    padding-right: 4px;
}

.nav-avatar {
    width: 37px;
    height: 37px;
    border-radius: 12px;
    background: linear-gradient(135deg, var(--emsi-green), var(--emsi-green-deep));
    color: #ffffff;
    font-size: 12.5px;
    font-weight: 800;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 4px 10px rgba(0, 102, 47, 0.2);
}

.nav-user-meta {
    text-align: right;
    line-height: 1.2;
    min-width: 0;
}

.nav-user-name {
    font-size: 13px;
    font-weight: 700;
    color: var(--emsi-text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.nav-role-badge {
    display: inline-block;
    margin-top: 2px;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.03em;
    background: var(--emsi-green-soft);
    color: var(--emsi-green-dark);
    border: 1px solid var(--emsi-green-border);
}

.st-key-top_navigation .stButton > button {
    border-radius: 11px !important;
    min-height: 38px !important;
    border: 1px solid var(--emsi-border) !important;
    background: var(--emsi-surface-alt) !important;
    color: var(--emsi-text-soft) !important;
    font-size: 12.5px !important;
    font-weight: 600 !important;
    padding: 0 12px !important;
}

.st-key-top_navigation .stButton > button:hover {
    border-color: var(--emsi-orange) !important;
    background: var(--emsi-orange-soft) !important;
    color: #b5350b !important;
}

/* ============================================================
   EN-TÊTES DE PAGE & FIL D'ARIANE
   ============================================================ */
.emsi-page-hero {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 16px;
    margin: 0 0 1.25rem 0;
    padding-bottom: 0.85rem;
    border-bottom: 1px solid var(--emsi-border);
}

.emsi-breadcrumb {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
}

.emsi-eyebrow {
    color: var(--emsi-green);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}



.emsi-page-title {
    font-size: 27px;
    font-weight: 800;
    color: var(--emsi-text);
    letter-spacing: -0.03em;
    margin: 0;
    line-height: 1.15;
}

.emsi-page-subtitle {
    color: var(--emsi-muted);
    font-size: 13.5px;
    margin-top: 5px;
}

/* ============================================================
   CARTES KPI, PANNEAUX & SURFACES
   ============================================================ */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 14px;
    margin-bottom: 1.15rem;
}

.kpi-card {
    background: var(--emsi-surface);
    border: 1px solid var(--emsi-border);
    border-radius: var(--emsi-radius);
    padding: 18px 18px 16px;
    box-shadow: var(--emsi-shadow-xs);
    position: relative;
    overflow: hidden;
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: var(--emsi-shadow-sm);
}

.kpi-card::before {
    content: "";
    position: absolute;
    left: 0;
    top: 0;
    width: 100%;
    height: 3.5px;
    background: linear-gradient(90deg, var(--emsi-green), #33b86e);
}

.kpi-card.orange::before {
    background: linear-gradient(90deg, var(--emsi-orange), #f58a57);
}

.kpi-card.blue::before {
    background: linear-gradient(90deg, var(--emsi-blue), #4e92d0);
}

.kpi-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
}

.kpi-label {
    color: var(--emsi-muted);
    font-size: 11.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.kpi-icon {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: var(--emsi-green-soft);
    color: var(--emsi-green-dark);
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

.kpi-card.orange .kpi-icon {
    background: var(--emsi-orange-soft);
    color: var(--emsi-orange);
}

.kpi-card.blue .kpi-icon {
    background: var(--emsi-blue-soft);
    color: var(--emsi-blue);
}

.kpi-value {
    color: var(--emsi-text);
    font-size: 31px;
    font-weight: 800;
    letter-spacing: -0.035em;
    line-height: 1.05;
}

.kpi-note {
    color: var(--emsi-muted);
    font-size: 12px;
    margin-top: 6px;
}

[class*="st-key-surface_card_"] {
    background: var(--emsi-surface) !important;
    border: 1px solid var(--emsi-border) !important;
    border-radius: var(--emsi-radius) !important;
    padding: 20px 22px !important;
    box-shadow: var(--emsi-shadow-xs) !important;
}

.card-section-title {
    font-size: 15.5px;
    font-weight: 800;
    color: var(--emsi-text);
    letter-spacing: -0.015em;
    margin: 0 0 2px 0;
}

.card-section-sub {
    font-size: 12.5px;
    color: var(--emsi-muted);
    margin: 0 0 14px 0;
}

/* Progress bars état plateforme */
.health-row {
    margin-bottom: 14px;
}

.health-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 6px;
    font-size: 13px;
}

.health-label { font-weight: 600; color: var(--emsi-text-soft); }
.health-value { font-weight: 800; color: var(--emsi-text); }

.health-track {
    height: 8px;
    border-radius: 999px;
    background: #e6eee9;
    overflow: hidden;
}

.health-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--emsi-green), #2eb86c);
}

.health-fill.orange {
    background: linear-gradient(90deg, var(--emsi-orange), #f58a57);
}

.stack-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 12px;
}

.stack-badge {
    font-size: 11px;
    font-weight: 700;
    color: var(--emsi-text-soft);
    background: var(--emsi-surface-alt);
    border: 1px solid var(--emsi-border);
    border-radius: 999px;
    padding: 4px 10px;
}

.stack-badge .dot-ok {
    display: inline-block;
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: var(--emsi-green);
    margin-right: 5px;
    vertical-align: middle;
}

/* Mini stats strip */
.stat-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 14px;
}

.stat-pill {
    background: var(--emsi-surface);
    border: 1px solid var(--emsi-border);
    border-radius: 12px;
    padding: 8px 14px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 12.5px;
    color: var(--emsi-muted);
    font-weight: 600;
}

.stat-pill strong {
    color: var(--emsi-text);
    font-size: 15px;
    font-weight: 800;
}

/* ============================================================
   TABLES HTML PERSONNALISÉES (RENDU SAAS)
   ============================================================ */
.emsi-table-wrap {
    width: 100%;
    overflow-x: auto;
    border: 1px solid var(--emsi-border);
    border-radius: 13px;
    background: #fff;
}

.emsi-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}

.emsi-table thead th {
    text-align: left;
    padding: 11px 14px;
    background: var(--emsi-surface-alt);
    color: var(--emsi-muted);
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.055em;
    border-bottom: 1px solid var(--emsi-border);
}

.emsi-table tbody td {
    padding: 12px 14px;
    color: var(--emsi-text);
    border-bottom: 1px solid #edf2ef;
    vertical-align: middle;
}

.emsi-table tbody tr:last-child td {
    border-bottom: none;
}

.emsi-table tbody tr:hover {
    background: #f8fbf9;
}

.tbl-user {
    display: flex;
    align-items: center;
    gap: 10px;
}

.tbl-avatar {
    width: 31px;
    height: 31px;
    border-radius: 9px;
    background: var(--emsi-green-soft);
    color: var(--emsi-green-dark);
    font-size: 11px;
    font-weight: 800;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.tbl-avatar.admin { background: var(--emsi-orange-soft); color: #b5350b; }
.tbl-avatar.enseignant { background: var(--emsi-blue-soft); color: var(--emsi-blue); }

.tbl-name { font-weight: 700; color: var(--emsi-text); }
.tbl-muted { color: var(--emsi-muted); }

.badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 11.5px;
    font-weight: 700;
    white-space: nowrap;
}

.badge-green { background: var(--emsi-green-soft); color: var(--emsi-green-dark); border: 1px solid var(--emsi-green-border); }
.badge-orange { background: var(--emsi-orange-soft); color: #b5350b; border: 1px solid #f7c7b7; }
.badge-blue { background: var(--emsi-blue-soft); color: var(--emsi-blue); border: 1px solid #c5dcf3; }
.badge-amber { background: var(--emsi-amber-soft); color: var(--emsi-amber); border: 1px solid #f5d882; }
.badge-gray { background: #f1f4f2; color: #526359; border: 1px solid #dde4e0; }
.badge-red { background: #feeceb; color: #b42318; border: 1px solid #f5c2bf; }

.status-dot {
    width: 6.5px;
    height: 6.5px;
    border-radius: 999px;
    display: inline-block;
    background: currentColor;
}

/* Guide pipeline documents */
.pipeline-step {
    display: flex;
    gap: 12px;
    padding: 11px 12px;
    border-radius: 12px;
    background: var(--emsi-surface-alt);
    border: 1px solid var(--emsi-border);
    margin-bottom: 10px;
}

.pipeline-num {
    width: 26px;
    height: 26px;
    border-radius: 8px;
    background: var(--emsi-green);
    color: #fff;
    font-size: 12px;
    font-weight: 800;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.pipeline-num.muted { background: #6f8578; }

.pipeline-title { font-size: 13px; font-weight: 700; color: var(--emsi-text); }
.pipeline-desc { font-size: 12px; color: var(--emsi-muted); margin-top: 2px; line-height: 1.4; }

/* ============================================================
   BOUTONS, FORMULAIRES & CONTRÔLES STREAMLIT
   ============================================================ */
.stButton > button,
.stFormSubmitButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    min-height: 40px !important;
    border-color: var(--emsi-border-strong) !important;
    transition: all 0.16s ease !important;
}

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #007665 0%, #00584f 100%) !important;
    border-color: #00584f !important;
    color: #ffffff !important;
    box-shadow: 0 6px 16px rgba(0, 132, 61, 0.2) !important;
}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #007536 0%, #005527 100%) !important;
    transform: translateY(-1px);
}

[data-testid="stTextInputRootElement"],
[data-testid="stTextInput"] > div > div,
.stSelectbox [data-baseweb="select"] > div {
    border-radius: 10px !important;
    border: 1.5px solid #cbd7d0 !important;
    background: #f8fbf9 !important;
    transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
}

[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stTextInput"] > div > div:focus-within,
.stSelectbox [data-baseweb="select"] > div:focus-within {
    border-color: var(--emsi-green) !important;
    background: #ffffff !important;
    box-shadow: 0 0 0 3px rgba(0, 132, 61, 0.14) !important;
}

[data-testid="stTextInput"] input {
    background: transparent !important;
    border: none !important;
    color: var(--emsi-text) !important;
}

/* Suggestions d'accueil de hauteur identique */
[class*="st-key-surface_card_prompt_"] .stButton > button {
    min-height: 62px !important;
    font-size: 13px !important;
    line-height: 1.35 !important;
    text-align: left !important;
    background: var(--emsi-surface-alt) !important;
    border: 1px solid var(--emsi-border) !important;
    color: var(--emsi-text) !important;
}

[class*="st-key-surface_card_prompt_"] .stButton > button:hover {
    background: var(--emsi-green-soft) !important;
    border-color: var(--emsi-green-border) !important;
    color: var(--emsi-green-dark) !important;
}

[data-testid="stFileUploaderDropzone"] {
    border: 1.5px dashed var(--emsi-green-border) !important;
    background: var(--emsi-surface-alt) !important;
    border-radius: 14px !important;
    padding: 18px !important;
}

[data-testid="stExpander"] {
    background: var(--emsi-surface) !important;
    border: 1px solid var(--emsi-border) !important;
    border-radius: 14px !important;
    box-shadow: var(--emsi-shadow-xs) !important;
}

/* ============================================================
   PAGE DE CONNEXION (SPLIT SAAS)
   ============================================================ */
.st-key-login_split_wrapper {
    max-width: 1120px;
    margin: 5vh auto 0;
}

.login-hero-panel {
    background:
        radial-gradient(circle at 85% 15%, rgba(232, 78, 27, 0.22), transparent 36%),
        radial-gradient(circle at 15% 85%, rgba(72, 211, 132, 0.18), transparent 40%),
        linear-gradient(145deg, #07381f 0%, #00584f 52%, #007665 100%);
    border-radius: 24px;
    padding: 44px 40px;
    color: #ffffff;
    min-height: 540px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: var(--emsi-shadow-md);
    position: relative;
    overflow: hidden;
}

.login-hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.24);
    border-radius: 999px;
    padding: 5px 13px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 20px;
}

.login-hero-title {
    font-size: 33px;
    font-weight: 800;
    line-height: 1.18;
    letter-spacing: -0.03em;
    margin: 0 0 14px 0;
    color: #ffffff;
}

.login-hero-desc {
    font-size: 14.5px;
    line-height: 1.6;
    color: rgba(255, 255, 255, 0.85);
    margin: 0 0 28px 0;
}

.login-feature {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 14px;
}

.login-feature-icon {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.15);
    border: 1px solid rgba(255, 255, 255, 0.2);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.login-feature-title { font-size: 13.5px; font-weight: 700; color: #fff; }
.login-feature-sub { font-size: 12px; color: rgba(255, 255, 255, 0.76); margin-top: 2px; }

.login-hero-footer {
    border-top: 1px solid rgba(255, 255, 255, 0.18);
    padding-top: 16px;
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 11px;
    font-weight: 600;
    color: rgba(255, 255, 255, 0.82);
}

.st-key-login_card {
    background: var(--emsi-surface) !important;
    border: 1px solid var(--emsi-border) !important;
    border-radius: 24px !important;
    padding: 38px 34px !important;
    box-shadow: var(--emsi-shadow-md) !important;
    min-height: 540px;
    display: flex;
    flex-direction: column;
    justify-content: center;
}

.st-key-login_card [data-testid="stForm"] {
    border: none !important;
    padding: 0 !important;
}

.login-logo-wrap {
    text-align: center;
    margin-bottom: 14px;
}

.login-logo-wrap img {
    max-width: 195px;
    height: auto;
    object-fit: contain;
}

.login-sec-note {
    margin-top: 18px;
    padding: 10px 12px;
    border-radius: 10px;
    background: var(--emsi-surface-alt);
    border: 1px solid var(--emsi-border);
    text-align: center;
    color: var(--emsi-muted);
    font-size: 11.5px;
}

/* ============================================================
   ASSISTANT IA (WORKBENCH CONVERSATIONNEL)
   ============================================================ */
.st-key-chat_history_panel {
    background: var(--emsi-surface) !important;
    border: 1px solid var(--emsi-border) !important;
    border-radius: 18px !important;
    box-shadow: var(--emsi-shadow-xs) !important;
    max-height: calc(100vh - 150px);
    min-height: 70vh;
    overflow-y: auto;
    padding: 16px !important;
    position: sticky;
    top: 14px;
}

.history-title-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: 10px 2px 6px;
}

.history-heading {
    font-size: 11px;
    font-weight: 800;
    color: var(--emsi-muted);
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

.history-count {
    font-size: 11px;
    font-weight: 700;
    color: var(--emsi-green-dark);
    background: var(--emsi-green-soft);
    padding: 1px 7px;
    border-radius: 999px;
}

.st-key-chat_history_panel [class*="st-key-assistant_page_history_"] .stButton > button {
    background: transparent !important;
    border: 1px solid transparent !important;
    color: var(--emsi-text-soft) !important;
    min-height: 36px !important;
    text-align: left !important;
    justify-content: flex-start !important;
    font-weight: 500 !important;
    font-size: 12.8px !important;
    padding: 0 10px !important;
}

.st-key-chat_history_panel [class*="st-key-assistant_page_history_"] .stButton > button:hover {
    background: var(--emsi-bg) !important;
    color: var(--emsi-text) !important;
}

.st-key-chat_history_panel [class*="st-key-assistant_page_history_"] .stButton > button[kind="primary"] {
    background: var(--emsi-green-soft) !important;
    color: var(--emsi-green-dark) !important;
    border: 1px solid var(--emsi-green-border) !important;
    font-weight: 700 !important;
    box-shadow: none !important;
}

[data-testid="stPopover"] > button {
    min-width: 32px !important;
    width: 32px !important;
    min-height: 32px !important;
    height: 32px !important;
    padding: 0 !important;
    border: none !important;
    border-radius: 8px !important;
    background: transparent !important;
    box-shadow: none !important;
    font-size: 0 !important;
    justify-content: center !important;
}

[data-testid="stPopover"] > button:hover { background: var(--emsi-bg) !important; }
[data-testid="stPopover"] > button svg,
[data-testid="stPopover"] > button span[data-testid="stIconMaterial"],
[data-testid="stPopover"] > button > div { display: none !important; }
[data-testid="stPopover"] > button::after {
    content: "⋯";
    color: var(--emsi-muted);
    font-size: 20px;
    font-weight: 700;
    line-height: 1;
}

.chat-topbar {
    background: var(--emsi-surface);
    border: 1px solid var(--emsi-border);
    border-radius: 14px;
    padding: 11px 16px;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    box-shadow: var(--emsi-shadow-xs);
}

.chat-topbar-title {
    font-size: 14.5px;
    font-weight: 700;
    color: var(--emsi-text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.chat-welcome-card {
    background:
        radial-gradient(circle at 90% 10%, rgba(0, 132, 61, 0.09), transparent 38%),
        radial-gradient(circle at 8% 90%, rgba(232, 78, 27, 0.06), transparent 32%),
        var(--emsi-surface);
    border: 1px solid var(--emsi-border);
    border-radius: 22px;
    padding: 44px 32px 34px;
    text-align: center;
    box-shadow: var(--emsi-shadow-sm);
    margin-bottom: 18px;
}

.chat-welcome-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: var(--emsi-green-soft);
    color: var(--emsi-green-dark);
    border: 1px solid var(--emsi-green-border);
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    margin-bottom: 14px;
}

.chat-welcome-title {
    font-size: 30px;
    font-weight: 800;
    color: var(--emsi-text);
    letter-spacing: -0.03em;
    margin-bottom: 10px;
}

.chat-welcome-sub {
    color: var(--emsi-muted);
    font-size: 14.5px;
    max-width: 580px;
    margin: 0 auto;
    line-height: 1.55;
}

[data-testid="stChatMessage"] {
    background: var(--emsi-surface) !important;
    border: 1px solid var(--emsi-border) !important;
    border-radius: 16px !important;
    padding: 15px 18px !important;
    margin-bottom: 11px !important;
    box-shadow: var(--emsi-shadow-xs) !important;
}

[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background: var(--emsi-surface-alt) !important;
    border-color: var(--emsi-border) !important;
}

[data-testid="stChatInput"] {
    border-radius: 16px !important;
    border: 1.5px solid var(--emsi-border-strong) !important;
    box-shadow: var(--emsi-shadow-sm) !important;
}

.source-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 10px;
    padding-top: 10px;
    border-top: 1px solid #edf2ef;
}

.source-chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 999px;
    background: var(--emsi-green-soft);
    border: 1px solid var(--emsi-green-border);
    color: var(--emsi-green-dark) !important;
    text-decoration: none !important;
    font-size: 11.8px;
    font-weight: 600;
    transition: all 0.14s ease;
}

.source-chip:hover {
    background: #d7eddf;
    transform: translateY(-1px);
}

.prompt-cat {
    font-size: 10.5px;
    font-weight: 800;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--emsi-green-dark);
    margin-bottom: 6px;
}

/* ============================================================
   RESPONSIVE
   ============================================================ */
@media (max-width: 1100px) {
    .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}

@media (max-width: 860px) {
    [data-testid="stMainBlockContainer"] { padding: 0.8rem !important; }
    .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .nav-user-meta { display: none; }
    .login-hero-panel { min-height: auto; padding: 28px 24px; }
    .st-key-login_card { min-height: auto; padding: 26px 20px !important; }
    .st-key-chat_history_panel { position: static; min-height: auto; max-height: 360px; }
}

.login-hero-panel, .emsi-page-hero, .chat-welcome-card {
    background: radial-gradient(ellipse at 105% 120%, #008675, transparent 60%),
                linear-gradient(110deg, #10243f, #133957) !important;
    color: white;
    border: none;
    box-shadow: 0 12px 30px #12294512;
}
.emsi-page-hero, .chat-welcome-card { padding: 30px 36px; border-radius: 18px; }
.emsi-page-title, .chat-welcome-title, .login-hero-title { color: white !important; letter-spacing: -.035em; }
.emsi-page-subtitle, .chat-welcome-sub, .login-hero-desc { color: #deedf5 !important; }
.emsi-eyebrow, .chat-welcome-badge, .login-hero-badge {
    color: #a1f3dc !important;
    background: transparent !important;
    padding: 0;
    border: 0;
    letter-spacing: .12em;
    text-transform: uppercase;
    font-size: 11px;
}
.login-hero-panel { justify-content: center; }
.login-hero-title { font-size: clamp(32px, 3.3vw, 52px) !important; }
.login-feature-icon { background: #ffffff19; border-radius: 12px; }
.st-key-login_card, .st-key-chat_history_panel, .kpi-card, [class*="st-key-surface_card_"] {
    border-radius: 16px !important;
    box-shadow: 0 6px 22px #12294509 !important;
}
.emsi-table th { color: #425b74; background: #f1f5fa; letter-spacing:.045em; }
.emsi-table tbody tr:hover { background: #effaf7; }
[data-testid="stChatMessage"] { background: white; border: 1px solid #dde6ee; padding: 20px; border-radius: 16px; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background: #e6f6f2; border-color:#d1ebe5; }
.stApp button:focus-visible { outline: 3px solid #159b89; outline-offset: 3px; }
@media (max-width: 760px) {
    .emsi-page-hero, .chat-welcome-card { padding: 22px; }
    .login-feature { display: none; }
    .st-key-login_split_wrapper [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
}
</style>
"""


def inject_styles() -> None:
    """Injecte la feuille de style EMSI professionnelle."""
    st.markdown(EMSI_CSS, unsafe_allow_html=True)
