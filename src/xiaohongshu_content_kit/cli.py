"""Command line interface for xiaohongshu-content-kit.

Subcommands: sample, check, titles, build, tags, plan, categories.
Everything runs locally; no scraping, no login, no automation.
Errors exit nonzero with a clear message on stderr.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .builder import CATEGORIES, build_note, template_summary_lines
from .hashtags import format_hashtags, generate_from_topic, generate_hashtags
from .planner import plan_week
from .report import check_note, verdict_line
from .scorer import format_score_lines, score_title
from .variants import variant_summary_lines

SAMPLE_NOTE = {
    "title": "5个新手护肤要点，油皮夏天这样做更清爽",
    "category": "美妆",
    "body": (
        "先说结论：油皮夏天护肤，清洁和保湿做对顺序，比堆产品更重要。\n"
        "清洁方面，洗面奶选温和的，早晚各一次就够了。洗完不紧绷，就是合适的信号。\n"
        "保湿方面，选清爽的乳液薄涂一层。太厚重的面霜夏天容易闷。\n"
        "我记录了两周，出油情况有改善。皮肤状态因人而异，建议先在耳后试用。\n"
        "同肤质的朋友可以评论区交流你们的经验。"
    ),
    "keywords": ["护肤", "油皮"],
    "points": ["洗面奶早晚各一次", "保湿薄涂清爽乳液", "证据:记录两周出油情况有改善"],
}

RISKY_SAMPLE = {
    "title": "全网最顶级的面霜，百分百治愈痘痘",
    "body": "这款产品国家级品质，包治痘痘，稳赚不赔，错过后悔。",
}


def sample_note_json() -> str:
    return json.dumps(SAMPLE_NOTE, ensure_ascii=False, indent=2)


def _read_note_file(path: str) -> tuple[str, str]:
    """Read a note from JSON ({title, body}) or plain text."""
    text = Path(path).read_text(encoding="utf-8")
    stripped = text.strip()
    if stripped.startswith("{"):
        data = json.loads(stripped)
        if not isinstance(data, dict) or "title" not in data:
            raise ValueError("JSON note must contain a 'title' field")
        return str(data["title"]), str(data.get("body", ""))
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("note file is empty")
    return lines[0].strip().lstrip("# ").strip(), "\n".join(lines[1:])


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print(f"written: {out}")
    else:
        print(text, end="" if text.endswith("\n") else "\n")


def cmd_sample(args: argparse.Namespace) -> int:
    if args.risky:
        payload = json.dumps(RISKY_SAMPLE, ensure_ascii=False, indent=2)
    else:
        payload = sample_note_json()
    _emit(payload + "\n", args.out)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    if args.file:
        title, body = _read_note_file(args.file)
    else:
        title, body = args.title or "", args.body or ""
    keywords = [k.strip() for k in (args.keywords or "").split(",") if k.strip()]
    custom = [w.strip() for w in (args.custom_words or "").split(",") if w.strip()]
    report = check_note(title, body, keywords=keywords or None, custom_words=custom or None)
    if args.json:
        _emit(report.to_json() + "\n", args.out)
    else:
        _emit(report.to_markdown(), args.out)
        if not args.out:
            print(verdict_line(report))
    return 0


def cmd_titles(args: argparse.Namespace) -> int:
    result = score_title(args.title)
    if args.json:
        from .variants import generate_variants

        payload = {
            "score": result.to_dict(),
            "variants": [v.to_dict() for v in generate_variants(args.title)],
        }
        _emit(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", args.out)
        return 0
    lines = format_score_lines(result)
    lines.append("")
    lines.append("A/B 变体：")
    lines.extend(variant_summary_lines(args.title)[1:])
    _emit("\n".join(lines) + "\n", args.out)
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    points = [p.strip() for p in (args.points or "").split(";") if p.strip()]
    skeleton = build_note(args.category, args.topic, points)
    if args.json:
        _emit(json.dumps(skeleton.to_dict(), ensure_ascii=False, indent=2) + "\n", args.out)
    else:
        _emit(skeleton.to_markdown(), args.out)
    return 0


def cmd_tags(args: argparse.Namespace) -> int:
    keywords = [k.strip() for k in (args.keywords or "").split(",") if k.strip()]
    if args.topic:
        tags = generate_from_topic(args.category, args.topic, keywords, count=args.count)
    else:
        tags = generate_hashtags(category=args.category, keywords=keywords, count=args.count)
    if args.json:
        _emit(json.dumps({"tags": tags}, ensure_ascii=False, indent=2) + "\n", args.out)
    else:
        _emit(format_hashtags(tags) + "\n", args.out)
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    categories = [c.strip() for c in args.categories.split(",") if c.strip()]
    topics = [t.strip() for t in (args.topics or "").split(",") if t.strip()]
    plan = plan_week(
        categories,
        topics or None,
        start_date=args.start,
        posts_per_day=args.per_day,
        seed=args.seed,
    )
    if args.json:
        _emit(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2) + "\n", args.out)
    else:
        _emit("\n".join(plan.summary_lines()) + "\n", args.out)
    return 0


def cmd_categories(args: argparse.Namespace) -> int:
    lines = ["支持的类别（未知类别自动使用通用模板）：" + "、".join(CATEGORIES)]
    lines.extend(template_summary_lines())
    _emit("\n".join(lines) + "\n", args.out)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xhs-kit",
        description="小红书离线内容工具包：标题评分、敏感词扫描、结构生成、话题标签、发布计划（纯本地文本工具）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sample = sub.add_parser("sample", help="输出示例笔记 JSON")
    p_sample.add_argument("--out", help="写入文件路径")
    p_sample.add_argument("--risky", action="store_true", help="输出含敏感词的示例")
    p_sample.set_defaults(func=cmd_sample)

    p_check = sub.add_parser("check", help="标题评分 + 敏感词扫描 + 可读性合规报告")
    p_check.add_argument("file", nargs="?", help="笔记文件（JSON 或纯文本）")
    p_check.add_argument("--title", help="直接传入标题")
    p_check.add_argument("--body", help="直接传入正文")
    p_check.add_argument("--keywords", help="逗号分隔的关键词（算密度）")
    p_check.add_argument("--custom-words", help="逗号分隔的自定义敏感词")
    p_check.add_argument("--json", action="store_true", help="输出 JSON")
    p_check.add_argument("--out", help="报告写入文件路径")
    p_check.set_defaults(func=cmd_check)

    p_titles = sub.add_parser("titles", help="标题评分与 A/B 变体")
    p_titles.add_argument("title", help="要评分的标题")
    p_titles.add_argument("--json", action="store_true", help="输出 JSON")
    p_titles.add_argument("--out", help="写入文件路径")
    p_titles.set_defaults(func=cmd_titles)

    p_build = sub.add_parser("build", help="按类别模板生成笔记骨架")
    p_build.add_argument("--category", default="通用", help="类别：美妆/美食/旅行/学习/职场/母婴/通用")
    p_build.add_argument("--topic", required=True, help="笔记主题")
    p_build.add_argument("--points", help="分号分隔的要点；证据: 开头的要点进入证据区")
    p_build.add_argument("--json", action="store_true", help="输出 JSON")
    p_build.add_argument("--out", help="写入文件路径")
    p_build.set_defaults(func=cmd_build)

    p_tags = sub.add_parser("tags", help="生成话题标签")
    p_tags.add_argument("--category", default="通用", help="类别")
    p_tags.add_argument("--topic", help="主题（用于扩展长尾标签）")
    p_tags.add_argument("--keywords", help="逗号分隔的关键词")
    p_tags.add_argument("--count", type=int, default=8, help="标签数量（1-20，默认 8）")
    p_tags.add_argument("--json", action="store_true", help="输出 JSON")
    p_tags.add_argument("--out", help="写入文件路径")
    p_tags.set_defaults(func=cmd_tags)

    p_plan = sub.add_parser("plan", help="生成 7 天发布计划（经验启发式时段）")
    p_plan.add_argument("--categories", required=True, help="逗号分隔的类别列表")
    p_plan.add_argument("--topics", help="逗号分隔的主题列表")
    p_plan.add_argument("--start", default="2026-12-14", help="起始日期 YYYY-MM-DD")
    p_plan.add_argument("--per-day", type=int, default=1, help="每天发布数（1-3）")
    p_plan.add_argument("--seed", type=int, default=20261210, help="轮换随机种子")
    p_plan.add_argument("--json", action="store_true", help="输出 JSON")
    p_plan.add_argument("--out", help="写入文件路径")
    p_plan.set_defaults(func=cmd_plan)

    p_categories = sub.add_parser("categories", help="列出类别模板")
    p_categories.add_argument("--out", help="写入文件路径")
    p_categories.set_defaults(func=cmd_categories)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except FileNotFoundError as exc:
        print(f"error: file not found: {exc.filename}", file=sys.stderr)
        return 2
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
