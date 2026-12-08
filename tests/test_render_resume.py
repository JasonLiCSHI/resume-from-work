import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / ".github" / "skills" / "resume-from-work"
EXAMPLE = SKILL / "examples"


class ResumeRendererTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.bank = json.loads((EXAMPLE / "experience.example.json").read_text(encoding="utf-8"))
        self.target = json.loads((EXAMPLE / "target.example.json").read_text(encoding="utf-8"))

    def render(self, name, *options):
        bank, target = self.root / "bank.json", self.root / "target.json"
        bank.write_text(json.dumps(self.bank), encoding="utf-8")
        target.write_text(json.dumps(self.target), encoding="utf-8")
        output = self.root / name
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SKILL / "scripts" / "render_resume.py"),
             "--experience", str(bank), "--target", str(target), "--output-dir", str(output), *options],
            capture_output=True, text=True, encoding="utf-8",
        )
        return result, output

    def test_same_bank_selects_and_orders_different_experience_for_two_roles(self):
        result, platform = self.render("platform")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.target = {
            "role": {"zh": "技术负责人", "en": "Technical Lead"},
            "source": "role",
            "requirements": [
                {"requirement": "Lead staged delivery", "status": "supported", "ids": ["release"]},
                {"requirement": "Make measured improvements", "status": "supported", "ids": ["batch"]},
                {"requirement": "Own delivery across all environments", "status": "partial", "ids": ["retry"]},
                {"requirement": "Manage budgets", "status": "gap", "ids": []},
            ],
        }
        result, lead = self.render("lead")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected_names = {"resume-zh.md", "resume-en.md", "resume-zh.html", "resume-en.html", "resume-review.md"}
        self.assertEqual(expected_names, {path.name for path in platform.iterdir()})
        self.assertEqual(expected_names, {path.name for path in lead.iterdir()})
        for language, batch, retry, release in (
            ("zh", "将调度记录改为批量读取", "实现带退避的重试", "协调两个团队"),
            ("en", "Batched dispatch-record reads", "Implemented retries", "Coordinated a phased rollout"),
        ):
            for extension in ("md", "html"):
                platform_resume = (platform / f"resume-{language}.{extension}").read_text(encoding="utf-8")
                lead_resume = (lead / f"resume-{language}.{extension}").read_text(encoding="utf-8")
                self.assertLess(platform_resume.index(batch), platform_resume.index(retry))
                self.assertEqual(1, platform_resume.count(batch))
                self.assertLess(platform_resume.index(retry), platform_resume.index(release))
                self.assertLess(lead_resume.index(release), lead_resume.index(batch))
                self.assertNotIn(retry, lead_resume)
                for text in (platform_resume, lead_resume):
                    for fact in ("2022.04 – 2025.01", "180 ms", "60 ms"):
                        self.assertIn(fact, text)
                    for private in ("EXAMPLE-123", "EXAMPLE-124", "EXAMPLE-125", "Kubernetes", "Manage budgets", "Budget ownership", "预算职责"):
                        self.assertNotIn(private, text)
        self.assertIn("Kubernetes", (platform / "resume-review.md").read_text(encoding="utf-8"))
        for evidence in ("EXAMPLE-123", "EXAMPLE-124", "EXAMPLE-125"):
            self.assertIn(evidence, (platform / "resume-review.md").read_text(encoding="utf-8"))
        review = (lead / "resume-review.md").read_text(encoding="utf-8")
        self.assertIn("not employer requirements", review)
        self.assertIn("partial", review)
        self.assertIn("技术负责人 / Technical Lead", review)
        self.assertIn("实现带退避的重试", review)
        self.assertIn("EXAMPLE-123", review)

    def test_pending_or_unknown_ids_fail_before_writing(self):
        for identifier in ("budget", "not-in-bank"):
            with self.subTest(identifier=identifier):
                self.target["requirements"][0]["ids"] = [identifier]
                result, output = self.render("invalid")
                self.assertNotEqual(0, result.returncode)
                self.assertIn("not confirmed", result.stderr)
                self.assertFalse(output.exists())

    def test_a_target_with_only_gaps_outputs_a_review_not_an_empty_resume(self):
        self.target["requirements"] = [{"requirement": "Kubernetes", "status": "gap", "ids": []}]
        result, output = self.render("gaps")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["resume-review.md"], [path.name for path in output.iterdir()])
        self.assertIn("No resume", result.stdout)

    def test_local_html_escapes_text_and_refuses_to_overwrite_a_previous_export(self):
        self.bank["name"] = "A & B <script>alert(1)</script>"
        result, output = self.render("escaped", "--language", "en")
        self.assertEqual(0, result.returncode, result.stderr)
        resume = output / "resume-en.html"
        original = resume.read_bytes()
        self.assertIn(b"A &amp; B &lt;script&gt;alert(1)&lt;/script&gt;", original)
        self.assertNotIn(b"<script>", original)
        self.assertFalse((output / "resume-zh.html").exists())
        self.bank["name"] = "Replacement"
        result, _ = self.render("escaped", "--language", "en")
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(original, resume.read_bytes())


if __name__ == "__main__":
    unittest.main()
