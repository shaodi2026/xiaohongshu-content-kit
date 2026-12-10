import random
import unittest
from collections import Counter

from xiaohongshu_content_kit.lexicon import (
    BUILTIN_LEXICON,
    HYPE_WORDS,
    apply_suggestions,
    build_entries,
    category_label,
    hype_hits,
    lexicon_by_category,
    lexicon_words,
    scan_summary,
    scan_text,
)


def brute_force_oracle(text, words):
    """Plain substring-search oracle: every occurrence, overlaps kept."""
    found = []
    for word in words:
        pos = text.find(word)
        while pos != -1:
            found.append((word, pos, pos + len(word)))
            pos = text.find(word, pos + 1)
    return Counter(found)


class LexiconDataTests(unittest.TestCase):
    def test_lexicon_not_empty(self):
        self.assertGreater(len(BUILTIN_LEXICON), 50)

    def test_words_unique(self):
        words = lexicon_words()
        self.assertEqual(len(words), len(set(words)))

    def test_every_entry_has_suggestion(self):
        for entry in BUILTIN_LEXICON:
            self.assertTrue(entry.suggestion.strip(), entry.word)

    def test_every_entry_has_category(self):
        for entry in BUILTIN_LEXICON:
            self.assertTrue(entry.category.strip(), entry.word)

    def test_severity_range(self):
        for entry in BUILTIN_LEXICON:
            self.assertIn(entry.severity, (1, 2, 3))

    def test_categories_cover_required(self):
        grouped = lexicon_by_category()
        for cat in ("superlative", "guarantee", "medical", "financial", "authority"):
            self.assertIn(cat, grouped)
            self.assertGreater(len(grouped[cat]), 3)

    def test_category_labels_chinese(self):
        self.assertEqual(category_label("superlative"), "绝对化用语")
        self.assertEqual(category_label("custom"), "自定义词")

    def test_category_label_unknown_falls_back(self):
        self.assertEqual(category_label("nope"), "nope")

    def test_hype_words_nonempty(self):
        self.assertGreater(len(HYPE_WORDS), 10)


class ScanTests(unittest.TestCase):
    def test_empty_text_no_hits(self):
        self.assertEqual(scan_text(""), [])

    def test_clean_text_no_hits(self):
        self.assertEqual(scan_text("今天天气不错，适合散步和读书。"), [])

    def test_single_hit_positions(self):
        hits = scan_text("这是最好的选择")
        words = [h.word for h in hits]
        self.assertIn("最", words)
        hit = [h for h in hits if h.word == "最"][0]
        self.assertEqual((hit.start, hit.end), (2, 3))

    def test_hit_fields(self):
        hits = scan_text("保证有效")
        self.assertTrue(hits)
        hit = hits[0]
        self.assertEqual(hit.category, "guarantee")
        self.assertTrue(hit.suggestion)
        self.assertIn("【", hit.context)

    def test_hit_to_dict(self):
        data = scan_text("稳赚不赔")[0].to_dict()
        self.assertEqual(data["word"], "稳赚不赔")
        self.assertIn("suggestion", data)

    def test_multiple_occurrences(self):
        hits = scan_text("保证保证")
        starts = sorted(h.start for h in hits if h.word == "保证")
        self.assertEqual(starts, [0, 2])

    def test_overlapping_hits_kept(self):
        hits = scan_text("最顶级")
        words = {h.word for h in hits}
        self.assertIn("最", words)
        self.assertIn("顶级", words)

    def test_hits_sorted_by_start(self):
        hits = scan_text("百分百治愈，保证有效")
        starts = [h.start for h in hits]
        self.assertEqual(starts, sorted(starts))

    def test_custom_words(self):
        hits = scan_text("这款面霜真香", custom_words=["真香"])
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].category, "custom")

    def test_custom_word_deduped_against_builtin(self):
        entries = build_entries(["保证", "保证", " 新词 "])
        words = [e.word for e in entries]
        self.assertEqual(words.count("保证"), 1)
        self.assertIn("新词", words)

    def test_custom_empty_words_dropped(self):
        entries = build_entries(["", "  "])
        self.assertEqual(len(entries), len(BUILTIN_LEXICON))

    def test_custom_non_string_raises(self):
        with self.assertRaises(TypeError):
            build_entries([123])

    def test_scan_non_string_raises(self):
        with self.assertRaises(TypeError):
            scan_text(None)

    def test_context_snippet_bounds(self):
        hits = scan_text("保证")
        self.assertEqual(hits[0].context, "【保证】")

    def test_medical_category(self):
        hits = scan_text("宣称可以治愈疾病")
        self.assertTrue(any(h.category == "medical" for h in hits))

    def test_financial_category(self):
        hits = scan_text("零风险高收益")
        cats = {h.category for h in hits}
        self.assertIn("financial", cats)

    def test_summary_counts(self):
        summary = scan_summary(scan_text("保证保证百分百"))
        self.assertEqual(summary["total_hits"], 3)
        self.assertEqual(summary["by_category"]["guarantee"], 3)
        self.assertGreaterEqual(summary["severe_count"], 1)

    def test_summary_empty(self):
        summary = scan_summary([])
        self.assertEqual(summary["total_hits"], 0)
        self.assertEqual(summary["unique_words"], [])

    def test_apply_suggestions_marks_hits(self):
        text = "保证有效"
        out = apply_suggestions(text, scan_text(text))
        self.assertIn("【保证→", out)

    def test_apply_suggestions_no_hits_unchanged(self):
        self.assertEqual(apply_suggestions("普通文本", []), "普通文本")

    def test_hype_hits_found(self):
        self.assertIn("震惊", hype_hits("震惊！这个方法绝了"))

    def test_hype_hits_clean(self):
        self.assertEqual(hype_hits("平静的日常记录"), [])


class RandomizedOracleTests(unittest.TestCase):
    def test_scan_matches_brute_force_oracle(self):
        rng = random.Random(20261210)
        words = lexicon_words()
        filler = list("的了是我在和人这中大为上个国地到以说时要就出会可也你对生能而子那得于着下自之年过发后作里用道行所然家种事成方多经么去法学如都同现当没动面起看定天分还进好小部其些主样理心她本前开但因只从想实日军者意无力它与长把机十民第公此已工使情明性知全三又关点正业外将两高间由问很最重并物手应战向头文体政美相见被利什二等产或新己制身果加西斯月话合回特代内信表化老给世位次度门任常先海通教儿原东声提立及比员解水名真论处走义各入几口认条平系气题活尔更别打女变四神总何电数安少报才结反受目太量再感建务做接必场件计管期市直德资命山金指克许统区保至队形社便空决者干石展马科司五基眼书非则听白却界达光放强即或难且权思王象完设式色路记南品住告类求据程北边死张该交规万拉格望觉术领共确传师观清今切院让识候带导争运笑飞风步改收根干造言联持组每济车亲极林服快办议往元英士证近失转夫令准布始怎呢存未远叫台单影具罗字爱击流备兵连调深商算质团集百需价花党华城石级整府离况亚请技际约示复病息究线似官火断精满支视消越器容照须九增研写称企八功吗包片史委花路华南安记山车马")
        for _ in range(120):
            chars = [rng.choice(filler) for _ in range(rng.randint(5, 60))]
            for _ in range(rng.randint(0, 4)):
                word = rng.choice(words)
                pos = rng.randint(0, len(chars))
                chars[pos:pos] = list(word)
            text = "".join(chars)
            expected = brute_force_oracle(text, words)
            actual = Counter((h.word, h.start, h.end) for h in scan_text(text))
            self.assertEqual(actual, expected, text)

    def test_scan_custom_matches_oracle(self):
        rng = random.Random(42)
        custom = ["苹果派", "香蕉船", "橙子汁"]
        all_words = lexicon_words() + custom
        for _ in range(40):
            parts = []
            for _ in range(rng.randint(1, 8)):
                parts.append(rng.choice(all_words + ["日常", "记录", "分享", "。"]))
            text = "".join(parts)
            expected = brute_force_oracle(text, all_words)
            actual = Counter((h.word, h.start, h.end) for h in scan_text(text, custom_words=custom))
            self.assertEqual(actual, expected, text)


if __name__ == "__main__":
    unittest.main()
