import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from datetime import date
from io import BytesIO, StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit


SCRIPTS = Path(__file__).resolve().parents[1] / ".github" / "skills" / "resume-from-work" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from code_graph import build_graph
from collect import PATCH_LIMIT, check_git_version, collect_commits, git as run_git, git_bytes, match_work_items, patch_excerpt, repository
from work_items import HTTPStatus, WorkItems, parse_scope


class GitPreflightTests(unittest.TestCase):
    def test_supported_git_versions(self):
        for version in (b"git version 2.37.0\n", b"git version 2.47.1.windows.1\n", b"git version 2.39.3 (Apple Git-146)\n"):
            with self.subTest(version=version), patch("collect.subprocess.run", return_value=subprocess.CompletedProcess([], 0, version, b"")):
                check_git_version()

    def test_old_or_unrecognized_git_is_rejected(self):
        for version, message in ((b"git version 2.36.9\n", "found git version 2.36.9"),
                                 (b"unexpected version\n", "Cannot determine Git version")):
            with self.subTest(version=version), patch("collect.subprocess.run", return_value=subprocess.CompletedProcess([], 0, version, b"")):
                with self.assertRaisesRegex(RuntimeError, message):
                    check_git_version()

    def test_version_failure_preserves_stderr(self):
        result = subprocess.CompletedProcess([], 2, b"", b"version diagnostic\n")
        with patch("collect.subprocess.run", return_value=result):
            with self.assertRaisesRegex(RuntimeError, "version diagnostic"):
                check_git_version()

    def test_missing_git_reports_installation_requirement(self):
        with patch("collect.subprocess.run", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(RuntimeError, "Install Git 2.37.0 or newer"):
                check_git_version()

    def test_old_git_stops_before_opening_repository_or_writing_report(self):
        from collect import main
        with tempfile.TemporaryDirectory() as scratch:
            output = Path(scratch) / "report.json"
            args = ["collect.py", "--repo", scratch, "--author", "dev@example.test",
                    "--since", "2025-01-01", "--output", str(output)]
            result = subprocess.CompletedProcess([], 0, b"git version 2.36.9\n", b"")
            errors = StringIO()
            with patch.object(sys, "argv", args), patch("collect.subprocess.run", return_value=result) as run, redirect_stderr(errors):
                with self.assertRaises(SystemExit) as exit:
                    main()
            self.assertEqual(1, exit.exception.code)
            self.assertIn("Git 2.37.0 or newer", errors.getvalue())
            self.assertFalse(output.exists())
            run.assert_called_once()


class GitCollectorTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.env = os.environ | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        self.git("init", "-q", "--initial-branch=main")

    def git(self, *args, **env):
        return subprocess.run(
            ["git", "-C", str(self.repo), *args],
            env=self.env | env, capture_output=True, check=True, text=True,
        ).stdout.strip()

    def commit(self, email, day, message, text):
        (self.repo / "file 私.txt").write_text(text, encoding="utf-8")
        self.git("add", ".")
        return self.snapshot(email, day, message)

    def snapshot(self, email, day, message, *flags):
        timestamp = f"2025-01-{day:02d}T12:00:00+00:00"
        self.git(
            "-c", "user.name=Synthetic Developer", "-c", f"user.email={email}",
            "commit", *flags, "-qm", message, GIT_AUTHOR_DATE=timestamp, GIT_COMMITTER_DATE=timestamp,
        )
        return self.git("rev-parse", "HEAD")

    def collect(self, *args, output_name="evidence.json"):
        output = self.root / output_name
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "collect.py"), "--repo", str(self.repo),
             "--author", "dev@example.test", "--since", "2025-01-10", "--until", "2025-01-12",
             "--output", str(output), *args],
            env=self.env, capture_output=True, text=True,
        )
        return result, output

    def query_graph(self, graph, *args):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SCRIPTS / "code_graph.py"), str(graph), *args],
            env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_collects_only_selected_author_dates_and_branch_with_optional_patches(self):
        self.commit("dev@example.test", 9, "Too old", "before\n")
        first = self.commit("DEV@example.test", 10, "First change", "first\n")
        self.commit("other@example.test", 11, "Someone else's work", "second\n")
        last = self.commit("dev@example.test", 12, "Last change", "one very long line" * 3_000 + "\n")
        self.commit("dev@example.test", 13, "Too new", "after\n")
        self.git("switch", "-qc", "other")
        self.commit("dev@example.test", 11, "Different branch", "different branch\n")

        result, output = self.collect("--branch", "main", "--include-patches")
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual([last, first], [item["sha"] for item in evidence["commits"]])
        self.assertEqual(["file 私.txt"], evidence["commits"][0]["files"])
        self.assertTrue(evidence["commits"][0]["patch"]["truncated"])
        self.assertEqual(PATCH_LIMIT, len(evidence["commits"][0]["patch"]["text"].encode()))
        self.assertIn("+first", evidence["commits"][1]["patch"]["text"])
        self.assertFalse(list(self.root.glob("code-graph-*.sqlite3")))

    def test_batches_changed_files_for_root_rename_and_empty_commits(self):
        email = "dev@example.test"
        initial = self.commit(email, 10, "Initial APP-1", "moved unchanged\n")
        self.git("mv", "file 私.txt", "renamed.txt")
        (self.repo / "added file.txt").write_text("new file\n", encoding="utf-8")
        self.git("add", ".")
        renamed = self.snapshot(email, 11, "Rename\n\nRefs APP-2")
        empty = self.snapshot(email, 12, "Empty APP-3", "--allow-empty")
        args = SimpleNamespace(author=email, since=date(2025, 1, 10), until=None,
                               max_commits=100, include_patches=False)
        scope = parse_scope("https://demo.atlassian.net/browse/APP")

        with patch.dict(os.environ, self.env), patch("collect.git", wraps=run_git) as git:
            commits = collect_commits(self.repo, "HEAD", args, scope)

        self.assertEqual([empty, renamed, initial], [commit["sha"] for commit in commits])
        self.assertEqual([[], ["added file.txt", "renamed.txt"], ["file 私.txt"]],
                         [commit["files"] for commit in commits])
        self.assertEqual(["APP-3", "APP-2", "APP-1"], [commit["references"][0]["key"] for commit in commits])
        self.assertEqual(2, git.call_count)

    def test_commit_limit_does_not_write_a_partial_report(self):
        self.commit("dev@example.test", 10, "First", "first")
        self.commit("dev@example.test", 11, "Second", "second")
        result, output = self.collect("--max-commits", "1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("exceed --max-commits", result.stderr)
        self.assertFalse(output.exists())

    def test_git_failures_include_stderr_for_commands_and_patch(self):
        self.commit("dev@example.test", 10, "First", "first")
        with self.assertRaisesRegex(RuntimeError, "Git rev-parse failed.*fatal:"):
            git_bytes(self.repo, "rev-parse", "--verify", "nonexistent-ref")
        with self.assertRaisesRegex(RuntimeError, "Git show failed.*fatal:"):
            patch_excerpt(self.repo, "0" * 40)

    def test_collector_runs_in_isolated_python_without_site_packages(self):
        self.commit("dev@example.test", 10, "First", "first")
        output = self.root / "isolated.json"
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SCRIPTS / "collect.py"), "--repo", str(self.repo),
             "--author", "dev@example.test", "--since", "2025-01-01", "--output", str(output), "--code-graph"],
            env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(1, len(json.loads(output.read_text(encoding="utf-8"))["commits"]))

    def test_remote_use_is_temporary_and_never_checks_out_the_repo(self):
        commit = self.commit("dev@example.test", 10, "First", "with a working tree file")

        def clone_from_fixture(path, *args, **kwargs):
            if "clone" in args:
                clone = args.index("clone")
                args = (*args[:clone], "-c", "protocol.file.allow=always", *args[clone:-2], str(self.repo), args[-1])
            return run_git(path, *args, **kwargs)

        env = self.env | {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.bareRepository",
                          "GIT_CONFIG_VALUE_0": "explicit"}
        with patch.dict(os.environ, env), patch("collect.git", side_effect=clone_from_fixture):
            with repository("https://public.example.test/org/project.git", "main") as (repo, ref):
                self.assertEqual(commit, run_git(repo, "rev-parse", ref).strip())
                self.assertFalse((repo / "file 私.txt").exists())
                graph = build_graph(git_bytes, repo, commit, self.root)
                self.assertFalse(graph.reused)
            self.assertFalse(repo.parent.exists())
        result = self.query_graph(graph.path, "--file", "file 私.txt")
        self.assertTrue(result["found"])
        self.assertEqual(commit, result["commit"])

    def test_local_graph_indexes_committed_paths_and_python_imports_only(self):
        pkg = self.repo / "pkg"
        pkg.mkdir()
        files = {
            "worker.py": b"from . import helpers\nfrom pkg.helpers import helper\nimport missing\n"
                         b"class Worker:\n    async def run(self):\n        return 1\n",
            "helpers.py": b"def helper():\n    return 1\n",
            "page.ts": b"export const App = 1;",
            "large.py": b"#" * (128 * 1024 + 1),
            "broken.py": b"def invalid(\n",
        }
        for name, content in files.items():
            (pkg / name).write_bytes(content)
        self.git("add", ".")
        sha = self.snapshot("dev@example.test", 10, "Project sources")
        (pkg / "worker.py").write_text("class Dirty:\n    pass\n", encoding="utf-8")
        (pkg / "untracked.py").write_text("class Untracked:\n    pass\n", encoding="utf-8")
        result, evidence = self.collect("--code-graph")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Python files not parsed", result.stdout)
        self.assertIn("No symbol references or call graph", result.stdout)
        self.assertEqual(sha, json.loads(evidence.read_text(encoding="utf-8"))["commits"][0]["sha"])
        graph, = self.root.glob("code-graph-*.sqlite3")

        worker = self.query_graph(graph, "--file", "pkg/worker.py", "--limit", "1")
        self.assertIn("All languages: file and directory paths only", worker["index_scope"])
        self.assertIn("no symbol references or call graph", worker["index_scope"])
        self.assertEqual(sha, worker["commit"])
        self.assertEqual(2, worker["skipped_python"])
        self.assertEqual([{"name": "Worker", "kind": "class", "line": 4}], worker["symbols"])
        self.assertEqual([{"path": "pkg/helpers.py"}], worker["imports"])
        self.assertTrue(worker["truncated"])
        helper = self.query_graph(graph, "--file", "pkg/helpers.py")
        self.assertEqual([{"path": "pkg/worker.py"}], helper["imported_by"])
        package = self.query_graph(graph, "--directory", "pkg")
        self.assertEqual([f"pkg/{name}" for name in sorted(files)], [item["path"] for item in package["files"]])
        self.assertEqual([{"path": "pkg"}], self.query_graph(graph, "--directory", ".")["directories"])
        self.assertEqual([], self.query_graph(graph, "--symbol", "Dirty")["definitions"])

    def test_graph_reuses_the_same_commit_and_rebuilds_after_revision_changes(self):
        path = self.repo / "service.py"
        path.write_bytes(b"def first(): pass\n")
        self.git("add", ".")
        first = self.snapshot("dev@example.test", 10, "First revision")
        with patch.dict(os.environ, self.env):
            original = build_graph(git_bytes, self.repo, first, self.root)
            self.assertFalse(original.reused)
            unused_git = Mock(side_effect=AssertionError("Cache hit must not read Git objects"))
            reused = build_graph(unused_git, self.repo, first, self.root)
            self.assertTrue(reused.reused)
            self.assertEqual(original.path, reused.path)
            self.assertEqual(original.snapshot, reused.snapshot)
            unused_git.assert_not_called()

            path.write_bytes(b"def second(): pass\n")
            self.git("add", ".")
            second = self.snapshot("dev@example.test", 11, "Second revision")
            new = build_graph(git_bytes, self.repo, second, self.root)
        self.assertNotEqual(original.path, new.path)
        self.assertFalse(new.reused)
        self.assertEqual([], self.query_graph(original.path, "--symbol", "second")["definitions"])
        self.assertEqual([{"path": "service.py", "name": "second", "kind": "function", "line": 1}],
                         self.query_graph(new.path, "--symbol", "second")["definitions"])


class WorkItemTests(unittest.TestCase):
    def test_supported_links_and_cross_site_references(self):
        azure = parse_scope("https://dev.azure.com/org/My%20Project")
        self.assertEqual(
            ["3", "7"],
            azure.references("AB#3 closes [work](https://dev.azure.com/org/My%20Project/_workitems/edit/7) "
                             "not https://dev.azure.com/other/My%20Project/_workitems/edit/8"),
        )
        jira = parse_scope("https://demo.atlassian.net/jira/software/projects/APP/summary")
        self.assertEqual(
            ["APP-3"], jira.references("APP-3 https://other.atlassian.net/browse/APP-7"),
        )
        saved_filter = parse_scope("https://demo.atlassian.net/issues/?filter=10000")
        self.assertEqual(("query", "filter = 10000"), (saved_filter.kind, saved_filter.value))
        for url in (
            "http://demo.atlassian.net/browse/APP-3",
            "https://demo.atlassian.net.evil.test/browse/APP-3",
            "https://name:" + "synthetic" + "@dev.azure.com/org/project",
            "https://dev.azure.com/org/%2e%2e",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_scope(url)

    def test_azure_query_deduplicates_and_marks_matches_and_missing_items(self):
        query = "12345678-1234-1234-1234-123456789abc"
        scope = parse_scope(f"https://dev.azure.com/org/project/_queries/query/{query}")
        commits = [{"references": [{"key": key, "status": "outside_scope"} for key in keys]}
                   for keys in (["1", "2"], ["1", "3"], [])]
        client = WorkItems(scope, "", "synthetic-token")

        def response(path, **params):
            if path.endswith(query):
                self.assertEqual(params["api-version"], "7.1")
                return {"queryType": "flat", "workItems": [{"id": 1}, {"id": 2}, {"id": 4}]}
            if path.endswith("/2"):
                raise HTTPStatus(404)
            self.assertTrue(path.endswith("/1"))
            return {"id": 1, "fields": {"System.Title": "Synthetic task", "System.WorkItemType": "Task",
                                         "System.State": "Done", "System.TeamProject": "Project"}}

        with patch.object(client, "get", side_effect=response) as get, patch.object(WorkItems, "prompt", return_value=client):
            work_items = match_work_items(commits, scope)
        self.assertEqual(3, get.call_count)
        self.assertEqual(["retrieved", "not_found_or_inaccessible"], [item["status"] for item in work_items])
        self.assertEqual(
            [["matched", "not_found_or_inaccessible"], ["matched", "outside_scope"], []],
            [[ref["status"] for ref in commit["references"]] for commit in commits],
        )

    def test_azure_item_from_another_project_does_not_expose_its_title(self):
        scope = parse_scope("https://dev.azure.com/org/selected/_workitems/edit/9")
        client = WorkItems(scope, "", "synthetic-token")
        with patch.object(client, "get", return_value={
            "id": 9, "fields": {"System.TeamProject": "Other", "System.Title": "Other project work"},
        }):
            self.assertEqual({"key": "9", "status": "outside_scope"}, client.item("9"))

    def test_jira_search_paginates_and_retrieves_only_linked_keys(self):
        scope = parse_scope("https://demo.atlassian.net/issues/?jql=project%20%3D%20APP")
        client = WorkItems(scope, "demo@example.test", "synthetic-token")
        client.opener = Mock()
        client.opener.open.side_effect = [
            BytesIO(json.dumps(payload).encode())
            for payload in (
                {"issues": [{"key": "APP-1"}], "isLast": False, "nextPageToken": "next-page"},
                {"issues": [{"key": "APP-2"}, {"key": "APP-3"}], "isLast": True},
                {"key": "APP-2", "fields": {"summary": "Synthetic task", "issuetype": {"name": "Task"},
                                           "status": {"name": "Done"}}},
            )
        ]
        commits = [{"references": [{"key": "APP-2", "status": "outside_scope"}]}]
        with patch.object(WorkItems, "prompt", return_value=client):
            items = match_work_items(commits, scope)
        urls = [urlsplit(call.args[0].full_url) for call in client.opener.open.call_args_list]
        self.assertTrue(all(url.netloc == "demo.atlassian.net" for url in urls))
        self.assertEqual(["next-page"], parse_qs(urls[1].query)["nextPageToken"])
        self.assertEqual("/rest/api/3/issue/APP-2", urls[2].path)
        self.assertEqual(["APP-2"], [item["key"] for item in items])
        self.assertEqual("matched", commits[0]["references"][0]["status"])

    def test_requested_item_without_reference_is_not_a_match(self):
        scope = parse_scope("https://demo.atlassian.net/browse/APP-2")
        client = Mock()
        client.item.return_value = {"key": "APP-2", "status": "retrieved"}
        commits = [{"references": [{"key": "APP-3", "status": "outside_scope"}]}]
        with patch.object(WorkItems, "prompt", return_value=client):
            self.assertEqual(["APP-2"], [item["key"] for item in match_work_items(commits, scope)])
        self.assertEqual("outside_scope", commits[0]["references"][0]["status"])

    def test_api_errors_do_not_echo_service_content_or_credentials(self):
        scope = parse_scope("https://demo.atlassian.net/browse/APP-2")
        client = WorkItems(scope, "demo@example.test", "synthetic-token")
        client.opener = Mock()
        client.opener.open.side_effect = HTTPError(scope.base, 401, "Echoed synthetic-token", {}, None)
        with self.assertRaisesRegex(HTTPStatus, "HTTP 401") as error:
            client.item("APP-2")
        self.assertNotIn("synthetic-token", str(error.exception))

    def test_missing_terminal_refuses_to_read_credentials(self):
        scope = parse_scope("https://demo.atlassian.net/browse/APP-2")
        with patch("work_items.sys.stdin.isatty", return_value=False), patch("work_items.getpass.getpass") as prompt:
            with self.assertRaisesRegex(RuntimeError, "interactive terminal"):
                WorkItems.prompt(scope)
        prompt.assert_not_called()


if __name__ == "__main__":
    unittest.main()
