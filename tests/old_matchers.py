"""Pre-Phase-2 builder matchers, frozen verbatim from app.py for regression tests."""
# ── Match helpers ─────────────────────────────────────────────────────────────
def word_matches(F, w, wc):
    if wc.get("lemma")       and wc["lemma"].strip()       not in (F.lex.v(w) or ""):          return False
    if wc.get("consonantal") and wc["consonantal"].strip() not in (F.g_cons_utf8.v(w) or ""):  return False
    if wc.get("vocalized")   and wc["vocalized"].strip()   not in (F.g_word_utf8.v(w) or ""):  return False
    for feat in ["pdp","vs","vt","gn","nu","ps","st","language"]:
        allowed = _allowed_set(wc.get(feat))
        if allowed and getattr(F, feat).v(w) not in allowed:
            return False
    return True

def phrase_matches(F, L, ph, pc):
    _fun=_allowed_set(pc.get("ph_fun"))
    if _fun and F.function.v(ph) not in _fun: return False
    _typ=_allowed_set(pc.get("ph_typ"))
    if _typ and F.typ.v(ph) not in _typ: return False
    words_in_phrase = L.d(ph, otype="word")
    # Each word constraint must match the NEXT word in sequence (strict adjacency)
    word_constraints = [wc for wc in pc.get("words",[]) if is_word_constrained(wc)]
    if not word_constraints:
        return True
    # Find first matching position
    for start in range(len(words_in_phrase)):
        if start + len(word_constraints) > len(words_in_phrase):
            break
        if all(word_matches(F, words_in_phrase[start+i], word_constraints[i])
               for i in range(len(word_constraints))):
            return True
    return False

def clause_matches(F, L, cl, cc):
    _t=_allowed_set(cc.get("cl_typ"))
    if _t and F.typ.v(cl) not in _t: return False
    _r=_allowed_set(cc.get("cl_rel"))
    if _r and F.rela.v(cl) not in _r: return False
    _d=_allowed_set(cc.get("cl_dom"))
    if _d and F.domain.v(cl) not in _d: return False
    phrase_constraints = [pc for pc in cc.get("phrases",[]) if is_phrase_constrained(pc)]
    if not phrase_constraints:
        return True
    phrases_in_clause = L.d(cl, otype="phrase")
    # Each phrase constraint must match the NEXT phrase in sequence
    for start in range(len(phrases_in_clause)):
        if start + len(phrase_constraints) > len(phrases_in_clause):
            break
        if all(phrase_matches(F, L, phrases_in_clause[start+i], phrase_constraints[i])
               for i in range(len(phrase_constraints))):
            return True
    return False

def is_word_constrained(wc):
    if wc.get("lemma") or wc.get("consonantal") or wc.get("vocalized"): return True
    for feat in ["pdp","vs","vt","gn","nu","ps","st","language"]:
        if _allowed_set(wc.get(feat)): return True
    return False

def is_phrase_constrained(pc):
    if pc.get("ph_fun","any") not in ("any",""): return True
    if pc.get("ph_typ","any") not in ("any",""): return True
    for wc in pc.get("words",[]):
        if is_word_constrained(wc): return True
    return False

def is_clause_constrained(cc):
    if _allowed_set(cc.get("cl_typ")): return True
    if _allowed_set(cc.get("cl_rel")): return True
    if _allowed_set(cc.get("cl_dom")): return True
    for pc in cc.get("phrases",[]):
        if is_phrase_constrained(pc): return True
    return False

# --- Match functions that return the ACTUAL matched words (not clause-initial) ---
def phrase_match_words(F, L, ph, pc):
    """Matched word nodes if phrase matches; [] if matched with no word constraint; None if no match."""
    _fun=_allowed_set(pc.get("ph_fun"))
    if _fun and F.function.v(ph) not in _fun: return None
    _typ=_allowed_set(pc.get("ph_typ"))
    if _typ and F.typ.v(ph) not in _typ: return None
    words_in_phrase = L.d(ph, otype="word")
    wcons = [wc for wc in pc.get("words",[]) if is_word_constrained(wc)]
    if not wcons: return []
    for start in range(len(words_in_phrase)):
        if start + len(wcons) > len(words_in_phrase): break
        window = [words_in_phrase[start+i] for i in range(len(wcons))]
        if all(word_matches(F, window[i], wcons[i]) for i in range(len(wcons))):
            return window
    return None

def clause_match_words(F, L, cl, cc):
    """Matched word nodes if clause matches; [] if matched by type/rel only; None if no match."""
    _t=_allowed_set(cc.get("cl_typ"))
    if _t and F.typ.v(cl) not in _t: return None
    _r=_allowed_set(cc.get("cl_rel"))
    if _r and F.rela.v(cl) not in _r: return None
    _dom = _allowed_set(cc.get("cl_dom"))
    if _dom and F.domain.v(cl) not in _dom: return None
    pcons = [pc for pc in cc.get("phrases",[]) if is_phrase_constrained(pc)]
    if not pcons: return []
    phrases_in_clause = L.d(cl, otype="phrase")
    for start in range(len(phrases_in_clause)):
        if start + len(pcons) > len(phrases_in_clause): break
        window = [phrases_in_clause[start+i] for i in range(len(pcons))]
        matched, ok = [], True
        for i in range(len(pcons)):
            mw = phrase_match_words(F, L, window[i], pcons[i])
            if mw is None: ok = False; break
            matched.extend(mw)
        if ok: return matched
    return None

# ── Search engines ────────────────────────────────────────────────────────────
def _allowed_set(v):
    """None = no filter; else a set of allowed values. Accepts str, list, or 'any'."""
    if v in ("any","",None): return None
    if isinstance(v,(list,tuple,set)):
        vals=[x for x in v if x not in ("any","")]
        return set(vals) if vals else None
    return {v}

def search_single(api, word_index, params, books_allowed, max_r, corpus_set=None):
    F, L = api.F, api.L
    results = []
    for w, (book, chapter, verse) in word_index.items():
        if book not in books_allowed: continue
        if corpus_set is not None and (book, chapter, verse) not in corpus_set: continue
        wc = {k: params.get(k,"any") for k in ["lemma","consonantal","vocalized",
              "pdp","vs","vt","gn","nu","ps","st","language"]}
        if not word_matches(F, w, wc): continue
        ph_fun = _allowed_set(params.get("ph_fun"))
        ph_typ = _allowed_set(params.get("ph_typ"))
        if ph_fun or ph_typ:
            phrases = L.u(w, otype="phrase")
            if not phrases: continue
            if ph_fun and F.function.v(phrases[0]) not in ph_fun: continue
            if ph_typ and F.typ.v(phrases[0]) not in ph_typ: continue
        cl_typ  = _allowed_set(params.get("cl_typ"))
        rel_inc = _allowed_set(params.get("cl_rel_inc"))
        rel_exc = set(x for x in (params.get("cl_rel_exc") or []) if x not in ("any",""))
        dom_allowed = _allowed_set(params.get("cl_dom"))
        if cl_typ or rel_inc or rel_exc or dom_allowed:
            clauses = L.u(w, otype="clause")
            if not clauses: continue
            rela = F.rela.v(clauses[0])
            if cl_typ and F.typ.v(clauses[0]) not in cl_typ: continue
            if rel_inc and rela not in rel_inc: continue
            if rel_exc and rela in rel_exc: continue
            if dom_allowed and F.domain.v(clauses[0]) not in dom_allowed: continue
        results.append((w, book, chapter, verse))
        if len(results) >= max_r: break
    return results

def search_structure(api, clause_chapter, clause_constraints, books_allowed, max_r,
                     corpus_set=None):
    """Search for a sequence of adjacent clauses matching the constraints."""
    F, L, T = api.F, api.L, api.T

    active = [cc for cc in clause_constraints if is_clause_constrained(cc)]
    if not active:
        return []

    # Group clauses by (book, chapter)
    chapter_clauses = {}
    for cl, (book, chapter) in clause_chapter.items():
        if book not in books_allowed: continue
        key = (book, chapter)
        if key not in chapter_clauses:
            chapter_clauses[key] = []
        chapter_clauses[key].append(cl)

    # Sort clauses within each chapter by node order (node order = text order in TF)
    for key in chapter_clauses:
        chapter_clauses[key].sort()

    results = []
    n = len(active)

    for (book, chapter), cls in chapter_clauses.items():
        if len(cls) < n: continue
        for i in range(len(cls) - n + 1):
            # Check n consecutive clauses, collecting the words that actually matched
            matched_words, ok = [], True
            for j in range(n):
                mw = clause_match_words(F, L, cls[i+j], active[j])
                if mw is None:
                    ok = False; break
                matched_words.extend(mw)
            if not ok:
                continue
            # Anchor = first matched constrained word; fall back to clause predicate / first word
            span_words = []
            for cl in cls[i:i+n]:
                span_words.extend(L.d(cl, otype="word"))
            if matched_words:
                anchor = matched_words[0]
                highlight = list(matched_words)
            else:
                # matched by clause type/rel only: anchor on predicate verb if present
                verbs = [w for w in span_words if F.pdp.v(w) == "verb"]
                anchor = verbs[0] if verbs else span_words[0]
                highlight = span_words          # highlight the whole matched clause span
            sec = T.sectionFromNode(anchor)
            if not (sec and len(sec) >= 3):
                continue
            if corpus_set is not None and (sec[0], sec[1], sec[2]) not in corpus_set:
                continue
            results.append((anchor, sec[0], sec[1], sec[2], cls[i:i+n], highlight))
            if len(results) >= max_r: break
        if len(results) >= max_r: break
    return results

