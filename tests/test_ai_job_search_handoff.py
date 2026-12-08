import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / ".github" / "skills" / "resume-from-work"
SCRIPT = SKILL / "scripts" / "handoff_ai_job_search.py"


def load_handoff():
    spec = importlib.util.spec_from_file_location("handoff_ai_job_search", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sample_bank():
    return {
        "jobs": [
            {
                "kind": "employment",
                "organization": "Example Co.",
                "title": {"en": "Software Engineer", "zh": "软件工程师"},
                "period": "2022--2025",
                "achievements": [
                    {
                        "id": "employment-proof",
                        "status": "confirmed",
                        "bullet": {"en": "Improved a production workflow.", "zh": "改进了生产工作流。"},
                    },
                    {
                        "id": "pending-proof",
                        "status": "pending",
                        "bullet": {"en": "Unverified claim.", "zh": "待确认的说法。"},
                    },
                ],
            },
            {
                "kind": "project",
                "organization": "Example Project",
                "title": {"en": "Project Engineer", "zh": "项目工程师"},
                "period": "2024",
                "achievements": [
                    {
                        "id": "project-proof",
                        "status": "confirmed",
                        "bullet": {"en": "Built a sample tool.", "zh": "构建了示例工具。"},
                    }
                ],
            },
        ]
    }


def sample_target():
    return {
        "source": "jd",
        "role": {"en": "Software Engineer", "zh": "软件工程师"},
        "requirements": [
            {"requirement": "Improve workflows", "status": "supported", "ids": ["employment-proof"]},
            {"requirement": "Build tools", "status": "supported", "ids": ["project-proof"]},
            {"requirement": "Own the pending claim", "status": "gap", "ids": []},
        ],
    }


def initialize_job_search_repository(root, ignored=True, remote=None):
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    if ignored:
        (root / ".gitignore").write_text("documents/cv/*.tex\n", encoding="utf-8")
    cv = root / "documents" / "cv"
    cv.mkdir(parents=True)
    if remote:
        subprocess.run(
            ["git", "-C", str(root), "remote", "add", "origin", remote],
            check=True,
        )
    return cv


class AIJobSearchHandoffTests(unittest.TestCase):
    def setUp(self):
        self.module = load_handoff()

    def test_only_confirmed_employment_is_emitted_from_supported_achievements(self):
        output = self.module.render_addendum(sample_bank(), sample_target(), "en")

        self.assertIn(r"\section*{Professional Experience}", output)
        self.assertIn(r"\subsection*{Software Engineer -- Example Co. (2022--2025)}", output)
        self.assertIn(r"\begin{itemize}", output)
        self.assertIn(r"  \item Improved a production workflow.", output)
        self.assertIn(r"\end{itemize}", output)
        self.assertNotIn("Built a sample tool.", output)
        self.assertNotIn("Unverified claim.", output)
        self.assertEqual(1, output.count(r"\item "))
        self.assertTrue(output.endswith("\n"))
        self.assertFalse(output.endswith("\n\n"))

    def test_chinese_heading_and_bullet_are_preserved(self):
        output = self.module.render_addendum(sample_bank(), sample_target(), "zh")

        self.assertIn(r"\section*{工作经历}", output)
        self.assertIn(r"\subsection*{软件工程师 -- Example Co. (2022--2025)}", output)
        self.assertIn(r"  \item 改进了生产工作流。", output)

    def test_tex_special_characters_are_escaped_in_dynamic_text(self):
        bank = sample_bank()
        job = bank["jobs"][0]
        job["title"]["en"] = r"Role\{}$&#%_^~"
        job["organization"] = r"Org\{}$&#%_^~"
        job["period"] = r"Period\{}$&#%_^~"
        job["achievements"][0]["bullet"]["en"] = r"Claim\{}$&#%_^~ 中文"
        output = self.module.render_addendum(bank, sample_target(), "en")

        escaped = (
            r"Role\textbackslash{}\{\}\$\&\#\%\_\textasciicircum{}\textasciitilde{}"
        )
        self.assertIn(escaped, output)
        self.assertIn(
            r"Org\textbackslash{}\{\}\$\&\#\%\_\textasciicircum{}\textasciitilde{}",
            output,
        )
        self.assertIn(
            r"Period\textbackslash{}\{\}\$\&\#\%\_\textasciicircum{}\textasciitilde{}",
            output,
        )
        self.assertIn(
            r"Claim\textbackslash{}\{\}\$\&\#\%\_\textasciicircum{}\textasciitilde{} 中文",
            output,
        )

    def test_untyped_roles_and_targets_without_confirmed_supported_employment_error(self):
        untyped = sample_bank()
        untyped["jobs"][0].pop("kind")
        for bank, target in (
            (untyped, sample_target()),
            (sample_bank(), {
                **sample_target(),
                "requirements": [
                    {"requirement": "Build tools", "status": "supported", "ids": ["project-proof"]}
                ],
            }),
        ):
            with self.subTest(bank=bank):
                with self.assertRaisesRegex(ValueError, "employment"):
                    self.module.render_addendum(bank, target, "en")

    def test_pending_or_untyped_achievement_cannot_be_exported(self):
        bank = sample_bank()
        bank["jobs"][0]["kind"] = "employment"
        target = copy.deepcopy(sample_target())
        target["requirements"] = [
            {"requirement": "Make an unverified claim", "status": "supported", "ids": ["pending-proof"]}
        ]

        with self.assertRaisesRegex(ValueError, "not confirmed"):
            self.module.render_addendum(bank, target, "en")

    def test_unsupported_explicit_job_kind_is_rejected(self):
        for kind in ("contractor", None, ""):
            with self.subTest(kind=kind):
                bank = sample_bank()
                bank["jobs"][0]["kind"] = kind
                with self.assertRaisesRegex(ValueError, "kind"):
                    self.module.render_addendum(bank, sample_target(), "en")

    def test_import_helpers_work_in_isolated_and_normal_script_invocation(self):
        bank = sample_bank()
        target = sample_target()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bank_path = root / "bank.json"
            target_path = root / "target.json"
            bank_path.write_text(json.dumps(bank), encoding="utf-8")
            target_path.write_text(json.dumps(target), encoding="utf-8")
            repository = root / "job-search"
            cv = initialize_job_search_repository(repository)

            for flags in ([], ["-I", "-S"]):
                with self.subTest(flags=flags):
                    result = subprocess.run(
                        [
                            sys.executable,
                            *flags,
                            str(SCRIPT),
                            "--experience",
                            str(bank_path),
                            "--target",
                            str(target_path),
                            "--ai-job-search",
                            str(repository),
                            "--confirm-content-reviewed",
                            "--confirm-private-copy",
                            "--language",
                            "en",
                        ],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                    )
                    self.assertEqual(0, result.returncode, result.stderr)
                    self.assertIn("for review", result.stdout.lower())
                    output = cv / "resume-from-work-en.tex"
                    self.assertIn(r"\section*{Professional Experience}", output.read_text(encoding="utf-8"))
                    output.unlink()

    def run_handoff(self, root, bank_path, target_path, *extra_args, flags=(), env=None):
        return subprocess.run(
            [
                sys.executable,
                *flags,
                str(SCRIPT),
                "--experience",
                str(bank_path),
                "--target",
                str(target_path),
                "--ai-job-search",
                str(root),
                *extra_args,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )

    def write_inputs(self, root):
        bank_path = root / "bank.json"
        target_path = root / "target.json"
        bank_path.write_text(json.dumps(sample_bank()), encoding="utf-8")
        target_path.write_text(json.dumps(sample_target()), encoding="utf-8")
        return bank_path, target_path

    def test_requires_content_review_attestation_without_writing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(root)
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-private-copy",
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn("--confirm-content-reviewed", result.stderr)
            self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_requires_exactly_one_destination_attestation_without_writing_output(self):
        for attestations in ((), ("--confirm-private-copy", "--confirm-local-only")):
            with self.subTest(attestations=attestations), tempfile.TemporaryDirectory() as directory:
                root = Path(directory) / "job-search"
                cv = initialize_job_search_repository(root)
                bank_path, target_path = self.write_inputs(Path(directory))

                result = self.run_handoff(
                    root,
                    bank_path,
                    target_path,
                    "--confirm-content-reviewed",
                    *attestations,
                )

                self.assertNotEqual(0, result.returncode)
                expected_message = "not allowed" if attestations else "requires exactly one"
                self.assertIn(expected_message, result.stderr.lower())
                self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_rejects_missing_cv_directory_without_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            root.mkdir()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-local-only",
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn("documents/cv", result.stderr)
            self.assertFalse((root / "documents" / "cv").exists())

    def test_rejects_destination_that_is_not_the_worktree_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(root)
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                cv,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-local-only",
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn("worktree root", result.stderr.lower())
            self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_rejects_output_not_ignored_by_git_without_writing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(root, ignored=False)
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-local-only",
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn("ignored by git", result.stderr.lower())
            self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_invalid_input_is_rejected_before_output_is_created(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(root)
            bank_path, target_path = self.write_inputs(Path(directory))
            bank_path.write_text("{invalid json", encoding="utf-8")

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-private-copy",
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn("invalid json", result.stderr.lower())
            self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_rejects_public_upstream_remote_in_private_copy_mode(self):
        for remote in (
            "https://github.com/ai-job-search-dev/ai-job-search",
            "git@github.com:ai-job-search-dev/ai-job-search.git",
        ):
            with self.subTest(remote=remote), tempfile.TemporaryDirectory() as directory:
                root = Path(directory) / "job-search"
                cv = initialize_job_search_repository(root, remote=remote)
                bank_path, target_path = self.write_inputs(Path(directory))

                result = self.run_handoff(
                    root,
                    bank_path,
                    target_path,
                    "--confirm-content-reviewed",
                    "--confirm-private-copy",
                )

                self.assertNotEqual(0, result.returncode)
                self.assertIn("canonical public upstream", result.stderr.lower())
                self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_remote_normalization_accepts_only_canonical_url_forms(self):
        canonical = (
            "https://github.com/ai-job-search-dev/ai-job-search",
            "HTTPS://GITHUB.COM/AI-JOB-SEARCH-DEV/AI-JOB-SEARCH.GIT",
            "ssh://git@GitHub.com/ai-job-search-dev/ai-job-search.git",
            "git@GitHub.com:AI-JOB-SEARCH-DEV/AI-JOB-SEARCH",
        )
        malformed = (
            "https://user:secret@github.com/ai-job-search-dev/ai-job-search.git",
            "https://github.com:443/ai-job-search-dev/ai-job-search",
            "https://github.com/ai-job-search-dev/ai-job-search?token=secret",
            "https://github.com/ai-job-search-dev/ai-job-search#secret",
            "https://github.com/ai-job-search-dev/ai-job-search?",
            "https://github.com/ai-job-search-dev/ai-job-search#",
            "ssh://user:secret@github.com/ai-job-search-dev/ai-job-search",
            "git@github.com:ai-job-search-dev/ai-job-search?token=secret",
            "git:secret@github.com:ai-job-search-dev/ai-job-search",
        )

        for remote in canonical:
            with self.subTest(remote=remote):
                self.assertEqual(
                    self.module.PUBLIC_UPSTREAM,
                    self.module.normalize_remote(remote),
                )
        for remote in malformed:
            with self.subTest(remote=remote):
                self.assertIsNone(self.module.normalize_remote(remote))

    def test_private_copy_rejects_ambiguous_upstream_variants_without_echoing_credentials(self):
        remotes = (
            "https://user:secret@github.com/ai-job-search-dev/ai-job-search.git",
            "https://github.com:443/ai-job-search-dev/ai-job-search",
            "https://github.com/ai-job-search-dev/ai-job-search?token=secret",
            "https://github.com/ai-job-search-dev/ai-job-search#secret",
            "https://github.com/ai-job-search-dev/ai-job-search?",
            "https://github.com/ai-job-search-dev/ai-job-search#",
            "ssh://user:secret@github.com/ai-job-search-dev/ai-job-search",
            "git@github.com:ai-job-search-dev/ai-job-search?token=secret",
            "git:secret@github.com:ai-job-search-dev/ai-job-search",
        )
        for remote in remotes:
            with self.subTest(remote=remote), tempfile.TemporaryDirectory() as directory:
                root = Path(directory) / "job-search"
                cv = initialize_job_search_repository(root, remote=remote)
                bank_path, target_path = self.write_inputs(Path(directory))

                result = self.run_handoff(
                    root,
                    bank_path,
                    target_path,
                    "--confirm-content-reviewed",
                    "--confirm-private-copy",
                )

                self.assertNotEqual(0, result.returncode)
                self.assertIn("ambiguous variant", result.stderr.lower())
                self.assertNotIn("secret", result.stdout + result.stderr)
                self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_private_copy_rejects_canonical_origin_push_url(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(
                root,
                remote="https://github.com/example/private-copy.git",
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "remote",
                    "set-url",
                    "--add",
                    "--push",
                    "origin",
                    "https://github.com/example/private-push.git",
                ],
                check=True,
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "remote",
                    "set-url",
                    "--add",
                    "--push",
                    "origin",
                    "git@github.com:ai-job-search-dev/ai-job-search.git",
                ],
                check=True,
            )
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-private-copy",
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn("canonical public upstream", result.stderr.lower())
            self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_private_origin_with_fetch_only_public_upstream_remains_usable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(
                root,
                remote="https://github.com/example/private-copy.git",
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "remote",
                    "add",
                    "upstream",
                    "https://github.com/ai-job-search-dev/ai-job-search.git",
                ],
                check=True,
            )
            branch = subprocess.run(
                ["git", "-C", str(root), "branch", "--show-current"],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
            ).stdout.strip()
            subprocess.run(
                ["git", "-C", str(root), "config", f"branch.{branch}.remote", "upstream"],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(root), "config", "remote.pushDefault", "origin"],
                check=True,
            )
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-private-copy",
            )

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertTrue((cv / "resume-from-work-en.tex").is_file())

    def test_private_copy_rejects_public_default_push_remote(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(
                root,
                remote="https://github.com/example/private-copy.git",
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "remote",
                    "add",
                    "upstream",
                    "https://github.com/ai-job-search-dev/ai-job-search.git",
                ],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(root), "config", "remote.pushDefault", "upstream"],
                check=True,
            )
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-private-copy",
            )

            self.assertNotEqual(0, result.returncode)
            self.assertIn("canonical public upstream", result.stderr.lower())
            self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_preview_matches_export_without_changing_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(root)
            bank_path, target_path = self.write_inputs(Path(directory))
            before = {
                path.relative_to(root): path.read_bytes()
                for path in root.rglob("*")
                if path.is_file()
            }

            preview = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--preview",
            )

            after_preview = {
                path.relative_to(root): path.read_bytes()
                for path in root.rglob("*")
                if path.is_file()
            }
            output = cv / "resume-from-work-en.tex"
            self.assertEqual(0, preview.returncode, preview.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(before, after_preview)

            export = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-private-copy",
            )

            self.assertEqual(0, export.returncode, export.stderr)
            self.assertEqual(preview.stdout, output.read_text(encoding="utf-8"))

    def test_chinese_preview_and_export_messages_are_safe_under_cp1252(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "求职" / "job-search"
            cv = initialize_job_search_repository(root)
            bank_path, target_path = self.write_inputs(Path(directory))
            environment = os.environ.copy()
            environment["PYTHONIOENCODING"] = "cp1252"

            preview = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--preview",
                "--language",
                "zh",
                env=environment,
            )

            output = cv / "resume-from-work-zh.tex"
            expected = self.module.render_addendum(sample_bank(), sample_target(), "zh")
            self.assertEqual(0, preview.returncode, preview.stderr)
            self.assertEqual(expected, preview.stdout)
            self.assertFalse(output.exists())

            export = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-local-only",
                "--language",
                "zh",
                env=environment,
            )

            self.assertEqual(0, export.returncode, export.stderr)
            self.assertEqual(expected, output.read_text(encoding="utf-8"))
            self.assertIn("Generated addendum for review: resume-from-work-zh.tex", export.stdout)
            self.assertTrue(export.stdout.isascii())

    def test_preview_rejects_write_confirmation_options_without_writing(self):
        for option in (
            "--confirm-content-reviewed",
            "--confirm-private-copy",
            "--confirm-local-only",
        ):
            with self.subTest(option=option), tempfile.TemporaryDirectory() as directory:
                root = Path(directory) / "job-search"
                cv = initialize_job_search_repository(root)
                bank_path, target_path = self.write_inputs(Path(directory))

                result = self.run_handoff(
                    root,
                    bank_path,
                    target_path,
                    "--preview",
                    option,
                )

                self.assertNotEqual(0, result.returncode)
                self.assertIn("cannot be combined", result.stderr.lower())
                self.assertFalse((cv / "resume-from-work-en.tex").exists())

    def test_local_only_attestation_succeeds_with_do_not_push_warning(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(
                root,
                remote="git@github.com:ai-job-search-dev/ai-job-search.git",
            )
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-local-only",
            )

            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("do not push", result.stderr.lower())
            self.assertTrue((cv / "resume-from-work-en.tex").is_file())

    def test_private_copy_writes_exact_english_addendum_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(
                root,
                remote="https://github.com/example/private-copy.git",
            )
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-private-copy",
                "--language",
                "en",
                flags=("-I", "-S"),
            )

            output = cv / "resume-from-work-en.tex"
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertTrue(output.is_file())
            self.assertIn("for review", result.stdout.lower())
            self.assertIn(r"\section*{Professional Experience}", output.read_text(encoding="utf-8"))
            self.assertEqual({output}, set(cv.glob("resume-from-work-*.tex")))

    def test_existing_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "job-search"
            cv = initialize_job_search_repository(root)
            output = cv / "resume-from-work-en.tex"
            output.write_text("existing content\n", encoding="utf-8")
            bank_path, target_path = self.write_inputs(Path(directory))

            result = self.run_handoff(
                root,
                bank_path,
                target_path,
                "--confirm-content-reviewed",
                "--confirm-private-copy",
            )

            self.assertNotEqual(0, result.returncode)
            self.assertEqual("existing content\n", output.read_text(encoding="utf-8"))

    def test_standalone_renderer_still_accepts_legacy_jobs_without_kind(self):
        bank = sample_bank()
        bank["jobs"][0].pop("kind")
        target = sample_target()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bank_path = root / "bank.json"
            target_path = root / "target.json"
            bank_path.write_text(json.dumps(bank), encoding="utf-8")
            target_path.write_text(json.dumps(target), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    str(SKILL / "scripts" / "render_resume.py"),
                    "--experience",
                    str(bank_path),
                    "--target",
                    str(target_path),
                    "--output-dir",
                    str(root / "output"),
                    "--language",
                    "en",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )

        self.assertEqual(0, result.returncode, result.stderr)


if __name__ == "__main__":
    unittest.main()
