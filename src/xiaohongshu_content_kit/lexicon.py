"""Sensitive-word lexicon and scanner for advertising-law risky expressions.

This module is a purely local, offline text checker. It contains a built-in
categorized lexicon of Chinese expressions that are commonly risky under
advertising law and platform review (superlatives, guarantees, medical
claims, financial promises, authority misuse). Scanning never performs any
network access and never contacts any platform.

Overlap policy
--------------
Every occurrence of every lexicon word is reported, including overlapping
hits. For example, the text "最顶级" yields a hit for "最" and a hit for
"顶级" when both words are in the lexicon. Hits are sorted by start
position, then by longer word first, then by word text, so output is
deterministic. This "report all" policy is deliberately simple and matches
a brute-force substring-search oracle exactly, which the test suite uses
for randomized cross-checking.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LexiconEntry:
    """One sensitive word with its category and a safer replacement."""

    word: str
    category: str
    suggestion: str
    severity: int = 2


@dataclass(frozen=True)
class ScanHit:
    """One occurrence of a sensitive word inside a scanned text."""

    word: str
    category: str
    start: int
    end: int
    suggestion: str
    context: str
    severity: int = 2

    def to_dict(self) -> dict:
        return {
            "word": self.word,
            "category": self.category,
            "start": self.start,
            "end": self.end,
            "suggestion": self.suggestion,
            "context": self.context,
            "severity": self.severity,
        }


CATEGORY_LABELS: dict[str, str] = {
    "superlative": "绝对化用语",
    "guarantee": "效果保证",
    "medical": "医疗功效",
    "financial": "金融收益承诺",
    "authority": "权威误用",
    "exaggeration": "夸大宣传",
    "custom": "自定义词",
}

_BUILTIN: tuple[tuple[str, str, str, int], ...] = (
    ("最", "superlative", "改用「较为」「相对」或给出具体对比依据", 1),
    ("第一", "superlative", "改用「名列前茅」并注明排名来源与范围", 2),
    ("国家级", "superlative", "删除级别表述，改述具体资质或标准", 3),
    ("顶级", "superlative", "改用「高品质」并说明具体指标", 2),
    ("唯一", "superlative", "改用「少有」或限定具体范围后再表述", 2),
    ("首选", "superlative", "改用「值得考虑」并说明理由", 2),
    ("王牌", "superlative", "改用「主打」并说明具体特点", 1),
    ("极致", "superlative", "改用「细致」并给出可验证的细节", 1),
    ("完美", "superlative", "改用「表现均衡」并承认适用边界", 1),
    ("无敌", "superlative", "改用「表现突出」并给出对比对象", 2),
    ("史上最强", "superlative", "改用「近期表现较好」并注明时间范围", 3),
    ("全网最低", "superlative", "改用「价格有竞争力」并注明活动时间", 3),
    ("销量冠军", "superlative", "改用「销量靠前」并注明统计口径", 3),
    ("遥遥领先", "superlative", "改用「处于前列」并给出对比数据", 2),
    ("绝无仅有", "superlative", "改用「较为少见」并限定范围", 2),
    ("空前绝后", "superlative", "改用「较为少见」并限定范围", 2),
    ("包过", "guarantee", "改用「帮助提升通过概率」并说明条件", 3),
    ("保证", "guarantee", "改用「力争」或说明具体的服务承诺范围", 2),
    ("百分百", "guarantee", "改用「大概率」并给出依据", 3),
    ("100%", "guarantee", "改用「多数情况下」并给出依据", 2),
    ("无效退款", "guarantee", "如确有政策，写明退款条件与流程", 3),
    ("必过", "guarantee", "改用「有助于备考」并说明适用人群", 3),
    ("包治", "guarantee", "删除治疗承诺，改述使用体验", 3),
    ("一次见效", "guarantee", "改用「坚持使用后可能改善」并注明个体差异", 3),
    ("立竿见影", "guarantee", "改用「使用后感受较明显」并注明个体差异", 2),
    ("永不反弹", "guarantee", "改用「有助于维持状态」并注明个体差异", 3),
    ("包赔", "guarantee", "如确有政策，写明赔付条件与上限", 3),
    ("稳过", "guarantee", "改用「备考更充分」并说明方法", 2),
    ("包学会", "guarantee", "改用「循序渐进教学」并说明练习要求", 2),
    ("包就业", "guarantee", "改用「提供就业指导」并说明实际服务", 3),
    ("治愈", "medical", "删除治愈表述，非药品不得宣称治疗疾病", 3),
    ("根治", "medical", "删除根治表述，非药品不得宣称治疗疾病", 3),
    ("疗效", "medical", "改用「使用感受」并注明非药品", 2),
    ("药到病除", "medical", "删除治疗表述，改述日常护理体验", 3),
    ("抗癌", "medical", "删除抗癌表述，非药品不得宣称防癌抗癌", 3),
    ("防癌", "medical", "删除防癌表述，非药品不得宣称防癌抗癌", 3),
    ("消炎", "medical", "改用「舒缓」并注明非药品", 2),
    ("杀菌", "medical", "如无检测依据，改用「清洁」表述", 2),
    ("祛斑", "medical", "改用「改善肤色不均观感」并注明个体差异", 2),
    ("美白", "medical", "需特证支持；无特证改用「提亮肤色观感」", 2),
    ("减肥", "medical", "改用「辅助体重管理」并提示健康饮食运动", 2),
    ("降糖", "medical", "删除降糖表述，食品不得宣称降血糖功效", 3),
    ("降压", "medical", "删除降压表述，食品不得宣称降血压功效", 3),
    ("排毒", "medical", "改用「帮助日常代谢」并避免疾病化表述", 2),
    ("修复受损细胞", "medical", "删除细胞级表述，改述皮肤表面感受", 3),
    ("促进伤口愈合", "medical", "删除愈合表述，非药品不得宣称", 3),
    ("稳赚", "financial", "改用「历史表现」并提示投资有风险", 3),
    ("保本", "financial", "删除保本表述并提示本金风险", 3),
    ("高收益", "financial", "改用具体历史数据并提示风险", 2),
    ("零风险", "financial", "删除零风险表述并提示风险", 3),
    ("躺赚", "financial", "改用「被动收入的可能方式」并提示不确定性", 3),
    ("月入过万", "financial", "改用真实个案并注明不可复制", 3),
    ("日入千元", "financial", "改用真实个案并注明不可复制", 3),
    ("稳赚不赔", "financial", "删除收益承诺并提示投资有风险", 3),
    ("保收益", "financial", "删除收益保证并提示风险", 3),
    ("年化收益保证", "financial", "改用历史年化数据并提示不代表未来", 3),
    ("无风险套利", "financial", "删除无风险表述并说明套利风险", 3),
    ("翻倍收益", "financial", "改用具体历史数据并提示风险", 2),
    ("国家免检", "authority", "免检制度已取消，删除该表述", 3),
    ("官方认证", "authority", "如确有认证，写明认证机构与编号", 2),
    ("政府推荐", "authority", "删除政府背书表述，改述自身资质", 3),
    ("军工品质", "authority", "改用具体工艺指标，不借军工背书", 2),
    ("央视推荐", "authority", "删除媒体背书表述或注明具体报道", 3),
    ("专家一致推荐", "authority", "改用具名专家观点并注明出处", 2),
    ("国际认证", "authority", "写明具体认证机构、标准与编号", 2),
    ("驰名商标", "authority", "删除驰名商标宣传表述", 3),
    ("特供", "authority", "删除特供表述，改述产品本身特点", 2),
    ("秒杀一切", "exaggeration", "改用「对比表现较好」并给出对比对象", 2),
    ("碾压", "exaggeration", "改用「优于」并给出可验证对比", 1),
    ("吊打", "exaggeration", "改用「优于」并给出可验证对比", 1),
    ("逆天", "exaggeration", "改用「超出预期」并说明具体表现", 1),
    ("神器", "exaggeration", "改用「实用工具」并说明具体用途", 1),
    ("万能", "exaggeration", "改用「适用场景较多」并列明场景", 2),
    ("人人必备", "exaggeration", "改用「适合特定人群」并说明人群", 1),
    ("错过后悔", "exaggeration", "改用「活动期间可考虑」并注明时间", 1),
    ("限时疯抢", "exaggeration", "改用「活动期间」并写明起止时间", 1),
    ("清仓甩卖", "exaggeration", "如非真实清仓，改用「促销活动」", 2),
)

BUILTIN_LEXICON: tuple[LexiconEntry, ...] = tuple(
    LexiconEntry(word=w, category=c, suggestion=s, severity=sev)
    for (w, c, s, sev) in _BUILTIN
)

HYPE_WORDS: tuple[str, ...] = (
    "震惊", "惊呆", "必看", "速看", "赶紧", "千万别", "不看后悔",
    "内幕", "揭秘", "曝光", "绝了", "yyds", "封神", "天花板",
    "闭眼入", "无脑冲", "冲就完了", "血赚", "白嫖", "免费领",
    "手慢无", "错过再等一年", "全网都在", "刷爆", "爆火",
)


def lexicon_words() -> list[str]:
    """Return all built-in lexicon words in definition order."""
    return [entry.word for entry in BUILTIN_LEXICON]


def lexicon_by_category() -> dict[str, list[LexiconEntry]]:
    """Group built-in entries by category key."""
    grouped: dict[str, list[LexiconEntry]] = {}
    for entry in BUILTIN_LEXICON:
        grouped.setdefault(entry.category, []).append(entry)
    return grouped


def category_label(category: str) -> str:
    """Return the Chinese label for a category key (falls back to key)."""
    return CATEGORY_LABELS.get(category, category)


def _context_snippet(text: str, start: int, end: int, radius: int = 10) -> str:
    """Return a short context window around [start, end) with markers."""
    lo = max(0, start - radius)
    hi = min(len(text), end + radius)
    prefix = "…" if lo > 0 else ""
    suffix = "…" if hi < len(text) else ""
    return f"{prefix}{text[lo:start]}【{text[start:end]}】{text[end:hi]}{suffix}"


def _find_all(text: str, word: str) -> list[int]:
    """Return every start index of ``word`` in ``text``, overlaps allowed."""
    starts: list[int] = []
    if not word:
        return starts
    pos = text.find(word)
    while pos != -1:
        starts.append(pos)
        pos = text.find(word, pos + 1)
    return starts


def build_entries(
    custom_words: list[str] | None = None,
    custom_suggestion: str = "删除或改用更克制的表述",
) -> list[LexiconEntry]:
    """Return built-in entries plus validated custom entries."""
    entries = list(BUILTIN_LEXICON)
    seen = {entry.word for entry in entries}
    for raw in custom_words or []:
        if not isinstance(raw, str):
            raise TypeError("custom words must be strings")
        word = raw.strip()
        if not word or word in seen:
            continue
        seen.add(word)
        entries.append(
            LexiconEntry(
                word=word,
                category="custom",
                suggestion=custom_suggestion,
                severity=2,
            )
        )
    return entries


def scan_text(
    text: str,
    custom_words: list[str] | None = None,
    custom_suggestion: str = "删除或改用更克制的表述",
) -> list[ScanHit]:
    """Scan ``text`` and return all sensitive-word hits."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if text == "":
        return []
    entries = build_entries(custom_words, custom_suggestion)
    hits: list[ScanHit] = []
    for entry in entries:
        for start in _find_all(text, entry.word):
            end = start + len(entry.word)
            hits.append(
                ScanHit(
                    word=entry.word,
                    category=entry.category,
                    start=start,
                    end=end,
                    suggestion=entry.suggestion,
                    context=_context_snippet(text, start, end),
                    severity=entry.severity,
                )
            )
    hits.sort(key=lambda h: (h.start, -(h.end - h.start), h.word))
    return hits


def scan_summary(hits: list[ScanHit]) -> dict:
    """Summarize hits: total, per-category counts, severity totals."""
    by_category: dict[str, int] = {}
    severity_total = 0
    severe_count = 0
    for hit in hits:
        by_category[hit.category] = by_category.get(hit.category, 0) + 1
        severity_total += hit.severity
        if hit.severity >= 3:
            severe_count += 1
    return {
        "total_hits": len(hits),
        "by_category": dict(sorted(by_category.items())),
        "severity_total": severity_total,
        "severe_count": severe_count,
        "unique_words": sorted({h.word for h in hits}),
    }


def apply_suggestions(text: str, hits: list[ScanHit]) -> str:
    """Return ``text`` with hit spans wrapped in review markers."""
    if not hits:
        return text
    ordered = sorted(hits, key=lambda h: (h.start, -(h.end - h.start)))
    pieces: list[str] = []
    cursor = 0
    for hit in ordered:
        if hit.start < cursor:
            continue
        pieces.append(text[cursor:hit.start])
        pieces.append(f"【{text[hit.start:hit.end]}→{hit.suggestion}】")
        cursor = hit.end
    pieces.append(text[cursor:])
    return "".join(pieces)


def hype_hits(text: str) -> list[str]:
    """Return hype words present in ``text`` (unique, definition order)."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return [w for w in HYPE_WORDS if w in text]
