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
  locally and print to PDF if accepted by the posting. Check headings,
  line wrapping, and whether copied Chinese and English text reads in order.
  When required, convert the Markdown to DOCX locally; DOCX generation is not built in.
- `resume-review.md`: private requirement mapping, gaps and optional evidence
  notes. Do not submit it.

The bundled template does not fetch themes, scripts, fonts, or stylesheets.
Resume formats differ by posting; do not claim the template passes every ATS.
