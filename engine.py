# Biblical Hebrew Research Tool — engine.py
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>.
# Academic / non-commercial research use, AS IS, without warranty.
# See COPYRIGHT_AND_DISCLAIMER.txt.
"""
Search core built on Text-Fabric's own search engine (api.S.search).

  * build_inventory(api) — every value that actually occurs for the features the
    builder exposes, with counts, so dropdowns are generated from the data.
  * validate(template, inv) — friendly warnings for values that never occur, or
    features used on a node type that never carries them.
  * run_template(...) — run a TF search template, scope it to a corpus, and turn
    result tuples into anchor + highlight words for the results/stats/export layer.

Nothing here imports Streamlit, so the engine can be tested and reused on its own.
"""
import contextlib
import difflib
import io
import re
from collections import Counter, defaultdict

# Features the guided builder / reference enumerate, per node type.
ENUM_SPEC = {
    "word": ["pdp", "sp", "vs", "vt", "st", "gn", "nu", "ps", "language",
             "prs", "prs_ps", "prs_nu", "prs_gn", "ls", "nametype",
             "pfm", "vbs", "vbe", "nme", "uvf"],
    "phrase": ["function", "typ", "det", "rela"],
    "phrase_atom": ["typ", "det", "rela"],
    "subphrase": ["rela"],
    "clause": ["typ", "rela", "domain", "kind", "txt"],
    "clause_atom": ["typ"],
    "lex": ["sp", "ls", "nametype", "language"],
}
# Morpheme code features and the feature holding their Hebrew realisation.
MORPH_FORM = {"prs": "g_prs_utf8", "pfm": "g_pfm_utf8", "vbs": "g_vbs_utf8",
              "vbe": "g_vbe_utf8", "nme": "g_nme_utf8", "uvf": "g_uvf_utf8"}
# Small closed sets read best in their natural order rather than by frequency.
CANONICAL_ORDER = {
    "ps": ["p1", "p2", "p3", "unknown", "NA"], "prs_ps": ["p1", "p2", "p3", "NA"],
    "nu": ["sg", "du", "pl", "unknown", "NA"], "prs_nu": ["sg", "pl", "NA"],
    "gn": ["m", "f", "unknown", "NA"], "prs_gn": ["m", "f", "unknown", "NA"],
    "st": ["a", "c", "e", "NA"], "domain": ["N", "Q", "D", "?"],
}
# Values that are bookkeeping rather than linguistic choices; listed last.
TRAILING = {"NA", "n/a", "absent", "unknown", "none", "?", ""}


def ensure_features(api, feats):
    """Load any of `feats` that exist in the dataset but are not loaded yet."""
    TF = getattr(api, "TF", None)
    if TF is None:
        return
    available = set(TF.features)
    want = [f for f in feats if f in available and not hasattr(api.F, f)
            and not hasattr(api.E, f)]
    if want:
        TF.load(want, add=True, silent="deep")


def build_inventory(api):
    """Census of the dataset: values + counts for every enumerated feature."""
    needed = sorted({f for fs in ENUM_SPEC.values() for f in fs}
                    | set(MORPH_FORM.values()) | {"otype", "language", "gloss"})
    ensure_features(api, needed)
    F = api.F
    counts = {}
    for otype, feats in ENUM_SPEC.items():
        for feat in feats:
            fobj = getattr(F, feat, None)
            if fobj is None:
                continue
            fl = dict(fobj.freqList(nodeTypes={otype}))
            if fl:
                counts[(otype, feat)] = fl

    # Hebrew realisation of each morpheme code (most frequent spelling).
    morph_forms = {}
    words = list(F.otype.s("word"))
    for feat, gfeat in MORPH_FORM.items():
        fo, go = getattr(F, feat, None), getattr(F, gfeat, None)
        if fo is None or go is None:
            continue
        acc = defaultdict(Counter)
        for w in words:
            code = fo.v(w)
            if code and code not in ("absent", "n/a"):
                form = go.v(w)
                if form:
                    acc[code][form] += 1
        morph_forms[feat] = {c: cnt.most_common(1)[0][0] for c, cnt in acc.items()}

    # Pronominal suffix forms: typical person/number/gender of each code.
    prs_meta = {}
    if all(hasattr(F, f) for f in ("prs", "prs_ps", "prs_nu", "prs_gn")):
        acc = defaultdict(Counter)
        for w in words:
            code = F.prs.v(w)
            if code and code not in ("absent", "n/a"):
                acc[code][(F.prs_ps.v(w), F.prs_nu.v(w), F.prs_gn.v(w))] += 1
        short = {"p1": "1", "p2": "2", "p3": "3", "sg": "s", "pl": "p",
                 "m": "m", "f": "f", "unknown": "c"}
        for code, cnt in acc.items():
            ps, nu, gn = cnt.most_common(1)[0][0]
            prs_meta[code] = f"{short.get(ps, '?')}{short.get(gn, '?')}{short.get(nu, '?')}"

    # Which language each verbal stem occurs in (to mark Aramaic-only stems).
    vs_lang = defaultdict(Counter)
    if hasattr(F, "vs") and hasattr(F, "language"):
        for w in words:
            v = F.vs.v(w)
            if v and v != "NA":
                vs_lang[v][F.language.v(w)] += 1

    # On which node types does each feature carry values (for validation).
    feature_otypes = defaultdict(set)
    for (otype, feat) in counts:
        feature_otypes[feat].add(otype)

    TF = getattr(api, "TF", None)
    return {
        "counts": counts,
        "morph_forms": morph_forms,
        "prs_meta": prs_meta,
        "vs_lang": {k: dict(v) for k, v in vs_lang.items()},
        "feature_otypes": {k: sorted(v) for k, v in feature_otypes.items()},
        "otypes": list(F.otype.all),
        "features": sorted(TF.features) if TF is not None else [],
    }


def options(inv, otype, feat, drop=()):
    """Values of a feature on a node type, most useful first."""
    vals = inv["counts"].get((otype, feat), {})
    order = CANONICAL_ORDER.get(feat)
    if order:
        out = [v for v in order if v in vals] + sorted(v for v in vals if v not in order)
    else:
        main = sorted((v for v in vals if v not in TRAILING), key=lambda v: -vals[v])
        tail = sorted((v for v in vals if v in TRAILING), key=lambda v: -vals[v])
        out = main + tail
    return [v for v in out if v not in drop]


def value_label(inv, otype, feat, code, with_count=True):
    """Readable label for a value, optionally with its corpus count."""
    import labels as LB
    base = LB.label(otype, feat, code, inv.get("morph_forms", {}).get(feat))
    if feat == "prs" and code in inv.get("prs_meta", {}):
        base = f"{base} · {inv['prs_meta'][code]}"
    if feat == "vs":
        langs = inv.get("vs_lang", {}).get(code, {})
        if langs and set(langs) == {"Aramaic"}:
            base = f"{base} (Aramaic)"
        elif langs.get("Aramaic") and langs.get("Hebrew"):
            base = f"{base} (Heb./Aram.)"
    if with_count:
        n = inv["counts"].get((otype, feat), {}).get(code)
        if n is not None:
            base = f"{base}  ·  {n:,}"
    return base


# ── Text-Fabric search templates ─────────────────────────────────────────────
_ATOM = re.compile(r"^(\s*)(?:([A-Za-z_]\w*):)?([A-Za-z_]\w*)(.*)$")
_COND = re.compile(r"^([A-Za-z_]\w*)([=#])(.+)$")
_FEATURE_REF = re.compile(r"([A-Za-z_]\w*)\s*(?:=|#|~|<|>)")
_EDGE_REF = re.compile(r"-([A-Za-z_]\w*)>")


def referenced_features(template):
    names = set(_FEATURE_REF.findall(template)) | set(_EDGE_REF.findall(template))
    for line in template.splitlines():  # bare feature names ("word gloss")
        m = _ATOM.match(line)
        if m and m.group(4):
            for tok in m.group(4).split():
                if re.fullmatch(r"[A-Za-z_]\w*", tok):
                    names.add(tok)
    return names


def validate(template, inv):
    """Learner-friendly warnings; TF itself reports structural errors."""
    warnings = []
    otypes = set(inv.get("otypes", []))
    for lineno, line in enumerate(template.splitlines(), 1):
        m = _ATOM.match(line)
        if not m or m.group(3) not in otypes:
            continue
        otype, rest = m.group(3), m.group(4) or ""
        for tok in re.split(r"(?<!\\)\s+", rest.strip()):
            c = _COND.match(tok)
            if not c:
                continue
            feat, values = c.group(1), c.group(3).replace("\\ ", " ")
            where = inv.get("feature_otypes", {}).get(feat)
            if where and otype not in where:
                warnings.append(
                    f"Line {lineno}: `{feat}` has no values on **{otype}** nodes "
                    f"(it occurs on: {', '.join(where)}), so this line can never match.")
                continue
            known = inv["counts"].get((otype, feat))
            if not known:
                continue
            for val in values.split("|"):
                if val not in known:
                    close = difflib.get_close_matches(val, list(known), n=3, cutoff=0.5)
                    hint = f" Did you mean: {', '.join(close)}?" if close else ""
                    warnings.append(
                        f"Line {lineno}: `{feat}={val}` never occurs on {otype} nodes.{hint}")
    return warnings


def _highlight_words(api, tup):
    """The words a result is *about*: the word nodes the template names.

    If the template names no word at all (e.g. only a phrase or clause), fall
    back to the words of the smallest unit in the result.
    """
    F, L = api.F, api.L
    hl = [n for n in tup if F.otype.v(n) == "word"]
    if hl:
        return sorted(set(hl))
    # No word named: show every phrase-level unit the template names …
    hl = [w for n in tup if F.otype.v(n) in ("phrase", "phrase_atom", "subphrase")
          for w in L.d(n, otype="word")]
    if hl:
        return sorted(set(hl))
    # … else the smallest textual unit (never a lexeme: it spans the whole Bible).
    units = [n for n in tup if F.otype.v(n) != "lex"]
    if not units:
        return [L.d(tup[0], otype="word")[0]]
    smallest = min(units, key=lambda n: len(L.d(n, otype="word")) or 10**9)
    return sorted(L.d(smallest, otype="word"))


def run_template(api, template, word_index, books_allowed=None, corpus_set=None,
                 max_results=200):
    """Run a TF search template and scope the results.

    Returns (rows, info). Each row: dict(anchor, highlight, book, chapter, verse,
    tuple). `info` carries counts (tuples, distinct matches, in scope) and any
    messages Text-Fabric printed (syntax errors etc.).
    """
    ensure_features(api, referenced_features(template))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            raw = api.S.search(template, silent="terse")
            raw = list(raw) if raw is not None else []
        except Exception as e:  # TF raises on some malformed templates
            print(f"{type(e).__name__}: {e}")
            raw = []
    messages = "\n".join(l for l in buf.getvalue().splitlines()
                         if l.strip() and not re.fullmatch(r"\s*[\d.]+s\s.*results?.*", l))

    # Word nodes are numbered in canonical text order, so sorting by the first
    # highlighted word gives biblical order regardless of the template's shape.
    raw.sort(key=lambda tup: min(tup))
    seen, in_scope = set(), []
    for tup in raw:
        hl = _highlight_words(api, tup)
        if not hl:
            continue
        key = tuple(hl)
        if key in seen:
            continue
        seen.add(key)
        anchor = hl[0]
        sec = word_index.get(anchor)
        if sec is None:
            continue
        if corpus_set is not None:
            if sec not in corpus_set:
                continue
        elif books_allowed is not None and sec[0] not in books_allowed:
            continue
        in_scope.append({"anchor": anchor, "highlight": hl, "book": sec[0],
                         "chapter": sec[1], "verse": sec[2], "tuple": tup})
    info = {"tuples": len(raw), "distinct": len(seen), "in_scope": len(in_scope),
            "messages": messages, "capped": len(in_scope) > max_results,
            # every in-scope match, so stats/charts use the full count, not the cap
            "sections": [(r["book"], r["chapter"], r["verse"]) for r in in_scope]}
    return in_scope[:max_results], info


# ── Precomputed inventory (saves loading ~30 features at start-up) ────────────
def save_inventory(inv, path):
    import json
    data = dict(inv)
    data["counts"] = {f"{o}|{f}": v for (o, f), v in inv["counts"].items()}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)


def load_inventory(path):
    import json
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    data["counts"] = {tuple(k.split("|", 1)): v for k, v in data["counts"].items()}
    return data
