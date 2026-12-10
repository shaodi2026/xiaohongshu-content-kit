"""Readability analysis for note bodies (offline text statistics)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .textutil import char_count, count_emoji, count_occurrences, split_paragraphs, split_sentences

LONG_SENTENCE_LIMIT = 40
VERY_LONG_SENTENCE_LIMIT = 70


@dataclass
class ReadabilityReport:
    """Readability statistics for one text."""

    char_total: int
    sentence_count: int
    paragraph_count: int
    avg_sentence_length: float
    max_sentence_length: int
    long_sentences: list[dict]
    avg_paragraph_length: float
    max_paragraph_length: int
    emoji_count: int
    keyword_density: dict[str, float]
    rating: str
    suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "char_total": self.char_total,
            "sentence_count": self.sentence_count,
            "paragraph_count": self.paragraph_count,
            "avg_sentence_length": round(self.avg_sentence_length, 2),
            "max_sentence_length": self.max_sentence_length,
            "long_sentences": [dict(s) for s in self.long_sentences],
            "avg_paragraph_length": round(self.avg_paragraph_length, 2),
            "max_paragraph_length": self.max_paragraph_length,
            "emoji_count": self.emoji_count,
            "keyword_density": {k: round(v, 4) for k, v in self.keyword_density.items()},
            "rating": self.rating,
            "suggestions": list(self.suggestions),
        }


def rate_avg_sentence_length(avg: float) -> str:
    """Rate an average sentence length for short-form notes."""
    if avg <= 0:
        return "无内容"
    if avg <= 18:
        return "轻快易读"
    if avg <= 28:
        return "节奏适中"
    if avg <= 40:
        return "略显冗长"
    return "句子过长"


def keyword_density(text: str, keywords: list[str]) -> dict[str, float]:
    """Occurrences per 100 non-whitespace characters, per keyword."""
    total = char_count(text)
    density: dict[str, float] = {}
    for keyword in keywords or []:
        if not isinstance(keyword, str):
            raise TypeError("keywords must be strings")
        kw = keyword.strip()
        if not kw:
            continue
        density[kw] = (count_occurrences(text, kw) * 100.0 / total) if total else 0.0
    return density


def analyze_readability(text: str, keywords: list[str] | None = None) -> ReadabilityReport:
    """Analyze readability of ``text``. Empty text raises ValueError."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not text.strip():
        raise ValueError("text must not be empty")
    sentences = split_sentences(text)
    paragraphs = split_paragraphs(text)
    sentence_lengths = [char_count(s) for s in sentences]
    paragraph_lengths = [char_count(p) for p in paragraphs]
    avg_sentence = sum(sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0.0
    avg_paragraph = sum(paragraph_lengths) / len(paragraph_lengths) if paragraph_lengths else 0.0
    long_sentences = [
        {"index": i, "length": length, "text": sentences[i]}
        for i, length in enumerate(sentence_lengths)
        if length > LONG_SENTENCE_LIMIT
    ]
    density = keyword_density(text, list(keywords or []))
    suggestions: list[str] = []
    rating = rate_avg_sentence_length(avg_sentence)
    if avg_sentence > 28:
        suggestions.append("平均句长偏长，建议把长句拆成短句，一句只说一个意思")
    if long_sentences:
        suggestions.append(f"有 {len(long_sentences)} 句超过 {LONG_SENTENCE_LIMIT} 字，建议拆分或删减修饰")
    if any(s["length"] > VERY_LONG_SENTENCE_LIMIT for s in long_sentences):
        suggestions.append(f"存在超过 {VERY_LONG_SENTENCE_LIMIT} 字的超长句，手机上阅读负担很重")
    if paragraph_lengths and max(paragraph_lengths) > 220:
        suggestions.append("有段落超过 220 字，建议按意思分段并加小标题")
    if len(paragraphs) == 1 and char_count(text) > 300:
        suggestions.append("全文只有一段，建议分段并用小标题或空行隔开")
    emoji_total = count_emoji(text)
    if emoji_total > 12:
        suggestions.append("表情符号偏多，建议保留关键位置的几个即可")
    for kw, value in density.items():
        if value > 3.0:
            suggestions.append(f"关键词「{kw}」密度偏高（每百字 {value:.1f} 次），建议换同义表达")
    if not suggestions:
        suggestions.append("句长与段落节奏较均衡，可继续检查标题与证据部分")
    return ReadabilityReport(
        char_total=char_count(text),
        sentence_count=len(sentences),
        paragraph_count=len(paragraphs),
        avg_sentence_length=avg_sentence,
        max_sentence_length=max(sentence_lengths) if sentence_lengths else 0,
        long_sentences=long_sentences,
        avg_paragraph_length=avg_paragraph,
        max_paragraph_length=max(paragraph_lengths) if paragraph_lengths else 0,
        emoji_count=emoji_total,
        keyword_density=density,
        rating=rating,
        suggestions=suggestions,
    )


def readability_summary_lines(report: ReadabilityReport) -> list[str]:
    """Human-readable Chinese summary lines for a report."""
    lines = [
        f"正文 {report.char_total} 字｜{report.sentence_count} 句｜{report.paragraph_count} 段",
        f"平均句长 {report.avg_sentence_length:.1f} 字（{report.rating}）｜最长句 {report.max_sentence_length} 字",
        f"平均段长 {report.avg_paragraph_length:.1f} 字｜最长段 {report.max_paragraph_length} 字｜表情 {report.emoji_count} 个",
    ]
    if report.keyword_density:
        parts = "、".join(f"{k} {v:.2f}/百字" for k, v in report.keyword_density.items())
        lines.append(f"关键词密度：{parts}")
    if report.long_sentences:
        lines.append(f"长句警告：{len(report.long_sentences)} 句超过 {LONG_SENTENCE_LIMIT} 字")
    for suggestion in report.suggestions:
        lines.append(f"- {suggestion}")
    return lines
