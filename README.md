# Resume from Work

> **Turn the work you’ve already done into a resume you can stand behind—and tailor each application without starting over.**

[![GitHub stars](https://img.shields.io/github/stars/JasonLiCSHI/resume-from-work?style=social)](https://github.com/JasonLiCSHI/resume-from-work/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[中文说明](#中文说明)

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

The examples are invented. You can try another target using the same sample experience and a **new output folder**; the selected achievements change without re-entering the source. See [the data format](.github/skills/resume-from-work/references/tailoring.md).

## Use it for your own job search

1. Copy the complete [`resume-from-work` folder](.github/skills/resume-from-work) to your AI agent's Skills directory. Keep its `SKILL.md`, `scripts`, `references`, and `examples` together.
2. Open it in an Agent Skills-compatible client. Tell the agent the role or paste the job description, then provide one starting point: your resume, a few notes, a repository, or a confirmed experience bank. It will use the sources you have already shared instead of asking for everything again.
3. Confirm the contribution review before using a draft. Add another job description later to tailor your existing experience without pulling it all again.

If Git evidence would help, the Skill defaults to the current branch and the last six months. Review or change the author email, branch, and date range if needed. Add a work-item link only when you want Jira or Azure DevOps evidence; if a token is required, enter it only at the hidden prompt in **your own terminal**. A missing token or ticket must not block using your resume, notes, or Git history.

Use the [collection guide](.github/skills/resume-from-work/references/collection.md) for private repositories and supported work-item links.

## Optional: Continue with AI Job Search

The optional handoff creates and reviews an evidence addendum locally. This
project does not upload your data or modify AI Job Search profiles. AI Job
Search `/setup` ingests the reviewed `.tex` from `documents/cv/`, but writes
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
- **Local code graph (optional):** a versioned SQLite index built from the selected commit. It maps files and directories in any language, and static Python definitions and imports. No external MCP is required. It gives code context; it cannot prove authorship or runtime behavior.
- **Reusable experience + target:** separate confirmed career facts from the requirements of one job. Selecting a different role does not change the facts.
- **Local renderer:** turns supported achievements into Markdown and standalone print HTML, with gaps and evidence notes in a separate review. No theme downloads or third-party Python packages.

This is a resume-writing aid, not a promise to pass a particular ATS or employer’s screening. Verify the final content and requested file format. PDF printing is local; DOCX generation is not included.

## Contributing

Run the offline test suite with Python 3.10+:

```powershell
python -B -S -m unittest discover -s tests -v
```

**If this makes it easier to explain the value of your work, give it a star and share what would make it more useful to you.** Feedback on the workflow and output matters more than another template.

## 中文说明

> **把你已经做过的工作，变成自己敢认、也更贴合目标岗位的简历；换岗位时，不用从头来过。**

写简历最难的，不是换模板，而是想起哪些工作值得写、判断哪些成果自己确实能认，以及找到经历与岗位的对应点。这个 Skill 帮你整理散落在旧简历、个人笔记、Git 和可选工单里的经历，标明每项要求是**有证据、部分匹配还是仍有缺口**，再用你确认过的个人贡献来写。没有证据的数据不硬编，团队成果也不会冒充个人贡献。

### 三步使用

1. **整理你做了什么**：先用手头已有的简历、笔记或确认过的经历库；需要时再拉 Git 或可选工单，核对“这部分是不是你做的、效果如何”。
2. **弄清岗位要什么**：提供 JD、公开招聘链接或岗位方向，把要求和你确认过的经历对上；没有 JD 时会清楚标记推断。
3. **写出贴近需求的简历**：针对岗位选择、排序经历，输出中英文简历，并把待核实事项单独放在私人核对页里。

**收益是少重复整理、更清楚地呈现岗位匹配度，以及一份更有依据的简历，而不只是又一个复杂模板。**

复制整个 [`resume-from-work` 技能目录](.github/skills/resume-from-work) 到兼容 Agent Skills 的客户端，即可用虚构素材试跑。自己的私有 Git 和工单在本地终端读取，工单是可选项；无 Token 或无工单时仍可用旧简历、笔记和 Git。默认生成中英文 Markdown 和可本地打印的单栏 HTML。完整步骤见上方说明与[采集指南](.github/skills/resume-from-work/references/collection.md)。

### 可选：继续使用 AI Job Search

可选交接只在本地创建并审阅经历证据附录；本项目不会上传数据，也不会修改 AI Job Search 个人资料。AI Job Search 的 `/setup` 会导入 `documents/cv/` 中经审阅的 `.tex`，但也会把个人候选人数据写入受 Git 跟踪的资料文件。请使用私有工作副本；不要把候选人数据推送到公开上游仓库或公开 Fork。`/setup` 之后，可以使用 AI Job Search 现有的 `/apply`、`/interview` 和 `/outcome` 工作流。这些是上游命令，本项目不提供求职搜索、申请跟踪、PDF 验证或面试自动化；双方没有隶属或背书关系。详见[交接命令和隐私保护说明](.github/skills/resume-from-work/references/tailoring.md)。

### 架构概览

Git 采集器整理提交证据 → 可选的本地 SQLite 代码图帮助理解代码结构 → Agent 将已确认的经历对应到一个目标岗位 → 本地渲染器生成简历和独立的核对页。**不依赖外部 MCP，不下载第三方简历主题；不确定的业绩数据由你确认，绝不靠猜测补齐。**

欢迎点 Star、试用虚构示例，并告诉我们哪一步对你找工作最有帮助、哪里还需要改进。

本仓库采用 MIT 许可证；该许可证仅适用于本项目，不适用于 AI Job Search。
