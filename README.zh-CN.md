# Resume from Work

[English](README.md) | **中文** | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md)

> **把你已经做过的工作，变成自己敢认、也更贴合目标岗位的简历；换岗位时，不用从头来过。**

[![GitHub stars](https://img.shields.io/github/stars/JasonLiCSHI/resume-from-work?style=social)](https://github.com/JasonLiCSHI/resume-from-work/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

写简历最难的，不是换模板，而是想起哪些工作值得写、判断哪些成果自己确实能认，以及找到经历与岗位的对应点。这个 Skill 帮你整理散落在旧简历、个人笔记、Git 和可选工单里的经历，标明每项要求是**有证据、部分匹配还是仍有缺口**，再用你确认过的个人贡献来写。没有证据的数据不硬编，团队成果也不会冒充个人贡献。

## 三步使用

1. **整理你做了什么**：先用手头已有的简历、笔记或确认过的经历库；需要时再拉 Git 或可选工单，核对“这部分是不是你做的、效果如何”。
2. **弄清岗位要什么**：提供 JD、公开招聘链接或岗位方向，把要求和你确认过的经历对上；没有 JD 时会清楚标记推断。
3. **写出贴近需求的简历**：针对岗位选择、排序经历，输出中英文简历，并把待核实事项单独放在私人核对页里。

**收益是少重复整理、更清楚地呈现岗位匹配度，以及一份更有依据的简历，而不只是又一个复杂模板。**

复制整个 [`resume-from-work` 技能目录](.github/skills/resume-from-work) 到兼容 Agent Skills 的客户端，即可用虚构素材试跑。自己的私有 Git 和工单在本地终端读取，工单是可选项；无 Token 或无工单时仍可用旧简历、笔记和 Git。默认生成中英文 Markdown 和可本地打印的单栏 HTML。完整步骤见[采集指南](.github/skills/resume-from-work/references/collection.md)。

## 可选：继续使用 AI Job Search

可选交接只在本地创建并审阅经历证据附录；本项目不会上传数据，也不会修改 AI Job Search 个人资料。[AI Job Search](https://github.com/ai-job-search-dev/ai-job-search) 的 `/setup` 会导入 `documents/cv/` 中经审阅的 `.tex`，但也会把个人候选人数据写入受 Git 跟踪的资料文件。请使用私有工作副本；不要把候选人数据推送到公开上游仓库或公开 Fork。`/setup` 之后，可以使用 AI Job Search 现有的 `/apply`、`/interview` 和 `/outcome` 工作流。这些是上游命令，本项目不提供求职搜索、申请跟踪、PDF 验证或面试自动化；双方没有隶属或背书关系。详见[交接命令和隐私保护说明](.github/skills/resume-from-work/references/tailoring.md)。

## 架构概览

Git 采集器整理提交证据 → 可选的本地 SQLite 代码图帮助理解代码结构 → Agent 将已确认的经历对应到一个目标岗位 → 本地渲染器生成简历和独立的核对页。**不依赖外部 MCP，不下载第三方简历主题；不确定的业绩数据由你确认，绝不靠猜测补齐。**

欢迎点 Star、试用虚构示例，并告诉我们哪一步对你找工作最有帮助、哪里还需要改进。

本仓库采用 MIT 许可证；该许可证仅适用于本项目，不适用于 AI Job Search。
