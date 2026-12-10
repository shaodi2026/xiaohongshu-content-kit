"""Shared text utilities: emoji counting, sentence splitting, cleanup."""

from __future__ import annotations

import re
import unicodedata

SENTENCE_ENDINGS = "。！？!?…"

_SENTENCE_RE = re.compile(r"[^。！？!?…]+[。！？!?…]*")
_WHITESPACE_RE = re.compile(r"\s+")
_DIGIT_RE = re.compile(r"\d")
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
_FILLER_WORDS = ("真的", "非常", "超级", "特别", "简直", "就是", "那个", "然后", "其实", "话说")


def is_emoji_char(ch: str) -> bool:
    """Return True when ``ch`` looks like an emoji / pictograph char."""
    if not ch:
        return False
    code = ord(ch)
    if code >= 0x1F300:
        return True
    if 0x2600 <= code <= 0x27BF:
        return True
    if code in (0x2764, 0x2B50, 0x2728):
        return True
    return unicodedata.category(ch) == "So" and code > 0x2000


def count_emoji(text: str) -> int:
    """Count emoji-like characters in ``text``."""
    return sum(1 for ch in text if is_emoji_char(ch))


def strip_emoji(text: str) -> str:
    """Return ``text`` with emoji-like characters removed."""
    return "".join(ch for ch in text if not is_emoji_char(ch))


def visible_length(text: str) -> int:
    """Length used for title bands: chars excluding spaces and emoji."""
    return len([ch for ch in strip_emoji(text) if not ch.isspace()])


def split_sentences(text: str) -> list[str]:
    """Split text into sentences on Chinese/English sentence endings."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    sentences = [s.strip() for s in _SENTENCE_RE.findall(text)]
    return [s for s in sentences if s]


def split_paragraphs(text: str) -> list[str]:
    """Split text into paragraphs on blank lines (or single newlines)."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    raw = re.split(r"\n\s*\n|\n", text)
    return [p.strip() for p in raw if p.strip()]


def has_digit(text: str) -> bool:
    """Return True when the text contains at least one digit."""
    return bool(_DIGIT_RE.search(text))


def extract_numbers(text: str) -> list[str]:
    """Return all number tokens (integers/decimals) in order."""
    return _NUMBER_RE.findall(text)


def normalize_spaces(text: str) -> str:
    """Collapse runs of whitespace into single spaces and strip ends."""
    return _WHITESPACE_RE.sub(" ", text).strip()


def remove_fillers(text: str) -> str:
    """Remove common Chinese filler words (used by the concise variant)."""
    out = text
    for filler in _FILLER_WORDS:
        out = out.replace(filler, "")
    return normalize_spaces(out)


def count_occurrences(text: str, needle: str) -> int:
    """Count non-overlapping occurrences of ``needle`` in ``text``."""
    if not needle:
        return 0
    return text.count(needle)


def char_count(text: str) -> int:
    """Character count excluding whitespace (density denominator)."""
    return len([ch for ch in text if not ch.isspace()])


def truncate(text: str, limit: int) -> str:
    """Truncate to ``limit`` chars, appending an ellipsis when cut."""
    if limit < 1:
        raise ValueError("limit must be >= 1")
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def dedupe_preserve_order(items: list[str]) -> list[str]:
    """Deduplicate strings keeping first-seen order."""
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out
