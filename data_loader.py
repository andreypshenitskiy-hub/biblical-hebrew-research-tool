# Biblical Hebrew Research Tool — data_loader.py
# Copyright (c) 2026 Andrey Pshenitskiy <andrey.pshenitskiy@gmail.com>.
# Academic / non-commercial research use, AS IS, without warranty.
# See COPYRIGHT_AND_DISCLAIMER.txt.
"""
Finding, fetching and loading the ETCBC/BHSA data — with as little memory as possible.

Text-Fabric's own `use("etcbc/bhsa")` loads every feature (~3–4 GB). The tool needs far
fewer, so it loads a core set and adds others only when a search names them
(engine.ensure_features). On Linux/macOS it also hides BHSA's transliterated text
formats, which the tool never shows (saves ~200 MB). Result: ~2.2 GB instead of ~3 GB,
which fits free hosting such as Streamlit Community Cloud.

Where the data comes from, in order:
  1. BHRT_TF_LOCATION (environment variable) — a folder holding BHSA's tf/2021 files;
  2. an existing Text-Fabric download in ~/text-fabric-data (what the launcher makes);
  3. a fresh, shallow download of only tf/2021 from GitHub (git sparse checkout);
  4. Text-Fabric's own downloader, as a last resort.
"""
import os
import shutil
import subprocess
from pathlib import Path

VERSION = "2021"

# Loaded at start-up. Everything else is loaded when a search needs it.
CORE_FEATURES = ("otype lex pdp sp vs vt gn nu ps st language function typ rela domain "
                 "mother gloss prs").split()

# The text formats the tool uses (Hebrew script only).
SLIM_FORMATS = ["@fmt:lex-default={voc_lex_utf8} ",
                "@fmt:lex-orig-plain={lex_utf8} ",
                "@fmt:text-orig-full={g_word_utf8}{trailer_utf8}",
                "@fmt:text-orig-plain={g_cons_utf8}{trailer_utf8}"]


def _candidates():
    home = Path.home() / "text-fabric-data" / "github"
    for org in ("ETCBC", "etcbc"):
        yield home / org / "bhsa" / "tf" / VERSION


def _is_data(p):
    return p is not None and (Path(p) / "otype.tf").exists()


def _sparse_clone(dest_repo):
    """Download only tf/2021 of github.com/ETCBC/bhsa (about 100 MB)."""
    if not shutil.which("git"):
        return False
    dest_repo.parent.mkdir(parents=True, exist_ok=True)
    try:
        if not (dest_repo / ".git").exists():
            subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse",
                            "https://github.com/ETCBC/bhsa.git", str(dest_repo)],
                           check=True, capture_output=True, timeout=900)
        subprocess.run(["git", "-C", str(dest_repo), "sparse-checkout", "set", f"tf/{VERSION}"],
                       check=True, capture_output=True, timeout=1800)
        return _is_data(dest_repo / "tf" / VERSION)
    except Exception:
        return False


def locate_or_fetch():
    """Folder with BHSA tf/2021 files, downloading them if necessary."""
    env = os.environ.get("BHRT_TF_LOCATION")
    if _is_data(env):
        return str(env)
    for c in _candidates():
        if _is_data(c):
            return str(c)
    repo = Path.home() / "text-fabric-data" / "github" / "ETCBC" / "bhsa"
    if _sparse_clone(repo):
        return str(repo / "tf" / VERSION)
    from tf.app import use      # last resort: Text-Fabric's downloader, without loading
    use("ETCBC/bhsa", loadData=False, hoist=False, silent="deep")
    for c in _candidates():
        if _is_data(c):
            return str(c)
    raise RuntimeError("Could not find or download the ETCBC/BHSA data.")


def slim_view(loc):
    """A folder that links to the BHSA files but declares only Hebrew text formats.
    Links need no extra disk space; on Windows (no plain symlinks) the original
    folder is used unchanged."""
    if os.name == "nt":
        return loc
    src = Path(loc)
    dst = src.parent / f".bhrt-slim-{VERSION}"
    try:
        dst.mkdir(exist_ok=True)
        for f in src.glob("*.tf"):
            if f.name == "otext.tf":
                continue
            link = dst / f.name
            if not link.exists():
                link.symlink_to(f.resolve())
        lines = (src / "otext.tf").read_text(encoding="utf-8").split("\n")
        keep = [l for l in lines if not l.startswith("@fmt:")]
        at = next((i for i, l in enumerate(keep) if l.startswith("@sectionFeatures")), 1)
        keep[at:at] = SLIM_FORMATS
        (dst / "otext.tf").write_text("\n".join(keep), encoding="utf-8")
        return str(dst)
    except OSError:
        return loc


def load_lean(silent="deep"):
    """(location, api) with the core features loaded."""
    from tf.fabric import Fabric
    loc = slim_view(locate_or_fetch())
    api = Fabric(locations=loc, silent=silent).load(" ".join(CORE_FEATURES), silent=silent)
    if not api:
        raise RuntimeError(f"Text-Fabric could not load BHSA from {loc}")
    return loc, api
