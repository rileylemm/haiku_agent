from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Tuple
from importlib import resources as _res


_VOWELS = "aeiouy"
_DIPHTHONGS = [
    "ai",
    "au",
    "ea",
    "ee",
    "ei",
    "ie",
    "io",
    "oa",
    "oe",
    "oo",
    "ou",
    "ue",
]

_WORD_RE = re.compile(r"[a-zA-Z']+")
_VOWEL_GROUP_RE = re.compile(r"[aeiouy]+")


def _repo_data_dir() -> Path:
    # repo root assumed at parent of package dir
    return Path(__file__).resolve().parents[1] / "data"


def validate_line_count(poem: str) -> Tuple[bool, str]:
    """Validate that the poem has exactly 3 non-empty lines."""
    lines = [ln.strip() for ln in poem.splitlines() if ln.strip()]
    if len(lines) != 3:
        return False, f"Expected exactly 3 non-empty lines, found {len(lines)}."
    return True, "ok"


def _normalize_word(word: str) -> str:
    return word.lower()


def _tokenize(text: str) -> list[str]:
    return [_normalize_word(m.group(0)) for m in _WORD_RE.finditer(text)]


def count_syllables(line: str) -> int:
    """Heuristic syllable counter for a single line.

    - Counts vowel groups as syllables
    - Merges common diphthongs
    - Handles silent trailing 'e' (except for '-le' endings)
    - Treats 'y' as a vowel
    - Ensures at least one syllable per word
    """
    words = _tokenize(line)
    total = 0

    for word in words:
        w = word
        if not w:
            continue
        # Merge diphthongs to single vowel representation
        for d in _DIPHTHONGS:
            w = w.replace(d, "~")  # ~ acts as a single vowel marker
        # Handle qu -> treat 'u' as not adding an extra syllable in 'qu'
        w = re.sub(r"qu", "q", w)

        # Base count from vowel groups
        groups = _VOWEL_GROUP_RE.findall(w.replace("~", "a"))
        syllables = len(groups)

        # Silent trailing 'e' (not counting '-le')
        if w.endswith("e") and not w.endswith("le") and syllables > 1:
            syllables -= 1

        # '-le' ending after a consonant typically adds a syllable (e.g., "bottle")
        if w.endswith("le") and len(w) > 2 and w[-3] not in _VOWELS:
            syllables += 1

        total += max(1, syllables)

    return total


def validate_575(poem: str) -> Tuple[bool, str]:
    """Validate syllable structure 5-7-5 using count_syllables."""
    lines = [ln.strip() for ln in poem.splitlines() if ln.strip()]
    if len(lines) != 3:
        return False, "Line count invalid; cannot validate 5-7-5."

    counts = [count_syllables(ln) for ln in lines]
    if counts != [5, 7, 5]:
        return False, f"Syllable pattern {counts} != [5, 7, 5]."
    return True, "ok"


def _read_json(path: Path) -> dict:
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _load_seasons() -> dict:
    # Try packaged resource first
    try:
        with _res.as_file(_res.files("poetry_agent").joinpath("data", "seasons.json")) as p:
            if p.exists():
                data = _read_json(p)
                if data:
                    return data
    except Exception:
        pass

    # Fallback to repo-level data dir
    repo_path = _repo_data_dir() / "seasons.json"
    if repo_path.exists():
        return _read_json(repo_path)

    return {}


def validate_season(poem: str, seasons: dict | None = None) -> Tuple[bool, str]:
    """Validate presence of a seasonal cue from a small kigo-like list.

    Accepts exact token matches or simple substring matches (e.g., 'snowfall' counts for 'snow').
    """
    seasons = seasons if seasons is not None else _load_seasons()
    if not seasons:
        return False, "Season data unavailable."

    season_words = {w.lower() for words in seasons.values() for w in words}
    tokens = {t.lower() for t in _tokenize(poem)}

    exact_hits = sorted(tokens & season_words)
    if exact_hits:
        return True, f"Seasonal cue found: {', '.join(exact_hits)}."

    # Substring (length >= 4 to avoid spurious matches)
    subs_hits: set[str] = set()
    for t in tokens:
        for w in season_words:
            if (len(w) >= 4 and (w in t or t in w)):
                subs_hits.add(w)
    if subs_hits:
        return True, f"Seasonal cue found via substring: {', '.join(sorted(subs_hits))}."

    return False, "No seasonal cue detected."


def _read_stopwords(path: Path) -> set[str]:
    try:
        with path.open("r", encoding="utf-8") as f:
            return {ln.strip().lower() for ln in f if ln.strip() and not ln.startswith("#")}
    except Exception:
        return set()


def _load_stopwords() -> set[str]:
    # Try packaged resource first
    try:
        with _res.as_file(_res.files("poetry_agent").joinpath("data", "stopwords.txt")) as p:
            if p.exists():
                data = _read_stopwords(p)
                if data:
                    return data
    except Exception:
        pass

    # Fallback to repo-level data dir
    repo_path = _repo_data_dir() / "stopwords.txt"
    if repo_path.exists():
        return _read_stopwords(repo_path)

    return set()


def validate_theme(poem: str, theme: str, stopwords: set[str] | None = None) -> Tuple[bool, str]:
    """Crude theme relevance: non-stopword token overlap >= 1.

    Also accepts simple prefix/substring matches (min length 4), so 'snowy' counts for 'snow'.
    """
    stop = stopwords if stopwords is not None else _load_stopwords()
    poem_tokens = [t for t in _tokenize(poem) if t not in stop]
    theme_tokens = [t for t in _tokenize(theme) if t not in stop]

    overlap = sorted(set(poem_tokens) & set(theme_tokens))
    if len(overlap) >= 1:
        return True, f"Theme overlap: {', '.join(overlap)}."

    fuzzy_hits: set[str] = set()
    for pt in poem_tokens:
        for tt in theme_tokens:
            if len(tt) >= 4 and (pt.startswith(tt) or tt.startswith(pt) or tt in pt or pt in tt):
                fuzzy_hits.add(tt)
    if fuzzy_hits:
        return True, f"Theme overlap (fuzzy): {', '.join(sorted(fuzzy_hits))}."

    return False, "Insufficient theme overlap."


def validate_all(poem: str, theme: str) -> list[str]:
    """Run all deterministic validators and return a list of failure messages.

    Empty list means pass.
    """
    failures: list[str] = []

    ok, msg = validate_line_count(poem)
    if not ok:
        failures.append(msg)

    ok, msg = validate_575(poem)
    if not ok:
        failures.append(msg)

    ok, msg = validate_season(poem)
    if not ok:
        failures.append(msg)

    ok, msg = validate_theme(poem, theme)
    if not ok:
        failures.append(msg)

    return failures 