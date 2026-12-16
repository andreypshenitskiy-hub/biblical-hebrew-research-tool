# Biblical Hebrew Research Tool — theme.py
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>.
# Academic / non-commercial research use, AS IS, without warranty.
# See COPYRIGHT_AND_DISCLAIMER.txt.
"""
Dark and light interfaces.

All colours live in two palettes; the stylesheet uses them through CSS variables and
also restyles Streamlit's own widgets (labels, fields, menus, tabs, expanders, code),
so the whole page follows the chosen interface whatever Streamlit's base theme is.
Every text colour meets WCAG AA contrast (≥ 4.5:1) on the backgrounds it is used on;
tests/test_theme.py checks this.
"""
import html as _html

PALETTES = {
    "dark": {
        "bg": "#0f0e0c", "panel": "#1a1916", "panel2": "#161410", "field": "#1f1d19",
        "border": "#3a3428", "border_strong": "#5a4c2c",
        "text": "#f0e9db", "muted": "#cfc4ae", "faint": "#b3a78f",
        "accent": "#e6c483", "accent_strong": "#f3d9a2", "on_accent": "#14120e",
        "phrase": "#bcd09e", "word": "#a8c6e4", "tag": "#ddc28c",
        "link": "#e8bf72", "hl_bg": "rgba(230,196,131,0.24)", "hl_text": "#fbe6b4",
        "phrase_bg": "#121710", "phrase_border": "#33452f",
        "word_bg": "#0f141b", "word_border": "#273a50",
        "clause_border": "#5a4c2c",
        "chart": {"EBH": "#e6c483", "Transitional": "#a9c08a", "LBH": "#8fb0dc", "Unknown": "#8c8270"},
    },
    "light": {
        "bg": "#faf7f0", "panel": "#ffffff", "panel2": "#f3eee3", "field": "#ffffff",
        "border": "#ddd3c0", "border_strong": "#c4b28c",
        "text": "#231e16", "muted": "#4f4638", "faint": "#665b49",
        "accent": "#7f5310", "accent_strong": "#5f3d0a", "on_accent": "#ffffff",
        "phrase": "#3f5a22", "word": "#24507a", "tag": "#6e4a12",
        "link": "#8a4f00", "hl_bg": "rgba(212,160,60,0.28)", "hl_text": "#3d2600",
        "phrase_bg": "#f2f6ec", "phrase_border": "#c3d2ad",
        "word_bg": "#eef3f9", "word_border": "#b8cbe0",
        "clause_border": "#c4b28c",
        "chart": {"EBH": "#b07a1c", "Transitional": "#5f8a3a", "LBH": "#3f6fa8", "Unknown": "#8a8070"},
    },
}


def css(name):
    p = PALETTES[name]
    v = "\n".join(f"  --{k.replace('_', '-')}: {val};" for k, val in p.items()
                  if not isinstance(val, dict))
    return f"""<style>
@import url('https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,600;1,400&family=JetBrains+Mono:wght@400;600&display=swap');
:root {{
{v}
  color-scheme: {name};
}}
html, body, [class*="css"] {{ font-family: 'EB Garamond', serif; }}
.stApp {{ background-color: var(--bg); color: var(--text); }}
header[data-testid="stHeader"] {{ background: var(--bg); }}
header[data-testid="stHeader"] * {{ color: var(--muted); }}
.main .block-container, [data-testid="stMainBlockContainer"] {{ padding: 2rem 2rem; max-width: 1500px; }}
h1, h2, h3, h4, h5, h6,
[data-testid="stMarkdownContainer"] h1, [data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3, [data-testid="stMarkdownContainer"] h4 {{
  font-family: 'EB Garamond', serif; font-weight: 600; color: var(--accent) !important; }}
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {{ color: var(--text); }}
[data-testid="stMarkdownContainer"] strong {{ color: var(--text); }}
[data-testid="stMarkdownContainer"] a, .stApp a {{ color: var(--link); }}
[data-testid="stMarkdownContainer"] code {{ background: var(--panel2); color: var(--accent-strong); }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: var(--muted) !important; }}
hr {{ border-color: var(--border) !important; }}

/* ── widget labels and fields ── */
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p,
div[data-testid="stSelectbox"] label, div[data-testid="stTextInput"] label {{
  color: var(--muted) !important; font-size: 0.85rem !important; }}
[data-testid="stTooltipIcon"] svg, [data-testid="stTooltipHoverTarget"] svg {{ color: var(--faint); stroke: var(--faint); }}
body {{ background-color: var(--bg); }}
[data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"],
[data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"],
[data-testid="stTextAreaRootElement"], [data-testid="stTextArea"] textarea,
[data-testid="stDateInput"] [role="group"],
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
[data-baseweb="select"] > div {{
  background-color: var(--field) !important; border-color: var(--border-strong) !important; }}
.stApp input, .stApp textarea, [role="combobox"],
[data-baseweb="select"] div {{
  color: var(--text) !important; -webkit-text-fill-color: var(--text); }}
[data-testid="stSelectbox"] [role="group"] button, [data-testid="stMultiSelect"] [role="group"] button,
[data-testid="stSelectbox"] [role="group"] span, [data-testid="stSelectbox"] [role="group"] div {{
  color: var(--text) !important; }}
[data-testid="stSelectbox"] [role="group"] button svg, [data-testid="stMultiSelect"] [role="group"] > button svg {{
  color: var(--muted) !important; }}
/* open drop-down lists (rendered outside the page body) */
[data-testid$="Dropdown"], [data-testid$="Dropdown"] [role="listbox"] {{
  background-color: var(--panel) !important; border-color: var(--border-strong) !important; }}
[role="listbox"] [role="option"], [role="listbox"] [role="option"] * {{ color: var(--text) !important; }}
[role="listbox"] [role="option"]:hover, [role="listbox"] [role="option"][data-focused="true"],
[role="listbox"] [role="option"][data-focused] {{ background-color: var(--panel2) !important; }}
[data-testid="stMultiSelectTagsContainer"] [data-testid] *,
[data-testid="stMultiSelectTagsContainer"] span {{ color: var(--on-accent); }}
input::placeholder, textarea::placeholder {{ color: var(--faint) !important; -webkit-text-fill-color: var(--faint) !important; opacity: 1; }}
[data-baseweb="select"] svg {{ color: var(--muted); fill: var(--muted); }}
[data-testid="stNumberInput"] button {{ background: var(--field); color: var(--text); border-color: var(--border); }}
[data-baseweb="tag"] {{ background-color: var(--accent) !important; }}
[data-baseweb="tag"] span, [data-baseweb="tag"] svg {{ color: var(--on-accent) !important; fill: var(--on-accent) !important; }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] {{
  background-color: var(--panel) !important; }}
[data-baseweb="popover"] li, [data-baseweb="popover"] [role="option"] {{ color: var(--text) !important; }}
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] [aria-selected="true"] {{ background-color: var(--panel2) !important; }}
[data-baseweb="tooltip"], [data-baseweb="tooltip"] * {{ background: var(--panel) !important; color: var(--text) !important; }}
[data-testid="stRadio"] label p, [data-testid="stCheckbox"] label p, [data-testid="stToggle"] label p {{ color: var(--text) !important; }}

/* ── expanders, tabs, code, alerts ── */
[data-testid="stExpander"] details {{ background: var(--panel2); border-color: var(--border) !important; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary svg {{ color: var(--text) !important; fill: var(--text); }}
button[data-baseweb="tab"] p {{ color: var(--muted); font-size: 1rem; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: var(--accent); font-weight: 600; }}
[data-baseweb="tab-highlight"] {{ background-color: var(--accent) !important; }}
[data-baseweb="tab-border"] {{ background-color: var(--border) !important; }}
[data-testid="stCode"] pre, .stCode pre, pre {{ background: var(--panel2) !important; }}
[data-testid="stCode"] code, pre code {{ color: var(--text) !important; }}
[data-testid="stAlert"] p, [data-testid="stAlert"] {{ color: var(--text) !important; }}
[data-testid="stSpinner"] * {{ color: var(--muted) !important; }}

/* ── buttons ── */
.stButton button, .stDownloadButton button {{
  background: var(--panel); color: var(--accent); border: 1px solid var(--border-strong);
  font-family: 'EB Garamond', serif; font-size: 0.95rem;
  padding: 0.3rem 1rem; border-radius: 4px; cursor: pointer; }}
.stButton button p, .stDownloadButton button p {{ color: var(--accent); }}
.stButton button:hover, .stDownloadButton button:hover {{ background: var(--panel2); border-color: var(--accent); }}
.st-key-run_search button {{
  background: var(--accent) !important; color: var(--on-accent) !important;
  font-size: 1.1rem !important; font-weight: 600 !important;
  padding: 0.6rem 2rem !important; border: none !important; width: 100%; }}
.st-key-run_search button p {{ color: var(--on-accent) !important; }}

/* ── the tool's own blocks ── */
[data-testid="stMainBlockContainer"] {{ padding-top: 3.5rem !important; }}
.title-block {{
  border-left: 3px solid var(--accent); padding: 1rem 1.5rem; margin-bottom: 1rem;
  background: linear-gradient(90deg, var(--hl-bg) 0%, transparent 100%); }}
.title-block h1 {{ font-size: 2rem; margin: 0; }}
.title-block p {{ color: var(--muted); margin: 0.2rem 0 0; font-style: italic; font-size: 1rem; }}
[class*="st-key-clausebox_"] {{ border: 1px solid var(--clause-border); border-radius: 8px;
  padding: 1rem 1.2rem; margin-bottom: 1rem; background: var(--panel2); }}
.clause-header {{ font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.12em;
  color: var(--accent); margin-bottom: 0.8rem; font-family: 'JetBrains Mono', monospace; }}
[class*="st-key-phrasebox_"] {{ border: 1px solid var(--phrase-border); border-radius: 6px;
  padding: 0.8rem 1rem; margin: 0.4rem 0 0.4rem 1.5rem; width: calc(100% - 1.5rem); background: var(--phrase-bg); }}
.phrase-header {{ font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.1em;
  color: var(--phrase); margin-bottom: 0.6rem; font-family: 'JetBrains Mono', monospace; }}
[class*="st-key-wordbox_"] {{ border: 1px solid var(--word-border); border-radius: 4px;
  padding: 0.6rem 0.8rem; margin: 0.4rem 0 0.4rem 1.5rem; width: calc(100% - 1.5rem); background: var(--word-bg); }}
.word-header {{ font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.1em;
  color: var(--word); margin-bottom: 0.5rem; font-family: 'JetBrains Mono', monospace; }}
.seq-arrow {{ text-align: center; color: var(--accent); font-size: 1.4rem; margin: 0.3rem 0;
  font-family: 'JetBrains Mono', monospace; }}
.hebrew-text {{ font-size: 1.4rem; direction: rtl; text-align: right;
  font-family: 'SBL Hebrew','Ezra SIL','David',serif; color: var(--text);
  line-height: 2; padding: 0.3rem 0.5rem; }}
.hebrew-highlight {{ background: var(--hl-bg); border-bottom: 2px solid var(--accent);
  border-radius: 3px; padding: 0 2px; color: var(--hl-text); }}
.result-row {{ background: var(--panel); border: 1px solid var(--border); border-radius: 6px;
  padding: 1rem 1.2rem; margin-bottom: 0.8rem; }}
.result-row:hover {{ border-color: var(--accent); }}
.ref-label {{ font-family: 'JetBrains Mono', monospace; color: var(--accent);
  font-size: 0.85rem; margin-bottom: 0.3rem; }}
.tag-pill {{ display: inline-block; background: var(--hl-bg); border: 1px solid var(--border-strong);
  border-radius: 12px; padding: 1px 8px; font-size: 0.75rem;
  font-family: 'JetBrains Mono', monospace; color: var(--tag); margin: 2px; }}
.stat-box {{ background: var(--panel); border: 1px solid var(--border); border-radius: 8px;
  padding: 1rem; text-align: center; }}
.stat-num {{ font-size: 2rem; color: var(--accent); font-weight: 600; }}
.stat-lbl {{ font-size: 0.85rem; color: var(--muted); font-style: italic; }}
.mode-info {{ background: var(--panel2); border: 1px solid var(--border); border-radius: 6px;
  padding: 0.8rem 1rem; font-size: 0.9rem; color: var(--muted); margin-bottom: 1rem; }}
.mode-info strong {{ color: var(--text); }}
.welcome {{ text-align: center; padding: 3rem 2rem; color: var(--faint); }}
.welcome .msg {{ font-size: 1.1rem; font-style: italic; color: var(--muted); }}
.welcome strong {{ color: var(--accent); }}
.footer {{ text-align: center; font-size: 0.82rem; color: var(--faint); line-height: 1.75;
  padding: 0.5rem 0 1.5rem; }}
.footer b {{ color: var(--muted); }}
.footer a {{ color: var(--link); }}

/* ── KWIC and plain tables ── */
.kwic {{ width: 100%; border-collapse: collapse; font-family: "SBL Hebrew","Ezra SIL","Times New Roman",serif;
  font-size: 1.15rem; }}
.kwic td {{ padding: .25rem .5rem; border-bottom: 1px solid var(--border); white-space: nowrap; }}
.kwic .kw-l {{ text-align: left; max-width: 34vw; overflow: hidden; direction: rtl; color: var(--muted); }}
.kwic .kw-r {{ text-align: right; max-width: 34vw; overflow: hidden; direction: rtl; color: var(--muted); }}
.kwic .kw-m {{ text-align: center; color: var(--hl-text); background: var(--hl-bg); font-weight: 600; }}
.kwic .kw-ref {{ direction: ltr; font-family: "EB Garamond", serif; font-size: .9rem; }}
.kwic a {{ color: var(--link); }}
.tbl-wrap {{ max-height: 32rem; overflow: auto; border: 1px solid var(--border); border-radius: 6px;
  margin-bottom: 1rem; }}
.tbl {{ width: 100%; border-collapse: collapse; font-size: 0.92rem; }}
.tbl th {{ position: sticky; top: 0; background: var(--panel2); color: var(--accent);
  text-align: left; padding: .35rem .6rem; border-bottom: 1px solid var(--border-strong); font-weight: 600; }}
.tbl td {{ padding: .3rem .6rem; border-bottom: 1px solid var(--border); color: var(--text);
  background: var(--panel); }}
.tbl td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}

.tbl td.long {{ min-width: 26rem; white-space: normal; }}
.tbl td.heb {{ font-family: 'SBL Hebrew','Ezra SIL','David',serif; font-size: 1.05rem; direction: rtl; }}
</style>"""


def plotly_layout(name):
    p = PALETTES[name]
    return dict(
        plot_bgcolor=p["panel"], paper_bgcolor=p["bg"],
        font=dict(family="EB Garamond, serif", color=p["text"]),
        title_font_color=p["accent"],
        xaxis=dict(tickangle=-45, gridcolor=p["border"], color=p["muted"]),
        yaxis=dict(gridcolor=p["border"], color=p["muted"]),
        legend=dict(bgcolor=p["panel"], bordercolor=p["border"]),
        bargap=0.15)


def _is_heb(s):
    return any("֐" <= ch <= "׿" for ch in s)


def html_table(df, max_rows=None):
    """A theme-aware table (Streamlit's data grid ignores page styles)."""
    d = df if max_rows is None else df.head(max_rows)
    head = "".join(f"<th>{_html.escape(str(c))}</th>" for c in d.columns)
    body = []
    for row in d.itertuples(index=False):
        cells = []
        for val in row:
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                txt = f"{val:,}" if isinstance(val, int) or float(val).is_integer() else f"{val:,.3f}"
                cells.append(f'<td class="num">{txt}</td>')
            else:
                s = "" if val is None else str(val)
                if s.startswith("https://"):
                    cells.append(f'<td><a href="{_html.escape(s)}" target="_blank">open ↗</a></td>')
                else:
                    cls = (' class="heb long"' if _is_heb(s) and len(s) > 40
                           else ' class="heb"' if _is_heb(s) else "")
                    cells.append(f"<td{cls}>{_html.escape(s)}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


# ── contrast (used by tests) ───────────────────────────────────────────────────
def _lum(hex_):
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)
