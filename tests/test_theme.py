"""Both interfaces keep every text colour readable (WCAG AA, contrast >= 4.5:1).

Run:  python tests/test_theme.py      (no data needed)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import theme as TH

bad = 0
for name, p in TH.PALETTES.items():
    pairs = [(fg, bg) for fg in ("text", "muted", "faint", "accent", "accent_strong", "link", "tag")
             for bg in ("bg", "panel", "panel2", "field")]
    pairs += [("phrase", "phrase_bg"), ("word", "word_bg"), ("on_accent", "accent")]
    for fg, bg in pairs:
        c = TH.contrast(p[fg], p[bg])
        if c < 4.5:
            bad += 1
            print(f"FAIL {name}: {fg} on {bg} = {c:.2f}")
    worst = min(TH.contrast(p[f], p[b]) for f, b in pairs)
    print(f"{name}: {len(pairs)} colour pairs, lowest contrast {worst:.2f}:1")
    assert "{" not in TH.css(name).split(":root")[0]
print("ALL PASSED" if not bad else f"{bad} FAILED")
sys.exit(1 if bad else 0)
