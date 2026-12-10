"""Hashtag generator with per-category keyword banks.

Tags are assembled deterministically: topic keywords first, then
category core tags, long-tail tags and scene tags. Every tag starts
with ``#`` and contains no whitespace; duplicates are removed keeping
first-seen order. Result size is clamped to ``[min_count, max_count]``
and defaults to 8 tags.
"""

from __future__ import annotations

from .builder import resolve_category
from .textutil import dedupe_preserve_order

DEFAULT_COUNT = 8
MIN_COUNT = 1
MAX_COUNT = 20

KEYWORD_BANK: dict[str, dict[str, tuple[str, ...]]] = {
    "美妆": {
        "core": ("美妆分享", "护肤日常", "彩妆测评", "好物分享"),
        "long_tail": ("油皮护肤", "敏感肌护理", "平价彩妆", "通勤妆容", "新手化妆"),
        "scene": ("日常妆容", "约会妆容", "换季护肤", "晚间护肤"),
    },
    "美食": {
        "core": ("美食探店", "美食分享", "吃货日常", "探店记录"),
        "long_tail": ("平价美食", "本地美食", "隐藏小店", "必点菜品", "人均消费"),
        "scene": ("周末探店", "朋友聚餐", "一人食", "夜宵推荐"),
    },
    "旅行": {
        "core": ("旅行攻略", "旅行记录", "出行分享", "景点打卡"),
        "long_tail": ("小众旅行地", "自驾路线", "旅行花费", "行程安排", "避坑指南"),
        "scene": ("周末出游", "亲子旅行", "独自旅行", "假期旅行"),
    },
    "学习": {
        "core": ("学习方法", "学习记录", "自律打卡", "备考经验"),
        "long_tail": ("学习计划", "错题整理", "记忆方法", "时间管理", "复习节奏"),
        "scene": ("早起学习", "图书馆日常", "考试周", "碎片时间学习"),
    },
    "职场": {
        "core": ("职场经验", "工作日常", "职场成长", "效率工具"),
        "long_tail": ("职场沟通", "汇报技巧", "新人入职", "项目复盘", "办公技巧"),
        "scene": ("通勤日常", "远程办公", "会议记录", "加班日常"),
    },
    "母婴": {
        "core": ("母婴好物", "育儿日常", "宝宝用品", "新手妈妈"),
        "long_tail": ("宝宝护理", "辅食记录", "母婴测评", "带娃日常", "睡眠记录"),
        "scene": ("遛娃日常", "居家带娃", "宝宝出行", "亲子时光"),
    },
    "通用": {
        "core": ("经验分享", "生活记录", "日常分享", "实用技巧"),
        "long_tail": ("避坑指南", "新手入门", "省钱技巧", "效率提升", "真实测评"),
        "scene": ("日常记录", "周末日常", "生活方式", "好物推荐"),
    },
}


def normalize_tag(raw: str) -> str:
    """Normalize one tag: strip spaces/#, drop inner whitespace, add #."""
    if not isinstance(raw, str):
        raise TypeError("tag must be a string")
    text = raw.strip().lstrip("#")
    text = "".join(text.split())
    text = text.strip("，,、;；。")
    if not text:
        return ""
    return f"#{text}"


def normalize_tags(raw_tags: list[str]) -> list[str]:
    """Normalize a list of tags, dropping empties, keeping order."""
    out = []
    for raw in raw_tags:
        tag = normalize_tag(raw)
        if tag:
            out.append(tag)
    return dedupe_preserve_order(out)


def bank_tags(category: str) -> list[str]:
    """All bank tags for a category in core/long-tail/scene order."""
    resolved, _ = resolve_category(category)
    bank = KEYWORD_BANK[resolved]
    tags: list[str] = []
    for group in ("core", "long_tail", "scene"):
        tags.extend(normalize_tag(t) for t in bank[group])
    return dedupe_preserve_order(tags)


def generate_hashtags(
    category: str = "通用",
    keywords: list[str] | None = None,
    count: int = DEFAULT_COUNT,
    *,
    min_count: int = MIN_COUNT,
    max_count: int = MAX_COUNT,
    include_scene: bool = True,
) -> list[str]:
    """Generate hashtags for a note."""
    if not isinstance(count, int) or isinstance(count, bool):
        raise TypeError("count must be an integer")
    if min_count < 1 or max_count < min_count:
        raise ValueError("require 1 <= min_count <= max_count")
    target = max(min_count, min(max_count, count))
    resolved, _ = resolve_category(category)
    bank = KEYWORD_BANK[resolved]
    pool: list[str] = []
    pool.extend(normalize_tags(list(keywords or [])))
    pool.extend(normalize_tag(t) for t in bank["core"])
    pool.extend(normalize_tag(t) for t in bank["long_tail"])
    if include_scene:
        pool.extend(normalize_tag(t) for t in bank["scene"])
    pool = dedupe_preserve_order([t for t in pool if t])
    return pool[:target]


def expand_keywords(keywords: list[str]) -> list[str]:
    """Expand topic keywords with common suffix variants (deterministic)."""
    out: list[str] = []
    for raw in keywords or []:
        base = "".join(str(raw).strip().lstrip("#").split())
        if not base:
            continue
        out.append(base)
        if len(base) <= 8:
            out.append(f"{base}分享")
            out.append(f"{base}记录")
    return dedupe_preserve_order(out)


def generate_from_topic(
    category: str,
    topic: str,
    extra_keywords: list[str] | None = None,
    count: int = DEFAULT_COUNT,
) -> list[str]:
    """Generate hashtags from a topic string plus optional keywords."""
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("topic must not be empty")
    seeds = expand_keywords([topic.strip()] + list(extra_keywords or []))
    return generate_hashtags(category=category, keywords=seeds, count=count)


def format_hashtags(tags: list[str]) -> str:
    """Render tags as a single space-separated line for a note footer."""
    return " ".join(tags)


def validate_hashtags(tags: list[str]) -> list[str]:
    """Return validation problems for a tag list (empty = valid)."""
    problems: list[str] = []
    seen: set[str] = set()
    for tag in tags:
        if not tag.startswith("#"):
            problems.append(f"标签「{tag}」缺少 # 前缀")
        if any(ch.isspace() for ch in tag):
            problems.append(f"标签「{tag}」内部含有空格")
        if len(tag) <= 1:
            problems.append(f"标签「{tag}」内容为空")
        if tag in seen:
            problems.append(f"标签「{tag}」重复")
        seen.add(tag)
    return problems
