"""Note structure builder with category templates.

Unknown categories fall back to the 通用 template (documented
behaviour, covered by tests); the resolved category is reported in
the output so the fallback is never silent. Points prefixed with
``证据:`` or containing evidence markers go to the proof section;
when no evidence points are supplied the proof section contains a
concrete writing prompt.
"""

from __future__ import annotations

from dataclasses import dataclass, field

CATEGORIES = ("美妆", "美食", "旅行", "学习", "职场", "母婴", "通用")

_EVIDENCE_PREFIXES = ("证据:", "证据：", "evidence:", "Evidence:")
_EVIDENCE_MARKERS = ("对比", "前后", "数据", "实测", "截图", "%", "％")


@dataclass(frozen=True)
class CategoryTemplate:
    """Writing template for one content category."""

    category: str
    hook_patterns: tuple[str, ...]
    section_titles: tuple[str, ...]
    proof_prompt: str
    cta_patterns: tuple[str, ...]
    title_patterns: tuple[str, ...]
    tone_note: str


TEMPLATES: dict[str, CategoryTemplate] = {
    "美妆": CategoryTemplate(
        category="美妆",
        hook_patterns=(
            "先说结论：{topic}到底值不值得入，看完这篇再决定",
            "用了一段时间{topic}，把真实感受都写下来了",
            "关于{topic}，网上说法很多，我只说自己的使用记录",
        ),
        section_titles=("我的肤质与使用场景", "质地与上脸感受", "持妆与后续表现", "适合与不适合的人"),
        proof_prompt="【补充证据：使用前后的同光线对比照，注明拍摄条件与使用天数】",
        cta_patterns=("同肤质的姐妹可以评论区交流使用感受", "想看同系列对比的可以留言告诉我"),
        title_patterns=("{topic}实测记录：优缺点都写清楚了", "用了{topic}一段时间，真实感受分享", "{topic}适合谁？看完这篇再决定"),
        tone_note="语气以真实体验为主，避免功效承诺，注明个体差异",
    ),
    "美食": CategoryTemplate(
        category="美食",
        hook_patterns=(
            "这家{topic}我吃过不止一次，把点单经验整理出来了",
            "关于{topic}，好吃在哪、踩雷在哪，一次说清",
            "人均和排队情况都写在前面，{topic}探店记录",
        ),
        section_titles=("环境与排队情况", "招牌菜逐道点评", "价格与分量", "适合什么场合去"),
        proof_prompt="【补充证据：菜单价格照片与菜品实拍，注明到店日期与人数】",
        cta_patterns=("去过的朋友可以补充你觉得好吃的菜", "想看同商圈其他店的可以留言"),
        title_patterns=("{topic}探店：人均和必点菜都写清了", "吃过几次{topic}，点单避坑指南", "{topic}值得排队吗？真实记录"),
        tone_note="写清价格、分量与排队时间，口味评价注明个人偏好",
    ),
    "旅行": CategoryTemplate(
        category="旅行",
        hook_patterns=(
            "{topic}行程复盘：好玩的和踩坑的都写了",
            "去{topic}之前查了很多攻略，回来把实测版本整理出来",
            "{topic}几天怎么安排不赶路，这篇是我的实际走法",
        ),
        section_titles=("行程总览与交通", "每天的实际安排", "花费明细", "踩坑提醒与替代方案"),
        proof_prompt="【补充证据：车票/门票价格截图与实际花费清单，注明出行日期】",
        cta_patterns=("计划去的朋友可以收藏对照自己的行程", "有疑问的评论区问，我按实际经历回答"),
        title_patterns=("{topic}行程复盘：花费和踩坑都写了", "去{topic}这样安排不赶路", "{topic}实测攻略：交通住宿全记录"),
        tone_note="注明出行日期与季节，价格和开放时间以当时为准并提醒复核",
    ),
    "学习": CategoryTemplate(
        category="学习",
        hook_patterns=(
            "{topic}我是怎么学的：方法、节奏和复盘都在这篇",
            "关于{topic}，先说我的基础，再说实际用了什么方法",
            "{topic}学习记录：有效的方法和走过的弯路",
        ),
        section_titles=("我的起点与目标", "实际使用的方法", "每周节奏与复盘", "效果与下一步计划"),
        proof_prompt="【补充证据：练习记录或阶段性自测结果，注明统计口径与时间范围】",
        cta_patterns=("同在备考的朋友可以交流各自的节奏", "需要资料清单的可以留言说明科目"),
        title_patterns=("{topic}学习方法：我的实际节奏与复盘", "从零开始学{topic}，这几步最有用", "{topic}避坑：我走过的弯路别再走"),
        tone_note="只分享个人方法与记录，不承诺考试结果，注明适用基础",
    ),
    "职场": CategoryTemplate(
        category="职场",
        hook_patterns=(
            "{topic}这件事，我踩过坑之后总结了这几条",
            "关于{topic}，把可直接套用的做法整理出来了",
            "工作中遇到{topic}，我是这样处理的",
        ),
        section_titles=("问题背景", "具体做法（可套用）", "实际结果", "注意事项与边界"),
        proof_prompt="【补充证据：脱敏后的流程截图或结果数据，注明统计周期】",
        cta_patterns=("同行可以补充你们团队的做法", "想看模板细节的可以留言"),
        title_patterns=("{topic}实操：可直接套用的做法", "工作中{topic}这样处理更稳", "{topic}复盘：有效动作与注意事项"),
        tone_note="案例脱敏，不披露公司内部信息，方法注明适用场景",
    ),
    "母婴": CategoryTemplate(
        category="母婴",
        hook_patterns=(
            "{topic}使用记录：只写我家宝宝的真实情况",
            "关于{topic}，先说月龄和场景，再说使用感受",
            "{topic}要不要入？我把优缺点都列出来了",
        ),
        section_titles=("宝宝月龄与使用场景", "使用过程与感受", "清洁与收纳", "适合与不适合的情况"),
        proof_prompt="【补充证据：不同场景下的使用记录，注明月龄与使用时长】",
        cta_patterns=("同月龄的妈妈可以交流使用经验", "有疑问的评论区问，我按自家情况回答"),
        title_patterns=("{topic}使用记录：优缺点都写了", "宝宝{topic}实测：按月龄说清楚", "{topic}值得入吗？真实使用分享"),
        tone_note="只写自家个案，不做医疗建议，个体差异务必注明",
    ),
    "通用": CategoryTemplate(
        category="通用",
        hook_patterns=(
            "关于{topic}，把我的实际经验整理成这篇",
            "{topic}这件事，先说结论，再展开细节",
            "聊聊{topic}：好用的、不好用的都写了",
        ),
        section_titles=("背景与结论", "具体做法", "实际效果", "注意事项"),
        proof_prompt="【补充证据：能支撑结论的记录、数据或对比，注明来源与时间】",
        cta_patterns=("有类似经历的朋友可以评论区交流", "想看更多细节的可以留言告诉我"),
        title_patterns=("{topic}经验分享：结论和细节都在这", "关于{topic}，我的实际做法", "{topic}复盘：有效与无效都写了"),
        tone_note="结论先行，经验注明适用条件，避免绝对化表述",
    ),
}


@dataclass
class NoteSkeleton:
    """Structured note skeleton produced by the builder."""

    category: str
    requested_category: str
    topic: str
    title_candidates: list[str]
    hook: str
    sections: list[dict]
    proof: str
    cta: str
    tone_note: str
    points_used: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "requested_category": self.requested_category,
            "topic": self.topic,
            "title_candidates": list(self.title_candidates),
            "hook": self.hook,
            "sections": [dict(s) for s in self.sections],
            "proof": self.proof,
            "cta": self.cta,
            "tone_note": self.tone_note,
            "points_used": list(self.points_used),
        }

    def to_markdown(self) -> str:
        lines = [f"# {self.title_candidates[0]}", ""]
        lines.append(f"> 类别：{self.category}｜主题：{self.topic}｜语气提示：{self.tone_note}")
        lines.append("")
        lines.append("## 开头钩子")
        lines.append(self.hook)
        lines.append("")
        for section in self.sections:
            lines.append(f"## {section['title']}")
            lines.append(section["body"])
            lines.append("")
        lines.append("## 证据与实测")
        lines.append(self.proof)
        lines.append("")
        lines.append("## 结尾互动")
        lines.append(self.cta)
        lines.append("")
        lines.append("## 备选标题")
        for title in self.title_candidates:
            lines.append(f"- {title}")
        return "\n".join(lines) + "\n"


def resolve_category(category: str) -> tuple[str, CategoryTemplate]:
    """Resolve a category name to (canonical name, template)."""
    if not isinstance(category, str):
        raise TypeError("category must be a string")
    key = category.strip()
    if key in TEMPLATES:
        return key, TEMPLATES[key]
    return "通用", TEMPLATES["通用"]


def is_evidence_point(point: str) -> bool:
    """Heuristic: does this point look like evidence/proof material?"""
    text = point.strip()
    if any(text.startswith(p) for p in _EVIDENCE_PREFIXES):
        return True
    if any(marker in text for marker in _EVIDENCE_MARKERS):
        return True
    return any(ch.isdigit() for ch in text)


def _clean_point(point: str) -> str:
    text = point.strip()
    for prefix in _EVIDENCE_PREFIXES:
        if text.startswith(prefix):
            return text[len(prefix):].strip()
    return text


def _section_body(title: str, points: list[str], topic: str) -> str:
    if points:
        return "。".join(p.rstrip("。") for p in points) + "。"
    return f"围绕「{title}」展开：先交代与{topic}相关的具体情况，再写清做法、感受与适用条件，避免空泛形容词。"


def build_note(
    category: str,
    topic: str,
    points: list[str] | None = None,
    *,
    hook_index: int = 0,
    cta_index: int = 0,
) -> NoteSkeleton:
    """Build a structured note skeleton."""
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("topic must not be empty")
    topic = topic.strip()
    resolved, template = resolve_category(category)
    raw_points = []
    for point in points or []:
        if not isinstance(point, str):
            raise TypeError("points must be strings")
        cleaned = _clean_point(point)
        if cleaned:
            raw_points.append((point, cleaned, is_evidence_point(point)))
    body_points = [c for (_, c, ev) in raw_points if not ev]
    evidence_points = [c for (_, c, ev) in raw_points if ev]
    sections: list[dict] = []
    n_sections = len(template.section_titles)
    for idx, title in enumerate(template.section_titles):
        assigned = body_points[idx::n_sections] if body_points else []
        sections.append({"title": title, "body": _section_body(title, assigned, topic)})
    if evidence_points:
        proof = "；".join(evidence_points) + "。以上为实测记录，注明条件与时间范围，个体体验存在差异。"
    else:
        proof = template.proof_prompt
    hook = template.hook_patterns[hook_index % len(template.hook_patterns)].format(topic=topic)
    cta = template.cta_patterns[cta_index % len(template.cta_patterns)]
    titles = [p.format(topic=topic) for p in template.title_patterns]
    return NoteSkeleton(
        category=resolved,
        requested_category=category.strip() if isinstance(category, str) else str(category),
        topic=topic,
        title_candidates=titles,
        hook=hook,
        sections=sections,
        proof=proof,
        cta=cta,
        tone_note=template.tone_note,
        points_used=[c for (_, c, _) in raw_points],
    )


def template_summary_lines() -> list[str]:
    """One line per category describing its template (for CLI listing)."""
    lines = []
    for name in CATEGORIES:
        tpl = TEMPLATES[name]
        lines.append(
            f"{name}：{len(tpl.section_titles)} 个正文小节（{'/'.join(tpl.section_titles)}），"
            f"{len(tpl.title_patterns)} 个标题模板"
        )
    return lines
