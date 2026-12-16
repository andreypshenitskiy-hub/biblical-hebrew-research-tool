"""
corpora.py — Corpus definitions for diachronic Biblical Hebrew research.

Encodes Polzin's minimum-consensus P corpora (Pg, Ps) as verse sets,
plus CBH and LBH reference corpora, resolvable to ETCBC/BHSA verse nodes.

Source of Pg/Ps lists:
    Robert Polzin, Late Biblical Hebrew: Toward an Historical Typology of
    Biblical Hebrew Prose (HSM 12; Missoula: Scholars Press, 1976), 88-90, 101-102.

Half-verse note: Polzin assigns some half-verses (e.g. Gen 2:4a). This module
includes the WHOLE verse whenever any part of it belongs to the corpus.
Affected verses are ~30 of ~1,250 — negligible for frequency comparison,
but state this approximation in your methodology section.

Usage:
    from corpora import build_corpus_nodes, CORPORA
    corpus_nodes = build_corpus_nodes(A, T, F, L)   # dict: name -> set of verse nodes
    # then: verse_node in corpus_nodes["Polzin Pg"]
"""
#
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>. Academic / non-commercial research use, AS IS,
# without warranty. Corpus & source-critical definitions reflect the author's
# scholarly judgement. See COPYRIGHT_AND_DISCLAIMER.txt for full notices.


# ---------------------------------------------------------------------------
# Verse-range specification format:
#   { "BookName": [ "chapter", "chapter:v", "chapter:v1-v2", ... ] }
# A bare chapter string means the whole chapter.
# Book names use ETCBC conventions (underscores, e.g. "1_Chronicles").
# ---------------------------------------------------------------------------

POLZIN_PG = {
    "Genesis": [
        "1", "2:1-4",                      # 1:1-2:4a
        "5:1-28", "5:30-32",
        "6:9-22",
        "7:6", "7:11", "7:13-16", "7:18-21", "7:24",
        "8:1-2", "8:3-5", "8:13-19",       # 8:1-2a,3b-5,13a,14-19
        "9:1-17", "9:28-29",
        "10:1", "10:2-7", "10:20", "10:22-23", "10:31-32",
        "11:10-27", "11:31-32",
        "12:4-5",                           # 12:4b,5
        "13:6", "13:11-12",                 # 13:6,11b,12aba
        "16:1", "16:3", "16:15-16",
        "17",
        "19:29",
        "21:2-5",                           # 21:2b-5
        "23",
        "25:7-10", "25:12-17", "25:19-20", "25:26",
        "26:34-35",
        "27:46",
        "28:1-9",
        "35:9-13", "35:15", "35:22-29",     # 35:22b-29
        "36:1-2", "36:6-8",
        "37:1-2",
        "41:46",
        "46:6-7",
        "47:27-28",                         # 47:27b-28
        "48:3-6",
        "49:1", "49:29-33",
        "50:12-13",
    ],
    "Exodus": [
        "1:1-5", "1:7", "1:13-14",
        "2:23-25",                          # 2:23b-25
        "6:2-12",
        "7:1-13", "7:19-20", "7:21-22",     # 7:20aa,21b
        "9:8-12",
        "12:1", "12:3-20", "12:28", "12:40-41",
        "16:1-3", "16:6-7", "16:9-14",      # 16:9-13a,14
        "19:1",
        "24:15-18",                         # 24:15b-18a
        "25", "26", "27", "28",
    ],
    "Leviticus": [
        "9:1-24",                           # 9:1-4a,5-10a,11-17a,18-22,23b,24b
    ],
    "Numbers": [
        "1:1-47",
        "2",
        "3:5-10", "3:14-25", "3:27-30", "3:32-39",
        "8:5-22",
        "10:11-12",
        "13:1-2", "13:25-26", "13:32",
        "14:1-2", "14:5-7", "14:10", "14:26-29", "14:35-38",
        "20:2-4", "20:6-8", "20:10-12", "20:22-29",
        "22:1",                             # 22:1b
        "27:12-14",
    ],
    "Deuteronomy": [
        "34:1", "34:7-9",
    ],
}

POLZIN_PS = {
    "Genesis": [
        "46:8-27",
    ],
    "Exodus": [
        "6:13-30",
        "11:9-10",
        "12:42", "12:51",
        "16:8",
        "29:21", "29:38-42",
        "30",
        "31:1-11", "31:14-17",              # 31:14b-17
        "35:4-35",
        "36", "37", "38", "39",
        "40:1-16", "40:18-38",
    ],
    "Leviticus": [
        "8",
        "10:6-7", "10:12-20",
    ],
    "Numbers": [
        "1:48-53",
        "3:1-4", "3:26", "3:31-32", "3:40-43", "3:46-51",
        "4",
        "7",
        "8:23-26",
        "9",
        "10:13-28",
        "16:8-11", "16:16-17", "16:32",
        "27:1-11",
    ],
}

# Whole-book reference corpora (conventional assignments).
# CBH prose reference: the classical narrative core.
CBH_BOOKS = ["Genesis", "Exodus", "Joshua", "Judges",
             "1_Samuel", "2_Samuel", "1_Kings", "2_Kings"]

# CBH with the P-bearing books removed (Genesis & Exodus hold nearly all of Pg/Ps),
# so this set is effectively P-free and does not overlap the P corpus.
CBH_PFREE_BOOKS = ["Joshua", "Judges", "1_Samuel", "2_Samuel", "1_Kings", "2_Kings"]

# LBH core corpus (undisputed post-exilic books).
LBH_BOOKS = ["Ezra", "Nehemiah", "1_Chronicles", "2_Chronicles", "Esther", "Daniel"]

# Ph = Holiness Code (Polzin's explicit definition: Lev 17-26).
POLZIN_PH = {"Leviticus": ["17", "18", "19", "20", "21", "22", "23", "24", "25", "26"]}

# Pt = remaining priestly laws. Polzin defines Pt conceptually but gives no
# verse inventory (he excluded it from analysis). Operationalized here as the
# Leviticus legal blocks outside Pg/Ps/Ph: the sacrificial torot (Lev 1-7)
# and the purity laws (Lev 11-16). Lev 27 (appendix, often judged a late
# supplement) is included but easy to remove if you prefer a stricter Pt.
POLZIN_PT = {"Leviticus": ["1", "2", "3", "4", "5", "6", "7",
                           "11", "12", "13", "14", "15", "16",
                           "27"]}


# ---------------------------------------------------------------------------
# Resolution to BHSA verse nodes
# ---------------------------------------------------------------------------

def _parse_spec(spec):
    """'9' -> (9, None, None); '9:5' -> (9,5,5); '9:5-10' -> (9,5,10)."""
    if ":" not in spec:
        return int(spec), None, None
    ch, vv = spec.split(":")
    if "-" in vv:
        v1, v2 = vv.split("-")
        return int(ch), int(v1), int(v2)
    return int(ch), int(vv), int(vv)


def _verses_of_book(T, F, L, book_name):
    """Yield (verse_node, chapter, verse) for one book, using T.sectionFromNode."""
    for b in F.otype.s("book"):
        if T.sectionFromNode(b)[0] == book_name:
            for v in L.d(b, otype="verse"):
                _, ch, vs = T.sectionFromNode(v)
                yield v, ch, vs
            return


def resolve_ranges(T, F, L, book_ranges):
    """Resolve a {book: [range specs] or None} dict to a set of verse nodes."""
    nodes = set()
    for book, specs in book_ranges.items():
        verses = list(_verses_of_book(T, F, L, book))
        if specs is None:  # whole book
            nodes.update(v for v, _, _ in verses)
            continue
        parsed = [_parse_spec(s) for s in specs]
        for v, ch, vs in verses:
            for pch, v1, v2 in parsed:
                if ch == pch and (v1 is None or v1 <= vs <= v2):
                    nodes.add(v)
                    break
    return nodes


def build_corpus_nodes(A, T, F, L):
    """Build all corpora as verse-node sets. Call once, cache with @st.cache_resource."""
    corpora = {
        "Polzin Pg":  resolve_ranges(T, F, L, POLZIN_PG),
        "Polzin Ps":  resolve_ranges(T, F, L, POLZIN_PS),
        "Polzin Ph (Holiness Code)": resolve_ranges(T, F, L, POLZIN_PH),
        "Polzin Pt (priestly laws)":  resolve_ranges(T, F, L, POLZIN_PT),
        "CBH reference": resolve_ranges(T, F, L, {b: None for b in CBH_BOOKS}),
        "CBH P-free (Josh–Kings)": resolve_ranges(T, F, L, {b: None for b in CBH_PFREE_BOOKS}),
        "LBH reference": resolve_ranges(T, F, L, {b: None for b in LBH_BOOKS}),
    }
    # Combined units for headline comparisons
    corpora["P narrative (Pg+Ps)"] = corpora["Polzin Pg"] | corpora["Polzin Ps"]
    corpora["P all (Pg+Ps+Ph+Pt)"] = (corpora["P narrative (Pg+Ps)"]
                                      | corpora["Polzin Ph (Holiness Code)"]
                                      | corpora["Polzin Pt (priestly laws)"])
    return corpora


def corpus_size_words(corpus_nodes, L):
    """Word count of a corpus — the denominator for normalized frequencies."""
    return sum(len(L.d(v, otype="word")) for v in corpus_nodes)


def normalized_rate(hits, corpus_nodes, L, per=1000):
    """Hits per `per` words in the corpus."""
    n = corpus_size_words(corpus_nodes, L)
    return (hits / n * per) if n else 0.0
