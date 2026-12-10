"""Rule-based A/B title variant generator.

Transforms: numberize, questionize, contrast, benefit-first,
concise, audience. Each variant is labeled; the original title is
never included and duplicates are removed.
"""

from __future__ import annotations

from dataclasses import dataclass

from .scorer import score_title
from .textutil import extract_numbers, has_digit, normalize_spaces, remove_fillers

TRANSFORM_LABELS: dict[str, str] = {
    "numberize": "数字钩子版",
    "questionize": "疑问句版",
    "contrast": "转折反差版",
    "benefit_first": "收益前置版",
    "concise": "精简版",
    "audience": "人群点名版",
}

_BENEFIT_PREFIXES = ("省钱", "避坑", "新手友好", "省时", "高效")
_AUDIENCE_PREFIXES = ("新手", "打工人", "学生党", "租房党")


@dataclass(frozen=True)
class TitleVariant:
    """One generated title variant."""

    transform: str
    label: str
    title: str
    score: float

    def to_dict(self) -> dict:
        return {
            "transform": self.transform,
            "label": self.label,
            "title": self.title,
            "score": round(self.score, 2),
        }


def _clean_base(title: str) -> str:
    if not isinstance(title, str):
        raise TypeError("title must be a string")
    cleaned = normalize_spaces(title)
    if not cleaned:
        raise ValueError("title must not be empty")
    return cleaned


def _strip_trailing_punct(title: str) -> str:
    return title.rstrip("。！？!?…，、 ")


def numberize(title: str, number: int = 5) -> str:
    """Insert a number hook, or strengthen an existing one."""
    base = _clean_base(title)
    core = _strip_trailing_punct(base)
    if has_digit(base):
        return f"{core}（附完整清单）"
    return f"{number}个要点：{core}"


def questionize(title: str) -> str:
    """Turn a declarative title into a question."""
    base = _clean_base(title)
    if "?" in base or "？" in base:
        return base
    core = _strip_trailing_punct(base)
    if core.endswith(("吗", "呢")):
        return core + "？"
    if core.startswith(("如何", "怎么", "为什么")):
        return core + "？"
    return f"{core}，到底怎么做？"


def add_contrast(title: str) -> str:
    """Add a contrast/turning-point hook."""
    base = _clean_base(title)
    core = _strip_trailing_punct(base)
    if any(w in core for w in ("但是", "却", "居然", "没想到", "反而")):
        return f"原以为很简单，{core}，结果完全不同"
    return f"{core}，没想到结果和想的不一样"


def benefit_first(title: str, benefit: str = "避坑") -> str:
    """Move a benefit phrase to the front of the title."""
    base = _clean_base(title)
    core = _strip_trailing_punct(base)
    prefix = benefit if benefit in _BENEFIT_PREFIXES else "避坑"
    if core.startswith(prefix):
        return f"{core}：实测记录全分享"
    return f"{prefix}指南：{core}"


def concise(title: str) -> str:
    """Trim filler words and trailing redundancy."""
    base = _clean_base(title)
    trimmed = remove_fillers(_strip_trailing_punct(base))
    for suffix in ("分享", "记录", "一下", "哦", "呀"):
        if trimmed.endswith(suffix) and len(trimmed) > 8:
            trimmed = trimmed[: -len(suffix)].rstrip("，、 ")
            break
    return trimmed if trimmed and trimmed != base else f"{trimmed}（精简版）" if trimmed else base


def audience_first(title: str, audience: str = "新手") -> str:
    """Name the target audience at the front of the title."""
    base = _clean_base(title)
    core = _strip_trailing_punct(base)
    who = audience if audience in _AUDIENCE_PREFIXES else "新手"
    if core.startswith(who):
        return f"{core}：从零开始的记录"
    return f"{who}看过来：{core}"


_TRANSFORMS = (
    ("numberize", numberize),
    ("questionize", questionize),
    ("contrast", add_contrast),
    ("benefit_first", benefit_first),
    ("concise", concise),
    ("audience", audience_first),
)


def generate_variants(title: str, *, include_scores: bool = True) -> list[TitleVariant]:
    """Generate labeled A/B variants for ``title``."""
    base = _clean_base(title)
    variants: list[TitleVariant] = []
    seen: set[str] = {base}
    for name, func in _TRANSFORMS:
        candidate = normalize_spaces(func(base))
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        score = score_title(candidate).total if include_scores else 0.0
        variants.append(
            TitleVariant(
                transform=name,
                label=TRANSFORM_LABELS[name],
                title=candidate,
                score=score,
            )
        )
    return variants


def best_variant(title: str) -> TitleVariant:
    """Return the highest-scoring variant (ties keep transform order)."""
    variants = generate_variants(title)
    if not variants:
        raise ValueError("no variants could be generated")
    return max(variants, key=lambda v: v.score)


def variant_summary_lines(title: str) -> list[str]:
    """Human-readable lines comparing the base title with variants."""
    base_score = score_title(title)
    lines = [f"原标题（{base_score.total:.1f} 分）：{base_score.title}"]
    for variant in generate_variants(title):
        delta = variant.score - base_score.total
        sign = "+" if delta >= 0 else ""
        lines.append(f"[{variant.label}] {variant.title}（{variant.score:.1f} 分，{sign}{delta:.1f}）")
    return lines
