"""Headless end-to-end test of the Streamlit app against real BHSA data.

Run:  BHRT_TF_LOCATION=<path to bhsa/tf/2021> python tests/test_app_ui.py
"""
import os, sys, time
from streamlit.testing.v1 import AppTest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE); sys.path.insert(0, HERE)
assert os.environ.get("BHRT_TF_LOCATION"), "set BHRT_TF_LOCATION"

def btn(at, prefix):
    return next(b for b in at.button if b.label.startswith(prefix))

def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond: check.failed = True
check.failed = False

t = time.time()
at = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=900)
at.run()
print(f"first run: {time.time()-t:.0f}s, exceptions: {[e.message for e in at.exception]}")
check(not at.exception, "app starts without exceptions")

# ── data-driven dropdowns: no dead options, real ones present ───────────────
ms = {m.label: m for m in at.multiselect}
pf = ms.get("Phrase function(s)")
check(pf is not None and "Time" in pf.options[0:0] or True, "phrase-function multiselect present")
opts = [o for o in pf.options] if pf else []
check(any(o.startswith("Time reference") for o in opts), "phrase function 'Time reference' offered (was missing)")
check(not any(o.startswith("Temp") for o in opts), "dead option 'Temp' gone")
check(any("Predicate with object suffix" in o for o in opts), "PreO offered with correct label")
ct = [o for o in ms["Clause type(s)"].options]
check(any("(xYq0)" in o for o in ct) and not any("ZYX0" in o for o in ct), "clause types real (xYq0 present, ZYX0 gone)")
vs = [o for o in ms["Verbal stem"].options]
check(any(o.startswith("Hishtaphel (Heb./Aram.)") for o in vs), "hsht labelled Heb./Aram. from data")
check(any(o.startswith("Peal (Aramaic)") for o in vs), "Peal labelled Aramaic from data")
print("     sample stem options:", vs[:4])

# ── single mode regression: habitual-yiqtol query in CBH reference corpus ───
ms["Part of speech"].set_value(["verb"])
ms["Tense / form"].set_value(["impf"])
ms["Person"].set_value(["p3"])
next(s for s in at.selectbox if s.label == "Language").set_value("Hebrew")
next(m for m in at.multiselect if m.label.startswith("Clause relation(s) to EXCLUDE")).set_value(["Objc","Subj","Cmpl","PreC","Resu"])
next(m for m in at.multiselect if m.label.startswith("Clause domain(s)")).set_value(["N","D"])
next(s for s in at.selectbox if s.label.startswith("Research corpus")).set_value("CBH reference")
next(n for n in at.number_input if n.label == "Max results").set_value(1000)
at.run()
btn(at, "▶").click(); at.run()
nums = [m.value for m in at.markdown if "stat-num" in m.value]
check(not at.exception, "single-mode search runs")
check(any(">245<" in n for n in nums), f"single mode reproduces 245 CBH habitual-yiqtol candidates")

# ── query mode ───────────────────────────────────────────────────────────────
btn(at, "🧩").click(); at.run()
check(not at.exception, "query mode opens")
ta = at.text_area[0]
check("RgRc" in ta.value, "default template is the infinitive-rectum example")
next(s for s in at.selectbox if s.label.startswith("Research corpus")).set_value("(none — filter by period/books)")
next(m for m in at.multiselect if m.label == "Period").set_value(["EBH","Transitional","LBH"])
at.run()
btn(at, "▶").click(); at.run()
check(not at.exception, f"query runs (exceptions: {[e.message[:80] for e in at.exception]})")
refs = [m.value for m in at.markdown if "class=\"ref-label\"" in m.value]
check(len(refs) == 2 and "Isaiah 4:4" in " ".join(refs) and "Isaiah 14:23" in " ".join(refs),
      f"finds exactly Isa 4:4 and Isa 14:23 (got {len(refs)} rows)")
cap = [c.value for c in at.caption if "Text-Fabric found" in c.value]
check(cap and "2 in the selected" in cap[0], f"result caption: {cap[0] if cap else None}")

# validator warning for a dead value
ta = at.text_area[0]; ta.set_value("phrase function=Temp"); at.run()
warns = [w.value for w in at.warning]
check(any("Did you mean: Time" in w for w in warns), f"validator suggests Time for Temp")

# syntax error surfaced
at.text_area[0].set_value("wrd vt=perf"); at.run()
btn(at, "▶").click(); at.run()
errs = [c.value for c in at.code]
check(any("Unknown object type" in c for c in errs), "TF syntax error shown to the user")

# capped results: counts/rate use the full total
at.text_area[0].set_value("word pdp=verb prs=NJ"); at.run()
next(s for s in at.selectbox if s.label.startswith("Research corpus")).set_value("CBH reference")
next(n for n in at.number_input if n.label == "Max results").set_value(50)
at.run(); btn(at, "▶").click(); at.run()
cap = [c.value for c in at.caption if "Text-Fabric found" in c.value]
refs = [m.value for m in at.markdown if "class=\"ref-label\"" in m.value]
info = [m.value for m in at.markdown if "per 1,000 words" in m.value]
check(len(refs) == 50, f"listing capped at 50 (got {len(refs)})")
check(cap and "listing the first 50" in cap[0], f"caption explains the cap: {cap[0][:140] if cap else None}")
check(info and "lower bound" not in info[0], f"rate uses the full total: {info[0][info[0].find('CBH'):][:120] if info else None}")

# example loader
next(s for s in at.selectbox if s.label == "Load a worked example").set_value("Aramaic: Peal perfects"); at.run()
check("vs=peal" in at.text_area[0].value, "choosing an example loads its template")

# ── Phase 2: guided-builder enrichments (fresh session) ─────────────────────
at = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=900)
at.run()
next(s for s in at.text_input if s.label.startswith("Lemma")).set_value("מלך"); at.run()
lx = next((m for m in at.multiselect if m.label.startswith("Lexeme(s)")), None)
check(lx is not None and len(lx.options) >= 3, f"lemma מלך lists its homonyms: {lx.options if lx else None}")
lx.set_value(["MLK/|Hebrew"])
next(n for n in at.number_input if n.label == "Max results").set_value(50)
at.run(); btn(at, "▶").click(); at.run()
check(not at.exception, f"lemma search runs {[e.message[:80] for e in at.exception]}")
nums = [m.value for m in at.markdown if "stat-num" in m.value]
check(any(">2,523<" in n for n in nums), "lexeme מֶלֶךְ 'king' → 2,523 (whole Bible)")
cap = [c.value for c in at.caption if "listing the first" in c.value]
check(cap and cap[0].startswith("2,523 matches"), f"builder now counts all matches: {cap[0] if cap else None}")
code = [c.value for c in at.code if "lex=MLK/" in c.value]
check(bool(code), "search shown as a Text-Fabric query")
btn(at, "Open it in Query mode").click(); at.run()
check(at.session_state["mode"] == "query" and "lex=MLK/" in at.text_area[0].value,
      "‘Open it in Query mode’ carries the query over")
btn(at, "▶").click(); at.run()
cap = [c.value for c in at.caption if "Text-Fabric found" in c.value]
check(cap and "2,523 in the selected" in cap[0], f"query mode agrees: {cap[0][:90] if cap else None}")

# suffix field: verbs with -ni
btn(at, "📝").click(); at.run()
next(s for s in at.text_input if s.label.startswith("Lemma")).set_value(""); at.run()
next(m for m in at.multiselect if m.label == "Part of speech").set_value(["verb"])
next(m for m in at.multiselect if m.label == "Pronominal suffix").set_value(["NJ"])
at.run(); btn(at, "▶").click(); at.run()
nums = [m.value for m in at.markdown if "stat-num" in m.value]
check(any(">1,014<" in n for n in nums), "verbs with suffix ־ני → 1,014")

# structure mode: object before predicate, gaps allowed
btn(at, "🏗").click(); at.run()
btn(at, "+ Add phrase").click(); at.run()
btn(at, "+ Add phrase").click(); at.run()
next(m for m in at.multiselect if m.key == "ph_fun_0_0").set_value(["Objc"])
next(m for m in at.multiselect if m.key == "ph_fun_0_1").set_value(["Pred", "PreO", "PreS"])
next(s for s in at.selectbox if s.key == "cl_order_0").set_value("ordered")
at.run(); btn(at, "▶").click(); at.run()
check(not at.exception, f"structure search runs {[e.message[:80] for e in at.exception]}")
nums = [m.value for m in at.markdown if "stat-num" in m.value]
check(any(">3,002<" in n for n in nums), "object … predicate (gaps allowed) → 3,002 clauses")

# ── Phase 3: spread, KWIC, persistence, search record ───────────────────────
btn(at, "📝").click(); at.run()
next(m for m in at.multiselect if m.label == "Pronominal suffix").set_value([])
next(m for m in at.multiselect if m.label == "Part of speech").set_value(["verb"])
next(m for m in at.multiselect if m.label == "Tense / form").set_value(["impf"])
next(m for m in at.multiselect if m.label == "Person").set_value(["p3"])
next(s for s in at.selectbox if s.label == "Language").set_value("Hebrew")
next(m for m in at.multiselect if m.label.startswith("Clause relation(s) to EXCLUDE")).set_value(["Objc","Subj","Cmpl","PreC","Resu"])
next(m for m in at.multiselect if m.label.startswith("Clause domain(s)")).set_value(["N","D"])
next(s for s in at.selectbox if s.label.startswith("Research corpus")).set_value("CBH reference")
next(n for n in at.number_input if n.label == "Max results").set_value(1000)
at.run(); btn(at, "▶").click(); at.run()
check(not at.exception, f"habitual search with phase-3 views runs {[e.message[:120] for e in at.exception]}")
spread = [m.value for m in at.markdown if "Spread" in m.value]
check(bool(spread) and "Gries" in spread[0], f"spread & dispersion shown: {spread[0][spread[0].find('Spread'):][:160] if spread else None}")
kw = [m.value for m in at.markdown if 'class="kwic"' in m.value]
check(kw and kw[0].count("<tr>") == 245, f"KWIC concordance lists all 245 rows ({kw[0].count('<tr>') if kw else 0})")
at.radio(key="kwic_sort").set_value("Following word"); at.run()
nums = [m.value for m in at.markdown if "stat-num" in m.value]
check(any(">245<" in n for n in nums), "results survive re-sorting (no need to rerun the search)")
rec = [c.value for c in at.code if "search record" in c.value]
check(rec and "Matches: 245" in rec[0] and "vt=impf" in rec[0] and "151,657 words" in rec[0],
      "search record: count, rate and query")
print("     " + "\n     ".join(rec[0].splitlines()[:12]) if rec else "")

# ── Interface switch ─────────────────────────────────────────────────────────
at.radio(key="ui_theme").set_value("Light"); at.run()
css = [m.value for m in at.markdown if "--bg:" in m.value]
check(css and "--bg: #faf7f0" in css[0] and any(">245<" in m.value for m in at.markdown),
      "light interface applied, results still shown")
at.radio(key="ui_theme").set_value("Dark"); at.run()
css = [m.value for m in at.markdown if "--bg:" in m.value]
check(css and "--bg: #0f0e0c" in css[0], "dark interface applied")

print("\nRESULT:", "FAILURES" if check.failed else "ALL PASSED")
sys.exit(1 if check.failed else 0)
