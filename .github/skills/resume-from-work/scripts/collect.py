import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
from contextlib import closing, contextmanager
from datetime import date
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile
from urllib.parse import urlsplit

SCRIPT_DIRECTORY = Path(__file__).resolve().parent
if str(SCRIPT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIRECTORY))

from code_graph import build_graph, read_graph, snapshot
from work_items import WorkItems, parse_scope


PATCH_LIMIT = 32_768
MIN_GIT_VERSION = (2, 37, 0)


def git_error(operation, returncode, stderr):
    detail = stderr.decode("utf-8", errors="replace").strip()
    return f"Git {operation} failed (exit {returncode})" + (f": {detail}" if detail else ".")


def check_git_version():
    try:
        result = subprocess.run(["git", "--version"], capture_output=True, timeout=60)
    except FileNotFoundError:
        raise RuntimeError("Git was not found. Install Git 2.37.0 or newer and make it available on PATH.") from None
    if result.returncode:
        raise RuntimeError(git_error("--version", result.returncode, result.stderr))
    version = result.stdout.decode("utf-8", errors="replace").strip()
    match = re.match(r"^git version (\d+)\.(\d+)(?:\.(\d+))?(?:\D.*)?$", version)
    if not match:
        raise RuntimeError(f"Cannot determine Git version from: {version!r}. Git 2.37.0 or newer is required.")
    installed = tuple(int(part or 0) for part in match.groups())
    if installed < MIN_GIT_VERSION:
        raise RuntimeError(f"Git 2.37.0 or newer is required; found {version}. Please upgrade Git.")


def git_command(repo, *args):
    return ["git", "--no-pager", "--no-replace-objects", "-C", str(repo), *args]


def git_bytes(repo, *args, timeout=60, stdin=None, offline=False):
    result = subprocess.run(
        git_command(repo, *args), input=stdin, capture_output=True, timeout=timeout,
        env=os.environ | {"GIT_NO_LAZY_FETCH": "1"} if offline else None,
    )
    if result.returncode:
        operation = "clone" if args[0] == "-c" else args[0]
        raise RuntimeError(git_error(operation, result.returncode, result.stderr))
    return result.stdout


def git(repo, *args, timeout=60, stdin=None):
    return git_bytes(repo, *args, timeout=timeout, stdin=stdin).decode("utf-8", errors="replace")


def validate_remote(remote):
    if any(char.isspace() or ord(char) < 32 for char in remote):
        raise ValueError("Use a valid remote Git URL without whitespace.")
    if re.fullmatch(r"[\w.-]+@[\w.-]+:[^?#\\]+", remote):
        return
    link = urlsplit(remote)
    if (
        link.scheme not in {"https", "ssh"}
        or not link.hostname
        or not link.path.strip("/")
        or link.password is not None
        or (link.scheme == "https" and link.username is not None)
        or link.query
        or link.fragment
        or "\\" in remote
    ):
        raise ValueError("Provide a local Git directory or an HTTPS/SSH remote without embedded credentials.")


@contextmanager
def repository(source, branch):
    if branch:
        git(Path.cwd(), "check-ref-format", f"refs/heads/{branch}")
    path = Path(source).expanduser()
    if path.is_dir():
        yield path, f"refs/heads/{branch}" if branch else "HEAD"
        return
    validate_remote(source)
    with TemporaryDirectory(prefix="resume-from-work-") as scratch:
        path = Path(scratch) / "repo"
        branch_flags = [f"--branch={branch}"] if branch else []
        git(
            Path(scratch), "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
            "-c", "protocol.ssh.allow=always", "-c", "http.followRedirects=false", "clone",
            "--no-checkout", "--no-recurse-submodules", "--single-branch", "--no-tags",
            *branch_flags, "--", source, str(path),
            timeout=600,
        )
        yield path, f"refs/heads/{branch}" if branch else "HEAD"


def patch_excerpt(repo, sha):
    command = git_command(repo, "show", "--format=", "--patch", "--no-ext-diff", "--no-textconv",
                          "--no-color", "--no-notes", "--no-show-signature", sha, "--")
    with TemporaryFile() as errors, subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors) as process:
        raw = process.stdout.read(PATCH_LIMIT + 1)
        truncated = len(raw) > PATCH_LIMIT
        if truncated:
            process.terminate()
        returncode = process.wait()
        if returncode and not truncated:
            errors.seek(0)
            raise RuntimeError(git_error("show", returncode, errors.read()))
    return {"text": raw[:PATCH_LIMIT].decode("utf-8", errors="replace"), "truncated": truncated}


def changed_files(repo, hashes):
    raw = git(
        repo, "log", "--no-walk=unsorted", "--stdin", "--format=tformat:%x00%H", "--name-only", "-z",
        "--no-notes", "--no-ext-diff", "--no-textconv", "--no-show-signature",
        stdin=("\n".join(hashes) + "\n").encode("ascii"),
    )
    # A leading NUL marks each commit; Git adds one LF before its first path.
    files = {}
    for record in raw.removeprefix("\0").removesuffix("\0").split("\0\0"):
        sha, separator, names = record.partition("\0\n")
        files[sha] = names.split("\0") if separator else []
    if files.keys() != set(hashes):
        raise RuntimeError("Git returned an unexpected changed-file listing.")
    return files


def collect_commits(repo, ref, args, scope):
    raw = git(
        repo, "log", "--format=%H%x00%ae%x00%cI%x00%B", "-z", "--no-merges", "--no-notes",
        "--no-show-signature", "--fixed-strings", "--regexp-ignore-case",
        f"--author=<{args.author}>", f"--since-as-filter={args.since}T00:00:00+00:00",
        *([f"--until={args.until}T23:59:59+00:00"] if args.until else []),
        f"--max-count={args.max_commits + 1}", ref, "--",
    )
    if not raw:
        return []
    fields = raw.removesuffix("\0").split("\0")
    if len(fields) > args.max_commits * 4:
        raise ValueError("Git results exceed --max-commits; narrow the date range or raise the limit.")
    rows = [
        (sha, timestamp, message)
        for sha, email, timestamp, message in zip(fields[::4], fields[1::4], fields[2::4], fields[3::4], strict=True)
        if email.casefold() == args.author.casefold()
    ]
    if not rows:
        return []
    files = changed_files(repo, [sha for sha, _, _ in rows])
    commits = []
    for sha, timestamp, message in rows:
        commit = {
            "sha": sha,
            "committed_at": timestamp,
            "subject": message.split("\n", 1)[0],
            "files": files[sha],
            "references": [{"key": key, "status": "outside_scope"} for key in scope.references(message)]
            if scope else [],
        }
        if args.include_patches:
            commit["patch"] = patch_excerpt(repo, sha)
        commits.append(commit)
    return commits


def match_work_items(commits, scope):
    if scope is None:
        return []
    references = {ref["key"] for commit in commits for ref in commit["references"]}
    keys = references
    if scope.kind == "item":
        keys = {scope.value}
    elif scope.kind == "project" and scope.provider == "jira":
        keys = {key for key in references if key.startswith(f"{scope.value}-")}
    if not keys:
        return []
    client = WorkItems.prompt(scope)
    if scope.kind == "query":
        keys = client.query_keys(references)
    items = {key: client.item(key) for key in sorted(keys)}
    for commit in commits:
        for ref in commit["references"]:
            if ref["key"] in items:
                status = items[ref["key"]]["status"]
                ref["status"] = "matched" if status == "retrieved" else status
    return list(items.values())


def main():
    parser = argparse.ArgumentParser(description="Collect selected Git and work item evidence into a private JSON file.")
    parser.add_argument("--repo", required=True, help="Local Git directory or HTTPS/SSH remote URL")
    parser.add_argument("--branch", help="Local branch name, or use the repository's HEAD")
    parser.add_argument("--author", required=True, help="Exact Git author email")
    parser.add_argument("--since", required=True, type=date.fromisoformat, help="First day (UTC; YYYY-MM-DD)")
    parser.add_argument("--until", type=date.fromisoformat, help="Last day (UTC; YYYY-MM-DD)")
    parser.add_argument("--max-commits", type=int, default=100, help="Commit limit (1–500, default 100)")
    parser.add_argument("--work-items", help="An Azure DevOps Services or Jira Cloud work item scope URL")
    parser.add_argument("--include-patches", action="store_true", help="Include private patch excerpts (up to 32 KiB per commit)")
    parser.add_argument("--code-graph", action="store_true", help="Build or reuse a private local code graph next to the report")
    parser.add_argument("--graph-multilanguage", action="store_true",
                        help="Include optional multilingual definitions and candidate occurrences (requires --code-graph)")
    parser.add_argument("--output", required=True, type=Path, help="New private JSON file; never overwritten")
    args = parser.parse_args()
    if not re.fullmatch(r"[^@\s<>\x00-\x1f]+@[^@\s<>\x00-\x1f]+", args.author):
        parser.error("--author must be an exact email address")
    if args.until and args.until < args.since:
        parser.error("--until must be on or after --since")
    if not 1 <= args.max_commits <= 500:
        parser.error("--max-commits must be between 1 and 500")
    if args.graph_multilanguage and not args.code_graph:
        parser.error("--graph-multilanguage requires --code-graph")
    try:
        output = args.output.expanduser()
        if output.exists():
            raise ValueError("The output file already exists. Choose a new private file.")
        if not output.parent.is_dir():
            raise ValueError("Create the private output directory before running the collector.")
        scope = parse_scope(args.work_items) if args.work_items else None
        check_git_version()
        graph = None
        skipped_languages = {}
        partial_languages = {}
        with repository(args.repo, args.branch) as (repo, ref):
            if args.code_graph:
                ref = git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}").strip()
            commits = collect_commits(repo, ref, args, scope)
            if args.code_graph:
                graph = build_graph(partial(git_bytes, offline=True), repo, ref, output.parent,
                                    multilingual=args.graph_multilanguage)
                if args.graph_multilanguage:
                    with closing(read_graph(graph[0])) as db:
                        _, _, _, skipped_json, partial_json = snapshot(db)
                    skipped_languages = json.loads(skipped_json)
                    partial_languages = json.loads(partial_json)
        items = match_work_items(commits, scope)
        report = {
            "provider": scope.provider if scope else None,
            "commits": commits,
            "work_items": items,
        }
        with open(output, "x", encoding="utf-8", opener=lambda path, flags: os.open(path, flags, 0o600)) as file:
            file.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    except subprocess.TimeoutExpired:
        parser.exit(1, "Collection failed: a Git operation timed out.\n")
    except sqlite3.Error:
        parser.exit(1, "Collection failed: cannot read or write the local code graph. Check permissions or remove a damaged cache.\n")
    except UnicodeDecodeError:
        parser.exit(1, "Collection failed: the code graph requires UTF-8 Git paths.\n")
    except (KeyError, TypeError):
        parser.exit(1, "Collection failed: the service returned an unexpected data format.\n")
    except OSError as error:
        parser.exit(1, f"Collection failed: {error.strerror or 'file or Git process unavailable'}.\n")
    except (RuntimeError, ValueError) as error:
        parser.exit(1, f"Collection failed: {error}\n")
    misses = sum(item["status"] == "not_found_or_inaccessible" for item in items)
    matched = sum(ref["status"] == "matched" for commit in commits for ref in commit["references"])
    print(f"Private report saved: {len(commits)} commits, {matched} matched references, {misses} inaccessible items.")
    if graph is not None:
        path, reused, skipped = graph
        print(f"Local code graph {'reused' if reused else 'built'}: {path}")
        if args.graph_multilanguage:
            print("Graph scope: Python definitions and imports; other supported languages have definitions and same-name candidate occurrences, not resolved references or call graphs.")
            if skipped_languages:
                print(f"Multilingual files not parsed (size or encoding): {json.dumps(skipped_languages, sort_keys=True)}")
            if partial_languages:
                print(f"Multilingual files with partial syntax trees: {json.dumps(partial_languages, sort_keys=True)}")
        else:
            print("Graph scope: file and directory paths for all languages; definitions and local imports only for Python. No symbol references or call graph.")
        if skipped:
            print(f"Python files not parsed (over size limit or unsupported syntax): {skipped}")
    if scope and not matched:
        print("No work items were linked to commits. Review the private report and confirm matches manually.")
    if not commits:
        print("No commits matched that author, branch, and date range.")


if __name__ == "__main__":
    main()
