# Biblical Hebrew Research Tool — query_help.py
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>.
# Academic / non-commercial research use, AS IS, without warranty.
# See COPYRIGHT_AND_DISCLAIMER.txt.
"""Worked examples and a quick guide for the Text-Fabric query mode.

Every example here is tested against BHSA 2021 (see tests/test_examples.py).
"""

# name → (template, explanation)
EXAMPLES = {
    "Infinitive absolute as nomen rectum (Isa 4:4; 14:23)": (
        "reg:word st=c\n"
        "c:clause rela=RgRc\n"
        "  inf:word vt=infa\n"
        "c -mother> reg",
        "ETCBC links a construct noun to an infinitive rectum through a clause with "
        "relation RgRc (regens/rectum connection) whose mother is the construct word. "
        "Change vt=infa to vt=infa|infc to include infinitive construct recta "
        "(e.g. עֵת סְפוֹד, Qoh 3:4)."),
    "Periphrastic היה + participle (two adjacent phrases)": (
        "clause domain=N|D\n"
        "  p1:phrase function=Pred\n"
        "    word lex=HJH[ pdp=verb\n"
        "  p2:phrase function=PreC\n"
        "    word pdp=verb vt=ptca\n"
        "  p1 <: p2",
        "p1 <: p2 means phrase p2 begins right after p1 ends. Replace <: with < to "
        "allow material in between (e.g. an intervening subject)."),
    "Verbs with the 1cs object suffix ־נִי": (
        "word pdp=verb prs=NJ",
        "prs holds the suffix form (NJ = ־נִי); prs_ps, prs_nu and prs_gn hold its "
        "person, number and gender. Such verbs sit in phrases with function PreO "
        "(predicate with object suffix), not Pred."),
    "Construct chains whose rectum begins with a proper noun": (
        "np:phrase\n"
        "  reg:word st=c\n"
        "  sp:subphrase rela=rec\n"
        "    w:word pdp=nmpr\n"
        "  sp -mother> reg\n"
        "  sp =: w",
        "A subphrase with rela=rec is the nomen rectum; its mother edge points to the "
        "regens word. sp =: w means the rectum starts with the proper noun. Drop that "
        "last line to allow the proper noun anywhere in the rectum."),
    "Wayyiqtol clauses without an explicit subject phrase": (
        "clause typ=Way0|WayX\n"
        "/without/\n"
        "  phrase function=Subj\n"
        "/-/",
        "/without/ … /-/ keeps only the clauses that do NOT contain what is written "
        "inside the block."),
    "Object fronted before the predicate": (
        "clause\n"
        "  o:phrase function=Objc\n"
        "  p:phrase function=Pred|PreO|PreS\n"
        "  o < p",
        "o < p: the object phrase comes somewhere before the predicate phrase in the "
        "same clause."),
    "Verbs glossed 'weep' (search by English gloss)": (
        "lex gloss~weep\n"
        "  word pdp=verb",
        "gloss lives on lexeme (lex) nodes, and every word sits 'inside' its lexeme. "
        "~ is a regular-expression match."),
    "Rare verbs (lexemes attested fewer than 5 times)": (
        "word pdp=verb freq_lex<5",
        "freq_lex is the number of occurrences of the word's lexeme in the whole "
        "Hebrew Bible."),
    "Interrogative הֲ": (
        "word lex=H=",
        "ETCBC separates homographs with '=' marks: H is the article, H= the "
        "interrogative he. (pdp=inrg would also catch מָה and לָמָּה.)"),
    "Aramaic: Peal perfects": (
        "word language=Aramaic vs=peal vt=perf",
        "The Aramaic portions have their own stems (peal, pael, haphel, hithpeel …)."),
}

GUIDE = r"""
**One unit per line.** Start with a node type and add conditions:
`word vt=perf vs=qal` · `phrase function=Subj` · `clause domain=N`.
Node types: `word`, `subphrase`, `phrase`, `phrase_atom`, `clause`, `clause_atom`,
`sentence`, `verse`, `chapter`, `book`, `lex` (lexeme).

**Indentation means "inside".** A line indented under another must lie within it:

    clause typ=Way0
      word vt=wayq

**Conditions**
- several values: `vt=perf|impf`  ·  exclude values: `vt#wayq`
- regular expression: `g_cons_utf8~^ו` (consonantal text starting with ו)
- numbers: `freq_lex<5`  ·  feature present at all: `word gloss`

**Names and relations.** Name a node with `name:` and relate names on their own line:
- `a <: b` b begins right after a · `a < b` a somewhere before b
- `a =: b` a and b start at the same word · `a := b` they end at the same word
- `a -mother> b` a's mother (syntactic parent) is b

**Negation.** Remove results that contain something:

    clause
    /without/
      phrase function=Subj
    /-/

**Useful text features:** `g_word_utf8` (pointed word), `g_cons_utf8` (consonants),
`lex` (ETCBC lexeme, e.g. `HJH[` = the verb היה; `[` marks verbs, `/` nouns),
`gloss` (on `lex` nodes), `freq_lex`.

Use the **Feature reference** below for every value with its meaning and count.
The full language is documented in Text-Fabric's
[search guide](https://annotation.github.io/text-fabric/tf/about/searchusage.html).
"""
