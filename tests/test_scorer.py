import random
import unittest

from xiaohongshu_content_kit.scorer import format_score_lines, rank_titles, score_title, score_titles
from xiaohongshu_content_kit.textutil import count_emoji, visible_length


class ScorerBasicTests(unittest.TestCase):
    def test_empty_title_raises(self):
        with self.assertRaises(ValueError):
            score_title("")

    def test_whitespace_title_raises(self):
        with self.assertRaises(ValueError):
            score_title("   ")

    def test_non_string_raises(self):
        with self.assertRaises(TypeError):
            score_title(123)

    def test_total_in_range(self):
        result = score_title("5个新手护肤要点，油皮夏天这样做更清爽")
        self.assertGreaterEqual(result.total, 0)
        self.assertLessEqual(result.total, 100)

    def test_ideal_length_full_marks(self):
        title = "新手护肤的五个要点记录分享"
        result = score_title(title)
        self.assertEqual(result.length_score, 25.0)

    def test_short_title_penalized(self):
        result = score_title("护肤")
        self.assertLess(result.length_score, 25.0)

    def test_long_title_penalized(self):
        result = score_title("这是一个非常非常长的标题用来测试长度惩罚效果是否生效的标题内容")
        self.assertLess(result.length_score, 25.0)

    def test_number_hook_scores(self):
        with_number = score_title("5个护肤要点记录分享给你")
        without = score_title("护肤要点记录分享给你看看")
        self.assertGreater(with_number.hook_score, without.hook_score)

    def test_question_hook_scores(self):
        result = score_title("油皮夏天到底怎么做才清爽？")
        self.assertTrue(result.details["has_question"])
        self.assertGreater(result.hook_score, 0)

    def test_contrast_hook_scores(self):
        result = score_title("原以为很贵，没想到平价又好用")
        self.assertTrue(result.details["contrast_words"])

    def test_benefit_words_detected(self):
        result = score_title("新手避坑攻略：护肤清单分享")
        self.assertTrue(result.details["benefit_words"])

    def test_emoji_ideal_band(self):
        result = score_title("护肤记录分享✨油皮要点整理")
        self.assertEqual(result.emoji_score, 15.0)

    def test_emoji_zero_slight_penalty(self):
        result = score_title("护肤记录分享油皮要点整理")
        self.assertEqual(result.emoji_score, 9.0)

    def test_emoji_too_many_penalized(self):
        result = score_title("护肤✨✨✨✨✨✨✨记录")
        self.assertLess(result.emoji_score, 10.0)

    def test_punctuation_stack_penalized(self):
        result = score_title("护肤记录！！！快来看！！！")
        self.assertLess(result.punctuation_score, 10.0)

    def test_unpaired_bracket_penalized(self):
        result = score_title("护肤记录【油皮要点整理分享")
        self.assertLess(result.punctuation_score, 10.0)

    def test_sensitive_word_penalty(self):
        result = score_title("百分百治愈痘痘的面霜分享")
        self.assertLess(result.hype_penalty, 0)
        self.assertIn("百分百", result.details["sensitive_words"])

    def test_hype_word_penalty(self):
        result = score_title("震惊！护肤记录分享给你")
        self.assertLess(result.hype_penalty, 0)

    def test_clean_title_no_penalty(self):
        result = score_title("油皮护肤记录：两周使用感受分享")
        self.assertEqual(result.hype_penalty, 0.0)

    def test_reasons_chinese_nonempty(self):
        result = score_title("5个护肤要点记录")
        self.assertTrue(result.reasons)
        self.assertTrue(any("长度" in r or "数字" in r for r in result.reasons))

    def test_grade_bands(self):
        self.assertIn(score_title("5个新手护肤要点，油皮夏天这样做更清爽✨").grade(), ("优秀", "良好"))
        self.assertEqual(score_title("百分百治愈").grade(), "需重写")

    def test_to_dict_keys(self):
        data = score_title("护肤记录分享要点").to_dict()
        for key in ("total", "length_score", "hook_score", "emoji_score", "hype_penalty", "reasons"):
            self.assertIn(key, data)

    def test_score_titles_preserves_order(self):
        titles = ["护肤记录", "5个护肤要点分享记录"]
        results = score_titles(titles)
        self.assertEqual([r.title for r in results], titles)

    def test_rank_titles_best_first(self):
        ranked = rank_titles(["护肤", "5个新手护肤要点，油皮夏天这样做更清爽"])
        self.assertGreaterEqual(ranked[0].total, ranked[-1].total)

    def test_format_lines(self):
        lines = format_score_lines(score_title("护肤记录分享要点"))
        self.assertTrue(lines[0].startswith("标题："))
        self.assertIn("总分", lines[1])


class ScorerPropertyTests(unittest.TestCase):
    def test_score_always_in_range_random(self):
        rng = random.Random(7)
        pool = list("护肤美食旅行学习职场母婴记录分享要点方法攻略新手避坑油皮清爽夏天")
        for _ in range(200):
            title = "".join(rng.choice(pool) for _ in range(rng.randint(1, 40)))
            if rng.random() < 0.3:
                title += str(rng.randint(1, 99))
            if rng.random() < 0.2:
                title += "✨" * rng.randint(1, 8)
            result = score_title(title)
            self.assertGreaterEqual(result.total, 0.0)
            self.assertLessEqual(result.total, 100.0)

    def test_number_hook_never_lowers_hook_score(self):
        rng = random.Random(99)
        bases = [
            "新手护肤要点记录分享", "油皮夏天清爽做法整理", "周末探店点单经验分享",
            "备考复习节奏与方法记录", "旅行行程安排与花费复盘", "职场汇报处理经验分享",
        ]
        for base in bases:
            before = score_title(base).hook_score
            for n in (3, 5, 7, 10):
                after = score_title(f"{n}个要点：{base}").hook_score
                self.assertGreaterEqual(after, before, base)
        for _ in range(60):
            base = "".join(rng.choice("护肤记录分享要点方法整理经验") for _ in range(rng.randint(6, 16)))
            before = score_title(base).hook_score
            after = score_title(f"5个{base}").hook_score
            self.assertGreaterEqual(after, before, base)

    def test_sensitive_word_always_penalizes(self):
        bases = ["护肤记录分享要点整理", "油皮清爽做法经验记录", "探店点单经验分享记录"]
        for base in bases:
            before = score_title(base)
            self.assertEqual(before.hype_penalty, 0.0)
            after = score_title(base + "百分百")
            self.assertLess(after.hype_penalty, before.hype_penalty)

    def test_hype_word_always_penalizes(self):
        before = score_title("护肤记录分享要点整理")
        after = score_title("震惊" + "护肤记录分享要点整理")
        self.assertLess(after.hype_penalty, before.hype_penalty)

    def test_more_sensitive_words_more_penalty(self):
        one = score_title("护肤记录百分百分享")
        two = score_title("护肤记录百分百治愈分享")
        self.assertLessEqual(two.hype_penalty, one.hype_penalty)

    def test_visible_length_ignores_emoji_and_spaces(self):
        self.assertEqual(visible_length("护 肤 ✨"), 2)
        self.assertEqual(count_emoji("a✨b✨"), 2)


if __name__ == "__main__":
    unittest.main()
