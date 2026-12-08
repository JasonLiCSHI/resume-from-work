import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / ".github" / "skills" / "resume-from-work" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from multilingual_graph import load_parsers, parse_source


SAMPLES = {
    "csharp": ("class Worker { public void Run() { Helper(); } }", "Worker", "Run", "Helper"),
    "java": ("class Worker { void run() { helper(); } }", "Worker", "run", "helper"),
    "javascript": ("class Worker { run() { helper(); } }", "Worker", "run", "helper"),
    "typescript": ("class Worker { run() { helper(); } }", "Worker", "run", "helper"),
    "tsx": ("class Worker { run() { helper(); } }", "Worker", "run", "helper"),
    "go": ("package x\ntype Worker struct{}\nfunc run() { helper() }", "Worker", "run", "helper"),
    "rust": ("struct Worker {}\nimpl Worker { fn run(&self) { helper(); } }", "Worker", "run", "helper"),
    "c": ("struct Worker { int a; }; void run() { helper(); }", "Worker", "run", "helper"),
    "cpp": ("class Worker { void run() { helper(); } };", "Worker", "run", "helper"),
    "ruby": ("class Worker\n def run\n helper()\n end\nend", "Worker", "run", "helper"),
    "php": ("<?php class Worker { function run() { helper(); } }", "Worker", "run", "helper"),
    "kotlin": ("class Worker { fun run() { helper() } }", "Worker", "run", "helper"),
    "swift": ("class Worker { func run() { helper() } }", "Worker", "run", "helper"),
}


class DependencyTests(unittest.TestCase):
    def test_missing_dependency_has_installation_guidance(self):
        import importlib.metadata
        with patch("multilingual_graph.importlib.metadata.version",
                   side_effect=importlib.metadata.PackageNotFoundError):
            with self.assertRaisesRegex(RuntimeError, "requirements-graph.txt"):
                load_parsers()


@unittest.skipUnless(importlib.util.find_spec("tree_sitter_language_pack"), "optional graph parsers not installed")
class MultilingualGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parsers, _ = load_parsers()

    def test_mainstream_language_definitions_and_candidate_occurrences(self):
        for language, (source, class_name, function_name, call_name) in SAMPLES.items():
            with self.subTest(language=language):
                definitions, candidates, _ = parse_source(self.parsers[language], source.encode())
                names = {name for name, _, _ in definitions}
                self.assertIn(class_name, names)
                self.assertIn(function_name, names)
                self.assertIn(call_name, {name for name, _, _ in candidates})
                self.assertNotIn(function_name, {name for name, _, _ in candidates})

    def test_invalid_source_is_marked_partial_or_skipped(self):
        _, _, partial = parse_source(self.parsers["csharp"], b"class Broken { void Run( }")
        self.assertTrue(partial)
        with self.assertRaises(UnicodeDecodeError):
            parse_source(self.parsers["java"], b"\xff")

    def test_javascript_arrow_functions_have_definitions(self):
        source = b"const run = () => helper();"
        definitions, candidates, partial = parse_source(self.parsers["javascript"], source)
        self.assertFalse(partial)
        self.assertIn(("run", "function", 1), definitions)
        self.assertNotIn("run", {name for name, _, _ in candidates})

    def test_cpp_qualified_method_definitions(self):
        source = b"void ns::Worker::run() { helper(); }"
        definitions, candidates, partial = parse_source(self.parsers["cpp"], source)
        self.assertFalse(partial)
        self.assertIn(("run", "function", 1), definitions)
        self.assertIn("helper", {name for name, _, _ in candidates})
        self.assertNotIn("run", {name for name, _, _ in candidates})

    def test_collector_builds_queries_and_reuses_versioned_cache(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            repo = root / "repo"
            repo.mkdir()
            env = os.environ | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

            def git(*args):
                return subprocess.run(["git", "-C", str(repo), *args], env=env, check=True,
                                      capture_output=True, text=True).stdout.strip()

            git("init", "-q")
            (repo / "worker.cs").write_text("class Worker { void Run() { Helper(); } }", encoding="utf-8")
            (repo / "other.cs").write_text("class Other { void Helper() {} }", encoding="utf-8")
            (repo / "broken.cs").write_text("class Broken { void Run( }", encoding="utf-8")
            (repo / "service.py").write_text("def helper(): pass\n", encoding="utf-8")
            (repo / "unindexed.txt").write_text("Helper()", encoding="utf-8")
            git("add", ".")
            git("-c", "user.name=Example", "-c", "user.email=dev@example.test", "commit", "-qm", "example")

            def collect(output):
                return subprocess.run(
                    [sys.executable, str(SCRIPTS / "collect.py"), "--repo", str(repo),
                     "--author", "dev@example.test", "--since", "2000-01-01", "--output", str(root / output),
                     "--code-graph", "--graph-multilanguage"],
                    env=env, capture_output=True, text=True,
                )

            first = collect("first.json")
            self.assertEqual(0, first.returncode, first.stderr)
            self.assertIn("candidate occurrences", first.stdout)
            self.assertIn('"csharp": 1', first.stdout)
            graph, = root.glob("code-graph-*.sqlite3")
            second = collect("second.json")
            self.assertEqual(0, second.returncode, second.stderr)
            self.assertIn("reused", second.stdout)
            self.assertIn('"csharp": 1', second.stdout)
            self.assertEqual([graph], list(root.glob("code-graph-*.sqlite3")))
            result = subprocess.run(
                [sys.executable, "-I", "-S", str(SCRIPTS / "code_graph.py"), str(graph), "--symbol", "Helper"],
                capture_output=True, text=True, check=True,
            )
            report = json.loads(result.stdout)
            self.assertEqual("multilingual", report["graph_mode"])
            self.assertEqual({}, report["skipped_languages"])
            self.assertEqual({"csharp": 1}, report["partial_languages"])
            self.assertEqual([{"path": "other.cs", "name": "Helper", "kind": "function", "line": 1}],
                             report["definitions"])
            self.assertEqual(["worker.cs"], [row["path"] for row in report["candidate_occurrences"]])
            self.assertIn("not resolved references", report["index_scope"])
            self.assertNotIn("unindexed.txt", str(report["candidate_occurrences"]))


if __name__ == "__main__":
    unittest.main()
