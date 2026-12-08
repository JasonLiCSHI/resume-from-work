import argparse
import ast
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


SCHEMA_VERSION = 1
MAX_PYTHON_BYTES = 128 * 1024
BATCH_SIZE = 64

SCHEMA = """
CREATE TABLE snapshot (sha TEXT NOT NULL, skipped_python INTEGER NOT NULL);
CREATE TABLE directories (path TEXT PRIMARY KEY, parent TEXT NOT NULL);
CREATE INDEX directory_parent ON directories (parent, path);
CREATE TABLE files (path TEXT PRIMARY KEY, directory TEXT NOT NULL);
CREATE INDEX file_directory ON files (directory, path);
CREATE TABLE symbols (path TEXT NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL, line INTEGER NOT NULL);
CREATE INDEX symbol_file ON symbols (path, line, name);
CREATE INDEX symbol_name ON symbols (name, path, line);
CREATE TABLE imports (source TEXT NOT NULL, target TEXT NOT NULL, PRIMARY KEY (source, target));
CREATE INDEX import_target ON imports (target, source);
"""


def git_blobs(run_git, repo, objects):
    for start in range(0, len(objects), BATCH_SIZE):
        batch = objects[start:start + BATCH_SIZE]
        request = "".join(f"{oid}\n" for oid, _ in batch).encode("ascii")
        response = run_git(repo, "cat-file", "--batch", stdin=request)
        cursor = 0
        for oid, size in batch:
            end = response.find(b"\n", cursor)
            if end < 0 or response[cursor:end] != f"{oid} blob {size}".encode("ascii"):
                raise RuntimeError("Git returned an unexpected code graph object.")
            cursor = end + 1 + size
            if response[cursor:cursor + 1] != b"\n":
                raise RuntimeError("Git returned an incomplete code graph object.")
            yield oid, response[end + 1:cursor]
            cursor += 1
        if cursor != len(response):
            raise RuntimeError("Git returned unexpected trailing code graph data.")


def resolve_module(base, roots, paths):
    candidates = {f"{root}{base}{suffix}" for root in roots for suffix in (".py", "/__init__.py")}
    matches = candidates & paths
    return next(iter(matches)) if len(matches) == 1 else None


def local_imports(path, node, paths):
    roots = ("", "src/")
    if isinstance(node, ast.Import):
        for alias in node.names:
            target = resolve_module(alias.name.replace(".", "/"), roots, paths)
            if target and target != path:
                yield target
        return
    module = (node.module or "").replace(".", "/")
    if node.level:
        package = path.split("/")[:-1]
        depth = len(package) - (1 if package[:1] == ["src"] else 0)
        if node.level > depth:
            return
        parent = package[:len(package) - node.level + 1]
        module = "/".join([*parent, module]).rstrip("/")
        roots = ("",)
    for alias in node.names:
        target = resolve_module(f"{module}/{alias.name}", roots, paths) or resolve_module(module, roots, paths)
        if target and target != path:
            yield target


def populate_graph(db, run_git, repo, sha):
    raw = run_git(repo, "ls-tree", "-rlz", "--full-tree", sha)
    files = []
    directories = {}
    python_paths = {}
    objects = {}
    skipped = 0
    for record in raw.split(b"\0")[:-1]:
        metadata, name = record.split(b"\t", 1)
        mode, kind, oid, size = metadata.split()
        if kind != b"blob" or mode not in {b"100644", b"100755"}:
            continue
        path = name.decode("utf-8", errors="strict")
        directory = path.rpartition("/")[0]
        files.append((path, directory))
        while directory and directory not in directories:
            parent = directory.rpartition("/")[0]
            directories[directory] = parent
            directory = parent
        if path.endswith(".py"):
            if int(size) > MAX_PYTHON_BYTES:
                skipped += 1
                continue
            key = oid.decode("ascii")
            objects[key] = int(size)
            python_paths.setdefault(key, []).append(path)
    db.executemany("INSERT INTO directories VALUES (?, ?)", directories.items())
    db.executemany("INSERT INTO files VALUES (?, ?)", files)
    paths = {path for path, _ in files}
    for oid, contents in git_blobs(run_git, repo, list(objects.items())):
        try:
            tree = ast.parse(contents)
        except (SyntaxError, RecursionError, ValueError):
            skipped += len(python_paths[oid])
            continue
        definitions = []
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                kind = "class" if isinstance(node, ast.ClassDef) else "function"
                definitions.append((node.name, kind, node.lineno))
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.append(node)
        for path in python_paths[oid]:
            db.executemany("INSERT INTO symbols VALUES (?, ?, ?, ?)", ((path, *row) for row in definitions))
            targets = {target for node in imports for target in local_imports(path, node, paths)}
            db.executemany("INSERT INTO imports VALUES (?, ?)", ((path, target) for target in sorted(targets)))
    db.execute("INSERT INTO snapshot VALUES (?, ?)", (sha, skipped))
    return skipped


def read_graph(path):
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)


def snapshot(db):
    row = db.execute("SELECT sha, skipped_python FROM snapshot").fetchone()
    if row is None:
        raise ValueError("The code graph has no snapshot. Remove the cache file and build it again.")
    return row


def build_graph(run_git, repo, sha, directory):
    parser_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    path = directory / f"code-graph-v{SCHEMA_VERSION}-py{parser_version}-{sha}.sqlite3"
    if path.exists():
        with closing(read_graph(path)) as db:
            indexed_sha, skipped = snapshot(db)
        if indexed_sha != sha:
            raise ValueError("Code graph snapshot does not match the selected commit. Remove the cache and retry.")
        return path, True, skipped
    with TemporaryDirectory(prefix="code-graph-", dir=directory) as scratch:
        staging = Path(scratch) / "graph.sqlite3"
        staging.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(staging)) as db:
            db.executescript(SCHEMA)
            skipped = populate_graph(db, run_git, repo, sha)
            db.commit()
        os.replace(staging, path)
    return path, False, skipped


def query_graph(db, file, directory, symbol, limit):
    sha, skipped = snapshot(db)
    report = {"commit": sha, "skipped_python": skipped, "truncated": False}
    db.row_factory = sqlite3.Row

    def rows(sql, key):
        result = db.execute(sql, (key, limit + 1)).fetchall()
        report["truncated"] |= len(result) > limit
        return [dict(row) for row in result[:limit]]

    if file is not None:
        row = db.execute("SELECT directory FROM files WHERE path = ?", (file,)).fetchone()
        report.update(
            file=file,
            directory=row["directory"] if row else None,
            found=row is not None,
            symbols=rows("SELECT name, kind, line FROM symbols WHERE path = ? ORDER BY line, name LIMIT ?", file),
            imports=rows("SELECT target AS path FROM imports WHERE source = ? ORDER BY target LIMIT ?", file),
            imported_by=rows("SELECT source AS path FROM imports WHERE target = ? ORDER BY source LIMIT ?", file),
        )
    elif directory is not None:
        report.update(
            directories=rows("SELECT path FROM directories WHERE parent = ? ORDER BY path LIMIT ?", directory),
            files=rows("SELECT path FROM files WHERE directory = ? ORDER BY path LIMIT ?", directory),
        )
    else:
        report["definitions"] = rows(
            "SELECT path, name, kind, line FROM symbols WHERE name = ? ORDER BY path, line LIMIT ?", symbol,
        )
    return report


def main():
    parser = argparse.ArgumentParser(description="Query a local resume code graph without loading source or calling a server.")
    parser.add_argument("graph", type=Path, help="SQLite path printed by collect.py --code-graph")
    selector = parser.add_mutually_exclusive_group(required=True)
    selector.add_argument("--file", help="Exact repository-relative Git file path")
    selector.add_argument("--directory", help="Exact Git directory, or . for the root")
    selector.add_argument("--symbol", help="Exact Python class or function name")
    parser.add_argument("--limit", type=int, default=10, help="Maximum results per list (1–50)")
    args = parser.parse_args()
    if not 1 <= args.limit <= 50:
        parser.error("--limit must be between 1 and 50")
    directory = "" if args.directory == "." else args.directory
    try:
        with closing(read_graph(args.graph.expanduser())) as db:
            report = query_graph(db, args.file, directory, args.symbol, args.limit)
    except (sqlite3.Error, ValueError):
        parser.exit(1, "Cannot query the local code graph. Check the path or rebuild the cache.\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
