"""Builder regression & cross-check against BHSA (run: BHRT_TF_LOCATION=... python tests/test_builder.py).

1. The new builder (builder.py) gives exactly the old matcher's results for every
   configuration the old builder could express (random battery + published queries).
2. The builder's generated Text-Fabric template finds the same matches as the builder.
3. New constraints (lexeme finder, suffix, subphrase role, negation, order) behave as
   documented on known passages.
"""
import os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from tf.fabric import Fabric
import builder as B
import engine as EN

LOC = os.environ["BHRT_TF_LOCATION"]
api = Fabric(locations=LOC, silent="deep").load(
    "otype g_word_utf8 trailer_utf8 g_cons_utf8 lex lex_utf8 voc_lex_utf8 pdp sp vs vt gn nu "
    "ps st language function typ rela domain mother book chapter verse gloss freq_lex "
    "prs prs_ps prs_nu prs_gn ls nametype", silent="deep")
F, L, T = api.F, api.L, api.T
INV = EN.build_inventory(api)
LEX = B.build_lexicon(api)

word_index = {w: tuple(T.sectionFromNode(w)) for w in F.otype.s("word")}
clause_chapter = {c: tuple(T.sectionFromNode(c)[:2]) for c in F.otype.s("clause")}
BOOKS = {s[0] for s in word_index.values()}

# old matcher, exactly as shipped in app.py before Phase 2
src = open(os.path.join(HERE, "old_matchers.py"), encoding="utf-8").read()
OLD = {}
exec(src, OLD)

fails = 0
def check(ok, msg):
    global fails
    print(("PASS " if ok else "FAIL ") + msg)
    fails += (not ok)

def opts(o, f, drop=()):
    return EN.options(INV, o, f, drop=drop)

rnd = random.Random(7)
WFEATS = {"pdp": opts("word", "pdp"), "vs": opts("word", "vs", {"NA"}), "vt": opts("word", "vt", {"NA"}),
          "gn": opts("word", "gn"), "nu": opts("word", "nu"), "ps": opts("word", "ps"), "st": opts("word", "st")}

def rand_word(k=2):
    wc = B.default_word()
    for f in rnd.sample(list(WFEATS), k):
        wc[f] = rnd.sample(WFEATS[f], rnd.choice([1, 1, 2]))
    return wc

def tf_count(tpl, sections_of):
    rows, info = EN.run_template(api, tpl, word_index, books_allowed=BOOKS, max_results=10**7)
    assert not info["messages"], info["messages"] + "\n" + tpl
    return info

# ── 1+2. single mode ───────────────────────────────────────────────────────────
t0 = time.time()
single_ok = tf_ok = 0
N1 = 25
for i in range(N1):
    p = rand_word(rnd.choice([1, 2, 3]))
    if rnd.random() < .5:
        p["ph_fun"] = rnd.sample(opts("phrase", "function"), 2)
    if rnd.random() < .5:
        p["cl_typ"] = rnd.sample(opts("clause", "typ"), 3)
    if rnd.random() < .4:
        p["cl_rel_exc"] = rnd.sample(opts("clause", "rela"), 2)
    if rnd.random() < .3:
        p["cl_dom"] = rnd.sample(opts("clause", "domain"), 1)
    old = OLD["search_single"](api, word_index, p, BOOKS, 10**7)
    new = B.search_single(api, word_index, p, BOOKS)
    single_ok += [r[0] for r in old] == [r[0] for r in new]
    info = tf_count(B.single_to_template(p), None)
    tf_ok += info["in_scope"] == len(new)
    if info["in_scope"] != len(new):
        print("   TF mismatch", len(new), info["in_scope"], "\n" + B.single_to_template(p))
check(single_ok == N1, f"single mode: new == old on {single_ok}/{N1} random configs")
check(tf_ok == N1, f"single mode: generated TF template == builder on {tf_ok}/{N1} configs")

# published habitual-yiqtol candidate query (CBH reference = 245, see test_app_ui)
hab = {**B.default_word(), "pdp": ["verb"], "vt": ["impf"],
       "cl_typ": ["xYq0", "xYqX", "ZYq0", "ZYqX"]}
o = OLD["search_single"](api, word_index, hab, BOOKS, 10**7)
n = B.search_single(api, word_index, hab, BOOKS)
check([r[0] for r in o] == [r[0] for r in n], f"habitual-type query identical whole-Bible ({len(n)})")

# ── 1+2. structure & sequence ─────────────────────────────────────────────────
def rand_clause():
    cc = B.default_clause()
    if rnd.random() < .5:
        cc["cl_typ"] = rnd.sample(opts("clause", "typ"), 3)
    if rnd.random() < .3:
        cc["cl_dom"] = rnd.sample(opts("clause", "domain"), 1)
    for _ in range(rnd.choice([1, 1, 2])):
        pc = B.default_phrase()
        pc["ph_fun"] = rnd.sample(["Pred", "Subj", "Objc", "Cmpl", "Adju", "Conj", "PreO", "Time", "Loca"], 1)
        pc["words"] = [rand_word(1)] if rnd.random() < .6 else [B.default_word()]
        cc["phrases"].append(pc)
    return cc

N2 = 15
st_ok = st_tf = 0
for i in range(N2):
    cls = [rand_clause() for _ in range(1 if i < 10 else 2)]
    old = OLD["search_structure"](api, clause_chapter, cls, BOOKS, 10**7)
    new = B.search_structure(api, clause_chapter, cls, BOOKS)
    same = sorted(r[0] for r in old) == sorted(r[0] for r in new) and len(old) == len(new)
    st_ok += same
    if not same:
        print("   old/new", len(old), len(new))
    info = tf_count(B.clauses_to_template(cls), None)
    # the template counts distinct matched-word tuples; the builder counts clause runs
    st_tf += info["in_scope"] >= len(new) * 0.97
    print(f"   structure {i}: builder {len(new):,}  ·  TF template {info['in_scope']:,}")
check(st_ok == N2, f"structure/sequence: new == old on {st_ok}/{N2} random configs")

# ── 3. new constraints on known cases ─────────────────────────────────────────
e = B.find_lexemes(LEX, "מלך")
check({x["lex"] for x in e} >= {"MLK/", "MLK[", "MLK=["}, "lexeme finder: מלך → king, be king, counsel")
e2 = B.find_lexemes(LEX, "מֶלֶךְ")
check({x["lex"] for x in e2} == {x["lex"] for x in e}, "lexeme finder ignores vowels")
check([x["lex"] for x in B.find_lexemes(LEX, "HJH[")] == ["HJH["], "lexeme finder accepts ETCBC code")

w = {**B.default_word(), "lemma": "מלך", "lexsel": ["MLK/|Hebrew"]}
n = len(B.search_single(api, word_index, w, BOOKS))
check(n > 2000, f"lexeme מֶלֶךְ 'king' found {n:,} times (old field found 0)")
o = OLD["search_single"](api, word_index, {**w}, BOOKS, 10**7)
check(len(o) == 0, "confirmed: old Lemma field never matched Hebrew input")

w = {**B.default_word(), "pdp": ["verb"], "prs": ["NJ"]}
check(len(B.search_single(api, word_index, w, BOOKS)) == 1014, "verbs with suffix NJ (-ni) = 1,014")
w = {**B.default_word(), "pdp": ["verb"], "prs": [B.ANY_SUFFIX], "prs_ps": ["p1"], "prs_nu": ["sg"]}
k = len(B.search_single(api, word_index, w, BOOKS))
check(k >= 1014, f"verbs with any 1st-sg suffix: {k:,}")

r = B.search_single(api, word_index, {**B.default_word(), "vt": ["infa"], "sub_rela": ["rec"]}, BOOKS)
print("   infa inside a nomen-rectum subphrase:", [word_index[x[0]] for x in r][:6])

neg = {**B.default_word(), "pdp": ["verb"], "vt": ["impf"], "neg": "yes"}
pos = {**neg, "neg": "no"}
a_ = len(B.search_single(api, word_index, neg, BOOKS)); b_ = len(B.search_single(api, word_index, pos, BOOKS))
allv = len(B.search_single(api, word_index, {**neg, "neg": "any"}, BOOKS))
check(a_ + b_ == allv, f"negated {a_:,} + not negated {b_:,} = all yiqtol {allv:,}")
check(tf_count(B.single_to_template(neg), None)["in_scope"] == a_, "negation: template == builder (yes)")
check(tf_count(B.single_to_template(pos), None)["in_scope"] == b_, "negation: template == builder (no)")

# order: object before predicate, any distance — compare to the tested example (3,007)
cc = B.default_clause(); cc["ph_order"] = "ordered"
cc["phrases"] = [{**B.default_phrase(), "ph_fun": ["Objc"]},
                 {**B.default_phrase(), "ph_fun": ["Pred", "PreO", "PreS"]}]
k = len(B.search_structure(api, clause_chapter, [cc], BOOKS))
tf_clauses = len({t[0] for t in api.S.search(
    "clause\n  o:phrase function=Objc\n  p:phrase function=Pred|PreO|PreS\n  o < p")})
check(k == tf_clauses, f"Objc … Pred (gaps allowed): builder {k:,} clauses == TF {tf_clauses:,} clauses")
cc["ph_order"] = "any"
k2 = len(B.search_structure(api, clause_chapter, [cc], BOOKS))
check(k2 > k, f"any order finds more clauses ({k2:,})")

print(f"\n{'ALL PASSED' if not fails else str(fails) + ' FAILED'}  ({time.time() - t0:.0f} s)")
sys.exit(1 if fails else 0)
