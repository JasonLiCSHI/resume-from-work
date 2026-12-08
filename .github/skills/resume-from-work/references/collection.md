# Run the bundled collector

Use Git 2.37.0 or newer and Python 3.10 or newer. The collector checks Git
before accessing the repository; 2.37 introduced `--since-as-filter`, which
avoids missing newer commits behind older timestamps. Git failures include
stderr: review and redact private paths or URLs before sharing errors.
Run the commands from the installed
`resume-from-work` skill directory. Create a private output directory outside
the source repository and any shared or synced folder. Replace the sample
path, author, dates and output path with your own values.

```powershell
python .\scripts\collect.py --repo 'C:\work\project' --author 'you@example.com' --since 2025-01-01 --output "$HOME\private-resume\evidence.json" --code-graph
```

On macOS or Linux use `python3`, `./scripts/collect.py` and local path syntax.
`--repo` also accepts an HTTPS or SSH Git URL. Git uses configured credentials
for the remote. `--branch` defaults to the repository's HEAD, and `--until` can
set an inclusive UTC end date. Omit `--code-graph` for Git-only evidence.

### Optional multilingual graph

The default graph needs no third-party packages. To index additional languages,
install the bundled optional dependencies once in your chosen Python environment:

```powershell
python -m pip install -r .\scripts\requirements-graph.txt
python .\scripts\collect.py --repo 'C:\work\project' --author 'you@example.com' --since 2025-01-01 --output "$HOME\private-resume\multi-evidence.json" --code-graph --graph-multilanguage
```

The pinned parser pack bundles grammars; after installation, collection and
queries run locally without downloading grammars or sending source to a
service. Supported file extensions cover C#, Java, JavaScript/JSX,
TypeScript/TSX, Go, Rust, C, C++, Ruby, PHP, Kotlin and Swift. `.h` is parsed
as C; use `.hpp` or `.hh` for C++ headers. Other files retain path-only
indexing. Python continues to use the standard-library parser.

Multilingual mode records static definitions and **same-name candidate
occurrences** for supported non-Python languages. These are syntax matches,
not resolved references: unrelated symbols, imports, declarations outside the
indexed definition kinds, or shadowed names can appear; some uses may be
missed. It does not build a call graph or determine authorship. `--file` shows
indexed definitions, while `--symbol 'Name'` returns definitions and bounded
`candidate_occurrences` with path, line and UTF-8 byte column. Python
occurrences are not indexed. Inspect the source and use the language's
compiler or language server for semantic references.

Source files over 128 KiB or with invalid UTF-8 are skipped in multilingual
mode. Parsers can return partial trees even for valid syntax; query results
report counts by language in `skipped_languages` and `partial_languages`, and
collection prints any such counts. Results may therefore be incomplete. Each
mode and parser version gets a separate cache. Graphs and their candidate names
are private source-derived data.

To match work items, add one `--work-items` URL:

- Azure DevOps Services: `https://dev.azure.com/ORG/PROJECT`, a work item under
  `/_workitems/edit/123`, or a flat saved query under `/_queries/query/QUERY-UUID`.
  Use the project name and a PAT with Work Items: Read.
- Jira Cloud: `https://SITE.atlassian.net/browse/TEAM-123`, a project under
  `/jira/software/projects/TEAM/summary`, or an `/issues/` URL with `jql` or
  `filter` in its query. Use the account email and a token for site Basic Auth.

Enter tracker credentials only at the hidden prompts in your own terminal.
`matched` in the report means a commit referenced an accessible in-scope work
item, not that it proves authorship of the project or a result.

After collecting, use the printed SQLite path in the query command:

```powershell
python .\scripts\code_graph.py '<printed graph path>' --file 'src/service.py'
```

Other selectors are `--directory 'src'` (or `.` for the root) and `--symbol
'Service'` for an exact indexed symbol name. Use repository-relative Git paths
and check `commit` and `truncated` in the result. Do not share private result
files; provide only an approved, redacted summary for resume drafting.
Without multilingual mode, non-Python languages have paths only; Python adds
static definitions and local imports. Every query includes `index_scope` to
make these limitations visible.
