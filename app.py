# Biblical Hebrew Research Tool
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>. Provided for academic / non-commercial research
# use, AS IS, without warranty of any kind. Semantic/aspect classifications reflect
# the author's scholarly judgement and should be verified against the sources.
# Uses the ETCBC/BHSA dataset (CC BY-NC 4.0) via Text-Fabric; the data is NOT
# redistributed here. See COPYRIGHT_AND_DISCLAIMER.txt for full notices.

import streamlit as st
import pandas as pd
import plotly.express as px
import json, copy
from corpora import build_corpus_nodes
import engine as EN
import labels as LB
import query_help as QH
import builder as B
import analysis as AN

st.set_page_config(
    page_title="Biblical Hebrew Research Tool",
    page_icon="𓀀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

import theme as TH

# ── Interface: dark or light (remembered in the page address, so bookmarks keep it)
if "ui_theme" not in st.session_state:
    _qp = st.query_params.get("theme")
    st.session_state.ui_theme = "Light" if _qp == "light" else "Dark"
THEME = st.session_state.ui_theme.lower()
st.query_params["theme"] = THEME
st.markdown(TH.css(THEME), unsafe_allow_html=True)

# ── Constants ─────────────────────────────────────────────────────────────────
EBH_BOOKS = ["Genesis","Exodus","Leviticus","Numbers","Deuteronomy",
             "Joshua","Judges","1_Samuel","2_Samuel","1_Kings","2_Kings",
             "Amos","Hosea","Micah","Isaiah","Job","Psalms","Proverbs"]
TRANS_BOOKS = ["Jeremiah","Ezekiel","Lamentations","Nahum","Habakkuk",
               "Zephaniah","Obadiah","Haggai","Zechariah","Malachi","Joel","Jonah"]
LBH_BOOKS = ["Ezra","Nehemiah","1_Chronicles","2_Chronicles",
             "Esther","Daniel","Ecclesiastes","Song_of_songs","Ruth"]
DIACHRONIC_ORDER = EBH_BOOKS + TRANS_BOOKS + LBH_BOOKS
BOOK_PERIOD = {b:"EBH" for b in EBH_BOOKS}
BOOK_PERIOD.update({b:"Transitional" for b in TRANS_BOOKS})
BOOK_PERIOD.update({b:"LBH" for b in LBH_BOOKS})
ALL_BOOKS = EBH_BOOKS + TRANS_BOOKS + LBH_BOOKS

# ── Labels ────────────────────────────────────────────────────────────────────
# Which values the builder offers is generated from the data at start-up
# (engine.build_inventory): nothing can be offered that never occurs in BHSA,
# and nothing that occurs is missing. labels.py holds the readable names,
# taken from BHSA's own feature documentation.
L_POS   = LB.table("word", "pdp")
L_VS    = LB.table("word", "vs")
L_VT    = LB.table("word", "vt")
L_GN    = LB.table("word", "gn")
L_NU    = LB.table("word", "nu")
L_PS    = LB.table("word", "ps")
L_ST    = LB.table("word", "st")
L_LANG  = LB.table("word", "language")
L_PHFUN = LB.table("phrase", "function")
L_PHTYP = LB.table("phrase", "typ")
L_CLREL = LB.table("clause", "rela")
L_DOM   = LB.table("clause", "domain")

def cltyp_label(code):
    """Readable name of an ETCBC clause type, with its code."""
    if code in ("any", "", None, "—"):
        return "Any" if code == "any" else (code or "")
    return LB.label("clause", "typ", code)

def _fmt(d):
    return lambda x: d.get(x, x)

def _ms(label, opts, current, fmt, key, help=None):
    """Multi-select for a morphology/structure field. Empty = no filter (any).
    Tolerates a legacy single-string value. Returns a list of ETCBC codes."""
    cur = current
    if isinstance(cur, str): cur = [] if cur in ("any","") else [cur]
    choices = [o for o in opts if o != "any"]
    cur = [c for c in (cur or []) if c in choices]
    return st.multiselect(label, choices, default=cur, format_func=fmt, key=key, help=help)

# ── TF loading ────────────────────────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading ETCBC Hebrew Bible data…")
def load_tf():
    import os
    loc = os.environ.get("BHRT_TF_LOCATION")
    if loc:  # offline / custom data folder: plain Text-Fabric
        # Load a core set only; any other feature a query names is loaded on
        # demand by engine.ensure_features (loading all ~110 at once needs GBs).
        from tf.fabric import Fabric
        core = ("otype g_word_utf8 trailer_utf8 g_cons_utf8 lex pdp sp vs vt gn nu ps st "
                "language function typ rela domain mother book chapter verse gloss freq_lex "
                "lex_utf8 voc_lex_utf8 prs prs_ps prs_nu prs_gn ls nametype")
        api = Fabric(locations=loc, silent="deep").load(core, silent="deep")
        return None, api
    from tf.app import use
    A = use("etcbc/bhsa", hoist=False, silent=True)
    return A, A.api

@st.cache_resource(show_spinner="Taking stock of every feature value in BHSA…")
def get_lexicon(_api):
    EN.ensure_features(_api, ["lex_utf8", "voc_lex_utf8", "gloss", "freq_lex"])
    return B.build_lexicon(_api)

@st.cache_resource(show_spinner="Taking stock of every feature value in BHSA…")
def get_inventory(_api):
    return EN.build_inventory(_api)

@st.cache_resource(show_spinner="Building indices…")
def build_indices(_api):
    T, F, L = _api.T, _api.F, _api.L
    # word -> (book, chapter, verse)
    word_index = {}
    for w in F.otype.s("word"):
        sec = T.sectionFromNode(w)
        if sec and len(sec) >= 3:
            word_index[w] = (sec[0], sec[1], sec[2])
    # clause -> chapter (for sequence search)
    clause_chapter = {}
    for cl in F.otype.s("clause"):
        sec = T.sectionFromNode(cl)
        if sec and len(sec) >= 2:
            clause_chapter[cl] = (sec[0], sec[1])
    # word count per book
    wc = {}
    for book,_,_ in word_index.values():
        wc[book] = wc.get(book, 0) + 1
    return word_index, clause_chapter, wc

@st.cache_resource(show_spinner="Resolving research corpora (Pg, Ps, Ph, Pt)…")
def build_corpora(_api):
    """Resolve Polzin's P strata + CBH/LBH reference corpora to verse triples."""
    T, F, L = _api.T, _api.F, _api.L
    node_sets = build_corpus_nodes(None, T, F, L)
    triples, words = {}, {}
    for name, vset in node_sets.items():
        tset, wcount = set(), 0
        for v in vset:
            sec = T.sectionFromNode(v)
            if sec and len(sec) >= 3:
                tset.add((sec[0], sec[1], sec[2]))
                wcount += len(L.d(v, otype="word"))
        triples[name] = tset
        words[name] = wcount
    return triples, words

@st.cache_data(show_spinner=False)
def corpus_book_sizes(corpus_name):
    """Words per book inside a research corpus (parts for the dispersion measure)."""
    tri = corpus_triples[corpus_name]
    out = {}
    for b, c, v in word_index.values():
        if (b, c, v) in tri:
            out[b] = out.get(b, 0) + 1
    return out

# Fixed diachronic display order for the corpus selector
CORPUS_ORDER = ["CBH reference", "CBH P-free (Josh–Kings)", "Polzin Pg", "Polzin Ps",
                "P narrative (Pg+Ps)", "Polzin Pt (priestly laws)",
                "Polzin Ph (Holiness Code)", "P all (Pg+Ps+Ph+Pt)",
                "LBH reference"]

# ── State helpers ─────────────────────────────────────────────────────────────
default_word, default_phrase, default_clause = B.default_word, B.default_phrase, B.default_clause

def init_state():
    if "mode" not in st.session_state:
        st.session_state.mode = "single"
    if "tfq_text" not in st.session_state:
        st.session_state.tfq_text = next(iter(QH.EXAMPLES.values()))[0]
    if "clauses" not in st.session_state:
        st.session_state.clauses = [default_clause()]
    if "single_word" not in st.session_state:
        st.session_state.single_word = default_word()
    if "single_ph_fun" not in st.session_state:
        st.session_state.single_ph_fun = []
    if "single_ph_typ" not in st.session_state:
        st.session_state.single_ph_typ = []
    if "single_cl_typ" not in st.session_state:
        st.session_state.single_cl_typ = []
    if "single_cl_rel_inc" not in st.session_state:
        st.session_state.single_cl_rel_inc = []
    if "single_cl_rel_exc" not in st.session_state:
        st.session_state.single_cl_rel_exc = []
    if "single_neg" not in st.session_state:
        st.session_state.single_neg = "any"
    if "single_cl_dom" not in st.session_state:
        st.session_state.single_cl_dom = []
    if "corpus_books" not in st.session_state:
        st.session_state.corpus_books = []
    if "corpus_periods" not in st.session_state:
        st.session_state.corpus_periods = ["EBH","Transitional","LBH"]
    if "max_results" not in st.session_state:
        st.session_state.max_results = 200
    if "corpus_unit" not in st.session_state:
        st.session_state.corpus_unit = "(none — filter by period/books)"

# ── Word constraint widget ────────────────────────────────────────────────────
def _sp_name(c):
    return LB.label("word", "pdp", c)

def word_widget(key_prefix, w_state):
    for k, v in default_word().items():          # sessions from older builds
        w_state.setdefault(k, copy.deepcopy(v))
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        w_state["lemma"] = st.text_input(
            "Lemma — Hebrew or ETCBC code", value=w_state["lemma"],
            placeholder="e.g. מלך or HJH[", key=f"{key_prefix}_lex",
            help="Exact lexeme. Vowels are optional and ignored. Several lemmas: separate "
                 "with commas. Homonyms are listed below so you can keep only the one you mean.")
    with c2:
        w_state["consonantal"] = st.text_input("Word form contains (consonants)",
            value=w_state["consonantal"], placeholder="e.g. ני", key=f"{key_prefix}_cons",
            help="Surface form as written, prefixes and suffixes included.")
    with c3:
        w_state["vocalized"] = st.text_input("Word form contains (pointed)",
            value=w_state["vocalized"], placeholder="g_word", key=f"{key_prefix}_voc")
    with c4:
        w_state["gloss"] = st.text_input("English gloss contains", value=w_state["gloss"],
            placeholder="e.g. weep", key=f"{key_prefix}_gloss",
            help="The lexicon gloss of the word's lexeme (ETCBC English glosses).")

    if w_state["lemma"].strip():
        found = B.find_lexemes(LEX, w_state["lemma"])
        if not found:
            st.warning(f"No lexeme “{w_state['lemma']}” in BHSA. Try the consonants only "
                       "(e.g. עת for עֵת), or search by gloss.")
            w_state["lexsel"] = []
        else:
            keys = [e["key"] for e in found]
            prev = [k for k in w_state.get("lexsel", []) if k in keys]
            sk = f"{key_prefix}_lexpick_{B.norm_heb(w_state['lemma']) or w_state['lemma']}"
            w_state["lexsel"] = st.multiselect(
                f"Lexeme(s) — {len(found)} found", keys, default=prev or keys,
                format_func=lambda k: B.lex_label(LEX["entries"][k], _sp_name), key=sk)
    else:
        w_state["lexsel"] = []

    c4,c5,c6,c7 = st.columns(4)
    with c4: w_state["pdp"] = _ms("Part of speech", POS_OPTS, w_state.get("pdp"), _fc("word", "pdp"), f"{key_prefix}_pdp")
    with c5: w_state["vs"]  = _ms("Verbal stem",    VS_OPTS,  w_state.get("vs"),  _fc("word", "vs"),  f"{key_prefix}_vs")
    with c6: w_state["vt"]  = _ms("Tense / form",   VT_OPTS,  w_state.get("vt"),  _fc("word", "vt"),  f"{key_prefix}_vt")
    with c7: w_state["gn"]  = _ms("Gender",         GN_OPTS,  w_state.get("gn"),  _fc("word", "gn"),  f"{key_prefix}_gn")

    c8,c9,c10,c11 = st.columns(4)
    with c8:  w_state["nu"] = _ms("Number", NU_OPTS, w_state.get("nu"), _fc("word", "nu"), f"{key_prefix}_nu")
    with c9:  w_state["ps"] = _ms("Person", PS_OPTS, w_state.get("ps"), _fc("word", "ps"), f"{key_prefix}_ps")
    with c10: w_state["st"] = _ms("State",  ST_OPTS, w_state.get("st"), _fc("word", "st"), f"{key_prefix}_st")
    with c11: w_state["language"] = st.selectbox("Language", LANG_OPTS,
                  index=LANG_OPTS.index(w_state.get("language","any")), format_func=_fc("word", "language"), key=f"{key_prefix}_lang")

    _n_more = sum(bool(B.allowed_set(w_state.get(k))) for k in
                  ("prs", "prs_ps", "prs_nu", "prs_gn", "ls", "nametype", "sub_rela"))
    with st.expander("Pronominal suffix · lexical set · proper names · position in a construct chain"
                     + (f"  ({_n_more} set)" if _n_more else "")):
        s1, s2, s3, s4 = st.columns(4)
        with s1: w_state["prs"] = _ms("Pronominal suffix", PRS_OPTS, w_state.get("prs"), _prs_fmt,
                     f"{key_prefix}_prs",
                     help="Any / none, or specific suffixes. Verbs with an object suffix "
                          "sit in phrases with function “Predicate with object suffix” (PreO).")
        with s2: w_state["prs_ps"] = _ms("Suffix person", PRS_PS_OPTS, w_state.get("prs_ps"), _fc("word", "prs_ps"), f"{key_prefix}_prs_ps")
        with s3: w_state["prs_nu"] = _ms("Suffix number", PRS_NU_OPTS, w_state.get("prs_nu"), _fc("word", "prs_nu"), f"{key_prefix}_prs_nu")
        with s4: w_state["prs_gn"] = _ms("Suffix gender", PRS_GN_OPTS, w_state.get("prs_gn"), _fc("word", "prs_gn"), f"{key_prefix}_prs_gn")
        s5, s6, s7 = st.columns(3)
        with s5: w_state["ls"] = _ms("Lexical set", LS_OPTS, w_state.get("ls"), _fc("word", "ls"), f"{key_prefix}_ls")
        with s6: w_state["nametype"] = _ms("Proper-noun type", NAMETYPE_OPTS, w_state.get("nametype"),
                     lambda c: f"{LB.NAMETYPE_PART.get(c, c)} · {NAMETYPE_COUNTS.get(c, 0):,}",
                     f"{key_prefix}_nametype", help="Some names carry several types (e.g. person and place); "
                     "a word matches if any of its types is selected.")
        with s7: w_state["sub_rela"] = _ms("Inside a subphrase of type", SUB_RELA_OPTS, w_state.get("sub_rela"),
                     _fc("subphrase", "rela"), f"{key_prefix}_subrela",
                     help="“Nomen rectum” finds words in the dependent (second) member of a "
                          "construct chain. For the head (regens) use State = construct.")

# ── Result row builder ────────────────────────────────────────────────────────
def build_result_row(api, w, book, chapter, verse, highlight_nodes=None):
    F, L = api.F, api.L
    hl = set(highlight_nodes) if highlight_nodes else {w}
    verse_nodes = L.u(w, otype="verse")
    if verse_nodes:
        vwords = L.d(verse_nodes[0], otype="word")
        parts = []
        for x in vwords:
            t = F.g_word_utf8.v(x) or ""
            parts.append(f'<span class="hebrew-highlight">{t}</span>' if x in hl else t)
        verse_html = " ".join(parts)
    else:
        verse_html = F.g_word_utf8.v(w) or ""

    # Plain verse text (for CSV quotation) and matched words (for the "match" column)
    if verse_nodes:
        try:
            verse_text = "".join((F.g_word_utf8.v(x) or "") + (F.trailer_utf8.v(x) or "") for x in vwords).strip()
        except Exception:
            verse_text = " ".join(F.g_word_utf8.v(x) or "" for x in vwords)
    else:
        verse_text = F.g_word_utf8.v(w) or ""
    match_words = " ".join(F.g_word_utf8.v(x) or "" for x in sorted(hl))

    phrases = L.u(w, otype="phrase")
    clauses = L.u(w, otype="clause")
    k_left, k_match, k_right = (AN.kwic(F, vwords, hl) if verse_nodes
                                else ("", F.g_word_utf8.v(w) or "", ""))
    return {
        "node":        w,
        "kwic_left":   k_left,
        "kwic_match":  k_match,
        "kwic_right":  k_right,
        "shebanq":     AN.shebanq_url(book, chapter, verse),
        "ref":         f"{book} {chapter}:{verse}",
        "book":        book,
        "g_word":      F.g_word_utf8.v(w) or "",
        "match":       match_words,
        "lex":         F.lex.v(w) or "",
        "gloss":       F.gloss.v(w) or "",
        "prs":         F.prs.v(w) or "",
        "pdp":         F.pdp.v(w) or "",
        "vs":          F.vs.v(w) or "",
        "vt":          F.vt.v(w) or "",
        "gn":          F.gn.v(w) or "",
        "nu":          F.nu.v(w) or "",
        "ps":          F.ps.v(w) or "",
        "ph_function": F.function.v(phrases[0]) if phrases else "—",
        "cl_type":     F.typ.v(clauses[0])      if clauses else "—",
        "rela":        (F.rela.v(clauses[0]) if clauses else "—") or "—",
        "language":    F.language.v(w) or "",
        "verse_html":  verse_html,
        "verse":       verse_text,
        "period":      BOOK_PERIOD.get(book, "Unknown"),
    }

# ── Diachronic chart ──────────────────────────────────────────────────────────
def show_diachronic(df, wc_per_book, sections=None):
    col_a, col_b = st.columns([2,1])
    with col_a:
        order_mode = st.radio("Book order",
                              ["Diachronic (EBH → LBH)","Canonical"], horizontal=True)
    with col_b:
        normalize = st.checkbox("Normalize per 1,000 words", value=False)

    if sections is not None:   # every match, not only those listed
        _src = pd.DataFrame({"book": [s[0] for s in sections]})
        _src["period"] = _src["book"].map(lambda b: BOOK_PERIOD.get(b, "Unknown"))
        _src["ref"] = 1
    else:
        _src = df
    bc = _src.groupby(["book","period"]).size().reset_index(name="count")
    if normalize:
        bc["count"] = bc.apply(
            lambda r: round(r["count"] / max(wc_per_book.get(r["book"],1),1)*1000, 3), axis=1)
        y_label = "Frequency per 1,000 words"
    else:
        y_label = "Matches"

    order = ([b for b in DIACHRONIC_ORDER if b in bc["book"].values]
             if order_mode.startswith("Diachronic")
             else sorted(bc["book"].tolist()))
    bc["book"] = pd.Categorical(bc["book"], categories=order, ordered=True)
    bc = bc.sort_values("book")

    fig = px.bar(bc, x="book", y="count", color="period",
                 color_discrete_map=TH.PALETTES[THEME]["chart"],
                 labels={"book":"Book","count":y_label,"period":"Period"},
                 title="Distribution across the Hebrew Bible corpus")
    fig.update_layout(**TH.plotly_layout(THEME))
    st.plotly_chart(fig, width="stretch", theme=None)
    st.markdown("#### Summary by period")
    summary = _src.groupby("period").agg(
        matches=("ref","count"), books=("book","nunique")).reset_index()
    st.markdown(TH.html_table(summary.rename(columns={"period": "Period", "matches": "Matches",
                                                      "books": "Books"})), unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
# MAIN
# ═════════════════════════════════════════════════════════════════════════════
_tc1, _tc2 = st.columns([6, 1], vertical_alignment="center")
with _tc1:
    st.markdown("""
<div class="title-block">
  <h1>Biblical Hebrew Research Tool</h1>
  <p>ETCBC/BHSA · Single item · Clause structure · Sequence search · Text-Fabric query · Diachronic analysis</p>
</div>
""", unsafe_allow_html=True)
with _tc2:
    st.radio("Interface", ["Dark", "Light"], key="ui_theme",
             format_func=lambda t: "🌙  Dark" if t == "Dark" else "☀️  Light",
             help="Dark or light colours. Your choice is kept in the page address, "
                  "so a bookmark opens the tool the same way.")

init_state()

try:
    A, api = load_tf()
    word_index, clause_chapter, wc_per_book = build_indices(api)
    corpus_triples, corpus_word_counts = build_corpora(api)
    INV = get_inventory(api)
    LEX = get_lexicon(api)
    data_ok = True
except Exception as e:
    st.error(f"Could not load ETCBC data: {e}")
    data_ok = False

if not data_ok:
    st.stop()

F, L = api.F, api.L

# ── Options generated from the data ──────────────────────────────────────────
def _opts(otype, feat, drop=()):
    return ["any"] + EN.options(INV, otype, feat, drop=drop)

def _fc(otype, feat):
    """Dropdown label: readable name · number of occurrences in BHSA."""
    return lambda c: "Any" if c == "any" else EN.value_label(INV, otype, feat, c)

POS_OPTS    = _opts("word", "pdp")
VS_OPTS     = _opts("word", "vs", drop={"NA"})
VT_OPTS     = _opts("word", "vt", drop={"NA"})
GN_OPTS     = _opts("word", "gn")
NU_OPTS     = _opts("word", "nu")
PS_OPTS     = _opts("word", "ps")
ST_OPTS     = _opts("word", "st")
LANG_OPTS   = _opts("word", "language")
PH_FUN_OPTS = _opts("phrase", "function")
PH_TYP_OPTS = _opts("phrase", "typ")
CL_TYP_OPTS = _opts("clause", "typ")
CL_REL_OPTS = _opts("clause", "rela")
DOM_OPTS    = _opts("clause", "domain")
PRS_OPTS    = ["any", B.ANY_SUFFIX, B.NO_SUFFIX] + EN.options(INV, "word", "prs", drop={"absent", "n/a"})
PRS_PS_OPTS = _opts("word", "prs_ps", drop={"NA"})
PRS_NU_OPTS = _opts("word", "prs_nu", drop={"NA"})
PRS_GN_OPTS = _opts("word", "prs_gn", drop={"NA"})
LS_OPTS     = _opts("word", "ls")
SUB_RELA_OPTS = _opts("subphrase", "rela")
NAMETYPE_COUNTS = {}
for _v, _n in INV["counts"].get(("word", "nametype"), {}).items():
    for _part in (_v or "").split(","):
        if _part:
            NAMETYPE_COUNTS[_part] = NAMETYPE_COUNTS.get(_part, 0) + _n
NAMETYPE_OPTS = ["any"] + sorted(NAMETYPE_COUNTS, key=lambda k: -NAMETYPE_COUNTS[k])
_n_suffixed = sum(n for v, n in INV["counts"].get(("word", "prs"), {}).items()
                  if v not in ("absent", "n/a"))

def _prs_fmt(c):
    if c == B.ANY_SUFFIX:
        return f"Any suffix  ·  {_n_suffixed:,}"
    if c == B.NO_SUFFIX:
        return "No suffix"
    return EN.value_label(INV, "word", "prs", c)

def _open_in_query(template):
    st.session_state.tfq_text = template
    st.session_state.mode = "query"
    st.session_state.tfq_example = "(choose an example…)"

def show_as_query(template, note):
    """The current builder search written as a Text-Fabric query."""
    with st.expander("🧩 This search as a Text-Fabric query"):
        st.code(template, language=None)
        st.caption(note)
        st.button("Open it in Query mode to edit or extend", key="to_query",
                  on_click=_open_in_query, args=(template,))


def render_feature_reference():
    """Every enumerable value in the database, with its meaning and count."""
    ots = [o for o in ("word", "subphrase", "phrase", "phrase_atom", "clause",
                       "clause_atom", "lex")
           if any((o, f) in INV["counts"] for f in EN.ENUM_SPEC.get(o, []))]
    ot = st.selectbox("Node type", ots, key="ref_otype")
    for feat in EN.ENUM_SPEC.get(ot, []):
        if (ot, feat) not in INV["counts"]:
            continue
        vals = EN.options(INV, ot, feat)
        st.markdown(f"**`{feat}`** — {LB.FEATURE_NAMES.get(feat, feat)}")
        st.markdown(TH.html_table(pd.DataFrame({
            "value": vals,
            "meaning": [EN.value_label(INV, ot, feat, v, with_count=False) for v in vals],
            "count": [INV["counts"][(ot, feat)][v] for v in vals]})), unsafe_allow_html=True)
    free = [f for f in ("lex", "gloss", "g_word_utf8", "g_cons_utf8", "voc_lex_utf8",
                        "freq_lex", "rank_lex", "qere_utf8") if f in INV["features"]]
    st.markdown("**Free-value features** (any text or number): "
                + ", ".join(f"`{f}`" for f in free))

# ── Mode selector ─────────────────────────────────────────────────────────────
st.markdown("### Search Mode")
mode_col1, mode_col2, mode_col3, mode_col4, _mode_pad = st.columns([1,1,1,1,1])
with mode_col1:
    if st.button("📝  Single Item"):
        st.session_state.mode = "single"
with mode_col2:
    if st.button("🏗  Clause Structure"):
        st.session_state.mode = "structure"
with mode_col3:
    if st.button("🔗  Clause Sequence"):
        st.session_state.mode = "sequence"
with mode_col4:
    if st.button("🧩  Query (Text-Fabric)"):
        st.session_state.mode = "query"

mode = st.session_state.mode

mode_descriptions = {
    "single":    "Search for a single word matching morphological and/or syntactic criteria.",
    "structure": "Build a clause structure: define phrase slots and word constraints within a single clause.",
    "sequence":  "Define a sequence of adjacent clauses (within the same chapter) each with their own structure.",
    "query":     "Write a Text-Fabric search template: any feature on any unit (word, subphrase, "
                 "phrase, clause, lexeme …), relations such as inside / before / mother-of, and "
                 "negation. Reaches everything in the database.",
}
st.markdown(f'<div class="mode-info">ℹ {mode_descriptions[mode]}</div>', unsafe_allow_html=True)

st.markdown("---")

# ═══════════════════ SINGLE MODE ═════════════════════════════════════════════
if mode == "single":
    st.markdown("#### Word Constraints")
    sw = st.session_state.single_word
    word_widget("single", sw)

    st.markdown("#### Phrase & Clause Context *(optional)*")
    pc1, pc2, cc1 = st.columns(3)
    with pc1: st.session_state.single_ph_fun = _ms(
        "Phrase function(s)", PH_FUN_OPTS, st.session_state.single_ph_fun, _fc("phrase", "function"), "s_ph_fun")
    with pc2: st.session_state.single_ph_typ = _ms(
        "Phrase type(s)", PH_TYP_OPTS, st.session_state.single_ph_typ, _fc("phrase", "typ"), "s_ph_typ")
    with cc1: st.session_state.single_cl_typ = _ms(
        "Clause type(s)", CL_TYP_OPTS, st.session_state.single_cl_typ, _fc("clause", "typ"), "s_cl_typ",
        help=LB.CLAUSE_TYP_LEGEND)

    cr1, cr2, cd1 = st.columns(3)
    with cr1: st.session_state.single_cl_rel_inc = st.multiselect(
        "Clause relation(s) to INCLUDE", [o for o in CL_REL_OPTS if o != "any"],
        default=st.session_state.single_cl_rel_inc, format_func=_fc("clause", "rela"), key="s_cl_rel_inc",
        help="Whitelist. Leave empty to allow every relation; otherwise keep ONLY these.")
    with cr2: st.session_state.single_cl_rel_exc = st.multiselect(
        "Clause relation(s) to EXCLUDE", [o for o in CL_REL_OPTS if o != "any"],
        default=st.session_state.single_cl_rel_exc, format_func=_fc("clause", "rela"), key="s_cl_rel_exc",
        help="Blacklist. Drop these relations. For the habitual-yiqtol task, exclude "
             "Object / Complement / Subject / Predicate-complement / Resumption to remove the "
             "deontic false positives while keeping relative (Attr/RgRc), adverbial (Adju) and "
             "main (NA) clauses. Exclude wins if a relation is in both lists.")
    with cd1: st.session_state.single_cl_dom = st.multiselect(
        "Clause domain(s) to INCLUDE", [o for o in DOM_OPTS if o != "any"],
        default=st.session_state.single_cl_dom, format_func=_fc("clause", "domain"), key="s_cl_dom",
        help="Leave empty for all. ETCBC has three: N narrative, Q direct speech, "
             "D discursive/gnomic. Habituals occur in all three — including D (e.g. "
             "'whatever the man calls it') — so N-only will miss some. N+D is a good middle ground.")
    _neg_keys = list(B.NEG_OPTS)
    st.session_state.single_neg = st.radio(
        "Negation in the clause", _neg_keys, horizontal=True,
        index=_neg_keys.index(st.session_state.single_neg),
        format_func=B.NEG_OPTS.get, key="s_neg",
        help="A clause counts as negated when it contains a negation phrase (ETCBC function "
             "Nega: לֹא, אַל, בַּל, בְּלִי …). אַיִן is usually analysed as a predicate, "
             "not as Nega.")
    _sp = {**st.session_state.single_word, "ph_fun": st.session_state.single_ph_fun,
           "ph_typ": st.session_state.single_ph_typ, "cl_typ": st.session_state.single_cl_typ,
           "cl_rel_inc": st.session_state.single_cl_rel_inc,
           "cl_rel_exc": st.session_state.single_cl_rel_exc,
           "cl_dom": st.session_state.single_cl_dom, "neg": st.session_state.single_neg}
    show_as_query(B.single_to_template(_sp),
                  "Finds exactly the same words as the builder (tested on BHSA).")

# ═══════════════════ QUERY MODE (Text-Fabric templates) ══════════════════════
elif mode == "query":
    st.markdown("#### Text-Fabric query")

    def _load_example():
        name = st.session_state.get("tfq_example")
        if name in QH.EXAMPLES:
            st.session_state.tfq_text = QH.EXAMPLES[name][0]

    st.selectbox("Load a worked example", ["(choose an example…)"] + list(QH.EXAMPLES),
                 key="tfq_example", on_change=_load_example)
    if st.session_state.get("tfq_example") in QH.EXAMPLES:
        st.caption("💡 " + QH.EXAMPLES[st.session_state.tfq_example][1])
    st.text_area("Search template — one unit per line; indentation means “inside”",
                 key="tfq_text", height=200)
    for _w in EN.validate(st.session_state.tfq_text, INV):
        st.warning(_w)
    with st.expander("📖 How to write a query — quick guide"):
        st.markdown(QH.GUIDE)
    with st.expander("🗂 Feature reference — every value in the database, with counts"):
        render_feature_reference()

# ═══════════════════ STRUCTURE & SEQUENCE MODES ══════════════════════════════
else:
    clauses = st.session_state.clauses

    for ci, clause in enumerate(clauses):
        if mode == "sequence" and ci > 0:
            st.markdown('<div class="seq-arrow">↓ immediately followed by</div>',
                        unsafe_allow_html=True)

        label = f"CLAUSE {ci+1}" if mode == "sequence" else "CLAUSE"
        with st.container(key=f"clausebox_{ci}"):
            st.markdown(f'<div class="clause-header">⬛ {label}</div>', unsafe_allow_html=True)

            for _k, _v in default_clause().items():
                clause.setdefault(_k, copy.deepcopy(_v))
            cc1, cc2, ccd, cc3 = st.columns([2,2,1,1])
            with cc1:
                clause["cl_typ"] = _ms("Clause type(s)", CL_TYP_OPTS,
                    clause.get("cl_typ"), _fc("clause", "typ"), f"cl_typ_{ci}", help=LB.CLAUSE_TYP_LEGEND)
            with cc2:
                clause["cl_rel"] = _ms("Clause relation(s)", CL_REL_OPTS,
                    clause.get("cl_rel"), _fc("clause", "rela"), f"cl_rel_{ci}")
            with ccd:
                _cd = clause.get("cl_dom", [])
                if isinstance(_cd, str): _cd = [] if _cd in ("any","") else [_cd]
                clause["cl_dom"] = st.multiselect("Clause domain(s)",
                    [o for o in DOM_OPTS if o != "any"], default=_cd,
                    format_func=_fc("clause", "domain"), key=f"cl_dom_{ci}",
                    help="Leave empty for all. Tick N + D together to match the yiqtol runs.")
            with cc3:
                if len(clauses) > 1 and mode == "sequence":
                    if st.button("✕ Remove clause", key=f"rm_cl_{ci}"):
                        st.session_state.clauses.pop(ci)
                        st.rerun()

            cn1, cn2 = st.columns(2)
            with cn1:
                clause["neg"] = st.selectbox("Negation", list(B.NEG_OPTS),
                    index=list(B.NEG_OPTS).index(clause["neg"]), format_func=B.NEG_OPTS.get,
                    key=f"cl_neg_{ci}")
            with cn2:
                clause["ph_order"] = st.selectbox("Phrase slots below must be …", list(B.ORDER_OPTS),
                    index=list(B.ORDER_OPTS).index(clause["ph_order"]), format_func=B.ORDER_OPTS.get,
                    key=f"cl_order_{ci}",
                    help="Default (as in earlier versions): consecutive phrases in the order given. "
                         "‘Gaps allowed’ lets other phrases intervene; ‘any order’ needs only that "
                         "all slots occur in the clause, in different phrases.")

            # Phrases within this clause
            for pi, phrase in enumerate(clause.get("phrases",[])):
                with st.container(key=f"phrasebox_{ci}_{pi}"):
                    st.markdown(f'<div class="phrase-header">▶ PHRASE {pi+1}</div>',
                                unsafe_allow_html=True)

                    phrase.setdefault("w_order", "adjacent")
                    pc1, pc2, pc3 = st.columns([2,2,1])
                    with pc1:
                        phrase["ph_fun"] = _ms("Phrase function(s)", PH_FUN_OPTS,
                            phrase.get("ph_fun"), _fc("phrase", "function"), f"ph_fun_{ci}_{pi}")
                    with pc2:
                        phrase["ph_typ"] = _ms("Phrase type(s)", PH_TYP_OPTS,
                            phrase.get("ph_typ"), _fc("phrase", "typ"), f"ph_typ_{ci}_{pi}")
                    with pc3:
                        if st.button("✕ Remove phrase", key=f"rm_ph_{ci}_{pi}"):
                            clause["phrases"].pop(pi)
                            st.rerun()

                    if len(phrase.get("words", [])) > 1:
                        phrase["w_order"] = st.selectbox("Word slots in this phrase must be …",
                            list(B.ORDER_OPTS), index=list(B.ORDER_OPTS).index(phrase["w_order"]),
                            format_func=B.ORDER_OPTS.get, key=f"ph_order_{ci}_{pi}")

                    # Words within this phrase
                    for wi, word in enumerate(phrase.get("words",[])):
                        with st.container(key=f"wordbox_{ci}_{pi}_{wi}"):
                            st.markdown(f'<div class="word-header">· WORD {wi+1}</div>',
                                        unsafe_allow_html=True)
                            word_widget(f"w_{ci}_{pi}_{wi}", word)
                            wc1, wc2 = st.columns([1,5])
                            with wc1:
                                if len(phrase["words"]) > 1:
                                    if st.button("✕ Remove word", key=f"rm_w_{ci}_{pi}_{wi}"):
                                        phrase["words"].pop(wi)
                                        st.rerun()

                    if st.button(f"+ Add word constraint", key=f"add_w_{ci}_{pi}"):
                        phrase["words"].append(default_word())
                        st.rerun()


            if st.button(f"+ Add phrase", key=f"add_ph_{ci}"):
                clause["phrases"].append(default_phrase())
                st.rerun()


    if mode == "sequence":
        if st.button("+ Add clause to sequence"):
            st.session_state.clauses.append(default_clause())
            st.rerun()

    _cls = clauses if mode == "sequence" else clauses[:1]
    if any(B.is_clause_constrained(c) for c in _cls):
        show_as_query(B.clauses_to_template(_cls),
            "Same constraints as the builder. Counting differs slightly: the builder counts "
            "each matching clause (or run of clauses) once, the query counts each distinct "
            "set of matched words; and in the query, consecutive clauses must also be "
            "adjacent in the text, whereas the builder follows ETCBC's clause order "
            "(which differs around embedded clauses).")

# ═══════════════════ CORPUS FILTER ═══════════════════════════════════════════
st.markdown("---")
st.markdown("#### Corpus Filter")

corpus_options = ["(none — filter by period/books)"] + \
                 [c for c in CORPUS_ORDER if c in corpus_triples]
st.session_state.corpus_unit = st.selectbox(
    "Research corpus (source-critical unit — overrides period/book filter)",
    corpus_options,
    index=corpus_options.index(st.session_state.corpus_unit)
          if st.session_state.corpus_unit in corpus_options else 0,
    key="corpus_unit_sel")

_cu = st.session_state.corpus_unit
active_corpus = None if _cu.startswith("(none") else corpus_triples[_cu]
if active_corpus is not None:
    st.markdown(
        f'<div class="mode-info">📐 <strong>{_cu}</strong> — '
        f'{len(active_corpus):,} verses · {corpus_word_counts[_cu]:,} words. '
        f'Period/book filters below are ignored while a research corpus is active.</div>',
        unsafe_allow_html=True)

cf1, cf2, cf3 = st.columns([2,3,1])
with cf1:
    st.session_state.corpus_periods = st.multiselect(
        "Period", ["EBH","Transitional","LBH"],
        default=st.session_state.corpus_periods, key="corpus_period_sel")
with cf2:
    filtered_by_period = [b for b in ALL_BOOKS
                          if BOOK_PERIOD.get(b) in st.session_state.corpus_periods]
    st.session_state.corpus_books = st.multiselect(
        "Specific books (empty = all in period)",
        options=ALL_BOOKS, default=st.session_state.corpus_books, key="corpus_book_sel")
with cf3:
    st.session_state.max_results = st.number_input(
        "Max results", min_value=10, max_value=1000,
        value=st.session_state.max_results, step=50)

if active_corpus is not None:
    books_to_search = {t[0] for t in active_corpus}
else:
    books_to_search = set(st.session_state.corpus_books if st.session_state.corpus_books
                          else filtered_by_period)

# ═══════════════════ RUN BUTTON ═══════════════════════════════════════════════
st.markdown("---")
run_col = st.columns([1,2,1])[1]
with run_col:
    run = st.button("▶  Run Search", key="run_search")

# ═══════════════════ EXECUTE & DISPLAY ═══════════════════════════════════════
if run:
    with st.spinner("Searching…"):
        rows = []
        tf_info = None
        builder_all = None

        if mode == "single":
            params = {**st.session_state.single_word,
                      "ph_fun": st.session_state.single_ph_fun,
                      "ph_typ": st.session_state.single_ph_typ,
                      "cl_typ": st.session_state.single_cl_typ,
                      "cl_rel_inc": st.session_state.single_cl_rel_inc,
                      "cl_rel_exc": st.session_state.single_cl_rel_exc,
                      "cl_dom": st.session_state.single_cl_dom,
                      "neg": st.session_state.single_neg}
            matches = B.search_single(api, word_index, params, books_to_search,
                                      corpus_set=active_corpus)
            builder_all = [(b, c, v) for _w, b, c, v in matches]
            for w, book, chapter, verse in matches[:st.session_state.max_results]:
                rows.append(build_result_row(api, w, book, chapter, verse,
                                             highlight_nodes={w}))

        elif mode == "structure":
            clause_constraints = [st.session_state.clauses[0]]
            matches = B.search_structure(api, clause_chapter, clause_constraints,
                                         books_to_search, corpus_set=active_corpus)
            builder_all = [(b, c, v) for _w, b, c, v, _s, _h in matches]
            for w, book, chapter, verse, _span, highlight in matches[:st.session_state.max_results]:
                rows.append(build_result_row(api, w, book, chapter, verse,
                                             highlight_nodes=highlight))

        elif mode == "sequence":
            matches = B.search_structure(api, clause_chapter, st.session_state.clauses,
                                         books_to_search, corpus_set=active_corpus)
            builder_all = [(b, c, v) for _w, b, c, v, _s, _h in matches]
            for w, book, chapter, verse, _span, highlight in matches[:st.session_state.max_results]:
                rows.append(build_result_row(api, w, book, chapter, verse,
                                             highlight_nodes=highlight))

        elif mode == "query":
            _tpl = st.session_state.tfq_text.strip()
            if _tpl:
                found, tf_info = EN.run_template(
                    api, _tpl, word_index, books_allowed=books_to_search,
                    corpus_set=active_corpus, max_results=st.session_state.max_results)
                for r in found:
                    rows.append(build_result_row(api, r["anchor"], r["book"], r["chapter"],
                                                 r["verse"], highlight_nodes=r["highlight"]))

    if mode == "single":
        _query = B.single_to_template(params)
    elif mode in ("structure", "sequence"):
        _query = B.clauses_to_template(st.session_state.clauses if mode == "sequence"
                                       else st.session_state.clauses[:1])
    else:
        _query = st.session_state.tfq_text.strip()
    if active_corpus is not None:
        _scope = st.session_state.corpus_unit
        _parts = corpus_book_sizes(_scope)
    else:
        _bk = sorted(books_to_search, key=ALL_BOOKS.index)
        _scope = ("all books" if len(_bk) == len(ALL_BOOKS)
                  else f"periods {', '.join(st.session_state.corpus_periods)}"
                  if not st.session_state.corpus_books else ", ".join(_bk))
        _parts = {b: wc_per_book.get(b, 0) for b in books_to_search}
    st.session_state.last_result = {
        "rows": rows, "tf_info": tf_info, "builder_all": builder_all, "mode": mode,
        "query": _query, "scope": _scope, "parts": _parts,
        "corpus_unit": st.session_state.corpus_unit if active_corpus is not None else None}

_res = st.session_state.get("last_result")
if _res:
    rows, tf_info, builder_all = _res["rows"], _res["tf_info"], _res["builder_all"]
    _corpus_unit = _res["corpus_unit"]
    st.markdown(f'<div class="mode-info">Results of the last search — '
                f'{ {"single": "Single item", "structure": "Clause structure", "sequence": "Clause sequence", "query": "Text-Fabric query"}[_res["mode"]] }'
                f' · {_res["scope"]}. Change the search and press ▶ Run Search to update.</div>',
                unsafe_allow_html=True)
    df = pd.DataFrame(rows) if rows else pd.DataFrame()

    # Query mode knows the exact number of matches; the builder modes stop at the cap.
    _all_sections = (tf_info["sections"] if tf_info
                     else builder_all if builder_all is not None else None)
    n_total = len(_all_sections) if _all_sections is not None else len(df)
    _books_all = ([s[0] for s in _all_sections] if _all_sections is not None
                  else (list(df["book"]) if not df.empty else []))
    if builder_all is not None and len(builder_all) > len(df):
        st.caption(f"{len(builder_all):,} matches — listing the first {len(df):,}; "
                   f"counts, rates and charts use all {len(builder_all):,}.")
    if tf_info:
        st.caption(
            f"Text-Fabric found {tf_info['tuples']:,} result tuples → "
            f"{tf_info['distinct']:,} distinct matches → {tf_info['in_scope']:,} in the "
            f"selected corpus/books"
            + (f" (listing the first {len(df):,}; counts, rates and charts use all "
               f"{tf_info['in_scope']:,})" if tf_info["capped"] else "") + ".")
        if tf_info["messages"]:
            st.error("Text-Fabric reported a problem with the query:")
            st.code(tf_info["messages"])

    # Stats
    c1,c2,c3,c4 = st.columns(4)
    with c1:
        st.markdown(f'<div class="stat-box"><div class="stat-num">{n_total:,}</div>'
                    f'<div class="stat-lbl">matches</div></div>', unsafe_allow_html=True)
    if _books_all:
        with c2:
            st.markdown(f'<div class="stat-box"><div class="stat-num">{len(set(_books_all))}</div>'
                        f'<div class="stat-lbl">books</div></div>', unsafe_allow_html=True)
        with c3:
            n = sum(BOOK_PERIOD.get(b) == "EBH" for b in _books_all)
            st.markdown(f'<div class="stat-box"><div class="stat-num">{n:,}</div>'
                        f'<div class="stat-lbl">EBH</div></div>', unsafe_allow_html=True)
        with c4:
            n = sum(BOOK_PERIOD.get(b) == "LBH" for b in _books_all)
            st.markdown(f'<div class="stat-box"><div class="stat-num">{n:,}</div>'
                        f'<div class="stat-lbl">LBH</div></div>', unsafe_allow_html=True)

    _rate_line = ""
    if _corpus_unit is not None:
        _n_words = corpus_word_counts[_corpus_unit]
        _rate = (n_total / _n_words * 1000) if _n_words else 0.0
        _rate_line = (f"{_corpus_unit}: {n_total:,} matches / {_n_words:,} words = "
                      f"{_rate:.3f} per 1,000 words")
        st.markdown(
            f'<div class="mode-info">📐 <strong>{_corpus_unit}</strong>: '
            f'{n_total:,} matches / {_n_words:,} words = '
            f'<strong>{_rate:.3f} per 1,000 words</strong></div>',
            unsafe_allow_html=True)

    _disp = AN.dispersion(_all_sections, _res["parts"]) if _all_sections else None
    if _disp:
        st.markdown(
            f'<div class="mode-info">🌐 <strong>Spread</strong>: {_disp["books"]} of '
            f'{_disp["books_in_scope"]} books · {_disp["chapters"]:,} chapters · '
            f'{_disp["verses"]:,} verses. Largest book: {_disp["top_book"]} '
            f'({_disp["top_book_share"]:.0%}); largest chapter: {_disp["top_chapter"]} '
            f'({_disp["top_chapter_share"]:.0%}). Dispersion across books '
            f'(Gries\'s DP, normalised): <strong>{_disp["dp_norm"]:.2f}</strong> '
            f'— 0 = spread in proportion to book size, 1 = concentrated in one book.</div>',
            unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    if df.empty:
        st.info("No results found. Try relaxing the constraints.")
    else:
        tab1, tabk, tab2, tab3 = st.tabs(["📜  Results", "🔎  Concordance (KWIC)",
                                          "📊  Diachronic Analysis", "⬇  Export"])

        with tab1:
            for _, row in df.iterrows():
                tag_items = [
                    ("Gloss",          row["gloss"]),
                    ("Part of speech", L_POS.get(row["pdp"], row["pdp"])),
                    ("Stem",           L_VS.get(row["vs"], row["vs"])),
                    ("Tense/form",     L_VT.get(row["vt"], row["vt"])),
                    ("Gender",         L_GN.get(row["gn"], row["gn"])),
                    ("Number",         L_NU.get(row["nu"], row["nu"])),
                    ("Person",         L_PS.get(row["ps"], row["ps"])),
                    ("Function",       L_PHFUN.get(row["ph_function"], row["ph_function"])),
                    ("Clause type",    cltyp_label(row["cl_type"])),
                    ("Clause relation",L_CLREL.get(row["rela"], row["rela"])),
                    ("Language",       row["language"]),
                ]
                tags_html = "".join(
                    f'<span class="tag-pill">{k}: {v}</span>'
                    for k,v in tag_items
                    if v and v not in ("","NA","unknown","—","Not applicable","Unknown","Hebrew","Any")
                )
                st.markdown(f"""
                <div class="result-row">
                  <div class="ref-label">{row["ref"]} · {row["period"]}</div>
                  <div class="hebrew-text">{row["verse_html"]}</div>
                  <div style="margin-top:0.4rem">{tags_html}</div>
                </div>
                """, unsafe_allow_html=True)

        with tabk:
            _sort = st.radio("Sort by", ["Reference", "Matched form", "Following word",
                                         "Preceding word"], horizontal=True, key="kwic_sort")
            _k = df[["ref", "kwic_left", "kwic_match", "kwic_right", "shebanq"]].copy()
            _k["_ord"] = range(len(_k))
            if _sort == "Matched form":
                _k = _k.sort_values(["kwic_match", "_ord"])
            elif _sort == "Following word":
                _k = _k.assign(_f=_k["kwic_right"].str.split().str[0].fillna("")) \
                       .sort_values(["_f", "_ord"])
            elif _sort == "Preceding word":
                _k = _k.assign(_p=_k["kwic_left"].str.split().str[-1].fillna("")) \
                       .sort_values(["_p", "_ord"])
            _trs = "".join(
                f'<tr><td class="kw-ref"><a href="{r.shebanq}" target="_blank">{r.ref}</a></td>'
                f'<td class="kw-l">{r.kwic_left}</td><td class="kw-m">{r.kwic_match}</td>'
                f'<td class="kw-r">{r.kwic_right}</td></tr>' for r in _k.itertuples())
            st.markdown(
                ''
                f'<div style="overflow-x:auto"><table class="kwic" dir="rtl">{_trs}</table></div>',
                unsafe_allow_html=True)
            st.caption("Hebrew reads right to left: the text before the match is on the right. "
                       "References open the verse on SHEBANQ (BHSA 2021).")

        with tab2:
            show_diachronic(df, wc_per_book,
                            sections=_all_sections)
            if _disp:
                st.markdown("#### Most concentrated chapters")
                st.markdown(TH.html_table(pd.DataFrame(_disp["top_chapters"],
                             columns=["Chapter", "Matches", "Share of all matches"])
                             .assign(**{"Share of all matches": lambda d: d["Share of all matches"]
                                        .map("{:.1%}".format)})), unsafe_allow_html=True)

        with tab3:
            cols = ["ref","book","g_word","match","verse","lex","gloss","pdp","vs","vt","prs",
                    "gn","nu","ps","ph_function","cl_type","rela","language","period",
                    "node","shebanq"]
            # Map coded columns to full descriptive names
            code_maps = {"pdp":L_POS,"vs":L_VS,"vt":L_VT,"gn":L_GN,"nu":L_NU,"ps":L_PS,
                         "ph_function":L_PHFUN,"rela":L_CLREL}
            df_out = df[cols].copy()
            for c, m in code_maps.items():
                df_out[c] = df_out[c].map(lambda x, m=m: m.get(x, x))
            df_out["prs"] = df_out["prs"].map(lambda x: "" if x in ("absent", "n/a", "") else
                                              EN.value_label(INV, "word", "prs", x, with_count=False))
            df_out["cl_type"] = df_out["cl_type"].map(cltyp_label)   # compositional clause-type gloss
            df_out = df_out.rename(columns={
                "ref":"Reference","book":"Book","g_word":"Word","match":"Match","verse":"Verse",
                "lex":"Lexeme","gloss":"Gloss","prs":"Pronominal suffix","pdp":"Part of speech","vs":"Stem","vt":"Tense/form","gn":"Gender",
                "nu":"Number","ps":"Person","ph_function":"Function","cl_type":"Clause type",
                "rela":"Clause relation","language":"Language","period":"Period",
                "node":"Text-Fabric word node (BHSA 2021)","shebanq":"SHEBANQ link"})
            # utf-8-sig BOM so Hebrew displays correctly in Excel
            csv_bytes = df_out.to_csv(index=False).encode("utf-8-sig")
            import tf.parameters as _tfp; import tf as _tfmod
            _record = AN.search_record(
                {"single": "Single item", "structure": "Clause structure",
                 "sequence": "Clause sequence", "query": "Text-Fabric query"}[_res["mode"]],
                _res["query"], _res["scope"], n_total, _rate_line, _disp,
                getattr(_tfmod.parameters, "VERSION", "?"))
            d1, d2 = st.columns(2)
            with d1:
                st.download_button("Download results as CSV", csv_bytes,
                                   "hebrew_results.csv", "text/csv")
            with d2:
                st.download_button("Download the search record (.txt)",
                                   _record.encode("utf-8"), "hebrew_search_record.txt",
                                   "text/plain",
                                   help="Date, data version, scope, counts, rate, spread, and "
                                        "the search as a Text-Fabric query — for your notes "
                                        "or a footnote.")
            if len(df) < n_total:
                st.caption(f"The CSV holds the {len(df):,} listed matches; raise “Max results” "
                           f"(up to 1,000) or run the query in Text-Fabric for all {n_total:,}.")
            with st.expander("Search record"):
                st.code(_record, language=None)
            st.markdown(TH.html_table(df_out), unsafe_allow_html=True)

else:
    st.markdown("""
    <div class="welcome">
        <div style="font-size:3rem; margin-bottom:1rem;">𓀀</div>
        <div class="msg">
            Choose a search mode above, build your query, then press
            <strong>▶ Run Search</strong>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ── Credits / licence footer (always shown at the bottom of the app) ──────────
st.markdown("---")
st.markdown(
    '''<div class="footer">
    <b>Biblical Hebrew Research Tool</b> &nbsp;·&nbsp; © 2026 Andrey Pshenitskiy &nbsp;·&nbsp;
    <a href="mailto:andrey.pshenitskiy@gmail.com">andrey.pshenitskiy@gmail.com</a><br>
    Built on the <a href="https://doi.org/10.17026/dans-z6y-skyh" target="_blank">ETCBC / BHSA</a>
    dataset (CC BY-NC 4.0) via
    <a href="https://github.com/annotation/text-fabric" target="_blank">Text-Fabric</a>
    &nbsp;·&nbsp; text: Biblia Hebraica Stuttgartensia (Deutsche Bibelgesellschaft)<br>
    <span>Provided for academic / non-commercial research, AS IS, without warranty.
    Linguistic classifications reflect the author's scholarly judgement — verify against the sources.</span>
    </div>''',
    unsafe_allow_html=True)
