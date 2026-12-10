import random
import unittest

from xiaohongshu_content_kit.planner import (
    HEURISTIC_DISCLAIMER,
    parse_start_date,
    plan_invariants_ok,
    plan_week,
)
from xiaohongshu_content_kit.readability import (
    analyze_readability,
    keyword_density,
    rate_avg_sentence_length,
    readability_summary_lines,
)
from xiaohongshu_content_kit.textutil import split_paragraphs, split_sentences


class ReadabilityTests(unittest.TestCase):
    def test_empty_text_raises(self):
        with self.assertRaises(ValueError):
            analyze_readability("  ")

    def test_non_string_raises(self):
        with self.assertRaises(TypeError):
            analyze_readability(None)

    def test_sentence_count(self):
        report = analyze_readability("第一句。第二句！第三句？")
        self.assertEqual(report.sentence_count, 3)

    def test_sentence_without_terminator(self):
        report = analyze_readability("没有标点的一段话")
        self.assertEqual(report.sentence_count, 1)

    def test_paragraph_count(self):
        report = analyze_readability("第一段。\n第二段。\n第三段。")
        self.assertEqual(report.paragraph_count, 3)

    def test_avg_sentence_length(self):
        report = analyze_readability("短句。短句。")
        self.assertGreater(report.avg_sentence_length, 0)
        self.assertLess(report.avg_sentence_length, 10)

    def test_long_sentence_warning(self):
        long_sentence = "这是一个" + "非常长的句子" * 10 + "。"
        report = analyze_readability(long_sentence)
        self.assertTrue(report.long_sentences)
        self.assertTrue(any("超过" in s for s in report.suggestions))

    def test_keyword_density(self):
        density = keyword_density("护肤护肤记录", ["护肤"])
        self.assertGreater(density["护肤"], 0)

    def test_keyword_density_empty_text(self):
        self.assertEqual(keyword_density("", ["护肤"]), {"护肤": 0.0})

    def test_rating_bands(self):
        self.assertEqual(rate_avg_sentence_length(10), "轻快易读")
        self.assertEqual(rate_avg_sentence_length(22), "节奏适中")
        self.assertEqual(rate_avg_sentence_length(35), "略显冗长")
        self.assertEqual(rate_avg_sentence_length(60), "句子过长")
        self.assertEqual(rate_avg_sentence_length(0), "无内容")

    def test_emoji_counted(self):
        report = analyze_readability("记录✨分享✨要点。")
        self.assertEqual(report.emoji_count, 2)

    def test_to_dict(self):
        data = analyze_readability("短句。短句。", keywords=["短句"]).to_dict()
        self.assertIn("keyword_density", data)
        self.assertIn("rating", data)

    def test_summary_lines(self):
        lines = readability_summary_lines(analyze_readability("短句。短句。"))
        self.assertTrue(any("平均句长" in line for line in lines))

    def test_split_sentences_english(self):
        self.assertEqual(len(split_sentences("One! Two? Three…")), 3)

    def test_split_paragraphs_blank_lines(self):
        self.assertEqual(len(split_paragraphs("a\n\nb\n\n\nc")), 3)

    def test_single_paragraph_suggestion(self):
        text = "。".join(["这是一个句子"] * 60) + "。"
        report = analyze_readability(text)
        self.assertTrue(report.suggestions)

    def test_high_density_suggestion(self):
        report = analyze_readability("护肤" * 30 + "。", keywords=["护肤"])
        self.assertTrue(any("密度" in s for s in report.suggestions))


class PlannerTests(unittest.TestCase):
    def test_seven_days(self):
        plan = plan_week(["美妆"], start_date="2026-12-14")
        self.assertEqual({e.day_offset for e in plan.entries}, set(range(7)))
        self.assertEqual(len(plan.entries), 7)

    def test_no_duplicate_slots(self):
        plan = plan_week(["美妆", "美食"], posts_per_day=3)
        pairs = [(e.day_offset, e.slot) for e in plan.entries]
        self.assertEqual(len(pairs), len(set(pairs)))

    def test_categories_respected(self):
        cats = ["学习", "职场"]
        plan = plan_week(cats, posts_per_day=2)
        self.assertTrue(all(e.category in cats for e in plan.entries))

    def test_deterministic(self):
        a = plan_week(["美妆", "美食", "旅行"], ["a", "b"], start_date="2026-12-14")
        b = plan_week(["美妆", "美食", "旅行"], ["a", "b"], start_date="2026-12-14")
        self.assertEqual(a.to_dict(), b.to_dict())

    def test_seed_changes_rotation(self):
        a = plan_week(["美妆", "美食", "旅行", "学习"], seed=1)
        b = plan_week(["美妆", "美食", "旅行", "学习"], seed=2)
        self.assertNotEqual([e.category for e in a.entries], [e.category for e in b.entries])

    def test_disclaimer_present(self):
        plan = plan_week(["通用"])
        self.assertEqual(plan.disclaimer, HEURISTIC_DISCLAIMER)
        self.assertIn("非平台官方数据", plan.summary_lines()[1])

    def test_bad_date_raises(self):
        with self.assertRaises(ValueError):
            plan_week(["美妆"], start_date="2026/12/14")

    def test_bad_date_text_raises(self):
        with self.assertRaises(ValueError):
            parse_start_date("next monday")

    def test_parse_date_ok(self):
        self.assertEqual(parse_start_date("2026-12-14").isoformat(), "2026-12-14")

    def test_empty_categories_raise(self):
        with self.assertRaises(ValueError):
            plan_week([])

    def test_blank_category_raises(self):
        with self.assertRaises(ValueError):
            plan_week(["  "])

    def test_posts_per_day_clamped(self):
        plan = plan_week(["通用"], posts_per_day=99)
        self.assertEqual(len(plan.entries), 21)

    def test_dates_consecutive(self):
        plan = plan_week(["通用"], start_date="2026-12-14")
        dates = [e.date for e in plan.entries]
        self.assertEqual(dates[0], "2026-12-14")
        self.assertEqual(dates[-1], "2026-12-20")

    def test_weekday_labels(self):
        plan = plan_week(["通用"], start_date="2026-12-14")
        self.assertEqual(plan.entries[0].weekday, "周一")

    def test_food_prefers_meal_slots(self):
        plan = plan_week(["美食"], posts_per_day=1)
        self.assertTrue(all(e.slot == "lunch" for e in plan.entries))

    def test_beauty_prefers_night(self):
        plan = plan_week(["美妆"], posts_per_day=1)
        self.assertTrue(all(e.slot == "night" for e in plan.entries))

    def test_topics_rotate(self):
        plan = plan_week(["通用"], ["主题甲", "主题乙"])
        topics = [e.topic for e in plan.entries]
        self.assertIn("主题甲", topics)
        self.assertIn("主题乙", topics)

    def test_default_topics_from_categories(self):
        plan = plan_week(["学习"])
        self.assertTrue(all(e.topic == "学习主题" for e in plan.entries))

    def test_invariants_helper_ok(self):
        cats = ["美妆", "美食"]
        plan = plan_week(cats, posts_per_day=2)
        self.assertEqual(plan_invariants_ok(plan, cats), [])

    def test_random_invariants(self):
        rng = random.Random(314)
        all_cats = ["美妆", "美食", "旅行", "学习", "职场", "母婴", "通用"]
        for _ in range(40):
            cats = rng.sample(all_cats, rng.randint(1, 4))
            per_day = rng.randint(1, 3)
            plan = plan_week(cats, posts_per_day=per_day, seed=rng.randint(0, 9999))
            self.assertEqual(plan_invariants_ok(plan, cats), [])
            self.assertEqual(len(plan.entries), 7 * per_day)


if __name__ == "__main__":
    unittest.main()
