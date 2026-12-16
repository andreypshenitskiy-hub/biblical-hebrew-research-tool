# Biblical Hebrew Research Tool — builder.py
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>.
# Academic / non-commercial research use, AS IS, without warranty.
# See COPYRIGHT_AND_DISCLAIMER.txt.
"""
The guided builder's matching logic (Single item / Clause structure / Clause sequence).

  * Lexicon: find lexemes from Hebrew (with or without vowels) or ETCBC codes, and
    tell homonyms apart (מלך "be king" vs מלך "counsel").
  * word_matches / clause_match_words: the matchers, with suffix, lexical-set,
    proper-noun, subphrase-role, gloss and negation constraints, and a choice of
    order for phrases in a clause and words in a phrase.
  * search_single / search_structure: return EVERY match, so counts and rates are
    exact; the app lists the first N.
  * to_template: the same search written as a Text-Fabric query, to inspect, cite,
    or extend in Query mode.

No Streamlit here, so everything can be tested on its own.
"""
import re
from collections import defaultdict

# ── Hebrew normalisation & lexicon ────────────────────────────────────────────
_FINAL = str.maketrans("ךםןףץ", "כמנפצ")
_LETTER = re.compile(r"[א-ת]")


def norm_heb(s):
    """Consonants only (vowels, accents, ETCBC marks dropped), final forms unified."""
    return "".join(_LETTER.findall(s or "")).translate(_FINAL)


def has_hebrew(s):
    return bool(_LETTER.search(s or ""))


def build_lexicon(api):
    """Index of all lexemes: by consonants and by ETCBC code."""
    F = api.F
    by_cons, by_code = defaultdict(list), defaultdict(list)
    for lx in F.otype.s("lex"):
        e = {"key": f"{F.lex.v(lx)}|{F.language.v(lx)}", "lex": F.lex.v(lx),
             "language": F.language.v(lx), "sp": F.sp.v(lx), "gloss": F.gloss.v(lx) or "",
             "freq": F.freq_lex.v(lx) or 0,
             "voc": F.voc_lex_utf8.v(lx) or F.lex_utf8.v(lx) or "",
             "cons": norm_heb(F.lex_utf8.v(lx))}
        by_cons[e["cons"]].append(e)
        by_code[e["lex"].upper()].append(e)
    for d in (by_cons, by_code):
        for v in d.values():
            v.sort(key=lambda e: -e["freq"])
    entries = {e["key"]: e for v in by_code.values() for e in v}
    return {"by_cons": dict(by_cons), "by_code": dict(by_code), "entries": entries}


def find_lexemes(lexicon, text):
    """Lexemes for a comma/space-separated list of Hebrew forms or ETCBC codes."""
    out, seen = [], set()
    for part in re.split(r"[,;\s]+", (text or "").strip()):
        if not part:
            continue
        hits = (lexicon["by_cons"].get(norm_heb(part), []) if has_hebrew(part)
                else lexicon["by_code"].get(part.upper(), []))
        for e in hits:
            if e["key"] not in seen:
                seen.add(e["key"])
                out.append(e)
    return out


def lex_label(e, sp_label=lambda c: c):
    lang = "" if e["language"] == "Hebrew" else f" ({e['language']})"
    return f"{e['voc']} — {e['gloss']} · {sp_label(e['sp'])}{lang} · {e['lex']} · {e['freq']:,}×"


# ── Constraint helpers ────────────────────────────────────────────────────────
ANY_SUFFIX, NO_SUFFIX = "__any__", "__none__"
WORD_ENUMS = ["pdp", "vs", "vt", "gn", "nu", "ps", "st", "language",
              "ls", "prs_ps", "prs_nu", "prs_gn"]
ORDER_OPTS = {"adjacent": "next to each other, in this order",
              "ordered": "in this order, gaps allowed",
              "any": "any order"}
NEG_OPTS = {"any": "Any", "yes": "Negated (contains לֹא / אַל / בַּל …)",
            "no": "Not negated"}


def allowed_set(v):
    """None = no filter; else the set of allowed values (accepts str, list, 'any')."""
    if v in ("any", "", None):
        return None
    if isinstance(v, (list, tuple, set)):
        vals = [x for x in v if x not in ("any", "")]
        return set(vals) if vals else None
    return {v}


def default_word():
    return {"lemma": "", "lexsel": [], "consonantal": "", "vocalized": "", "gloss": "",
            "pdp": [], "vs": [], "vt": [], "gn": [], "nu": [], "ps": [], "st": [],
            "language": "any", "ls": [], "nametype": [], "prs": [],
            "prs_ps": [], "prs_nu": [], "prs_gn": [], "sub_rela": []}


def default_phrase():
    return {"ph_fun": [], "ph_typ": [], "w_order": "adjacent", "words": [default_word()]}


def default_clause():
    return {"cl_typ": [], "cl_rel": [], "cl_dom": [], "neg": "any",
            "ph_order": "adjacent", "phrases": []}


def is_word_constrained(wc):
    if any((wc.get(k) or "").strip() for k in ("lemma", "consonantal", "vocalized", "gloss")):
        return True
    return any(allowed_set(wc.get(f)) for f in WORD_ENUMS + ["nametype", "prs", "sub_rela"])


def is_phrase_constrained(pc):
    if allowed_set(pc.get("ph_fun")) or allowed_set(pc.get("ph_typ")):
        return True
    return any(is_word_constrained(wc) for wc in pc.get("words", []))


def is_clause_constrained(cc):
    if allowed_set(cc.get("cl_typ")) or allowed_set(cc.get("cl_rel")) \
            or allowed_set(cc.get("cl_dom")) or cc.get("neg", "any") != "any":
        return True
    return any(is_phrase_constrained(pc) for pc in cc.get("phrases", []))


# ── Matchers ──────────────────────────────────────────────────────────────────
def word_matches(api, w, wc):
    F, L = api.F, api.L
    if (wc.get("lemma") or "").strip():
        if f"{F.lex.v(w)}|{F.language.v(w)}" not in set(wc.get("lexsel") or []):
            return False
    if (wc.get("consonantal") or "").strip() and \
            wc["consonantal"].strip() not in (F.g_cons_utf8.v(w) or ""):
        return False
    if (wc.get("vocalized") or "").strip() and \
            wc["vocalized"].strip() not in (F.g_word_utf8.v(w) or ""):
        return False
    if (wc.get("gloss") or "").strip() and \
            wc["gloss"].strip().lower() not in (F.gloss.v(w) or "").lower():
        return False
    for feat in WORD_ENUMS:
        a = allowed_set(wc.get(feat))
        if a and getattr(F, feat).v(w) not in a:
            return False
    a = allowed_set(wc.get("nametype"))
    if a and not a & set((F.nametype.v(w) or "").split(",")):
        return False
    a = allowed_set(wc.get("prs"))
    if a:
        p = F.prs.v(w)
        has = p not in ("absent", "n/a", None)
        if not ((ANY_SUFFIX in a and has) or (NO_SUFFIX in a and not has) or p in a):
            return False
    a = allowed_set(wc.get("sub_rela"))
    if a and not any(F.rela.v(s) in a for s in L.u(w, otype="subphrase")):
        return False
    return True


def match_slots(units, cons, test, order="adjacent"):
    """Assign each constraint to a unit (adjacent / ordered with gaps / any order).
    `test(unit, constraint)` returns a list of matched words or None.
    Returns the concatenated matched words of the first assignment, or None."""
    n = len(cons)
    if n == 0:
        return []
    if order == "adjacent":
        for s in range(len(units) - n + 1):
            out = []
            for i in range(n):
                m = test(units[s + i], cons[i])
                if m is None:
                    break
                out.extend(m)
            else:
                return out
        return None

    def rec(i, start, used):
        if i == n:
            return []
        rng = range(start, len(units)) if order == "ordered" else range(len(units))
        for j in rng:
            if j in used:
                continue
            m = test(units[j], cons[i])
            if m is None:
                continue
            rest = rec(i + 1, j + 1, used | {j})
            if rest is not None:
                return m + rest
        return None
    return rec(0, 0, frozenset())


def phrase_match_words(api, ph, pc):
    F = api.F
    a = allowed_set(pc.get("ph_fun"))
    if a and F.function.v(ph) not in a:
        return None
    a = allowed_set(pc.get("ph_typ"))
    if a and F.typ.v(ph) not in a:
        return None
    wcons = [wc for wc in pc.get("words", []) if is_word_constrained(wc)]
    if not wcons:
        return []
    words = api.L.d(ph, otype="word")
    return match_slots(words, wcons, lambda w, wc: [w] if word_matches(api, w, wc) else None,
                       pc.get("w_order", "adjacent"))


def clause_negated(api, cl):
    F = api.F
    return any(F.function.v(p) == "Nega" for p in api.L.d(cl, otype="phrase"))


def clause_match_words(api, cl, cc):
    """Matched words if the clause matches; [] if matched without word constraints;
    None if no match."""
    F = api.F
    for key, feat in (("cl_typ", "typ"), ("cl_rel", "rela"), ("cl_dom", "domain")):
        a = allowed_set(cc.get(key))
        if a and getattr(F, feat).v(cl) not in a:
            return None
    neg = cc.get("neg", "any")
    if neg != "any" and clause_negated(api, cl) != (neg == "yes"):
        return None
    pcons = [pc for pc in cc.get("phrases", []) if is_phrase_constrained(pc)]
    if not pcons:
        return []
    phrases = api.L.d(cl, otype="phrase")
    return match_slots(phrases, pcons, lambda p, pc: phrase_match_words(api, p, pc),
                       cc.get("ph_order", "adjacent"))


# ── Searches (uncapped: every match is returned) ─────────────────────────────
def search_single(api, word_index, params, books_allowed, corpus_set=None):
    F, L = api.F, api.L
    wc = {k: params.get(k) for k in default_word()}
    ph_fun, ph_typ = allowed_set(params.get("ph_fun")), allowed_set(params.get("ph_typ"))
    cl_typ = allowed_set(params.get("cl_typ"))
    rel_inc = allowed_set(params.get("cl_rel_inc"))
    rel_exc = allowed_set(params.get("cl_rel_exc")) or set()
    dom = allowed_set(params.get("cl_dom"))
    neg = params.get("neg", "any")
    results = []
    for w, (book, chapter, verse) in word_index.items():
        if book not in books_allowed:
            continue
        if corpus_set is not None and (book, chapter, verse) not in corpus_set:
            continue
        if not word_matches(api, w, wc):
            continue
        if ph_fun or ph_typ:
            ph = L.u(w, otype="phrase")
            if not ph:
                continue
            if ph_fun and F.function.v(ph[0]) not in ph_fun:
                continue
            if ph_typ and F.typ.v(ph[0]) not in ph_typ:
                continue
        if cl_typ or rel_inc or rel_exc or dom or neg != "any":
            cl = L.u(w, otype="clause")
            if not cl:
                continue
            cl = cl[0]
            rela = F.rela.v(cl)
            if cl_typ and F.typ.v(cl) not in cl_typ:
                continue
            if rel_inc and rela not in rel_inc:
                continue
            if rela in rel_exc:
                continue
            if dom and F.domain.v(cl) not in dom:
                continue
            if neg != "any" and clause_negated(api, cl) != (neg == "yes"):
                continue
        results.append((w, book, chapter, verse))
    return results


def search_structure(api, clause_chapter, clause_constraints, books_allowed,
                     corpus_set=None):
    """Runs of adjacent clauses (same chapter) matching the constraints in order."""
    F, L, T = api.F, api.L, api.T
    active = [cc for cc in clause_constraints if is_clause_constrained(cc)]
    if not active:
        return []
    by_chapter = defaultdict(list)
    for cl, (book, chapter) in clause_chapter.items():
        if book in books_allowed:
            by_chapter[(book, chapter)].append(cl)
    results, n = [], len(active)
    for key in sorted(by_chapter, key=lambda k: min(by_chapter[k])):
        cls = sorted(by_chapter[key])
        for i in range(len(cls) - n + 1):
            matched = []
            for j in range(n):
                mw = clause_match_words(api, cls[i + j], active[j])
                if mw is None:
                    break
                matched.extend(mw)
            else:
                span = [w for cl in cls[i:i + n] for w in L.d(cl, otype="word")]
                if matched:
                    anchor, highlight = matched[0], list(matched)
                else:
                    verbs = [w for w in span if F.pdp.v(w) == "verb"]
                    anchor, highlight = (verbs[0] if verbs else span[0]), span
                sec = T.sectionFromNode(anchor)
                if not (sec and len(sec) >= 3):
                    continue
                if corpus_set is not None and tuple(sec[:3]) not in corpus_set:
                    continue
                results.append((anchor, sec[0], sec[1], sec[2], cls[i:i + n], highlight))
    return results


# ── Builder state → Text-Fabric template ──────────────────────────────────────
def _alt(vals):
    return "|".join(sorted(vals))


def _contains(s):
    """A literal substring as a TF regex value (no spaces allowed in TF values)."""
    return re.escape(s.strip()).replace("\\ ", ".").replace(" ", ".")


def word_line(wc, name):
    parts = []
    if (wc.get("lemma") or "").strip():
        sel = list(wc.get("lexsel") or [])
        if not sel:
            parts.append("lex=NO_SUCH_LEXEME")
        else:
            parts.append("lex=" + _alt({k.split("|")[0] for k in sel}))
            langs = {k.split("|")[1] for k in sel}
            if len(langs) == 1:
                parts.append("language=" + langs.pop())
    for key, feat in (("consonantal", "g_cons_utf8"), ("vocalized", "g_word_utf8")):
        if (wc.get(key) or "").strip():
            parts.append(f"{feat}~{_contains(wc[key])}")
    if (wc.get("gloss") or "").strip():
        parts.append(f"gloss~(?i){_contains(wc['gloss'])}")
    for feat in WORD_ENUMS:
        a = allowed_set(wc.get(feat))
        if a and not (feat == "language" and any(p.startswith("language=") for p in parts)):
            parts.append(f"{feat}={_alt(a)}")
    a = allowed_set(wc.get("nametype"))
    if a:
        parts.append("nametype~(^|,)(" + _alt(a) + ")(,|$)")
    a = allowed_set(wc.get("prs"))
    if a:
        real = a - {ANY_SUFFIX, NO_SUFFIX}
        if ANY_SUFFIX in a and NO_SUFFIX in a:
            pass
        elif ANY_SUFFIX in a:
            parts.append("prs#absent|n/a")
        elif NO_SUFFIX in a:
            parts.append("prs=" + _alt(real | {"absent", "n/a"}))
        else:
            parts.append("prs=" + _alt(real))
    return f"{name}:word" + ("" if not parts else " " + " ".join(parts))


def _word_block(wc, name, indent):
    pad = "  " * indent
    sub = allowed_set(wc.get("sub_rela"))
    if sub:
        return [f"{pad}subphrase rela={_alt(sub)}", f"{pad}  {word_line(wc, name)}"]
    return [pad + word_line(wc, name)]


def _rel(order):
    return {"adjacent": "<:", "ordered": "<", "any": "#"}[order]


def _neg_block(neg, indent):
    pad = "  " * indent
    if neg == "yes":
        return [f"{pad}  phrase function=Nega"]
    if neg == "no":
        return [f"{pad}/without/", f"{pad}  phrase function=Nega", f"{pad}/-/"]
    return []


def single_to_template(p):
    """Single-item mode → template (one result per word, as in the builder)."""
    lines = []
    cl_parts = []
    a = allowed_set(p.get("cl_typ"))
    if a:
        cl_parts.append(f"typ={_alt(a)}")
    inc, exc = allowed_set(p.get("cl_rel_inc")), allowed_set(p.get("cl_rel_exc")) or set()
    if inc:
        inc = inc - exc
        cl_parts.append("rela=" + (_alt(inc) if inc else "NO_SUCH_VALUE"))
    elif exc:
        cl_parts.append(f"rela#{_alt(exc)}")
    a = allowed_set(p.get("cl_dom"))
    if a:
        cl_parts.append(f"domain={_alt(a)}")
    neg = p.get("neg", "any")
    depth = 0
    if cl_parts or neg != "any":
        lines.append("c:clause" + ("" if not cl_parts else " " + " ".join(cl_parts)))
        lines += _neg_block(neg, 0)
        depth = 1
    ph_parts = []
    for key, feat in (("ph_fun", "function"), ("ph_typ", "typ")):
        a = allowed_set(p.get(key))
        if a:
            ph_parts.append(f"{feat}={_alt(a)}")
    if ph_parts:
        lines.append("  " * depth + "p:phrase " + " ".join(ph_parts))
        depth += 1
    wc = {k: p.get(k) for k in default_word()}
    lines += _word_block(wc, "w", depth)
    return "\n".join(lines)


def clauses_to_template(clauses):
    """Structure / sequence mode → template. Phrase and word order follow the
    builder's settings; successive clauses are adjacent (<:) as in the builder."""
    active = [cc for cc in clauses if is_clause_constrained(cc)]
    lines = []
    for ci, cc in enumerate(active, 1):
        parts = []
        for key, feat in (("cl_typ", "typ"), ("cl_rel", "rela"), ("cl_dom", "domain")):
            a = allowed_set(cc.get(key))
            if a:
                parts.append(f"{feat}={_alt(a)}")
        lines.append(f"c{ci}:clause" + ("" if not parts else " " + " ".join(parts)))
        lines += _neg_block(cc.get("neg", "any"), 0)
        pnames = []
        for pi, pc in enumerate([pc for pc in cc.get("phrases", [])
                                 if is_phrase_constrained(pc)], 1):
            pn = f"c{ci}p{pi}"
            pnames.append(pn)
            pp = []
            for key, feat in (("ph_fun", "function"), ("ph_typ", "typ")):
                a = allowed_set(pc.get(key))
                if a:
                    pp.append(f"{feat}={_alt(a)}")
            lines.append(f"  {pn}:phrase" + ("" if not pp else " " + " ".join(pp)))
            wnames = []
            for wi, wc in enumerate([w for w in pc.get("words", [])
                                     if is_word_constrained(w)], 1):
                wn = f"{pn}w{wi}"
                wnames.append(wn)
                lines += _word_block(wc, wn, 2)
            r = _rel(pc.get("w_order", "adjacent"))
            lines += [f"  {a} {r} {b}" for a, b in zip(wnames, wnames[1:])]
            if r == "#" and len(wnames) > 2:
                lines += [f"  {a} # {b}" for i, a in enumerate(wnames)
                          for b in wnames[i + 2:]]
        r = _rel(cc.get("ph_order", "adjacent"))
        lines += [f"  {a} {r} {b}" for a, b in zip(pnames, pnames[1:])]
        if r == "#" and len(pnames) > 2:
            lines += [f"  {a} # {b}" for i, a in enumerate(pnames) for b in pnames[i + 2:]]
    for i in range(1, len(active)):
        lines.append(f"c{i} <: c{i + 1}")
    return "\n".join(lines)


def save_lexicon(lexicon, path):
    import json
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(list(lexicon["entries"].values()), fh, ensure_ascii=False)


def load_lexicon(path):
    """Rebuild the lexicon from a saved entry list (no lexeme features needed)."""
    import json
    with open(path, encoding="utf-8") as fh:
        entries = json.load(fh)
    by_cons, by_code = defaultdict(list), defaultdict(list)
    for e in entries:
        by_cons[e.get("cons") or norm_heb(e["voc"])].append(e)
        by_code[e["lex"].upper()].append(e)
    for d in (by_cons, by_code):
        for v in d.values():
            v.sort(key=lambda e: -e["freq"])
    return {"by_cons": dict(by_cons), "by_code": dict(by_code),
            "entries": {e["key"]: e for e in entries}}


EXTRA_WORD_FEATURES = {"ls": "ls", "nametype": "nametype", "prs_ps": "prs_ps",
                       "prs_nu": "prs_nu", "prs_gn": "prs_gn"}


def features_needed(word_constraints):
    """Optional features a set of word constraints needs loaded (lean mode)."""
    need = set()
    for wc in word_constraints:
        for key, feat in EXTRA_WORD_FEATURES.items():
            if allowed_set(wc.get(key)):
                need.add(feat)
    return sorted(need)


def all_word_constraints(clauses):
    return [wc for cc in clauses for pc in cc.get("phrases", []) for wc in pc.get("words", [])]
