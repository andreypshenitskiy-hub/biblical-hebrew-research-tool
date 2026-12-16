# Biblical Hebrew Research Tool — labels.py
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>.
# Academic / non-commercial research use, AS IS, without warranty.
# See COPYRIGHT_AND_DISCLAIMER.txt.
"""
Human-readable names for ETCBC/BHSA feature values.

The wording follows BHSA's own feature documentation (docs/features/*.md in the
ETCBC/bhsa repository, version 2021). Only the *names* live here: which values
a dropdown offers is decided by the data itself (see engine.inventory), so no
option can be offered that never occurs, and no value that occurs is missing.
Any code without an entry here is shown as its raw ETCBC code.
"""

# ── word level ───────────────────────────────────────────────────────────────
POS = {  # sp / pdp
    "subs": "Noun", "verb": "Verb", "prep": "Preposition", "conj": "Conjunction",
    "nmpr": "Proper noun", "art": "Article", "adjv": "Adjective", "advb": "Adverb",
    "nega": "Negative particle", "prps": "Personal pronoun",
    "prde": "Demonstrative pronoun", "prin": "Interrogative pronoun",
    "intj": "Interjection", "inrg": "Interrogative particle",
}
VS = {  # verbal stem
    "qal": "Qal", "nif": "Niphal", "piel": "Piel", "pual": "Pual", "hif": "Hiphil",
    "hof": "Hophal", "hit": "Hithpael", "htpo": "Hithpoel", "poel": "Poel",
    "poal": "Poal", "hsht": "Hishtaphel", "hotp": "Hothpaal", "nit": "Nithpael",
    "tif": "Tiphil", "pasq": "Passive qal",
    "peal": "Peal", "peil": "Peil", "pael": "Pael", "haf": "Haphel", "afel": "Aphel",
    "shaf": "Shaphel", "htpe": "Hithpeel", "htpa": "Hithpaal",
    "etpe": "Ethpeel", "etpa": "Ethpaal",
}
VT = {  # verbal tense / form
    "perf": "Perfect (qatal)", "impf": "Imperfect (yiqtol)", "wayq": "Wayyiqtol",
    "impv": "Imperative", "infa": "Infinitive absolute", "infc": "Infinitive construct",
    "ptca": "Participle (active)", "ptcp": "Participle (passive)",
}
ST = {"a": "Absolute", "c": "Construct", "e": "Emphatic"}
GN = {"m": "Masculine", "f": "Feminine", "unknown": "Unmarked / common"}
NU = {"sg": "Singular", "du": "Dual", "pl": "Plural", "unknown": "Unmarked"}
PS = {"p1": "First person", "p2": "Second person", "p3": "Third person",
      "unknown": "Unmarked"}
LS = {  # lexical set
    "none": "None", "nmdi": "Distributive noun", "nmcp": "Copulative noun",
    "padv": "Potential adverb", "afad": "Anaphoric adverb",
    "ppre": "Potential preposition", "cjad": "Conjunctive adverb", "ordn": "Ordinal",
    "vbcp": "Copulative verb", "mult": "Noun of multitude", "focp": "Focus particle",
    "ques": "Interrogative particle", "gntl": "Gentilic", "quot": "Quotation verb",
    "card": "Cardinal number",
}
NAMETYPE_PART = {"pers": "person", "topo": "place", "gens": "people",
                 "mens": "measurement unit", "ppde": "demonstrative personal pronoun",
                 "god": "deity"}
LANGUAGE = {"Hebrew": "Hebrew", "Aramaic": "Aramaic"}

# ── phrase level ─────────────────────────────────────────────────────────────
FUNCTION = {
    "Pred": "Predicate", "PreO": "Predicate with object suffix",
    "PreS": "Predicate with subject suffix", "PtcO": "Participle with object suffix",
    "PreC": "Predicate complement", "PrcS": "Predicate complement with subject suffix",
    "Subj": "Subject", "Objc": "Object", "Cmpl": "Complement", "Adju": "Adjunct",
    "PrAd": "Predicative adjunct", "Time": "Time reference", "Loca": "Locative",
    "Modi": "Modifier", "ModS": "Modifier with subject suffix", "Conj": "Conjunction",
    "Rela": "Relative", "Nega": "Negation", "Ques": "Question", "Intj": "Interjection",
    "IntS": "Interjection with subject suffix", "Voct": "Vocative",
    "Frnt": "Fronted element", "Supp": "Supplementary constituent",
    "Exst": "Existence", "ExsS": "Existence with subject suffix",
    "NCop": "Negative copula", "NCoS": "Negative copula with subject suffix",
    "EPPr": "Enclitic personal pronoun", "Unkn": "Unknown",
}
PHRASE_TYP = {
    "VP": "Verbal phrase", "NP": "Nominal phrase", "PrNP": "Proper-noun phrase",
    "AdvP": "Adverbial phrase", "PP": "Prepositional phrase", "CP": "Conjunctive phrase",
    "PPrP": "Personal pronoun phrase", "DPrP": "Demonstrative pronoun phrase",
    "IPrP": "Interrogative pronoun phrase", "InjP": "Interjectional phrase",
    "NegP": "Negative phrase", "InrP": "Interrogative phrase", "AdjP": "Adjective phrase",
}
DET = {"det": "Determined", "und": "Undetermined"}
PHRASE_RELA = {"PrAd": "Predicative adjunct", "Resu": "Resumption",
               "NA": "None"}
PHRASE_ATOM_RELA = {"Appo": "Apposition", "Spec": "Specification", "Para": "Parallel",
                    "Link": "Conjunction (link)", "Sfxs": "Suffix specification",
                    "NA": "None"}
# In BHSA the lower-case code sits on the *daughter* subphrase; for `rec` the
# daughter is the nomen rectum and its mother is the regens word (BHSA rela.md).
SUBPHRASE_RELA = {
    "rec": "Nomen rectum (of a construct chain)", "par": "Parallel (coordinated)",
    "adj": "Adjunct", "atr": "Attribute", "dem": "Demonstrative", "mod": "Modifier",
    "NA": "None",
}

# ── clause level ─────────────────────────────────────────────────────────────
CLAUSE_TYP = {
    "Way0": "Wayyiqtol-null", "WayX": "Wayyiqtol-X",
    "WQt0": "We-qatal-null", "WQtX": "We-qatal-X", "WxQ0": "We-x-qatal-null",
    "WxQX": "We-x-qatal-X", "WXQt": "We-X-qatal", "xQt0": "x-qatal-null",
    "xQtX": "x-qatal-X", "XQtl": "X-qatal", "ZQt0": "Zero-qatal-null",
    "ZQtX": "Zero-qatal-X",
    "WYq0": "We-yiqtol-null", "WYqX": "We-yiqtol-X", "WxY0": "We-x-yiqtol-null",
    "WxYX": "We-x-yiqtol-X", "WXYq": "We-X-yiqtol", "xYq0": "x-yiqtol-null",
    "xYqX": "x-yiqtol-X", "XYqt": "X-yiqtol", "ZYq0": "Zero-yiqtol-null",
    "ZYqX": "Zero-yiqtol-X",
    "WIm0": "We-imperative-null", "WImX": "We-imperative-X",
    "WxI0": "We-x-imperative-null", "WxIX": "We-x-imperative-X",
    "WXIm": "We-X-imperative", "xIm0": "x-imperative-null", "xImX": "x-imperative-X",
    "XImp": "X-imperative", "ZIm0": "Zero-imperative-null", "ZImX": "Zero-imperative-X",
    "NmCl": "Nominal clause", "AjCl": "Adjective clause", "Ptcp": "Participle clause",
    "InfA": "Infinitive absolute clause", "InfC": "Infinitive construct clause",
    "CPen": "Casus pendens", "Ellp": "Ellipsis", "MSyn": "Macrosyntactic sign",
    "Voct": "Vocative clause", "XPos": "Extraposition", "Reop": "Reopening",
    "Defc": "Defective clause atom", "Unkn": "Unknown",
}
CLAUSE_TYP_LEGEND = (
    "ETCBC clause-type codes: W = clause opens with we-; Z = zero (verb first, "
    "asyndetic); x = a non-subject constituent precedes the verb; X before the "
    "verb = explicit subject precedes it; final X = explicit subject after the "
    "verb; final 0 / 'null' = no explicit subject. Qt = qatal, Yq/Y = yiqtol, "
    "Im/I = imperative, Way = wayyiqtol.")
CLAUSE_RELA = {
    "NA": "None (independent clause)", "Adju": "Adjunctive clause",
    "Attr": "Attributive clause", "Cmpl": "Complement clause",
    "Coor": "Coordinated clause", "Objc": "Object clause",
    "PrAd": "Predicative adjunct clause", "PreC": "Predicative complement clause",
    "ReVo": "Referral to the vocative", "Resu": "Resumptive clause",
    "RgRc": "Regens/rectum connection", "Spec": "Specification clause",
    "Subj": "Subject clause",
}
DOMAIN = {"N": "Narrative", "Q": "Quotation (direct speech)", "D": "Discursive",
          "?": "Unknown"}
KIND = {"VC": "Verbal clause", "NC": "Nominal clause", "WP": "Without predication"}
TXT_PART = {"N": "Narrative", "D": "Discursive", "Q": "Quotation", "?": "Unknown"}

# Morpheme placeholders shared by prs / pfm / vbs / vbe / nme / uvf
MORPH_SPECIAL = {"absent": "None", "n/a": "Not applicable", "": "∅ (zero morpheme)"}

GENERIC = {"NA": "Not applicable", "unknown": "Unmarked", "any": "Any"}

# (node type, feature) → label table
TABLES = {
    ("word", "sp"): POS, ("word", "pdp"): POS, ("lex", "sp"): POS,
    ("word", "vs"): VS, ("word", "vt"): VT, ("word", "st"): ST,
    ("word", "gn"): GN, ("word", "nu"): NU, ("word", "ps"): PS,
    ("word", "prs_gn"): GN, ("word", "prs_nu"): NU, ("word", "prs_ps"): PS,
    ("word", "ls"): LS, ("lex", "ls"): LS, ("word", "language"): LANGUAGE,
    ("phrase", "function"): FUNCTION, ("phrase", "typ"): PHRASE_TYP,
    ("phrase_atom", "typ"): PHRASE_TYP, ("phrase", "det"): DET,
    ("phrase_atom", "det"): DET, ("phrase", "rela"): PHRASE_RELA,
    ("phrase_atom", "rela"): PHRASE_ATOM_RELA, ("subphrase", "rela"): SUBPHRASE_RELA,
    ("clause", "typ"): CLAUSE_TYP, ("clause_atom", "typ"): CLAUSE_TYP,
    ("clause", "rela"): CLAUSE_RELA, ("clause", "domain"): DOMAIN,
    ("clause", "kind"): KIND,
}
SHOW_CODE = {("clause", "typ"), ("clause_atom", "typ")}  # codes worth showing too

# Names shown for features in the builder / reference
FEATURE_NAMES = {
    "sp": "Part of speech (lexical)", "pdp": "Part of speech",
    "vs": "Verbal stem", "vt": "Tense / form", "st": "State", "gn": "Gender",
    "nu": "Number", "ps": "Person", "language": "Language", "ls": "Lexical set",
    "nametype": "Named-entity type", "prs": "Pronominal suffix (form)",
    "prs_ps": "Suffix person", "prs_nu": "Suffix number", "prs_gn": "Suffix gender",
    "pfm": "Preformative", "vbs": "Root formation (stem prefix)",
    "vbe": "Verbal ending", "nme": "Nominal ending", "uvf": "Univalent final",
    "function": "Phrase function", "typ": "Type", "det": "Determination",
    "rela": "Relation", "domain": "Text domain", "kind": "Clause kind",
    "txt": "Text-type embedding", "lex": "Lexeme (ETCBC)", "gloss": "Gloss (English)",
    "freq_lex": "Lexeme frequency", "g_word_utf8": "Word (pointed)",
    "g_cons_utf8": "Word (consonantal)",
}


def nametype_label(code):
    parts = [NAMETYPE_PART.get(p, p) for p in str(code).split(",")]
    return " / ".join(parts).capitalize() if parts else str(code)


def txt_label(code):
    return " › ".join(TXT_PART.get(ch, ch) for ch in str(code))


def label(otype, feat, code, morph_forms=None):
    """Readable name for one value of a feature on a node type."""
    if code is None:
        return "—"
    if feat == "nametype":
        return nametype_label(code)
    if feat == "txt":
        return txt_label(code)
    if feat in ("prs", "pfm", "vbs", "vbe", "nme", "uvf"):
        if code in MORPH_SPECIAL:
            return MORPH_SPECIAL[code]
        form = (morph_forms or {}).get(code)
        return f"{form} ({code})" if form else str(code)
    table = TABLES.get((otype, feat), {})
    name = table.get(code) or GENERIC.get(code)
    if name is None:
        return str(code)
    if (otype, feat) in SHOW_CODE:
        return f"{name} ({code})"
    return name


def table(otype, feat):
    """Plain code → name dict (for results tables and CSV export)."""
    t = dict(GENERIC)
    t.update(TABLES.get((otype, feat), {}))
    if (otype, feat) in SHOW_CODE:
        t = {k: (f"{v} ({k})" if k in TABLES.get((otype, feat), {}) else v)
             for k, v in t.items()}
    return t
