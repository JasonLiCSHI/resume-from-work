# Tailor and export a resume

## Try it without personal data

Run from the installed Skill directory. Replace the destination with a new
folder under an **existing private directory**. The example is entirely fictional.

```powershell
python .\scripts\render_resume.py `
  --experience .\examples\experience.example.json `
  --target .\examples\target.example.json `
  --output-dir "$HOME\private-resume\platform-example"
```

Use `--language zh` or `--language en` to export just one language. On macOS
or Linux, use `python3`, `./scripts/render_resume.py`, and local path syntax.
No Git, external template, MCP, or network request is required for the export.

## Reusable experience bank

Start from [the example bank](../examples/experience.example.json). Save real
inputs privately (for example, `resume-bank.json`, outside work or public
repositories). Keep `jobs` in reverse chronological order; each may describe
an employment role or a standalone project. Each job has a `title` with `zh`
and/or `en` wording, optional `organization` and `period` strings, and an
`achievements` list. Only include verified dates and actual historical titles.
Set `kind` to `employment` for a role or `project` for standalone project work.
Older banks may omit `kind`; the Markdown/HTML renderer continues to accept
them, but the LaTeX job-search addendum exports only explicitly typed
employment entries.

- An achievement has a unique `id`, `status` (`confirmed` or `pending`) and
  `bullet` text under the desired language keys (`zh`, `en`). A pending item can
  omit its wording until it is confirmed.
- An achievement may have a short `evidence` note for the private review only.
  Keep secrets, patches, and raw tracker text out of the bank. Use a reference
  or approved note instead, and keep internal links and IDs out of `bullet`.
- Top-level `name` and `contact` are optional; omit them for placeholders. The
  optional `education` list uses the same `zh`/`en` text keys.
- Supply matching wording for every language exported. Translate from the same
  confirmed facts; verify who did what, dates, numbers, units, and the basis
  for each metric. The renderer does not translate or invent facts.

## One target per application

Start from [the example target](../examples/target.example.json). Set `role`
with language keys and `source` to `jd` for a supplied description or `role`
for inferred requirements. For each ordered `requirements` row, set
`requirement`, `status`, and an `ids` list of confirmed achievements:

| Status | Meaning | Output |
| --- | --- | --- |
| `supported` | Confirmed experience directly addresses the requirement | IDs select and prioritize bullets within each job, in requirement order |
| `partial` | The listed achievements cover only part of the requirement | Private follow-up only, unless also selected by a supported row |
| `gap` | No confirmed evidence | Empty `ids`; private follow-up only |

Changing goals requires only a new target file and a fresh output directory.
Do not fetch the source or re-enter profile and experience details. Select
achievements by what the role asks the person to deliver, not just keyword
overlap. If nothing is supported, the renderer produces the review only.

## Review and print

- `resume-zh.md` / `resume-en.md`: editable application drafts.
- `resume-zh.html` / `resume-en.html`: local single-column print drafts. Open
  the file in a browser, press Ctrl+P (Windows/Linux) or Command+P (macOS),
  select Save as PDF, and save to a private directory if the posting accepts
  PDF. Check the print preview, headings and wrapping, then copy text from the
  saved PDF to verify reading order. When required, convert the Markdown to
  DOCX locally; DOCX generation is not built in.
- `resume-review.md`: private requirement mapping, gaps and optional evidence
  notes. Do not submit it.

The bundled template does not fetch themes, scripts, fonts, or stylesheets.
Neither HTML nor PDF has been validated against a particular ATS. The renderer
trusts the input `confirmed` status and cannot verify evidence or truth; review
each claim before submitting. Resume formats differ by posting.

## Optional AI Job Search handoff

The default outputs remain the standalone Markdown and HTML drafts above. This
optional handoff generates an employment-evidence `.tex` addendum locally for
the public [AI Job Search v2.2.1 release](https://github.com/ai-job-search-dev/ai-job-search/releases/tag/v2.2.1)
(2026-12-07). This is unaffiliated community compatibility, not a partnership,
endorsement, or official integration.

The addendum contains only confirmed achievements selected by supported
requirements. Every included bank job must have an explicit `kind: employment`;
standalone projects and jobs with no `kind` are excluded. Do not put employment
achievements in AI Job Search's `documents/projects/`.

The script requires an existing `documents/cv/` directory in the AI Job Search
worktree, and requires the destination `.tex` path to be ignored by Git. It
uses UTF-8, creates the output exclusively, and refuses to overwrite an
existing file. The preview prints the exact content that an export would write
to the language-specific file; preview does not write files and needs no write
confirmations.

The commands below are illustrative PowerShell examples. They assume the
experience bank and distinct target files already exist at the shown paths,
and that `$HOME\private\ai-job-search` is your private working copy:

```powershell
python .\scripts\handoff_ai_job_search.py `
  --experience "$HOME\private-resume\resume-bank.json" `
  --target "$HOME\private-resume\target-en.json" `
  --ai-job-search "$HOME\private\ai-job-search" `
  --language en `
  --preview

python .\scripts\handoff_ai_job_search.py `
  --experience "$HOME\private-resume\resume-bank.json" `
  --target "$HOME\private-resume\target-zh.json" `
  --ai-job-search "$HOME\private\ai-job-search" `
  --language zh `
  --preview
```

Review the printed `.tex` content, then explicitly approve that exact content.
For an actual write, choose and attest the destination as a private copy or
local-only use. These example exports attest to a private copy:

```powershell
python .\scripts\handoff_ai_job_search.py `
  --experience "$HOME\private-resume\resume-bank.json" `
  --target "$HOME\private-resume\target-en.json" `
  --ai-job-search "$HOME\private\ai-job-search" `
  --language en `
  --confirm-content-reviewed `
  --confirm-private-copy

python .\scripts\handoff_ai_job_search.py `
  --experience "$HOME\private-resume\resume-bank.json" `
  --target "$HOME\private-resume\target-zh.json" `
  --ai-job-search "$HOME\private\ai-job-search" `
  --language zh `
  --confirm-content-reviewed `
  --confirm-private-copy
```

If the destination is not a private copy, replace `--confirm-private-copy`
with `--confirm-local-only`; the two destination attestations are mutually
exclusive. Never push personal candidate data to a public upstream or public
fork. AI Job Search `/setup` ingests the reviewed `.tex` from `documents/cv/`,
then writes personal candidate data to tracked profile files. Use a private
working copy, and review its changes before doing anything with them. Its
existing `/apply`, `/interview`, and `/outcome` commands are upstream's
workflow, not automation provided by this project.

Expected output basenames are `documents/cv/resume-from-work-en.tex` and
`documents/cv/resume-from-work-zh.tex`.
