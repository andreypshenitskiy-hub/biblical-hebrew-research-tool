# Biblical Hebrew Research Tool — analysis.py
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>.
# Academic / non-commercial research use, AS IS, without warranty.
# See COPYRIGHT_AND_DISCLAIMER.txt.
"""
Result analysis that does not depend on Streamlit:

  * dispersion(...)  — how evenly a feature is spread: books / chapters / verses
    attested, the largest single book and chapter, and Gries's DP across books.
  * kwic(...)        — key-word-in-context split of a verse around the match.
  * shebanq_url(...) — a link to the verse on SHEBANQ (same BHSA version).
  * search_record(...) — a plain-text record of the search for notes and citation.
"""
import datetime
from collections import Counter
from urllib.parse import urlencode

BHSA_VERSION = "2021"
TOOL_VERSION = "2.0 (December 2026)"


def dispersion(sections, part_sizes):
    """sections: (book, chapter, verse) of every match.
    part_sizes: {book: number of words searched in that book} (the scope).
    Gries's DP (deviation of proportions): 0 = spread exactly in proportion to the
    size of each book; values near 1 = concentrated in few books."""
    n = len(sections)
    if not n:
        return None
    books = Counter(s[0] for s in sections)
    chapters = Counter((s[0], s[1]) for s in sections)
    verses = {tuple(s[:3]) for s in sections}
    total = sum(part_sizes.values()) or 1
    dp = 0.5 * sum(abs(books.get(b, 0) / n - size / total) for b, size in part_sizes.items())
    dp += 0.5 * sum(c / n for b, c in books.items() if b not in part_sizes)
    smallest = min((v for v in part_sizes.values() if v), default=total) / total
    dp_norm = dp / (1 - smallest) if smallest < 1 else 0.0
    (tb, tbn), = books.most_common(1)
    (tc, tcn), = chapters.most_common(1)
    return {
        "matches": n, "books": len(books), "books_in_scope": len(part_sizes),
        "chapters": len(chapters), "verses": len(verses),
        "top_book": tb, "top_book_n": tbn, "top_book_share": tbn / n,
        "top_chapter": f"{tc[0]} {tc[1]}", "top_chapter_n": tcn, "top_chapter_share": tcn / n,
        "dp": dp, "dp_norm": min(dp_norm, 1.0),
        "top_chapters": [(f"{b} {c}", k, k / n) for (b, c), k in chapters.most_common(10)],
    }


def kwic(F, verse_words, highlight):
    """Preceding text, matched span (matched words marked), following text."""
    hl = [i for i, w in enumerate(verse_words) if w in highlight]
    if not hl:
        return "", "", ""
    a, b = hl[0], hl[-1]
    txt = lambda ws: " ".join(F.g_word_utf8.v(w) or "" for w in ws)
    return txt(verse_words[:a]), txt(verse_words[a:b + 1]), txt(verse_words[b + 1:])


# SHEBANQ names books in Latin (BHSA's own `book` feature); the tool shows English.
LATIN_BOOK = {
    "Numbers": "Numeri", "Deuteronomy": "Deuteronomium", "Joshua": "Josua",
    "Judges": "Judices", "1_Samuel": "Samuel_I", "2_Samuel": "Samuel_II",
    "1_Kings": "Reges_I", "2_Kings": "Reges_II", "Isaiah": "Jesaia", "Jeremiah": "Jeremia",
    "Ezekiel": "Ezechiel", "Obadiah": "Obadia", "Jonah": "Jona", "Micah": "Micha",
    "Habakkuk": "Habakuk", "Zephaniah": "Zephania", "Zechariah": "Sacharia",
    "Malachi": "Maleachi", "Psalms": "Psalmi", "Job": "Iob", "Proverbs": "Proverbia",
    "Song_of_songs": "Canticum", "Lamentations": "Threni", "Ezra": "Esra",
    "Nehemiah": "Nehemia", "1_Chronicles": "Chronica_I", "2_Chronicles": "Chronica_II"}


def shebanq_url(book, chapter, verse):
    """Verse link in the format the BHSA Text-Fabric app itself uses (webUrl)."""
    return "https://shebanq.ancient-data.org/hebrew/text?" + urlencode(
        {"book": LATIN_BOOK.get(book, book), "chapter": chapter, "verse": verse,
         "version": BHSA_VERSION, "mr": "m", "qw": "q", "tp": "txt_p", "tr": "hb",
         "wget": "v", "qget": "v", "nget": "vt"})


def search_record(mode, query, scope, n_total, rate_line, disp, tf_version):
    lines = [
        "Biblical Hebrew Research Tool — search record",
        f"Date: {datetime.date.today().isoformat()}",
        f"Tool: Biblical Hebrew Research Tool by Andrey Pshenitskiy, version {TOOL_VERSION}",
        f"Data: ETCBC BHSA version {BHSA_VERSION} via Text-Fabric {tf_version}",
        f"Search mode: {mode}",
        f"Scope: {scope}",
        f"Matches: {n_total:,}",
    ]
    if rate_line:
        lines.append(f"Rate: {rate_line}")
    if disp:
        lines += [
            f"Spread: {disp['books']} of {disp['books_in_scope']} books, "
            f"{disp['chapters']:,} chapters, {disp['verses']:,} verses",
            f"Largest book: {disp['top_book']} ({disp['top_book_share']:.0%}); largest "
            f"chapter: {disp['top_chapter']} ({disp['top_chapter_share']:.0%})",
            f"Dispersion across books (Gries's DP, normalised): {disp['dp_norm']:.3f}",
        ]
    lines += ["", "Search, as a Text-Fabric query (reproducible in Text-Fabric or this tool):",
              "", query or "(not expressible)", "",
              "Data citation: Roorda, D. et al., BHSA (Biblia Hebraica Stuttgartensia "
              "Amstelodamensis), ETCBC, https://doi.org/10.17026/dans-z6y-skyh (CC BY-NC 4.0)."]
    return "\n".join(lines) + "\n"
