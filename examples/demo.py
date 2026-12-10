"""End-to-end demo: score, scan, readability, variants, tags and plan.

Run from the repository root:

    PYTHONPATH=src python3 examples/demo.py

Fully offline and deterministic.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from xiaohongshu_content_kit.cli import SAMPLE_NOTE
from xiaohongshu_content_kit.hashtags import format_hashtags, generate_from_topic
from xiaohongshu_content_kit.lexicon import category_label, scan_text
from xiaohongshu_content_kit.planner import plan_week
from xiaohongshu_content_kit.readability import analyze_readability, readability_summary_lines
from xiaohongshu_content_kit.report import check_note, verdict_line
from xiaohongshu_content_kit.scorer import format_score_lines, score_title
from xiaohongshu_content_kit.variants import variant_summary_lines


def main() -> int:
    title = SAMPLE_NOTE["title"]
    body = SAMPLE_NOTE["body"]

    print("=== 标题评分 ===")
    for line in format_score_lines(score_title(title)):
        print(line)

    print()
    print("=== 敏感词扫描（示例正文）===")
    hits = scan_text(title + body)
    if hits:
        for hit in hits:
            print(f"{hit.word} [{category_label(hit.category)}] 位置 {hit.start}-{hit.end}：{hit.suggestion}")
    else:
        print("未命中敏感词")

    print()
    print("=== 风险示例扫描 ===")
    risky = "全网最顶级的面霜，百分百治愈痘痘，稳赚不赔"
    for hit in scan_text(risky):
        print(f"{hit.word} [{category_label(hit.category)}] 位置 {hit.start}-{hit.end}：{hit.suggestion}")

    print()
    print("=== 可读性 ===")
    for line in readability_summary_lines(analyze_readability(body, keywords=SAMPLE_NOTE["keywords"])):
        print(line)

    print()
    print("=== A/B 标题变体 ===")
    for line in variant_summary_lines(title):
        print(line)

    print()
    print("=== 话题标签 ===")
    print(format_hashtags(generate_from_topic("美妆", "油皮护肤", count=8)))

    print()
    print("=== 7 天发布计划 ===")
    plan = plan_week(["美妆", "美食", "学习"], ["油皮护肤", "周末探店", "备考节奏"], start_date="2026-12-14")
    for line in plan.summary_lines():
        print(line)

    print()
    print("=== 合规结论 ===")
    print(verdict_line(check_note(title, body, keywords=SAMPLE_NOTE["keywords"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
