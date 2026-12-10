"""xiaohongshu-content-kit: offline local text toolkit for note drafting.

Pure Python standard library. No scraping, no login, no automation
against any platform, and no network calls anywhere in the package.
"""

from .builder import CATEGORIES, NoteSkeleton, build_note, resolve_category
from .hashtags import generate_from_topic, generate_hashtags
from .lexicon import ScanHit, scan_summary, scan_text
from .planner import HEURISTIC_DISCLAIMER, WeekPlan, plan_week
from .readability import ReadabilityReport, analyze_readability
from .report import ComplianceReport, check_note
from .scorer import TitleScore, rank_titles, score_title
from .variants import TitleVariant, generate_variants

__version__ = "1.0.0"

__all__ = [
    "CATEGORIES",
    "ComplianceReport",
    "HEURISTIC_DISCLAIMER",
    "NoteSkeleton",
    "ReadabilityReport",
    "ScanHit",
    "TitleScore",
    "TitleVariant",
    "WeekPlan",
    "__version__",
    "analyze_readability",
    "build_note",
    "check_note",
    "generate_from_topic",
    "generate_hashtags",
    "generate_variants",
    "plan_week",
    "rank_titles",
    "resolve_category",
    "scan_summary",
    "scan_text",
    "score_title",
]
