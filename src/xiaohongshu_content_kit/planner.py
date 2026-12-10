"""7-day posting planner based on editorial time-slot heuristics.

The slot preferences are experience-based heuristics, NOT platform
data and NOT a traffic prediction; every plan output carries that
disclaimer. Invariants: exactly 7 days, no duplicate (day, slot)
pairs, categories respected, deterministic given the same inputs.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta

HEURISTIC_DISCLAIMER = "时段建议为经验启发式，非平台官方数据，不保证流量效果"

SLOTS: dict[str, str] = {
    "morning_commute": "07:30 通勤时段",
    "lunch": "11:30 午餐前",
    "afternoon": "15:30 下午茶时段",
    "evening_commute": "18:30 晚间通勤",
    "dinner": "19:30 晚餐前后",
    "night": "21:30 夜间休闲",
}

SLOT_ORDER = tuple(SLOTS.keys())

CATEGORY_SLOT_PREFERENCE: dict[str, tuple[str, ...]] = {
    "美妆": ("night", "evening_commute", "afternoon"),
    "美食": ("lunch", "dinner", "afternoon"),
    "旅行": ("afternoon", "night", "lunch"),
    "学习": ("night", "morning_commute", "evening_commute"),
    "职场": ("morning_commute", "evening_commute", "night"),
    "母婴": ("afternoon", "morning_commute", "night"),
    "通用": ("evening_commute", "night", "lunch"),
}

WEEKDAY_LABELS = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")

WEEKEND_BOOST = {"旅行", "美食", "母婴"}


@dataclass(frozen=True)
class PlanEntry:
    """One scheduled note slot."""

    day_offset: int
    date: str
    weekday: str
    slot: str
    slot_label: str
    category: str
    topic: str
    note: str

    def to_dict(self) -> dict:
        return {
            "day_offset": self.day_offset,
            "date": self.date,
            "weekday": self.weekday,
            "slot": self.slot,
            "slot_label": self.slot_label,
            "category": self.category,
            "topic": self.topic,
            "note": self.note,
        }


@dataclass
class WeekPlan:
    """A 7-day posting plan."""

    start_date: str
    entries: list[PlanEntry]
    disclaimer: str = HEURISTIC_DISCLAIMER

    def to_dict(self) -> dict:
        return {
            "start_date": self.start_date,
            "days": 7,
            "disclaimer": self.disclaimer,
            "entries": [e.to_dict() for e in self.entries],
        }

    def summary_lines(self) -> list[str]:
        lines = [f"7 天发布计划（起始 {self.start_date}）", f"说明：{self.disclaimer}"]
        for entry in self.entries:
            lines.append(
                f"{entry.date} {entry.weekday} {entry.slot_label}｜{entry.category}｜{entry.topic}"
            )
        return lines


def parse_start_date(value: str) -> date:
    """Parse an ISO ``YYYY-MM-DD`` date; bad formats raise ValueError."""
    if not isinstance(value, str):
        raise TypeError("start date must be a string")
    text = value.strip()
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"invalid date format, expected YYYY-MM-DD: {value!r}") from exc


def _normalize_topics(topics: list[str] | None, categories: list[str]) -> list[str]:
    cleaned = [t.strip() for t in (topics or []) if isinstance(t, str) and t.strip()]
    if cleaned:
        return cleaned
    return [f"{c}主题" for c in categories]


def plan_week(
    categories: list[str],
    topics: list[str] | None = None,
    start_date: str = "2026-12-14",
    *,
    posts_per_day: int = 1,
    seed: int = 20261210,
) -> WeekPlan:
    """Build a deterministic 7-day posting plan."""
    if not categories:
        raise ValueError("categories must not be empty")
    cleaned_categories: list[str] = []
    for category in categories:
        if not isinstance(category, str) or not category.strip():
            raise ValueError("categories must be non-empty strings")
        cleaned_categories.append(category.strip())
    start = parse_start_date(start_date)
    per_day = max(1, min(3, int(posts_per_day)))
    topic_pool = _normalize_topics(topics, cleaned_categories)
    rng = random.Random(seed)
    category_order = list(cleaned_categories)
    rng.shuffle(category_order)
    entries: list[PlanEntry] = []
    used: set[tuple[int, str]] = set()
    topic_cursor = 0
    for day_offset in range(7):
        current = start + timedelta(days=day_offset)
        weekday_label = WEEKDAY_LABELS[current.weekday()]
        is_weekend = current.weekday() >= 5
        day_slots: list[str] = []
        for slot_index in range(per_day):
            category = category_order[(day_offset * per_day + slot_index) % len(category_order)]
            if is_weekend and slot_index == 0:
                weekend_choices = [c for c in category_order if c in WEEKEND_BOOST]
                if weekend_choices:
                    category = weekend_choices[day_offset % len(weekend_choices)]
            preference = CATEGORY_SLOT_PREFERENCE.get(category, CATEGORY_SLOT_PREFERENCE["通用"])
            slot = next(
                (s for s in preference if (day_offset, s) not in used and s not in day_slots),
                next(s for s in SLOT_ORDER if (day_offset, s) not in used and s not in day_slots),
            )
            used.add((day_offset, slot))
            day_slots.append(slot)
            topic = topic_pool[topic_cursor % len(topic_pool)]
            topic_cursor += 1
            note = "周末时段（经验启发式）" if is_weekend else "工作日时段（经验启发式）"
            entries.append(
                PlanEntry(
                    day_offset=day_offset,
                    date=current.isoformat(),
                    weekday=weekday_label,
                    slot=slot,
                    slot_label=SLOTS[slot],
                    category=category,
                    topic=topic,
                    note=note,
                )
            )
    return WeekPlan(start_date=start.isoformat(), entries=entries)


def plan_invariants_ok(plan: WeekPlan, categories: list[str]) -> list[str]:
    """Return invariant violations for a plan (empty list = all hold)."""
    problems: list[str] = []
    days = {e.day_offset for e in plan.entries}
    if days != set(range(7)):
        problems.append(f"计划天数异常：{sorted(days)}")
    pairs = [(e.day_offset, e.slot) for e in plan.entries]
    if len(pairs) != len(set(pairs)):
        problems.append("存在重复的 (天, 时段) 组合")
    allowed = {c.strip() for c in categories}
    for entry in plan.entries:
        if entry.category not in allowed:
            problems.append(f"条目类别不在输入集合内：{entry.category}")
    if plan.disclaimer != HEURISTIC_DISCLAIMER:
        problems.append("计划缺少启发式免责说明")
    return problems
