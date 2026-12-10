import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from xiaohongshu_content_kit.cli import main
from xiaohongshu_content_kit.lexicon import scan_text
from xiaohongshu_content_kit.report import VERDICT_PASS, VERDICT_REVISE, check_note, decide_verdict
from xiaohongshu_content_kit.variants import (
    add_contrast,
    audience_first,
    benefit_first,
    best_variant,
    concise,
    generate_variants,
    numberize,
    questionize,
    variant_summary_lines,
)


class VariantTests(unittest.TestCase):
    def test_at_least_four_variants(self):
        variants = generate_variants("油皮护肤记录分享")
        self.assertGreaterEqual(len(variants), 4)

    def test_variants_labeled(self):
        for variant in generate_variants("油皮护肤记录分享"):
            self.assertTrue(variant.label)
            self.assertTrue(variant.transform)

    def test_original_excluded(self):
        title = "油皮护肤记录分享"
        self.assertNotIn(title, [v.title for v in generate_variants(title)])

    def test_variants_deduped(self):
        titles = [v.title for v in generate_variants("护肤记录")]
        self.assertEqual(len(titles), len(set(titles)))

    def test_numberize_adds_digit(self):
        self.assertTrue(any(ch.isdigit() for ch in numberize("护肤记录分享")))

    def test_numberize_existing_digit(self):
        out = numberize("3个护肤要点")
        self.assertNotEqual(out, "3个护肤要点")

    def test_questionize(self):
        self.assertTrue(questionize("油皮护肤记录").endswith("？"))

    def test_questionize_existing_question(self):
        self.assertEqual(questionize("油皮怎么做？"), "油皮怎么做？")

    def test_contrast(self):
        self.assertIn("没想到", add_contrast("平价面霜使用记录"))

    def test_benefit_first(self):
        self.assertTrue(benefit_first("面霜使用记录").startswith("避坑指南"))

    def test_concise_removes_fillers(self):
        out = concise("真的非常好用的护肤记录分享")
        self.assertNotIn("真的", out)
        self.assertNotIn("非常", out)

    def test_audience_first(self):
        self.assertTrue(audience_first("护肤记录").startswith("新手"))

    def test_empty_title_raises(self):
        with self.assertRaises(ValueError):
            generate_variants(" ")

    def test_variant_scores_present(self):
        for variant in generate_variants("护肤记录分享要点"):
            self.assertGreaterEqual(variant.score, 0)

    def test_best_variant(self):
        best = best_variant("护肤记录分享")
        variants = generate_variants("护肤记录分享")
        self.assertEqual(best.score, max(v.score for v in variants))

    def test_summary_lines(self):
        lines = variant_summary_lines("护肤记录分享")
        self.assertTrue(lines[0].startswith("原标题"))
        self.assertGreaterEqual(len(lines), 5)

    def test_to_dict(self):
        data = generate_variants("护肤记录")[0].to_dict()
        self.assertIn("transform", data)
        self.assertIn("score", data)


class ReportTests(unittest.TestCase):
    def test_clean_note_passes(self):
        report = check_note("油皮护肤记录：两周使用感受", "记录了两周，情况有改善。个体体验存在差异。")
        self.assertEqual(report.verdict, VERDICT_PASS)

    def test_severe_hit_revises(self):
        report = check_note("百分百治愈痘痘", "普通正文。")
        self.assertEqual(report.verdict, VERDICT_REVISE)

    def test_three_hits_revise(self):
        hits = scan_text("保证保证保证")
        self.assertEqual(decide_verdict(hits), VERDICT_REVISE)

    def test_two_mild_hits_pass(self):
        hits = scan_text("王牌极致")
        self.assertEqual(decide_verdict(hits), VERDICT_PASS)

    def test_empty_title_raises(self):
        with self.assertRaises(ValueError):
            check_note("", "正文")

    def test_body_optional(self):
        report = check_note("护肤记录分享要点")
        self.assertIsNone(report.readability)

    def test_markdown_report(self):
        md = check_note("百分百治愈痘痘", "正文内容。").to_markdown()
        self.assertIn("# 笔记合规自查报告", md)
        self.assertIn("需修改", md)
        self.assertIn("不能替代平台审核", md)

    def test_json_report(self):
        data = json.loads(check_note("护肤记录分享", "正文。").to_json())
        self.assertIn("verdict", data)
        self.assertIn("title_score", data)
        self.assertIn("scan_summary", data)

    def test_suggestions_include_replacements(self):
        report = check_note("保证治愈", "正文。")
        self.assertTrue(any("保证" in s for s in report.suggestions))

    def test_custom_words_in_report(self):
        report = check_note("这款面霜真香", "正文。", custom_words=["真香"])
        self.assertTrue(any(h.category == "custom" for h in report.all_hits))


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_sample(self):
        code, out, _ = self.run_cli(["sample"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertIn("title", data)

    def test_sample_risky(self):
        code, out, _ = self.run_cli(["sample", "--risky"])
        self.assertEqual(code, 0)
        self.assertIn("百分百", out)

    def test_check_title_body(self):
        code, out, _ = self.run_cli(["check", "--title", "护肤记录分享要点", "--body", "记录两周。"])
        self.assertEqual(code, 0)
        self.assertIn("合规自查报告", out)

    def test_check_json(self):
        code, out, _ = self.run_cli(["check", "--title", "护肤记录", "--json"])
        self.assertEqual(code, 0)
        self.assertIn("verdict", json.loads(out))

    def test_check_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.json"
            path.write_text(json.dumps({"title": "护肤记录分享", "body": "正文。"}, ensure_ascii=False), encoding="utf-8")
            code, out, _ = self.run_cli(["check", str(path)])
            self.assertEqual(code, 0)
            self.assertIn("护肤记录分享", out)

    def test_check_missing_file_errors(self):
        code, _, err = self.run_cli(["check", "/nonexistent/note.json"])
        self.assertNotEqual(code, 0)
        self.assertIn("error", err)

    def test_check_empty_title_errors(self):
        code, _, err = self.run_cli(["check", "--title", ""])
        self.assertNotEqual(code, 0)
        self.assertIn("error", err)

    def test_titles(self):
        code, out, _ = self.run_cli(["titles", "护肤记录分享"])
        self.assertEqual(code, 0)
        self.assertIn("A/B 变体", out)

    def test_titles_json(self):
        code, out, _ = self.run_cli(["titles", "护肤记录分享", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertGreaterEqual(len(data["variants"]), 4)

    def test_build(self):
        code, out, _ = self.run_cli(["build", "--category", "美食", "--topic", "牛肉面", "--points", "汤头浓郁;证据:人均35元"])
        self.assertEqual(code, 0)
        self.assertIn("牛肉面", out)

    def test_build_json(self):
        code, out, _ = self.run_cli(["build", "--topic", "收纳", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["category"], "通用")

    def test_tags(self):
        code, out, _ = self.run_cli(["tags", "--category", "美妆", "--topic", "油皮护肤", "--count", "5"])
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().split()), 5)

    def test_plan(self):
        code, out, _ = self.run_cli(["plan", "--categories", "美妆,美食", "--start", "2026-12-14"])
        self.assertEqual(code, 0)
        self.assertIn("非平台官方数据", out)

    def test_plan_bad_date_errors(self):
        code, _, err = self.run_cli(["plan", "--categories", "美妆", "--start", "2026/12/14"])
        self.assertNotEqual(code, 0)
        self.assertIn("error", err)

    def test_categories(self):
        code, out, _ = self.run_cli(["categories"])
        self.assertEqual(code, 0)
        self.assertIn("美妆", out)

    def test_out_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = str(Path(tmp) / "report.md")
            code, out, _ = self.run_cli(["check", "--title", "护肤记录", "--out", out_path])
            self.assertEqual(code, 0)
            self.assertIn("written", out)
            self.assertIn("合规自查报告", Path(out_path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
