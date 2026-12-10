"""Title scorer for Xiaohongshu-style notes (offline heuristics only).

Subscores: length (max 25, ideal band 12-24 visible chars), hook
(max 35, purely additive so adding a number hook never lowers it),
emoji (max 15, 1-3 ideal), punctuation (max 10), hype penalty
(max -25, grows monotonically with risky words), plus 15 base points.
Every score comes with Chinese, human-readable reasons. These are
editorial heuristics, not platform data.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .lexicon import hype_hits, scan_text
from .textutil import count_emoji, has_digit, visible_length

IDEAL_MIN = 12
IDEAL_MAX = 24

QUESTION_WORDS = ("为什么", "怎么", "如何", "什么", "哪", "吗", "呢", "是不是", "有没有", "能不能")
CONTRAST_WORDS = ("但是", "却", "居然", "没想到", "反而", "偏偏", "竟然", "原以为")
BENEFIT_WORDS = ("省", "省钱", "免费", "教程", "清单", "攻略", "技巧", "方法", "指南", "避坑", "新手", "入门", "平价", "高效", "简单")
CURIOSITY_PHRASES = ("原来", "真相", "秘密", "背后", "到底", "没想到", "居然", "竟然", "后悔没早", "早知道")
AUDIENCE_WORDS = ("新手", "学生", "打工人", "宝妈", "上班族", "小白", "零基础", "手残党", "租房党", "考研", "职场")


@dataclass
class TitleScore:
    """Scoring result for one title."""

    title: str
    total: float
    length_score: float
    hook_score: float
    emoji_score: float
    punctuation_score: float
    hype_penalty: float
    reasons: list[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "total": round(self.total, 2),
            "length_score": round(self.length_score, 2),
            "hook_score": round(self.hook_score, 2),
            "emoji_score": round(self.emoji_score, 2),
            "punctuation_score": round(self.punctuation_score, 2),
            "hype_penalty": round(self.hype_penalty, 2),
            "reasons": list(self.reasons),
            "details": dict(self.details),
        }

    def grade(self) -> str:
        """Letter grade derived from the total score."""
        if self.total >= 85:
            return "优秀"
        if self.total >= 70:
            return "良好"
        if self.total >= 55:
            return "一般"
        if self.total >= 40:
            return "偏弱"
        return "需重写"


def _length_score(length: int, reasons: list[str]) -> float:
    if IDEAL_MIN <= length <= IDEAL_MAX:
        reasons.append(f"长度 {length} 字，落在理想区间 {IDEAL_MIN}-{IDEAL_MAX} 字内")
        return 25.0
    if length < IDEAL_MIN:
        score = max(4.0, 25.0 - (IDEAL_MIN - length) * 2.0)
        reasons.append(f"标题偏短（{length} 字），建议补充具体信息到 {IDEAL_MIN} 字以上")
        return score
    over = length - IDEAL_MAX
    score = max(4.0, 25.0 - over * 1.2)
    reasons.append(f"标题偏长（{length} 字），超出理想区间 {over} 字，信息流里容易被截断")
    return score


def _hook_score(title: str, reasons: list[str], details: dict) -> float:
    score = 0.0
    if has_digit(title):
        score += 10.0
        details["has_number"] = True
        reasons.append("包含数字，信息具体、容易被快速扫读")
    else:
        details["has_number"] = False
        reasons.append("没有数字钩子，可考虑加入数量、天数或价格等具体数字")
    question_hit = ("?" in title) or ("？" in title) or any(w in title for w in QUESTION_WORDS)
    if question_hit:
        score += 8.0
        details["has_question"] = True
        reasons.append("带有疑问句式，能激发点开看答案的好奇心")
    else:
        details["has_question"] = False
    contrast = [w for w in CONTRAST_WORDS if w in title]
    if contrast:
        score += 7.0
        details["contrast_words"] = contrast
        reasons.append(f"包含转折词「{contrast[0]}」，有反差感")
    else:
        details["contrast_words"] = []
    benefit = [w for w in BENEFIT_WORDS if w in title]
    if benefit:
        score += min(6.0, 3.0 + len(benefit))
        details["benefit_words"] = benefit
        reasons.append(f"包含收益词「{benefit[0]}」，读者能立刻判断值不值得点")
    else:
        details["benefit_words"] = []
    curiosity = [w for w in CURIOSITY_PHRASES if w in title]
    if curiosity:
        score += 4.0
        details["curiosity_words"] = curiosity
        reasons.append(f"包含悬念词「{curiosity[0]}」，留有信息缺口")
    else:
        details["curiosity_words"] = []
    audience = [w for w in AUDIENCE_WORDS if w in title]
    if audience:
        details["audience_words"] = audience
        reasons.append(f"点名目标人群「{audience[0]}」，对号入座感强")
    else:
        details["audience_words"] = []
    return min(35.0, score)


def _emoji_score(count: int, reasons: list[str]) -> float:
    if 1 <= count <= 3:
        reasons.append(f"表情符号 {count} 个，数量适中，能起到视觉锚点作用")
        return 15.0
    if count == 0:
        reasons.append("没有表情符号，在信息流里略显平淡，可考虑加 1 个")
        return 9.0
    if count in (4, 5):
        reasons.append(f"表情符号 {count} 个，略多，建议删到 3 个以内")
        return 10.0
    reasons.append(f"表情符号 {count} 个，过多显得杂乱，建议大幅删减")
    return max(2.0, 10.0 - (count - 5) * 1.5)


def _punctuation_score(title: str, reasons: list[str]) -> float:
    score = 10.0
    bangs = title.count("!") + title.count("！")
    questions = title.count("?") + title.count("？")
    if bangs >= 3:
        score -= 3.0
        reasons.append("感叹号堆叠过多，语气显得用力过猛")
    if questions >= 3:
        score -= 2.0
        reasons.append("问号堆叠过多，建议只保留一个疑问点")
    if title.count("【") != title.count("】") or title.count("（") != title.count("）"):
        score -= 3.0
        reasons.append("括号不配对，请检查标点完整性")
    if title.rstrip()[-1:] in ("，", "、", "：", ":"):
        score -= 2.0
        reasons.append("标题以未完的标点结尾，像没写完")
    if "。。。" in title or "..." in title:
        score -= 1.0
        reasons.append("省略号使用偏随意，建议改用具体悬念词")
    if score == 10.0:
        reasons.append("标点使用克制完整")
    return max(0.0, score)


def _hype_penalty(title: str, reasons: list[str], details: dict) -> float:
    hits = scan_text(title)
    hype = hype_hits(title)
    penalty = 0.0
    if hits:
        penalty -= min(18.0, sum(3.0 + h.severity for h in hits))
        words = "、".join(sorted({h.word for h in hits}))
        reasons.append(f"命中敏感词「{words}」，有广告法与平台审核风险，扣分")
        details["sensitive_words"] = sorted({h.word for h in hits})
    else:
        details["sensitive_words"] = []
    if hype:
        penalty -= min(10.0, 2.5 * len(hype))
        reasons.append(f"包含夸张词「{'、'.join(hype)}」，容易显得标题党，扣分")
        details["hype_words"] = hype
    else:
        details["hype_words"] = []
    if not hits and not hype:
        reasons.append("未命中敏感词与夸张词，表述较稳妥")
    return max(-25.0, penalty)


def score_title(title: str) -> TitleScore:
    """Score one title. Empty/whitespace titles raise ``ValueError``."""
    if not isinstance(title, str):
        raise TypeError("title must be a string")
    cleaned = title.strip()
    if not cleaned:
        raise ValueError("title must not be empty")
    reasons: list[str] = []
    details: dict = {}
    length = visible_length(cleaned)
    details["visible_length"] = length
    emoji_count = count_emoji(cleaned)
    details["emoji_count"] = emoji_count
    length_score = _length_score(length, reasons)
    hook_score = _hook_score(cleaned, reasons, details)
    emoji_score = _emoji_score(emoji_count, reasons)
    punctuation_score = _punctuation_score(cleaned, reasons)
    hype_penalty = _hype_penalty(cleaned, reasons, details)
    raw_total = length_score + hook_score + emoji_score + punctuation_score + hype_penalty + 15.0
    total = max(0.0, min(100.0, raw_total))
    details["base_points"] = 15.0
    details["raw_total"] = round(raw_total, 2)
    return TitleScore(
        title=cleaned,
        total=total,
        length_score=length_score,
        hook_score=hook_score,
        emoji_score=emoji_score,
        punctuation_score=punctuation_score,
        hype_penalty=hype_penalty,
        reasons=reasons,
        details=details,
    )


def score_titles(titles: list[str]) -> list[TitleScore]:
    """Score several titles, preserving input order."""
    return [score_title(t) for t in titles]


def rank_titles(titles: list[str]) -> list[TitleScore]:
    """Score titles and return them sorted by total, best first."""
    scored = score_titles(titles)
    return sorted(scored, key=lambda s: (-s.total, s.title))


def format_score_lines(result: TitleScore) -> list[str]:
    """Human-readable Chinese lines describing a title score."""
    lines = [
        f"标题：{result.title}",
        f"总分：{result.total:.1f}/100（{result.grade()}）",
        f"长度分 {result.length_score:.1f}/25｜钩子分 {result.hook_score:.1f}/35｜"
        f"表情分 {result.emoji_score:.1f}/15｜标点分 {result.punctuation_score:.1f}/10｜"
        f"夸张扣分 {result.hype_penalty:.1f}",
    ]
    for reason in result.reasons:
        lines.append(f"- {reason}")
    return lines
