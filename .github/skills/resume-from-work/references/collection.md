# Run the bundled collector

Use Git and Python 3.10 or newer. Run the commands from the installed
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
'Service'` for an exact Python symbol name. Use repository-relative Git paths
and check `commit` and `truncated` in the result. Do not share private result
files; provide only an approved, redacted summary for resume drafting.
