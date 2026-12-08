# AI Job Search Companion Handoff Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a safe, optional handoff from confirmed employment evidence to AI Job Search v2.2.1 while preserving the standalone resume workflow.

**Architecture:** Keep experience collection, confirmation, and requirement mapping in this repository. Add a standard-library Python exporter that consumes the existing bank and target formats, emits a UTF-8 LaTeX addendum under a validated AI Job Search `documents/cv/` directory, and never edits the downstream profile. Reuse AI Job Search's `/setup`, `/apply`, `/interview`, and `/outcome`; standalone Markdown/HTML remains unchanged.

**Tech Stack:** Python 3.10+, standard library, `unittest`, Git CLI, GitHub Actions.

---

## Current repository map

- `.github/skills/resume-from-work/scripts/render_resume.py` owns current experience/target validation and standalone Markdown/HTML rendering. Keep its default outputs and safety behavior unchanged.
- `.github/skills/resume-from-work/scripts/handoff_ai_job_search.py` will own the optional `.tex` formatting, destination checks, explicit confirmations, and create-only file write.
- `.github/skills/resume-from-work/examples/experience.example.json` and `references/tailoring.md` define and demonstrate experience-bank fields.
- `.github/skills/resume-from-work/SKILL.md` describes the three-stage user flow and when/how to invoke the handoff.
- `tests/test_render_resume.py` protects standalone output. `tests/test_ai_job_search_handoff.py` will cover format and filesystem safety using temporary Git repositories only.
- `README.md` is the bilingual project landing page. Explain the optional companion workflow without claiming affiliation or duplicating downstream features.
- `LICENSE` will contain the approved MIT license.
- `.github/workflows/tests.yml` will run the offline suite on the documented runtime/platform matrix. No CI workflow currently exists.

## Task 1: Format only confirmed employment achievements as a LaTeX addendum

**Files:**
- Create: `.github/skills/resume-from-work/scripts/handoff_ai_job_search.py`
- Modify: `.github/skills/resume-from-work/examples/experience.example.json`
- Modify: `.github/skills/resume-from-work/references/tailoring.md`
- Test: `tests/test_ai_job_search_handoff.py`

- [ ] **Step 1: Write focused renderer tests**

Add a test fixture with one `kind: "employment"` role and one `kind: "project"` role. Make a supported target select an achievement from each role and include a pending achievement in the bank. Verify the resulting addendum contains only the confirmed employment bullet, retains its title/organization/period, and ends with one newline. Add a second test with every LaTeX-special character (`\`, `{`, `}`, `$`, `&`, `#`, `%`, `_`, `^`, and `~`) and verify correct escaping while Chinese text is preserved. Add a third test that an untyped role or a target with no confirmed supported employment achievement cannot produce an addendum, and that an unsupported `kind` value is rejected rather than silently skipped.

Run:

```powershell
python -B -S -m unittest discover -s tests -p test_ai_job_search_handoff.py -v
```

Expected: FAIL because the handoff module and renderer do not exist yet.

- [ ] **Step 2: Implement the pure addendum renderer**

In `handoff_ai_job_search.py`, reuse `read_input`, `confirmed_achievements`, `localized`, and `match_requirements` from `render_resume.py`. Define `render_addendum(bank, target, language)` and a character-by-character LaTeX escape table for `\`, `{`, `}`, `$`, `&`, `#`, `%`, `_`, `^`, and `~`. Accept only `employment` and `project` as explicit `kind` values; allow the field to be absent for legacy standalone banks, but never export those untyped entries. Use only IDs selected by `supported` target requirements, then retain entries whose containing job has the explicit `kind == "employment"`. Do not infer the kind from organization/title/date, do not export `pending` entries, and raise a user-readable `ValueError` if nothing eligible remains.

Render a self-contained fragment (not a document preamble) in this exact structure, with localized text and escaped dynamic values:

```tex
\section*{Professional Experience}
\subsection*{Software Engineer -- Example Co. (2022--2025)}
\begin{itemize}
  \item Reduced p95 latency by 20\%.
\end{itemize}
```

- [ ] **Step 3: Run the renderer tests**

Run the focused `unittest discover` command from Step 1.

Expected: all formatter, selection, and exclusion tests PASS.

- [ ] **Step 4: Document the backward-compatible bank field**

Add `kind: "employment"` to the fictional role in `experience.example.json`. In `references/tailoring.md`, document the accepted values `employment` and `project`; existing Markdown/HTML rendering continues to accept banks without `kind`, while the AI Job Search addendum requires an explicit employment value and excludes projects and untyped entries.

- [ ] **Step 5: Commit the verified formatter**

```powershell
git add -- .github/skills/resume-from-work/scripts/handoff_ai_job_search.py .github/skills/resume-from-work/examples/experience.example.json .github/skills/resume-from-work/references/tailoring.md tests/test_ai_job_search_handoff.py
git commit -m "Add confirmed employment addendum"
```

## Task 2: Guard the AI Job Search filesystem handoff

**Files:**
- Modify: `.github/skills/resume-from-work/scripts/handoff_ai_job_search.py`
- Test: `tests/test_ai_job_search_handoff.py`

- [ ] **Step 1: Add temporary-repository safety tests**

Build a helper in `tests/test_ai_job_search_handoff.py` that creates a temporary Git repository with an existing `documents/cv/` directory and a `.gitignore` rule for the generated `.tex` file. Invoke the script as a subprocess with synthetic bank/target JSON. Cover:

1. Missing `--confirm-content-reviewed` fails without writing.
2. Neither or both destination attestations (`--confirm-private-copy`, `--confirm-local-only`) fail without writing.
3. A repository without `documents/cv/`, or one where `git check-ignore` does not ignore the output path, fails without writing.
4. The canonical public upstream remote is rejected with `--confirm-private-copy`; the user-approved `--confirm-local-only` mode is accepted.
5. A successful handoff writes only `documents/cv/resume-from-work-en.tex`; an existing destination file is never overwritten.

Run:

```powershell
python -B -S -m unittest discover -s tests -p test_ai_job_search_handoff.py -v
```

Expected: the new CLI safety cases FAIL before the implementation.

- [ ] **Step 2: Add explicit CLI confirmation and destination validation**

Add required arguments `--experience`, `--target`, and `--ai-job-search`; add `--language` with `en` as the default and `zh` as the alternate. Add `--confirm-content-reviewed` and a required mutually exclusive group containing `--confirm-private-copy` and `--confirm-local-only`. Do not prompt for, read, or store credentials.

Before writing, validate all of the following:

- The destination resolves to a Git worktree root containing an existing `documents/cv/` directory.
- The final language-specific output path resolves inside that worktree and `git check-ignore --quiet -- documents/cv/resume-from-work-<language>.tex` succeeds.
- Normalize all configured remotes and recognize the canonical upstream in HTTPS/SSH forms, with or without the `.git` suffix. Refuse it in private-copy mode; allow local-only mode only with the explicit attestation and print a warning not to push.
- All confirmations and destination checks succeed before file creation. Write with UTF-8 and exclusive-create mode (`open("x")`); never create directories, overwrite an addendum, edit candidate profile files, or invoke `/setup`.

Use the existing CLI error style: concise messages to stderr and nonzero exit on invalid input or filesystem/Git errors. The success message names only the generated file and says it is an addendum for the user's review.

- [ ] **Step 3: Run the focused safety tests**

Run:

```powershell
python -B -S -m unittest discover -s tests -p test_ai_job_search_handoff.py -v
```

Expected: all format and safety cases PASS, including assertions that rejected attempts leave the destination untouched.

- [ ] **Step 4: Commit the guarded handoff**

```powershell
git add -- .github/skills/resume-from-work/scripts/handoff_ai_job_search.py tests/test_ai_job_search_handoff.py
git commit -m "Guard AI Job Search handoff writes"
```

## Task 3: Explain the companion workflow and privacy boundary

**Files:**
- Modify: `.github/skills/resume-from-work/SKILL.md`
- Modify: `.github/skills/resume-from-work/references/tailoring.md`
- Modify: `README.md`
- Create: `LICENSE`

- [ ] **Step 1: Update the Skill's Stage 3**

Keep the existing standalone Markdown/HTML export as the default. Add the optional AI Job Search path: show the candidate the supported/partial/gap mapping and proposed employment bullets, ask for explicit content approval, then ask them to confirm a private working copy or local-only use before running the handoff script with the corresponding confirmation flags. Explain that `/setup` ingests the reviewed `.tex` from `documents/cv/`, may update tracked candidate-profile files, and must be run only in the user's private working copy or an explicitly local-only workflow. After profile setup, direct the user to AI Job Search's existing `/apply`, `/interview`, and `/outcome`; do not recreate or claim to automate them. Never suggest placing employment achievements under `documents/projects/`.

- [ ] **Step 2: Document the command and data contract**

In `references/tailoring.md`, add the exact English and Chinese command examples:

```powershell
python .\scripts\handoff_ai_job_search.py `
  --experience "$HOME\private-resume\resume-bank.json" `
  --target "$HOME\private-resume\backend-target.json" `
  --ai-job-search "$HOME\private\ai-job-search" `
  --language en `
  --confirm-content-reviewed `
  --confirm-private-copy
```

```powershell
python .\scripts\handoff_ai_job_search.py `
  --experience "$HOME\private-resume\resume-bank.json" `
  --target "$HOME\private-resume\platform-target.json" `
  --ai-job-search "$HOME\private\ai-job-search" `
  --language zh `
  --confirm-content-reviewed `
  --confirm-private-copy
```

Explain the local-only alternative, language-specific filename, explicit `kind` requirement, ignored-output requirement, no-overwrite behavior, and that this compatibility is based on the public AI Job Search v2.2.1 release (published 2026-12-07). State that the project is not affiliated with or endorsed by AI Job Search.

- [ ] **Step 3: Update the landing page in both languages**

Preserve the user-value-first introduction and three-step flow in `README.md`. Add a short optional “close the loop” section explaining the evidence addendum → `/setup` → existing `/apply` → `/interview` → `/outcome` flow. Lead with the fact that the addendum does not upload data or modify profiles, and that `/setup` writes tracked profile data; direct users to a private working copy and warn against pushing personal data to the public upstream or a public fork. Keep job discovery, application tracking, PDF validation, and interview workflows attributed to AI Job Search rather than listing them as this repository's features.

- [ ] **Step 4: Add the approved MIT license**

Create `LICENSE` with the standard MIT license text and `Copyright (c) 2026 JasonLiCSHI`. Ensure README and Skill instructions identify this repository as MIT-licensed without implying that the separate AI Job Search repository shares this license.

- [ ] **Step 5: Commit the user-facing companion documentation**

```powershell
git add -- .github/skills/resume-from-work/SKILL.md .github/skills/resume-from-work/references/tailoring.md README.md LICENSE
git commit -m "Document AI Job Search companion workflow"
```

## Task 4: Verify offline behavior across supported platforms

**Files:**
- Create: `.github/workflows/tests.yml`
- Test: `tests/test_collect.py`
- Test: `tests/test_render_resume.py`
- Test: `tests/test_ai_job_search_handoff.py`

- [ ] **Step 1: Add a no-secret CI workflow**

Create a GitHub Actions workflow for `push` and `pull_request` with `permissions: contents: read`. Use a matrix of `ubuntu-latest`, `windows-latest`, and `macos-latest` with Python `3.10` and `3.14`. The workflow needs only checkout, setup-python, and this command:

```yaml
- name: Run offline tests
  run: python -B -S -m unittest discover -s tests -v
```

Do not add tracker tokens, external services, MCPs, or network-dependent integration tests.

- [ ] **Step 2: Run the full suite locally**

Run:

```powershell
python -B -S -m unittest discover -s tests -v
```

Expected: all collector, graph, renderer, and handoff tests PASS without credentials or network access.

- [ ] **Step 3: Stage and check the workflow**

Stage only `.github/workflows/tests.yml`, then run `git diff --cached --check` and `git status --short`. Confirm the changes across this plan's commits are limited to the handoff script/tests, directly related documentation/example, MIT license, and CI workflow. Confirm no private bank, token, tracker response, local graph, or generated resume was staged.

```powershell
git add -- .github/workflows/tests.yml
git diff --cached --check
git status --short
```

- [ ] **Step 4: Commit the offline CI coverage**

```powershell
git add -- .github/workflows/tests.yml
git commit -m "Test supported platforms in CI"
```

## Spec coverage and self-review

- Evidence collection, confirmation, and requirement mapping remain in the existing Skill; the new exporter only accepts supported confirmed IDs.
- Employment/project separation is explicit and backward-compatible for standalone exports; missing `kind` never defaults to employment.
- The `.tex` addendum is optional, language-specific, UTF-8, ignored by the destination Git worktree, and create-only.
- Content approval and private/local-only destination confirmation are separate mandatory gates. The script does not infer a remote's privacy or edit profile files.
- The public upstream is rejected in private-copy mode. Fork visibility cannot be proven from Git metadata, so the user must explicitly attest that the selected copy is private or will remain local-only.
- The downstream workflow is limited to the documented v2.2.1 file handoff and existing commands; no upstream code, assets, templates, APIs, PDF validation, or tracking features are duplicated.
- Existing standalone output, fictional offline demo, supported Python floor, privacy constraints, and MIT license have implementation tasks.
- CI is offline and credential-free; no changes to collection logic or graph indexing are included.

No placeholders, unresolved implementation choices, or requirements without a corresponding task remain.
