"""Regenerate static/inventory.json and static/lexicon.json from BHSA.

These small files let the app start without loading ~30 extra features
(the counts and lexeme list they hold never change for BHSA 2021).

Run from the tool's folder:   python tools/build_static.py
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import data_loader as DL, engine as EN, builder as B

loc, api = DL.load_lean()
inv = EN.build_inventory(api)
EN.ensure_features(api, ["lex_utf8", "voc_lex_utf8", "gloss", "freq_lex"])
lex = B.build_lexicon(api)
os.makedirs(os.path.join(ROOT, "static"), exist_ok=True)
EN.save_inventory(inv, os.path.join(ROOT, "static", "inventory.json"))
B.save_lexicon(lex, os.path.join(ROOT, "static", "lexicon.json"))
print(f"inventory: {len(inv['counts'])} feature tables; lexicon: {len(lex['entries'])} lexemes")
