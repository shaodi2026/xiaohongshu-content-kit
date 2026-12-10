"""Compliance report export combining score, scan and readability.

Verdict rule: any severe (severity 3) hit, or three or more hits in
total, yields 需修改; otherwise 通过 (still subject to platform
review — this local check cannot replace platform review).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .lexicon import ScanHit, category_label, scan_summary, scan_text
from .readability import ReadabilityReport, analyze_readability, readability_summary_lines
from .scorer import TitleScore, format_score_lines, score_title

VERDICT_PASS = "通过"
VERDICT_REVISE = "需修改"
REVIEW_DISCLAIMER = "本报告为本地离线自查参考，不能替代平台审核与法律意见"


@dataclass
class ComplianceReport:
    """Full compliance check for one note."""

    title: str
    body: str
    title_score: TitleScore
    title_hits: list[ScanHit]
    body_hits: list[ScanHit]
    readability: ReadabilityReport | None
    verdict: str
    suggestions: list[str] = field(default_factory=list)

    @property
    def all_hits(self) -> list[ScanHit]:
        return self.title_hits + self.body_hits

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "verdict": self.verdict,
            "disclaimer": REVIEW_DISCLAIMER,
            "title_score": self.title_score.to_dict(),
            "title_hits": [h.to_dict() for h in self.title_hits],
            "body_hits": [h.to_dict() for h in self.body_hits],
            "scan_summary": scan_summary(self.all_hits),
            "readability": self.readability.to_dict() if self.readability else None,
            "suggestions": list(self.suggestions),
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def to_markdown(self) -> str:
        lines = [
            "# 笔记合规自查报告",
            "",
            f"- 标题：{self.title}",
            f"- 结论：**{self.verdict}**",
            f"- 说明：{REVIEW_DISCLAIMER}",
            "",
            "## 标题评分",
            "",
        ]
        lines.extend(format_score_lines(self.title_score))
        lines.append("")
        lines.append("## 敏感词扫描")
        lines.append("")
        if not self.all_hits:
            lines.append("标题与正文均未命中内置敏感词库。")
        else:
            lines.append("| 位置 | 词语 | 类别 | 建议改法 | 上下文 |")
            lines.append("| --- | --- | --- | --- | --- |")
            for hit in self.title_hits:
                lines.append(
                    f"| 标题 {hit.start}-{hit.end} | {hit.word} | {category_label(hit.category)} | {hit.suggestion} | {hit.context} |"
                )
            for hit in self.body_hits:
                lines.append(
                    f"| 正文 {hit.start}-{hit.end} | {hit.word} | {category_label(hit.category)} | {hit.suggestion} | {hit.context} |"
                )
        lines.append("")
        lines.append("## 可读性")
        lines.append("")
        if self.readability is None:
            lines.append("正文为空，未做可读性分析。")
        else:
            lines.extend(readability_summary_lines(self.readability))
        lines.append("")
        lines.append("## 修改建议")
        lines.append("")
        for suggestion in self.suggestions:
            lines.append(f"- {suggestion}")
        return "\n".join(lines) + "\n"


def decide_verdict(hits: list[ScanHit]) -> str:
    """Verdict rule: any severe hit or >=3 hits means 需修改."""
    if any(h.severity >= 3 for h in hits):
        return VERDICT_REVISE
    if len(hits) >= 3:
        return VERDICT_REVISE
    return VERDICT_PASS


def build_suggestions(
    title_score: TitleScore,
    hits: list[ScanHit],
    readability: ReadabilityReport | None,
) -> list[str]:
    """Merge score, scan and readability advice into one ordered list."""
    suggestions: list[str] = []
    seen_words: set[str] = set()
    for hit in hits:
        if hit.word in seen_words:
            continue
        seen_words.add(hit.word)
        suggestions.append(f"把「{hit.word}」（{category_label(hit.category)}）改掉：{hit.suggestion}")
    if title_score.total < 55:
        suggestions.append("标题总分偏低，建议用 A/B 变体生成器换一个结构重写标题")
    elif title_score.total < 70:
        suggestions.append("标题还有提升空间，可参考评分理由补数字钩子或收益词")
    if readability is not None:
        suggestions.extend(readability.suggestions)
    if not suggestions:
        suggestions.append("未发现明显问题，发布前再人工通读一遍确认表述准确")
    return suggestions


def check_note(
    title: str,
    body: str = "",
    *,
    keywords: list[str] | None = None,
    custom_words: list[str] | None = None,
) -> ComplianceReport:
    """Run the full check: title score + scan + readability + verdict."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must not be empty")
    if not isinstance(body, str):
        raise TypeError("body must be a string")
    title_score = score_title(title)
    title_hits = scan_text(title, custom_words=custom_words)
    body_hits = scan_text(body, custom_words=custom_words) if body else []
    readability = analyze_readability(body, keywords=keywords) if body.strip() else None
    hits = title_hits + body_hits
    verdict = decide_verdict(hits)
    suggestions = build_suggestions(title_score, hits, readability)
    return ComplianceReport(
        title=title.strip(),
        body=body,
        title_score=title_score,
        title_hits=title_hits,
        body_hits=body_hits,
        readability=readability,
        verdict=verdict,
        suggestions=suggestions,
    )


def verdict_line(report: ComplianceReport) -> str:
    """One-line verdict summary used by the CLI and demo."""
    summary = scan_summary(report.all_hits)
    return (
        f"合规结论：{report.verdict}｜标题 {report.title_score.total:.1f} 分｜"
        f"敏感词命中 {summary['total_hits']} 处（严重 {summary['severe_count']} 处）"
    )
