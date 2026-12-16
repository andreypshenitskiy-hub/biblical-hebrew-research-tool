# Biblical Hebrew Research Tool

A free research application for the syntax and diachrony of Biblical Hebrew,
built on the ETCBC/BHSA database (via Text-Fabric) with a Streamlit interface.

## What it does

- **Four search modes**
  - *Single item* — one word by morphology, with optional phrase and clause context.
  - *Clause structure* — a clause built from phrase slots, each with word constraints.
  - *Clause sequence* — adjacent clauses, each with its own structure.
  - *Query (Text-Fabric)* — a full search template: any feature on any unit (word,
    subphrase, phrase, clause, lexeme …), relations such as *inside*, *before*,
    *mother of* (syntactic parent), and negation. Ships with tested worked examples,
    a quick guide, and a reference of every feature value with its count.
- **Guided builder** with exact lemma search (Hebrew with or without vowels, or ETCBC
  code; homonyms listed with glosses), English-gloss search, pronominal suffixes,
  lexical sets, proper-noun types, position in a construct chain, clause negation, and
  phrase/word order (adjacent, with gaps, or any order). Every builder search can be
  shown as the equivalent Text-Fabric query and opened in Query mode.
- **Exact counts**: all matches are counted; only the listing is limited by "Max results".
- **Multi-select everywhere**: values chosen within one field are OR'd; fields are AND'd.
- **Options generated from the data**: every dropdown lists exactly the values that
  occur in BHSA, with readable names (from BHSA's documentation) and occurrence counts.
- **Research corpora**: Polzin's P strata (Pg, Ps, Ph, Pt) and CBH/LBH reference
  corpora, with normalised frequencies (per 1,000 words) and a diachronic chart.
- **Spread and concentration**: books, chapters and verses attested, the largest single
  book and chapter, and Gries's DP (dispersion across books, in proportion to book size).
- **Concordance (KWIC)**: every match centred, sortable by form or by neighbouring word,
  with links to the verse on SHEBANQ.
- **Citable export**: CSV with fully named columns, Text-Fabric node numbers and SHEBANQ
  links (opens correctly in Excel), plus a search record — date, data version, scope,
  counts, rate, spread and the search as a Text-Fabric query — for notes and footnotes.
- **Dark or light interface** (switch at the top right; kept in the page address, so a
  bookmark remembers it). All text colours meet WCAG AA contrast in both.
- Results stay on screen while you sort, re-chart or export; they change only when you
  run a new search.

## Files

| file | role |
|---|---|
| `app.py` | the user interface |
| `builder.py` | the guided builder's matching (lexemes, suffixes, negation, order) and its translation into a Text-Fabric query |
| `engine.py` | query-mode core on Text-Fabric's engine; the data inventory behind the dropdowns |
| `analysis.py` | spread/dispersion, KWIC, SHEBANQ links, search record |
| `theme.py` | dark and light colour schemes |
| `labels.py` | readable names for ETCBC codes |
| `query_help.py` | worked examples and quick guide for the query mode |
| `corpora.py` | research-corpus definitions (Polzin P strata + reference corpora) |
| `tests/` | automated tests against the real data |
| `.streamlit/config.toml` | accent colour for Streamlit's own controls |
| `run_hebrew_tool.bat` | one-click launcher for Windows |
| `requirements.txt` | Python dependencies |

## Quick start (Windows)

1. Put all files in one folder (keep the `tests` subfolder inside it).
2. Double-click **`run_hebrew_tool.bat`**.

The first run creates a local environment, installs dependencies, downloads the
BHSA dataset (~1 GB, once) and opens the app in your browser.

## Manual run (any OS)

```bash
pip install -r requirements.txt
python -c "from tf.app import use; use('etcbc/bhsa')"   # first time only
streamlit run app.py
```

### Using a local copy of the data

To run from a BHSA folder you already have (offline, or a custom location), point
the app at the `tf/<version>` directory:

```bash
BHRT_TF_LOCATION=/path/to/bhsa/tf/2021 streamlit run app.py      # macOS/Linux
set BHRT_TF_LOCATION=C:\path\to\bhsa\tf\2021 && streamlit run app.py   # Windows
```

## Tests

```bash
export BHRT_TF_LOCATION=/path/to/bhsa/tf/2021
python tests/test_app_ui.py     # drives the app headlessly on the real data
python tests/test_builder.py    # builder == previous version; builder == its TF query
python tests/test_examples.py   # every worked example runs and finds results
python tests/test_theme.py      # colour contrast in both interfaces
```

## Data and licence

The ETCBC/BHSA dataset is CC BY-NC 4.0 (DOI 10.17026/dans-z6y-skyh) and is
downloaded by Text-Fabric, not redistributed here. See `COPYRIGHT_AND_DISCLAIMER.txt`.
