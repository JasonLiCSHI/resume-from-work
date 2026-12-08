# Resume from Work

**English** | [中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md)

> **Turn the work you’ve already done into a resume you can stand behind—and tailor each application without starting over.**

[![GitHub stars](https://img.shields.io/github/stars/JasonLiCSHI/resume-from-work?style=social)](https://github.com/JasonLiCSHI/resume-from-work/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

This repository is licensed under the MIT License; that license applies only
to this project, not to AI Job Search.

The hard part of writing a resume is remembering what mattered, knowing what you can honestly claim, and working out which experience fits this job. **Resume from Work helps with all three.**

- **Remember the work behind the bullet points.** Pull together relevant experience from an existing resume, personal notes, Git history, and—if you choose—Jira or Azure DevOps.
- **Make the fit visible.** Connect the job’s needs to your confirmed contributions. See what is supported, what is only a partial match, and what still needs evidence.
- **Stop starting over.** Confirm your experience once, then reuse it to shape different applications. Switch roles without re-entering your work history.
- **Sound like yourself.** Focus on what *you* did and the results you can support. Missing numbers and team outcomes stay out of the application draft unless you can verify them.

Designed for engineers and other people whose contributions are scattered across projects, tickets, old resumes, and memory.

## How it works

1. **Organize what you did.** Start with what you already have: an existing resume, brief notes, a Git repository, or your confirmed experience bank. Work-item access is optional. Review who did what before treating it as a personal accomplishment.
2. **Understand the job.** Provide a job description, its public listing, or simply the role you want. See which requirements your experience supports, which it partly supports, and where there is a gap.
3. **Write a closer fit.** Select and reorder confirmed work for that role. Get editable Chinese and English drafts, plus a separate private review showing gaps and evidence to verify.

**The point is less busywork and a more honest, more relevant application—not another elaborate resume editor.**

## Try it with fictional data

Preview the complete output before sharing any personal information. Requires Python 3.10+ and no account, token, MCP, installation, or network access. Create a private parent folder such as `$HOME\private-resume` first; the output folder must be new.

```powershell
python .github\skills\resume-from-work\scripts\render_resume.py `
  --experience .github\skills\resume-from-work\examples\experience.example.json `
  --target .github\skills\resume-from-work\examples\target.example.json `
  --output-dir "$HOME\private-resume\platform-example"
```

In the output folder:

- `resume-zh.md` and `resume-en.md`: editable application drafts.
- `resume-zh.html` and `resume-en.html`: clean, single-column layouts to open and print locally.
- `resume-review.md`: the private requirement-to-experience mapping and its evidence. **Review this; do not send it with your application.**

The examples are invented, not real career evidence. The sample target selects
three achievements, with fictional evidence references visible only in the
private review. You can try another target using the same sample experience
and a **new output folder**; the selected achievements change without
re-entering the source. See [the data format](.github/skills/resume-from-work/references/tailoring.md).

To make a PDF, open `resume-en.html` or `resume-zh.html` in a browser, choose
Print (Ctrl+P on Windows/Linux, Command+P on macOS), select **Save as PDF**,
and save it privately. Check the preview and copy text from the PDF to verify
layout and reading order. DOCX export is not included, and neither PDF nor
HTML has been validated against any particular ATS.

## Use it for your own job search

1. Copy the complete [`resume-from-work` folder](.github/skills/resume-from-work) to your AI agent's Skills directory. Keep its `SKILL.md`, `scripts`, `references`, and `examples` together.
2. Open it in an Agent Skills-compatible client. Tell the agent the role or paste the job description, then provide one starting point: your resume, a few notes, a repository, or a confirmed experience bank. It will use the sources you have already shared instead of asking for everything again.
3. Confirm the contribution review before using a draft. Add another job description later to tailor your existing experience without pulling it all again.

If Git evidence would help, the collector requires **Git 2.37.0+** and Python
3.10+ and checks the Git version before collection. It defaults to the current
branch and the last six months. Review or change the author email, branch, and
date range if needed. Add a work-item link only when you want Jira or Azure
DevOps evidence; if a token is required, enter it only at the hidden prompt in
**your own terminal**. A missing token or ticket must not block using your
resume, notes, or Git history. Git errors include diagnostic stderr; review
and redact it before sharing because it may contain private paths or URLs.

Use the [collection guide](.github/skills/resume-from-work/references/collection.md) for private repositories and supported work-item links.

## Optional: Continue with AI Job Search

The optional handoff creates and reviews an evidence addendum locally. This
project does not upload your data or modify AI Job Search profiles.
[AI Job Search](https://github.com/ai-job-search-dev/ai-job-search)'s `/setup`
ingests the reviewed `.tex` from `documents/cv/`, but writes
personal candidate data into tracked profile files. Use a private working copy;
do not push candidate data to a public upstream or public fork. After `/setup`,
you can use the existing `/apply`, `/interview`, and `/outcome` workflow from
AI Job Search. Those are upstream commands: this project does not provide job
search, application tracking, PDF validation, or interview automation, and is
not affiliated with or endorsed by AI Job Search. See the [handoff safeguards
and commands](.github/skills/resume-from-work/references/tailoring.md).

## Privacy and design

**You decide what leaves your machine.** Run private repository and tracker collection locally. Do not paste credentials, raw private work items, unreviewed patches, or private index files into chat. Share only the approved and redacted experience you want to use. Check your AI client’s data-handling settings before processing sensitive personal information.

The architecture is deliberately small:

- **Git collector:** reads selected commits and changed paths; optionally reads work-item titles, types, and states. It never needs a database service.
- **Local code graph (optional):** a versioned SQLite index built from the selected commit. The default indexes paths and Python definitions and local imports without extra packages. The [optional multilingual mode](.github/skills/resume-from-work/references/collection.md#optional-multilingual-graph) adds definitions and same-name candidate occurrences for C#, Java, JavaScript, TypeScript, Go, Rust, C/C++, Ruby, PHP, Kotlin and Swift. Candidates are not resolved references or a call graph, and results can be incomplete. No external MCP is required; the graph cannot prove authorship or runtime behavior.
- **Reusable experience + target:** separate confirmed career facts from the requirements of one job. Selecting a different role does not change the facts.
- **Local renderer:** turns supported achievements into Markdown and standalone print HTML, with gaps and evidence notes in a separate review. No theme downloads or third-party Python packages.

This is a resume-writing aid, not a promise to pass a particular ATS or employer’s screening. A `confirmed` label is user-provided; the renderer cannot verify the truth or provenance of a claim. Verify every final claim and the requested file format.

## Contributing

Run the offline test suite with Python 3.10+:

```powershell
python -B -S -m unittest discover -s tests -v
```

The optional multilingual parser tests require the dependencies in
`scripts/requirements-graph.txt` under the skill directory; run them with
`python -B -m unittest discover -s tests -p test_multilingual_graph.py -v`
(without `-S`).

**If this makes it easier to explain the value of your work, give it a star and share what would make it more useful to you.** Feedback on the workflow and output matters more than another template.
