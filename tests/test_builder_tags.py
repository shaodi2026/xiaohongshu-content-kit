import random
import unittest

from xiaohongshu_content_kit.builder import (
    CATEGORIES,
    TEMPLATES,
    build_note,
    is_evidence_point,
    resolve_category,
    template_summary_lines,
)
from xiaohongshu_content_kit.hashtags import (
    expand_keywords,
    format_hashtags,
    generate_from_topic,
    generate_hashtags,
    normalize_tag,
    normalize_tags,
    validate_hashtags,
)


class BuilderTests(unittest.TestCase):
    def test_all_categories_have_templates(self):
        for category in CATEGORIES:
            self.assertIn(category, TEMPLATES)

    def test_build_beauty_note(self):
        note = build_note("美妆", "油皮面霜", ["质地清爽", "薄涂一层"])
        self.assertEqual(note.category, "美妆")
        self.assertEqual(note.topic, "油皮面霜")
        self.assertTrue(note.title_candidates)
        self.assertTrue(note.hook)

    def test_unknown_category_falls_back(self):
        note = build_note("数码", "耳机")
        self.assertEqual(note.category, "通用")
        self.assertEqual(note.requested_category, "数码")

    def test_resolve_category_known(self):
        name, _ = resolve_category("美食")
        self.assertEqual(name, "美食")

    def test_resolve_category_strips(self):
        name, _ = resolve_category(" 旅行 ")
        self.assertEqual(name, "旅行")

    def test_empty_topic_raises(self):
        with self.assertRaises(ValueError):
            build_note("美妆", "  ")

    def test_non_string_point_raises(self):
        with self.assertRaises(TypeError):
            build_note("美妆", "面霜", [42])

    def test_points_distributed_to_sections(self):
        note = build_note("学习", "英语备考", ["每天背单词", "周末做套题", "错题复盘", "听力跟读"])
        bodies = " ".join(s["body"] for s in note.sections)
        self.assertIn("每天背单词", bodies)
        self.assertIn("错题复盘", bodies)

    def test_evidence_point_goes_to_proof(self):
        note = build_note("美妆", "面霜", ["质地清爽", "证据:记录14天出油有改善"])
        self.assertIn("记录14天", note.proof)

    def test_proof_prompt_when_no_evidence(self):
        note = build_note("美食", "拉面店", ["汤头浓郁"])
        self.assertIn("【补充证据", note.proof)

    def test_is_evidence_point_prefix(self):
        self.assertTrue(is_evidence_point("证据:实测数据"))
        self.assertTrue(is_evidence_point("evidence: before/after"))

    def test_is_evidence_point_markers(self):
        self.assertTrue(is_evidence_point("使用前后对比明显"))
        self.assertFalse(is_evidence_point("味道不错"))

    def test_sections_match_template(self):
        note = build_note("职场", "汇报技巧")
        self.assertEqual(len(note.sections), len(TEMPLATES["职场"].section_titles))

    def test_markdown_structure(self):
        md = build_note("旅行", "大理行程", ["第一天古城"]).to_markdown()
        self.assertIn("# ", md)
        self.assertIn("## 开头钩子", md)
        self.assertIn("## 证据与实测", md)
        self.assertIn("## 结尾互动", md)
        self.assertIn("## 备选标题", md)

    def test_to_dict_roundtrip_fields(self):
        data = build_note("母婴", "纸尿裤", ["透气性好"]).to_dict()
        self.assertEqual(data["category"], "母婴")
        self.assertEqual(data["points_used"], ["透气性好"])

    def test_hook_index_wraps(self):
        a = build_note("通用", "收纳", hook_index=0)
        b = build_note("通用", "收纳", hook_index=3)
        self.assertEqual(a.hook, b.hook)

    def test_title_candidates_contain_topic(self):
        note = build_note("美食", "牛肉面")
        self.assertTrue(all("牛肉面" in t for t in note.title_candidates))

    def test_template_summary_lines(self):
        lines = template_summary_lines()
        self.assertEqual(len(lines), len(CATEGORIES))

    def test_empty_points_still_builds(self):
        note = build_note("学习", "数学复习")
        self.assertTrue(all(s["body"] for s in note.sections))

    def test_blank_points_dropped(self):
        note = build_note("通用", "收纳", ["", "  ", "按类别分盒"])
        self.assertEqual(note.points_used, ["按类别分盒"])


class HashtagTests(unittest.TestCase):
    def test_default_count_eight(self):
        tags = generate_hashtags("美妆")
        self.assertEqual(len(tags), 8)

    def test_tags_start_with_hash(self):
        for tag in generate_hashtags("美食", ["拉面"]):
            self.assertTrue(tag.startswith("#"))

    def test_no_spaces_inside_tags(self):
        for tag in generate_hashtags("旅行", ["大 理 行 程"]):
            self.assertNotIn(" ", tag)

    def test_dedupe(self):
        tags = generate_hashtags("通用", ["记录", "记录", "#记录"])
        self.assertEqual(len(tags), len(set(tags)))

    def test_keywords_first(self):
        tags = generate_hashtags("美妆", ["油皮面霜"])
        self.assertEqual(tags[0], "#油皮面霜")

    def test_count_bounds_clamped(self):
        self.assertEqual(len(generate_hashtags("通用", count=0)), 1)
        self.assertLessEqual(len(generate_hashtags("通用", count=99)), 20)

    def test_count_type_checked(self):
        with self.assertRaises(TypeError):
            generate_hashtags("通用", count="8")

    def test_bad_bounds_raise(self):
        with self.assertRaises(ValueError):
            generate_hashtags("通用", min_count=5, max_count=2)

    def test_normalize_tag(self):
        self.assertEqual(normalize_tag(" 护肤 日常 "), "#护肤日常")
        self.assertEqual(normalize_tag("#美食"), "#美食")
        self.assertEqual(normalize_tag("   "), "")

    def test_normalize_tags_dedupes(self):
        self.assertEqual(normalize_tags(["a", "#a", "b"]), ["#a", "#b"])

    def test_expand_keywords(self):
        expanded = expand_keywords(["护肤"])
        self.assertIn("护肤", expanded)
        self.assertIn("护肤分享", expanded)

    def test_generate_from_topic(self):
        tags = generate_from_topic("学习", "英语备考", count=6)
        self.assertEqual(len(tags), 6)
        self.assertEqual(tags[0], "#英语备考")

    def test_generate_from_topic_empty_raises(self):
        with self.assertRaises(ValueError):
            generate_from_topic("学习", " ")

    def test_unknown_category_uses_generic_bank(self):
        tags = generate_hashtags("数码", count=4)
        self.assertEqual(len(tags), 4)

    def test_format_hashtags(self):
        self.assertEqual(format_hashtags(["#a", "#b"]), "#a #b")

    def test_validate_hashtags_ok(self):
        self.assertEqual(validate_hashtags(["#护肤", "#记录"]), [])

    def test_validate_hashtags_problems(self):
        problems = validate_hashtags(["护肤", "#有 空格", "#护肤", "#护肤"])
        self.assertGreaterEqual(len(problems), 3)

    def test_deterministic(self):
        a = generate_hashtags("母婴", ["纸尿裤", "辅食"], count=10)
        b = generate_hashtags("母婴", ["纸尿裤", "辅食"], count=10)
        self.assertEqual(a, b)

    def test_random_invariants(self):
        rng = random.Random(2026)
        pool = ["护肤", "探店", "备考", "旅行", "职场", "带娃", "收纳", "健身", "读书", "做饭"]
        for _ in range(80):
            keywords = [rng.choice(pool) for _ in range(rng.randint(0, 6))]
            count = rng.randint(1, 20)
            tags = generate_hashtags(rng.choice(CATEGORIES), keywords, count=count)
            self.assertEqual(len(tags), len(set(tags)))
            self.assertLessEqual(len(tags), count)
            for tag in tags:
                self.assertTrue(tag.startswith("#"))
                self.assertNotIn(" ", tag)
                self.assertGreater(len(tag), 1)


if __name__ == "__main__":
    unittest.main()
