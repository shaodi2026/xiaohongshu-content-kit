"""Benchmark: scan + score + readability over 10,000 synthetic notes.

Run from the repository root:

    PYTHONPATH=src python3 benchmarks/bench.py
"""

import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from xiaohongshu_content_kit.lexicon import scan_text
from xiaohongshu_content_kit.readability import analyze_readability
from xiaohongshu_content_kit.scorer import score_title

N = 10_000

TITLES = [
    "5个新手护肤要点，油皮夏天这样做更清爽",
    "周末探店记录：人均和必点菜都写清了",
    "备考节奏分享：我的复习方法与复盘",
    "全网最顶级的面霜，百分百治愈痘痘",
    "旅行行程复盘：花费和踩坑都写了",
    "工作中汇报这样处理更稳？实测记录",
]
BODY_PARTS = [
    "先说结论，方法做对顺序比堆产品更重要。",
    "第一步先把基础情况交代清楚，再写具体做法。",
    "我记录了两周，情况有改善，个体体验存在差异。",
    "这款产品包治痘痘，稳赚不赔，错过后悔。",
    "同场景的朋友可以评论区交流各自的经验。",
    "价格和时间都写在前面，方便大家对照参考。",
]


def generate(n: int) -> list[tuple[str, str]]:
    rng = random.Random(20261210)
    notes = []
    for _ in range(n):
        title = rng.choice(TITLES)
        body = "".join(rng.choice(BODY_PARTS) for _ in range(rng.randint(3, 6)))
        notes.append((title, body))
    return notes


def main() -> int:
    notes = generate(N)

    start = time.perf_counter()
    total_hits = 0
    for title, body in notes:
        total_hits += len(scan_text(title + body))
    t_scan = time.perf_counter() - start

    start = time.perf_counter()
    total_score = 0.0
    for title, _ in notes:
        total_score += score_title(title).total
    t_score = time.perf_counter() - start

    start = time.perf_counter()
    for _, body in notes:
        analyze_readability(body, keywords=["记录", "方法"])
    t_read = time.perf_counter() - start

    total = t_scan + t_score + t_read
    print(f"notes={N}")
    print(f"scan_seconds={t_scan:.3f}")
    print(f"score_seconds={t_score:.3f}")
    print(f"readability_seconds={t_read:.3f}")
    print(f"total_seconds={total:.3f}")
    print(f"notes_per_second={N / total:.0f}")
    print(f"total_hits={total_hits}")
    print(f"avg_title_score={total_score / N:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
