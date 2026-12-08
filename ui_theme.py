"""
Presentation layer for the DataLink app.

Everything in this module is look and feel only: colour tokens, the CSS that
dresses Streamlit's own widgets, and a few small helpers that build the HTML
blocks (page headers, step cards, tables, message panels).  No number on the
screen is computed here; the coders, the channel and the receiver stay in their
own modules.

Two themes live side by side:

    light   clean paper look for showing the project to a professor
    dark    dark dashboard look

Switching themes only swaps the CSS custom properties on the page, so the app
never restarts and no state is lost.
"""

import html as _html

from ui_fonts import FONTS_CSS

LIGHT = "Light"
DARK = "Dark"

TOKENS = {
    LIGHT: {
        "bg": "#f3f5f9",
        "bg-image": "radial-gradient(1100px 520px at 50% -12%, #e6ecfb 0%, rgba(230,236,251,0) 62%)",
        "surface": "#ffffff",
        "surface-alt": "#f7f9fc",
        "surface-sunk": "#eef2f8",
        "border": "#e3e7ef",
        "border-strong": "#ccd4e1",
        "text": "#0e1729",
        "text-soft": "#36435a",
        "muted": "#68748a",
        "accent": "#2450c8",
        "accent-hover": "#1b3ea3",
        "accent-soft": "#e9efff",
        "accent-line": "#c3d2fb",
        "on-accent": "#ffffff",
        "ok": "#0d7350",
        "ok-soft": "#e7f6ef",
        "ok-line": "#b6e3ce",
        "bad": "#a92518",
        "bad-soft": "#fdeceb",
        "bad-line": "#f5c4bf",
        "warn": "#8a5300",
        "warn-soft": "#fdf2e2",
        "warn-line": "#f0d5a8",
        "info": "#1f45b0",
        "info-soft": "#e9efff",
        "info-line": "#c3d2fb",
        "shadow": "0 1px 2px rgba(14,23,41,.05), 0 14px 34px -22px rgba(14,23,41,.35)",
        "shadow-lift": "0 1px 2px rgba(14,23,41,.06), 0 22px 44px -26px rgba(14,23,41,.45)",
        "radius": "16px",
        "radius-sm": "10px",
        "tabbar": "#e9edf5",
        "tab-active": "#ffffff",
        "code-bg": "#f6f8fc",
        "font-ui": "'Inter', 'Segoe UI', system-ui, sans-serif",
        "font-display": "'Newsreader', 'Iowan Old Style', Georgia, serif",
        "font-mono": "'Cascadia Mono', 'SFMono-Regular', Consolas, 'IBM Plex Sans Arabic', monospace",
        "metric-font": "'Newsreader', Georgia, serif",
        "grid": "none",
        "display-weight": "500",
        "display-track": "-0.015em",
        "chip-bg": "#eef2f8",
        "strip": "linear-gradient(90deg, #2450c8 0 6px, transparent 6px 10px, #2450c8 10px 14px, transparent 14px 18px, #b9c8ee 18px 24px, transparent 24px 28px, #2450c8 28px 30px, transparent 30px 36px)",
    },
    DARK: {
        "bg": "#070b14",
        "bg-image": ("radial-gradient(900px 460px at 12% -8%, rgba(70,110,220,.20) 0%, rgba(7,11,20,0) 60%),"
                     "radial-gradient(760px 420px at 88% 0%, rgba(34,211,238,.12) 0%, rgba(7,11,20,0) 58%)"),
        "surface": "#0e1727",
        "surface-alt": "#121c2e",
        "surface-sunk": "#0a1120",
        "border": "#1d2a41",
        "border-strong": "#2a3b57",
        "text": "#e8eefa",
        "text-soft": "#c2cee2",
        "muted": "#8b9cb6",
        "accent": "#5d8dff",
        "accent-hover": "#7ba2ff",
        "accent-soft": "rgba(93,141,255,.14)",
        "accent-line": "rgba(93,141,255,.38)",
        "on-accent": "#04101f",
        "ok": "#3ddc9a",
        "ok-soft": "#122c26",
        "ok-line": "rgba(61,220,154,.34)",
        "bad": "#ff8073",
        "bad-soft": "#2c1a1e",
        "bad-line": "rgba(255,128,115,.34)",
        "warn": "#ffc46b",
        "warn-soft": "#2b2317",
        "warn-line": "rgba(255,196,107,.32)",
        "info": "#8fb3ff",
        "info-soft": "#141f36",
        "info-line": "rgba(93,141,255,.34)",
        "shadow": "0 1px 0 rgba(255,255,255,.03) inset, 0 18px 40px -26px rgba(0,0,0,.9)",
        "shadow-lift": "0 1px 0 rgba(255,255,255,.05) inset, 0 26px 50px -28px rgba(0,0,0,.95)",
        "radius": "14px",
        "radius-sm": "9px",
        "tabbar": "#0b1322",
        "tab-active": "#182742",
        "code-bg": "#080f1c",
        "font-ui": "'Inter', 'Segoe UI', system-ui, sans-serif",
        "font-display": "'Space Grotesk', 'Inter', system-ui, sans-serif",
        "font-mono": "'Cascadia Mono', 'SFMono-Regular', Consolas, 'IBM Plex Sans Arabic', monospace",
        "metric-font": "'Cascadia Mono', 'SFMono-Regular', Consolas, monospace",
        "grid": "radial-gradient(circle at 1px 1px, rgba(120,160,255,.10) 1px, transparent 0)",
        "display-weight": "600",
        "display-track": "-0.02em",
        "chip-bg": "#16233a",
        "strip": "linear-gradient(90deg, #5d8dff 0 6px, transparent 6px 10px, #22d3ee 10px 14px, transparent 14px 18px, #2a3b57 18px 24px, transparent 24px 28px, #5d8dff 28px 30px, transparent 30px 36px)",
    },
}

# Colours handed to matplotlib so the charts belong to the same theme.
CHART = {
    LIGHT: {
        "figure": "#ffffff",
        "axes": "#ffffff",
        "text": "#0e1729",
        "muted": "#68748a",
        "grid": "#e3e7ef",
        "series": ["#9fb0d0", "#2450c8", "#0d9488"],
        "dash": ["#0d9488", "#6d5ae0", "#b06f10", "#0d7350", "#a92518"],
    },
    DARK: {
        "figure": "#0e1727",
        "axes": "#0e1727",
        "text": "#e8eefa",
        "muted": "#8b9cb6",
        "grid": "#1d2a41",
        "series": ["#43597f", "#5d8dff", "#22d3ee"],
        "dash": ["#22d3ee", "#8b7cf6", "#ffc46b", "#3ddc9a", "#ff8073"],
    },
}


def _root_vars(theme):
    tokens = TOKENS[theme]
    lines = ["  --dl-%s: %s;" % (key, value) for key, value in tokens.items()]
    # Streamlit's own widgets read these four, so the native controls follow
    # the theme instead of keeping the colours from the start-up config.
    lines += [
        "  --primary-color: %s;" % tokens["accent"],
        "  --background-color: %s;" % tokens["bg"],
        "  --secondary-background-color: %s;" % tokens["surface-alt"],
        "  --text-color: %s;" % tokens["text"],
        "  --font: %s;" % tokens["font-ui"],
    ]
    root = ":root, .stApp {\n" + "\n".join(lines) + "\n}"
    # Some native widgets (the slider, focus rings) paint from the theme
    # variables Streamlit sets deeper in the tree, so repeat the accent there.
    root += ("\n.stApp, .stApp * { --primary-color: %s !important;"
             " --background-color: %s !important;"
             " --text-color: %s !important; }"
             % (tokens["accent"], tokens["bg"], tokens["text"]))
    return root


BASE_CSS = """
/* ---------- page frame ---------- */
.stApp {
  background-color: var(--dl-bg);
  background-image: var(--dl-grid), var(--dl-bg-image);
  background-size: 24px 24px, cover, cover;
  background-repeat: repeat, no-repeat, no-repeat;
  background-attachment: fixed;
}
[data-testid="stAppViewContainer"] { background: transparent !important; }
#stHeader, [data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
[data-testid="stStatusWidget"], [data-testid="stDecoration"], footer {
  display: none !important;
}

[data-testid="stMainBlockContainer"] {
  max-width: 1160px; margin: 0 auto; padding: 22px 30px 90px;
}
[data-testid="stAppViewContainer"] > section { overflow-x: hidden; }
.block-container { padding-top: 0; }

html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input,
.stApp textarea, .stApp button, .stApp select, .stApp h1, .stApp h2,
.stApp h3, .stApp h4, [data-testid="stMarkdownContainer"] {
  font-family: var(--dl-font-ui);
  color: var(--dl-text);
}
.stApp { -webkit-font-smoothing: antialiased; }
[data-testid="stMarkdownContainer"] p { font-size: 0.95rem; line-height: 1.62; color: var(--dl-text-soft); }
[data-testid="stMarkdownContainer"] strong { color: var(--dl-text); font-weight: 600; }
[data-testid="stMarkdownContainer"] a { color: var(--dl-accent); }

/* ---------- top bar ---------- */
.st-key-dl_topbar { margin-bottom: 4px; }
.st-key-dl_topbar [data-testid="stHorizontalBlock"] { align-items: center; }
.dl-brand { display: flex; align-items: center; gap: 14px; padding: 6px 0 14px; }
.dl-mark {
  width: 42px; height: 42px; border-radius: 12px; flex: 0 0 42px;
  background: var(--dl-accent); color: var(--dl-on-accent);
  display: flex; align-items: center; justify-content: center;
  font-family: var(--dl-font-mono); font-size: 15px; font-weight: 700; letter-spacing: .02em;
  box-shadow: 0 8px 18px -10px var(--dl-accent);
}
.dl-brand-name {
  font-family: var(--dl-font-display); font-weight: var(--dl-display-weight);
  font-size: 1.32rem; letter-spacing: var(--dl-display-track); line-height: 1.15;
  color: var(--dl-text);
}
.dl-brand-sub { font-size: .8rem; color: var(--dl-muted); letter-spacing: .01em; margin-top: 2px; }

/* ---------- theme switch (st.pills) ---------- */
.st-key-dl_theme_switch [data-testid="stWidgetLabel"] { display: none; }
.st-key-dl_theme_switch [role="radiogroup"], .st-key-dl_theme_switch div[data-baseweb="button-group"] {
  display: flex; gap: 4px; padding: 4px; border-radius: 999px;
  background: var(--dl-tabbar); border: 1px solid var(--dl-border);
  width: fit-content; margin-left: auto;
}
.st-key-dl_theme_switch button {
  border-radius: 999px !important; border: 0 !important;
  background: transparent !important; color: var(--dl-muted) !important;
  font-size: .82rem !important; font-weight: 600 !important;
  padding: 6px 16px !important; min-height: 0 !important; box-shadow: none !important;
  transition: background .15s ease, color .15s ease;
}
.st-key-dl_theme_switch button:hover { color: var(--dl-text) !important; }
.st-key-dl_theme_switch button[aria-checked="true"], .st-key-dl_theme_switch button[aria-pressed="true"] {
  background: var(--dl-tab-active) !important; color: var(--dl-text) !important;
  box-shadow: var(--dl-shadow) !important;
}

/* ---------- tabs ---------- */
[data-testid="stTabs"] { margin-top: 4px; }
[data-testid="stTabs"] > div { border-bottom: 0 !important; }
[data-testid="stTabs"] [role="tablist"] {
  gap: 3px; background: var(--dl-tabbar); border: 1px solid var(--dl-border);
  border-radius: 999px; padding: 5px; margin-bottom: 24px;
  width: fit-content; max-width: 100%; overflow-x: auto; scrollbar-width: none;
}
[data-testid="stTabs"] [role="tablist"]::-webkit-scrollbar { display: none; }
[data-testid="stTab"] {
  border-radius: 999px !important; padding: 8px 15px !important;
  background: transparent !important; border: 0 !important;
  color: var(--dl-muted) !important; cursor: pointer; white-space: nowrap;
  transition: background .15s ease, color .15s ease, box-shadow .15s ease;
}
[data-testid="stTab"] p {
  font-size: .87rem !important; font-weight: 600 !important;
  color: inherit !important; margin: 0 !important; line-height: 1.2 !important;
}
[data-testid="stTab"]:hover { background: var(--dl-accent-soft) !important; color: var(--dl-text) !important; }
[data-testid="stTab"][aria-selected="true"] {
  background: var(--dl-tab-active) !important; color: var(--dl-text) !important;
  box-shadow: var(--dl-shadow);
}
.react-aria-SelectionIndicator { display: none !important; }
[data-testid="stTabPanel"] { padding-top: 0; }

/* ---------- slim action bars ---------- */
[class*="st-key-action-"] { padding: 0 0 6px; }

/* ---------- headings inside tabs ---------- */
[data-testid="stHeading"] h1, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3,
.stApp h1, .stApp h2, .stApp h3 {
  font-family: var(--dl-font-display); font-weight: var(--dl-display-weight);
  letter-spacing: var(--dl-display-track); color: var(--dl-text);
}
[data-testid="stHeading"] h2, .stApp h2 { font-size: 1.5rem; margin: 6px 0 2px; }
[data-testid="stHeading"] h3, .stApp h3 { font-size: 1.12rem; margin: 18px 0 6px; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
  color: var(--dl-muted); font-size: .82rem; line-height: 1.55;
}

/* ---------- cards ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--dl-surface); border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius); padding: 20px 22px; box-shadow: var(--dl-shadow);
}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] {
  box-shadow: none; background: var(--dl-surface-alt);
}

/* ---------- metrics ---------- */
[data-testid="stMetric"] {
  background: var(--dl-surface); border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius); padding: 16px 18px 14px;
  box-shadow: var(--dl-shadow); height: 100%;
}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {
  color: var(--dl-muted) !important; font-size: .74rem !important;
  font-weight: 600 !important; letter-spacing: .07em; text-transform: uppercase;
}
[data-testid="stMetricValue"] p, [data-testid="stMetricValue"] div {
  font-family: var(--dl-metric-font) !important; font-weight: var(--dl-display-weight) !important;
  color: var(--dl-text) !important; font-size: 1.42rem !important;
  letter-spacing: var(--dl-display-track); line-height: 1.3 !important; padding-top: 4px;
}
[data-testid="stMetricDelta"] svg, [data-testid="stMetricDeltaIcon-Up"],
[data-testid="stMetricDeltaIcon-Down"] { display: none !important; }
[data-testid="stMetricDelta"] { font-size: .8rem !important; font-weight: 600 !important; }
[data-testid="stMetricDelta"] div { font-size: .8rem !important; }
[data-testid="stMetric"] [data-testid="stMetricDeltaIcon-Up"] svg,
[data-testid="stMetric"] [data-testid="stMetricDeltaIcon-Down"] svg { display: none; }

/* ---------- buttons ---------- */
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primaryFormSubmit"], [data-testid="stBaseButton-secondaryFormSubmit"],
[data-testid="stDownloadButton"] button {
  border-radius: var(--dl-radius-sm) !important; font-weight: 600 !important;
  font-size: .88rem !important; padding: 9px 20px !important; min-height: 0 !important;
  box-shadow: none !important; transition: background .15s ease, border-color .15s ease, transform .1s ease;
}
[data-testid="stBaseButton-primary"] {
  background: var(--dl-accent) !important; border: 1px solid var(--dl-accent) !important;
  color: var(--dl-on-accent) !important;
}
[data-testid="stBaseButton-primary"]:hover { background: var(--dl-accent-hover) !important; border-color: var(--dl-accent-hover) !important; }
[data-testid="stBaseButton-primary"] p { color: var(--dl-on-accent) !important; font-weight: 600 !important; }
[data-testid="stBaseButton-secondary"], [data-testid="stDownloadButton"] button {
  background: var(--dl-surface) !important; border: 1px solid var(--dl-border-strong) !important;
  color: var(--dl-text) !important;
}
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stDownloadButton"] button:hover {
  border-color: var(--dl-accent) !important; color: var(--dl-accent) !important;
}
[data-testid="stBaseButton-secondary"] p, [data-testid="stDownloadButton"] button p { font-weight: 600 !important; color: inherit !important; }

/* ---------- inputs ---------- */
[data-testid="stTextArea"] textarea, [data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input, [data-baseweb="select"] > div {
  background: var(--dl-surface-alt) !important; color: var(--dl-text) !important;
  border: 1px solid var(--dl-border-strong) !important;
  border-radius: var(--dl-radius-sm) !important; font-size: .92rem !important;
}
[data-testid="stTextArea"] textarea:focus, [data-testid="stNumberInput"] input:focus {
  border-color: var(--dl-accent) !important; box-shadow: 0 0 0 3px var(--dl-accent-soft) !important;
}
[data-testid="stTextArea"] label p, [data-testid="stTextInput"] label p,
[data-testid="stNumberInput"] label p, [data-testid="stFileUploader"] label p,
[data-testid="stSlider"] label p, [data-testid="stWidgetLabel"] p {
  color: var(--dl-text-soft) !important; font-size: .84rem !important; font-weight: 600 !important;
}
[data-testid="stNumberInput"] button {
  background: var(--dl-surface-sunk) !important; border-color: var(--dl-border) !important;
  color: var(--dl-text-soft) !important;
}
[data-testid="stFileUploaderDropzone"] {
  background: var(--dl-surface-alt) !important; border: 1px dashed var(--dl-border-strong) !important;
  border-radius: var(--dl-radius-sm) !important; padding: 14px 18px !important;
}
[data-testid="stFileUploaderDropzone"] span, [data-testid="stFileUploaderDropzone"] small,
[data-testid="stFileUploaderDropzone"] div { color: var(--dl-muted) !important; font-size: .82rem !important; }
[data-testid="stFileUploaderDropzone"] button {
  background: var(--dl-surface) !important; border: 1px solid var(--dl-border-strong) !important;
  color: var(--dl-text) !important; border-radius: var(--dl-radius-sm) !important;
}
[data-testid="stSlider"] [role="group"] > div > div:first-child {
  background: var(--dl-accent) !important;
}
[data-testid="stSlider"] [role="group"] > div > div[style*="left"] {
  background: var(--dl-accent) !important;
}
[data-testid="stSlider"] [role="group"] > div > div[style*="left"] * { color: var(--dl-text) !important; }
[data-testid="stNumberInput"] { max-width: 240px; }
[data-testid="stSlider"] [data-testid="stTickBarMin"], [data-testid="stSlider"] [data-testid="stTickBarMax"] {
  color: var(--dl-muted) !important; font-size: .75rem !important;
}
[data-testid="stSliderThumbValue"] { color: var(--dl-text) !important; font-weight: 600 !important; }
[data-testid="stTooltipContent"] { background: var(--dl-surface) !important; color: var(--dl-text) !important; }
.stApp [data-baseweb="tooltip"] { background: var(--dl-surface-sunk) !important; color: var(--dl-text) !important; }

/* ---------- alerts ---------- */
[data-testid="stAlert"] {
  border-radius: var(--dl-radius-sm) !important; border: 1px solid var(--dl-border) !important;
  padding: 12px 16px !important; background: var(--dl-surface-alt) !important;
}
[data-testid="stAlert"] p { font-size: .88rem !important; line-height: 1.55 !important; }
[data-testid="stAlertContentSuccess"] { color: var(--dl-ok) !important; }
[data-testid="stAlertContentSuccess"] p { color: var(--dl-ok) !important; }
[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {
  background: var(--dl-ok-soft) !important; border-color: var(--dl-ok-line) !important;
}
[data-testid="stAlertContentError"] { color: var(--dl-bad) !important; }
[data-testid="stAlertContentError"] p { color: var(--dl-bad) !important; }
[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) {
  background: var(--dl-bad-soft) !important; border-color: var(--dl-bad-line) !important;
}
[data-testid="stAlertContentWarning"] p { color: var(--dl-warn) !important; }
[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) {
  background: var(--dl-warn-soft) !important; border-color: var(--dl-warn-line) !important;
}
[data-testid="stAlertContentInfo"] p { color: var(--dl-info) !important; }
[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) {
  background: var(--dl-info-soft) !important; border-color: var(--dl-info-line) !important;
}
[data-testid="stAlert"] svg { fill: currentColor; }

/* ---------- figures ---------- */
[data-testid="stPyplot"], [data-testid="stImage"] {
  background: var(--dl-surface); border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius); padding: 12px 14px; box-shadow: var(--dl-shadow);
  margin: 2px 0 6px;
}

/* ---------- expander ---------- */
[data-testid="stExpander"] {
  border: 1px solid var(--dl-border) !important; border-radius: var(--dl-radius-sm) !important;
  background: var(--dl-surface-alt) !important; overflow: hidden;
}
[data-testid="stExpander"] summary { padding: 10px 16px !important; }
[data-testid="stExpander"] summary p { font-size: .86rem !important; font-weight: 600 !important; color: var(--dl-text-soft) !important; }
[data-testid="stExpander"] [data-testid="stExpanderDetails"] { padding: 0 16px 12px !important; }
[data-testid="stExpander"] [data-testid="stJson"] { background: transparent !important; }
[data-testid="stJson"] { background: var(--dl-code-bg) !important; border-radius: var(--dl-radius-sm) !important; }
[data-testid="stJson"] * { font-family: var(--dl-font-mono) !important; font-size: .8rem !important; }

/* ---------- code ---------- */
[data-testid="stCode"], [data-testid="stCode"] pre {
  background: var(--dl-code-bg) !important; border: 1px solid var(--dl-border) !important;
  border-radius: var(--dl-radius-sm) !important;
}
[data-testid="stCode"] code, [data-testid="stCode"] pre {
  font-family: var(--dl-font-mono) !important; font-size: .88rem !important;
  color: var(--dl-text) !important; unicode-bidi: plaintext;
}
[data-testid="stCode"] button { color: var(--dl-muted) !important; }

/* ---------- my own blocks ---------- */
.dl-eyebrow {
  font-size: .72rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase;
  color: var(--dl-accent); margin-bottom: 10px;
}
.dl-hero {
  background: var(--dl-surface); border: 1px solid var(--dl-border);
  border-radius: calc(var(--dl-radius) + 6px); padding: 34px 38px 30px;
  box-shadow: var(--dl-shadow-lift); position: relative; overflow: hidden; margin-bottom: 20px;
}
.dl-hero::after {
  content: ""; position: absolute; left: 0; right: 0; top: 0; height: 3px;
  background: linear-gradient(90deg, var(--dl-accent) 0%, var(--dl-accent-line) 40%, transparent 88%);
}
.dl-hero h1 {
  font-family: var(--dl-font-display); font-weight: var(--dl-display-weight);
  font-size: 2.9rem; line-height: 1.05; letter-spacing: var(--dl-display-track);
  margin: 0 0 12px; color: var(--dl-text);
}
.dl-hero p { font-size: 1.02rem !important; line-height: 1.6 !important; color: var(--dl-text-soft) !important; max-width: 62ch; margin: 0; }
.dl-hero .dl-hero-meta {
  display: flex; flex-wrap: wrap; gap: 8px; margin-top: 20px;
}
.dl-chip {
  font-size: .76rem; font-weight: 600; color: var(--dl-text-soft);
  background: var(--dl-chip-bg); border: 1px solid var(--dl-border);
  border-radius: 999px; padding: 4px 12px;
}
.dl-bitstrip {
  height: 14px; margin-top: 24px; border-radius: 3px; opacity: .38;
  background: var(--dl-strip); background-repeat: repeat-x; background-size: 36px 14px;
  -webkit-mask-image: linear-gradient(90deg, #000 0%, #000 62%, transparent 100%);
  mask-image: linear-gradient(90deg, #000 0%, #000 62%, transparent 100%);
}

.dl-section {
  display: flex; align-items: baseline; gap: 12px;
  margin: 30px 0 14px; padding-bottom: 10px; border-bottom: 1px solid var(--dl-border);
}
.dl-section h2 {
  font-family: var(--dl-font-display); font-weight: var(--dl-display-weight);
  font-size: 1.32rem; letter-spacing: var(--dl-display-track); margin: 0; color: var(--dl-text);
}
.dl-section .dl-section-note { font-size: .8rem; color: var(--dl-muted); }

.dl-steps { display: flex; flex-direction: column; gap: 10px; }
.dl-step {
  display: flex; gap: 16px; align-items: flex-start;
  background: var(--dl-surface); border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius); padding: 16px 20px; box-shadow: var(--dl-shadow);
  transition: border-color .15s ease, transform .15s ease;
}
.dl-step:hover { border-color: var(--dl-accent-line); }
.dl-step-n {
  flex: 0 0 30px; width: 30px; height: 30px; border-radius: 9px;
  background: var(--dl-accent-soft); color: var(--dl-accent);
  border: 1px solid var(--dl-accent-line);
  display: flex; align-items: center; justify-content: center;
  font-family: var(--dl-font-mono); font-size: .82rem; font-weight: 700;
}
.dl-step-t { font-weight: 600; font-size: .95rem; color: var(--dl-text); margin-bottom: 3px; }
.dl-step-b { font-size: .89rem; line-height: 1.58; color: var(--dl-text-soft); }

.dl-notes { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.dl-note {
  background: var(--dl-surface-alt); border: 1px solid var(--dl-border);
  border-left: 3px solid var(--dl-accent); border-radius: var(--dl-radius-sm);
  padding: 16px 18px;
}
.dl-note-t { font-weight: 600; font-size: .93rem; color: var(--dl-text); margin-bottom: 6px; }
.dl-note-b { font-size: .87rem; line-height: 1.6; color: var(--dl-text-soft); }
.dl-note code, .dl-step code, .dl-hero code {
  font-family: var(--dl-font-mono); font-size: .84em; background: var(--dl-chip-bg);
  border-radius: 4px; padding: 1px 5px; color: var(--dl-text);
}

.dl-pagehead { margin: 4px 0 20px; }
.dl-pagehead h2 {
  font-family: var(--dl-font-display); font-weight: var(--dl-display-weight);
  font-size: 1.72rem; letter-spacing: var(--dl-display-track); margin: 0 0 6px; color: var(--dl-text);
}
.dl-pagehead p { font-size: .95rem; line-height: 1.6; color: var(--dl-text-soft); margin: 0; max-width: 70ch; }

.dl-panel {
  background: var(--dl-code-bg); border: 1px solid var(--dl-border);
  border-radius: var(--dl-radius-sm); padding: 14px 16px;
  font-family: var(--dl-font-mono); font-size: .9rem; line-height: 1.65;
  color: var(--dl-text); white-space: pre-wrap; word-break: break-word;
  unicode-bidi: plaintext; text-align: start; min-height: 58px;
}
.dl-panel-ok { border-color: var(--dl-ok-line); background: var(--dl-ok-soft); }
.dl-panel-bad { border-color: var(--dl-bad-line); background: var(--dl-bad-soft); }
.dl-panel-label {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  font-size: .72rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase;
  color: var(--dl-muted); margin-bottom: 7px;
}
.dl-tag {
  font-size: .68rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  border-radius: 999px; padding: 2px 9px; border: 1px solid transparent;
}
.dl-tag-ok { color: var(--dl-ok); background: var(--dl-ok-soft); border-color: var(--dl-ok-line); }
.dl-tag-bad { color: var(--dl-bad); background: var(--dl-bad-soft); border-color: var(--dl-bad-line); }
.dl-tag-plain { color: var(--dl-muted); background: var(--dl-chip-bg); border-color: var(--dl-border); }

.dl-tablewrap {
  border: 1px solid var(--dl-border); border-radius: var(--dl-radius-sm);
  overflow: auto; background: var(--dl-surface); box-shadow: var(--dl-shadow);
  margin: 2px 0 4px; max-height: 470px;
  scrollbar-width: thin; scrollbar-color: var(--dl-border-strong) transparent;
}
.dl-tablewrap::-webkit-scrollbar { width: 10px; height: 10px; }
.dl-tablewrap::-webkit-scrollbar-track { background: transparent; }
.dl-tablewrap::-webkit-scrollbar-thumb {
  background: var(--dl-border-strong); border-radius: 8px;
  border: 2px solid var(--dl-surface);
}
[data-testid="stCaptionContainer"] { margin-top: 8px !important; display: block; }
.dl-table { width: 100%; border-collapse: collapse; font-size: .85rem; }
.dl-table thead th {
  position: sticky; top: 0; z-index: 1;
  background: var(--dl-surface-alt); color: var(--dl-muted);
  font-size: .7rem; font-weight: 700; letter-spacing: .07em; text-transform: uppercase;
  text-align: left; padding: 10px 11px; border-bottom: 1px solid var(--dl-border);
  white-space: normal; line-height: 1.25;
}
.dl-table tbody td {
  padding: 8px 11px; border-bottom: 1px solid var(--dl-border);
  color: var(--dl-text-soft); white-space: nowrap; font-size: .82rem;
}
.dl-table tbody tr:last-child td { border-bottom: 0; }
.dl-table tbody tr:hover td { background: var(--dl-accent-soft); }
.dl-table td.num { text-align: right; font-family: var(--dl-font-mono); font-size: .82rem; color: var(--dl-text); }
.dl-table th.num { text-align: right; }
.dl-table td.rtl { unicode-bidi: plaintext; }
.dl-tablefoot { margin-top: 8px; }
"""

DASH_CSS = """
/* ---------- Home: the analytics dashboard ---------- */
.dl-dash {
  background: var(--dl-surface); border: 1px solid var(--dl-border);
  border-radius: calc(var(--dl-radius) + 6px); box-shadow: var(--dl-shadow-lift);
  overflow: hidden; margin: 2px 0 20px;
}
.dl-dash-band {
  display: flex; align-items: center; justify-content: space-between; gap: 18px;
  padding: 13px 18px; background: var(--dl-surface-alt);
  border-bottom: 1px solid var(--dl-border);
}
.dl-dash-band .dl-dash-title {
  font-family: var(--dl-font-display); font-weight: var(--dl-display-weight);
  font-size: .96rem; letter-spacing: .14em; text-transform: uppercase;
  color: var(--dl-text); margin: 0;
}
.dl-dash-band .dl-dash-sub {
  font-size: .73rem; color: var(--dl-muted); margin: 4px 0 0;
  line-height: 1.5; max-width: 66ch;
}
.dl-dash-chips { display: flex; gap: 6px; flex-wrap: nowrap; justify-content: flex-end; flex: 0 0 auto; }
.dl-dash-chip {
  display: inline-flex; align-items: center; gap: 6px; font-size: .64rem;
  font-weight: 700; letter-spacing: .09em; text-transform: uppercase;
  color: var(--dl-muted); background: var(--dl-chip-bg);
  border: 1px solid var(--dl-border); border-radius: 7px;
  padding: 5px 9px; white-space: nowrap;
}
.dl-dash-chip.live { color: var(--dl-ok); border-color: var(--dl-ok-line); background: var(--dl-ok-soft); }
.dl-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--dl-ok);
  box-shadow: 0 0 7px var(--dl-ok); }
.dl-dash-body { display: grid; grid-template-columns: 50px 1fr; }
.dl-rail {
  background: var(--dl-surface-sunk); border-right: 1px solid var(--dl-border);
  display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 12px 0;
}
.dl-rail-btn { width: 30px; height: 30px; border-radius: 8px; display: grid;
  place-items: center; opacity: .5; }
.dl-rail-btn.on { opacity: 1; background: var(--dl-accent-soft);
  box-shadow: inset 0 0 0 1px var(--dl-accent-line); }
.dl-rail-gap { flex: 1; }
.dl-dash-main { padding: 11px; display: grid; gap: 10px; min-width: 0; }
.dl-kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.dl-kpi {
  border: 1px solid var(--dl-border); border-radius: var(--dl-radius-sm);
  background: var(--dl-surface-alt); padding: 9px 11px 8px; min-width: 0;
}
.dl-kpi-top { display: flex; align-items: center; gap: 6px; }
.dl-kpi-ico { width: 18px; height: 18px; border-radius: 5px; display: grid;
  place-items: center; background: var(--dl-accent-soft);
  border: 1px solid var(--dl-accent-line); }
.dl-kpi-label { font-size: .59rem; font-weight: 700; letter-spacing: .12em;
  text-transform: uppercase; color: var(--dl-muted); }
.dl-kpi-row { display: flex; align-items: center; justify-content: space-between;
  gap: 6px; margin-top: 3px; }
.dl-kpi-value {
  font-family: var(--dl-metric-font); font-size: 1.3rem;
  font-weight: var(--dl-display-weight); letter-spacing: var(--dl-display-track);
  color: var(--dl-text); line-height: 1.1; white-space: nowrap;
}
.dl-kpi-unit { font-family: var(--dl-font-ui); font-size: .64rem;
  color: var(--dl-muted); margin-left: 3px; letter-spacing: 0; }
.dl-spark { width: 90px; height: 27px; object-fit: contain; flex: 0 0 90px; }
.dl-kpi-foot { font-size: .61rem; color: var(--dl-muted); margin-top: 4px;
  line-height: 1.45; }
.dl-kpi-foot b { color: var(--dl-text-soft); font-weight: 600; }
.dl-dash-row { display: grid; grid-template-columns: 2fr 1fr 1fr; gap: 10px; }
.dl-dash-row3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; }
.dl-dp {
  border: 1px solid var(--dl-border); border-radius: var(--dl-radius-sm);
  background: var(--dl-surface-alt); padding: 9px 11px 8px;
  display: flex; flex-direction: column; min-width: 0;
}
.dl-dp-head { display: flex; align-items: flex-start; justify-content: space-between;
  gap: 8px; margin-bottom: 3px; }
.dl-dp-title { font-size: .59rem; font-weight: 700; letter-spacing: .12em;
  text-transform: uppercase; color: var(--dl-muted); }
.dl-dp-sub { font-size: .6rem; color: var(--dl-muted); opacity: .78;
  margin-top: 2px; line-height: 1.35; }
.dl-legend { display: flex; gap: 8px; flex-wrap: wrap; }
.dl-lg { display: inline-flex; align-items: center; gap: 4px; font-size: .6rem;
  color: var(--dl-muted); white-space: nowrap; }
.dl-lg i { width: 6px; height: 6px; border-radius: 50%; display: inline-block; }
.dl-plot { display: flex; align-items: center; justify-content: center; }
.dl-shot { width: 100%; height: 100%; background-repeat: no-repeat;
  background-position: center; background-size: contain; }
.dl-shot.phone { display: none; }
.dl-plot img { width: 100%; height: 100%; object-fit: contain; }
.dl-plot-lg { flex: 1 1 auto; min-height: 132px; }
.dl-plot-sm { height: 106px; }
.dl-donut-legend { display: flex; justify-content: space-between; gap: 6px;
  border-top: 1px solid var(--dl-border); padding-top: 5px; margin-top: 4px; }
.dl-dl { display: flex; flex-direction: column; gap: 1px; font-size: .59rem;
  color: var(--dl-muted); }
.dl-dl b { font-weight: 600; display: flex; align-items: center; gap: 4px; }
.dl-dl b i { width: 6px; height: 6px; border-radius: 50%; display: inline-block; }
.dl-dl span { font-family: var(--dl-font-mono); font-size: .66rem; color: var(--dl-text); }
.dl-rows { display: flex; flex-direction: column; justify-content: space-between;
  gap: 6px; height: 100%; padding-top: 3px; }
.dl-rrow { display: flex; flex-direction: column; gap: 3px; }
.dl-rtop { display: flex; justify-content: space-between; align-items: baseline; gap: 6px; }
.dl-rlabel { font-size: .63rem; color: var(--dl-muted); }
.dl-rvalue { font-size: .68rem; color: var(--dl-text); font-family: var(--dl-font-mono); }
.dl-bar { height: 4px; border-radius: 3px; background: var(--dl-surface-sunk);
  overflow: hidden; border: 1px solid var(--dl-border); }
.dl-bar span { display: block; height: 100%; border-radius: 3px; }
.dl-dash-foot { display: grid; grid-template-columns: 1.3fr 1fr; gap: 10px; }
.dl-flow { border: 1px solid var(--dl-border); border-radius: var(--dl-radius-sm);
  background: var(--dl-surface-alt); padding: 9px 11px; }
.dl-flow-title { font-size: .59rem; font-weight: 700; letter-spacing: .12em;
  text-transform: uppercase; color: var(--dl-muted); margin-bottom: 7px; }
.dl-flow-steps { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; }
.dl-fstep { border-top: 1px solid var(--dl-border); padding-top: 5px; }
.dl-fstep:first-child { border-top: 2px solid var(--dl-accent); }
.dl-fstep b { display: block; font-size: .57rem; color: var(--dl-accent);
  letter-spacing: .1em; font-family: var(--dl-font-mono); }
.dl-fstep span { display: block; font-size: .65rem; color: var(--dl-text);
  font-weight: 600; margin-top: 1px; }
.dl-fstep em { display: block; font-size: .57rem; color: var(--dl-muted);
  font-style: normal; line-height: 1.4; margin-top: 1px; }
.dl-dash-note { border: 1px solid var(--dl-border); border-radius: var(--dl-radius-sm);
  background: var(--dl-surface-alt); padding: 9px 11px; }
.dl-dash-note .t { font-size: .65rem; font-weight: 600; color: var(--dl-text); }
.dl-dash-note .b { font-size: .59rem; color: var(--dl-muted); margin-top: 3px;
  line-height: 1.5; }

/* ---------- narrow screens: phones and small tablets ---------- */
@media (max-width: 1100px) {
  .dl-dash-band { flex-direction: column; align-items: flex-start; gap: 9px; }
  .dl-dash-chips { flex-wrap: wrap; justify-content: flex-start; }
}
@media (max-width: 900px) {
  [data-testid="stMainBlockContainer"] { padding: 14px 14px 64px !important; }
  [data-testid="stTabs"] [role="tablist"] {
    flex-wrap: wrap; width: 100%; max-width: 100%; overflow: visible;
    border-radius: 16px; row-gap: 3px;
  }
  [data-testid="stTab"] { padding: 6px 11px !important; }
  [data-testid="stTab"] p { font-size: .8rem !important; }
  [data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: 10px; }
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex: 1 1 100%; width: 100% !important; min-width: 0;
  }
  .st-key-dl_topbar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; }
  .st-key-dl_topbar [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex: 1 1 auto; width: auto !important;
  }
  .st-key-dl_theme_switch [role="radiogroup"] { margin-left: 0; }

  .dl-dash-band { padding: 11px 13px; }
  .dl-dash-band .dl-dash-sub { font-size: .71rem; max-width: 100%; }
  .dl-dash-body { grid-template-columns: 1fr; }
  .dl-rail { display: none; }
  .dl-dash-main { padding: 10px; gap: 9px; }
  .dl-kpis { grid-template-columns: repeat(2, 1fr); }
  .dl-dash-row { grid-template-columns: 1fr 1fr; }
  .dl-dash-row > .dl-dp:first-child { grid-column: 1 / -1; }
  .dl-dash-row3 { grid-template-columns: 1fr 1fr; }
  .dl-dash-row3 > .dl-dp:nth-child(3) { grid-column: 1 / -1; }
  .dl-dash-foot { grid-template-columns: 1fr; }
  .dl-kpi-value { font-size: 1.18rem; }
  .dl-spark { width: 74px; flex: 0 0 74px; }
  .dl-dp-head { flex-wrap: wrap; }
  .dl-legend { flex-wrap: wrap; }
  .dl-plot-lg { min-height: 118px; }
  .dl-plot-sm { height: 92px; }
  .dl-flow-steps { grid-template-columns: repeat(3, 1fr); }
}
@media (max-width: 560px) {
  [data-testid="stMainBlockContainer"] { padding: 12px 10px 56px !important; }
  .dl-brand { gap: 9px; padding: 2px 0 8px; }
  .dl-mark { width: 34px; height: 34px; border-radius: 10px; flex: 0 0 34px; font-size: 12px; }
  .dl-brand-name { font-size: 1.06rem; }
  .dl-brand-sub { display: none; }
  .st-key-dl_theme_switch [role="radiogroup"],
  .st-key-dl_theme_switch div[data-baseweb="button-group"] {
    flex-direction: row !important; flex-wrap: nowrap !important; width: auto;
    padding: 3px; gap: 2px;
  }
  .st-key-dl_theme_switch button {
    padding: 4px 9px !important; font-size: .72rem !important;
  }
  .dl-shot.desk { display: none; }
  .dl-shot.phone { display: block; }
  .dl-dash-main { padding: 8px; gap: 8px; }
  .dl-dash-band { padding: 10px 11px; }
  .dl-dash-band .dl-dash-title { font-size: .84rem; letter-spacing: .1em; }
  .dl-dash-band .dl-dash-sub { font-size: .68rem; }
  .dl-dash-chip { font-size: .56rem; padding: 4px 6px; letter-spacing: .05em; }
  .dl-kpi { padding: 7px 8px 6px; }
  .dl-kpi-value { font-size: 1.05rem; }
  .dl-kpi-unit { font-size: .56rem; }
  .dl-kpi-label { font-size: .56rem; letter-spacing: .08em; }
  .dl-kpi-foot { font-size: .56rem; }
  .dl-spark { width: 58px; flex: 0 0 58px; }
  .dl-dp { padding: 7px 8px 6px; }
  .dl-dp-title { font-size: .56rem; letter-spacing: .08em; }
  .dl-dp-sub { font-size: .56rem; }
  .dl-lg { font-size: .56rem; }
  .dl-plot-lg { min-height: 104px; }
  .dl-plot-sm { height: 86px; }
  .dl-dl { font-size: .54rem; }
  .dl-dl span { font-size: .6rem; }
  .dl-rlabel { font-size: .6rem; }
  .dl-rvalue { font-size: .64rem; }
  .dl-flow-steps { grid-template-columns: repeat(2, 1fr); }
  .dl-fstep span { font-size: .64rem; }
  .dl-fstep em { font-size: .56rem; }
  .dl-dash-note .t { font-size: .62rem; }
  .dl-dash-note .b { font-size: .58rem; }
}
"""


def css(theme):
    """The full stylesheet for one theme."""
    return ("<style>\n" + FONTS_CSS + "\n" + _root_vars(theme)
            + "\n" + BASE_CSS + "\n" + DASH_CSS + "\n</style>")


# --------------------------------------------------------------------------
# Small HTML builders.  They only format what the app hands them.
# --------------------------------------------------------------------------
def esc(text):
    return _html.escape(str(text), quote=False)


def is_rtl(text):
    for char in str(text):
        if "\u0590" <= char <= "\u08ff" or "\ufb1d" <= char <= "\ufdff" or "\ufe70" <= char <= "\ufeff":
            return True
    return False


def brand():
    return (
        '<div class="dl-brand">'
        '<div class="dl-mark">DL</div>'
        "<div>"
        '<div class="dl-brand-name">DataLink</div>'
        '<div class="dl-brand-sub">Compression and transmission simulator</div>'
        "</div></div>"
    )


def hero(eyebrow, title, lead, chips):
    chip_html = "".join('<span class="dl-chip">%s</span>' % esc(c) for c in chips)
    return (
        '<div class="dl-hero">'
        '<div class="dl-eyebrow">%s</div>'
        "<h1>%s</h1>"
        "<p>%s</p>"
        '<div class="dl-hero-meta">%s</div>'
        '<div class="dl-bitstrip"></div>'
        "</div>" % (esc(eyebrow), esc(title), esc(lead), chip_html)
    )


def page_head(step, title, lead):
    return (
        '<div class="dl-pagehead">'
        '<div class="dl-eyebrow">%s</div>'
        "<h2>%s</h2>"
        "<p>%s</p>"
        "</div>" % (esc(step), esc(title), esc(lead))
    )


def section(title, note=""):
    note_html = '<span class="dl-section-note">%s</span>' % esc(note) if note else ""
    return '<div class="dl-section"><h2>%s</h2>%s</div>' % (esc(title), note_html)


def steps(items):
    """items: list of (title, body) pairs, body may contain <code> already escaped."""
    parts = ['<div class="dl-steps">']
    for number, (title, body) in enumerate(items, start=1):
        parts.append(
            '<div class="dl-step">'
            '<div class="dl-step-n">%d</div>'
            "<div>"
            '<div class="dl-step-t">%s</div>'
            '<div class="dl-step-b">%s</div>'
            "</div></div>" % (number, esc(title), body)
        )
    parts.append("</div>")
    return "".join(parts)


def notes(items):
    parts = ['<div class="dl-notes">']
    for title, body in items:
        parts.append(
            '<div class="dl-note">'
            '<div class="dl-note-t">%s</div>'
            '<div class="dl-note-b">%s</div>'
            "</div>" % (esc(title), body)
        )
    parts.append("</div>")
    return "".join(parts)


def panel(text, label, tag=None, tone=""):
    """A message box.  Direction follows the text, so Arabic reads right to left."""
    body = esc(text) if text else "&nbsp;"
    tag_html = '<span class="dl-tag dl-tag-%s">%s</span>' % (tag[1], esc(tag[0])) if tag else ""
    return (
        '<div class="dl-panel-label"><span>%s</span>%s</div>'
        '<div class="dl-panel %s" dir="auto">%s</div>' % (esc(label), tag_html, tone, body)
    )


def table(df):
    """Render a DataFrame as a themed table.  Values are printed exactly as given."""
    columns = list(df.columns)
    numeric = {}
    for column in columns:
        values = [v for v in df[column].tolist() if v is not None]
        numeric[column] = bool(values) and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in values
        )
    head = "".join(
        '<th class="%s">%s</th>' % ("num" if numeric[c] else "", esc(c)) for c in columns
    )
    rows = []
    for record in df.itertuples(index=False):
        cells = []
        for column, value in zip(columns, record):
            if isinstance(value, bool):
                text = "yes" if value else "no"
            else:
                text = str(value)
            classes = []
            if numeric[column]:
                classes.append("num")
            if is_rtl(text):
                classes.append("rtl")
            cells.append('<td class="%s" dir="auto">%s</td>' % (" ".join(classes), esc(text)))
        rows.append("<tr>%s</tr>" % "".join(cells))
    return (
        '<div class="dl-tablewrap"><table class="dl-table">'
        "<thead><tr>%s</tr></thead><tbody>%s</tbody>"
        "</table></div>" % (head, "".join(rows))
    )


def chart_style(theme):
    """rcParams for matplotlib so a figure sits inside the theme."""
    palette = CHART[theme]
    return {
        "figure.facecolor": palette["figure"],
        "axes.facecolor": palette["axes"],
        "savefig.facecolor": palette["figure"],
        "axes.edgecolor": palette["grid"],
        "axes.labelcolor": palette["muted"],
        "axes.titlecolor": palette["text"],
        "xtick.color": palette["muted"],
        "ytick.color": palette["muted"],
        "text.color": palette["text"],
        "grid.color": palette["grid"],
        "legend.frameon": False,
        "legend.labelcolor": palette["muted"],
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans"],
        "font.size": 9,
        "axes.titlesize": 10.5,
        "axes.titleweight": "600",
        "axes.labelsize": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.6,
        "grid.linewidth": 0.7,
        "series": palette["series"],
    }
