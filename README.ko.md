# Resume from Work

[English](README.md) | [中文](README.zh-CN.md) | [日本語](README.ja.md) | **한국어** | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md)

> **이미 해온 일을 스스로 자신 있게 설명할 수 있고, 지원하는 직무에 맞춘 이력서로 바꿔 드립니다. 이직할 때마다 처음부터 다시 쓸 필요가 없습니다.**

[![GitHub stars](https://img.shields.io/github/stars/JasonLiCSHI/resume-from-work?style=social)](https://github.com/JasonLiCSHI/resume-from-work/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

이력서를 쓰는 것에서 가장 어려운 점은 템플릿이 아닙니다. 어떤 업무를 적어야 할지 떠올리고, 어떤 성과를 실제로 내 것이라고 말할 수 있는지 판단하고, 경험과 채용 요건을 연결하는 일입니다. 이 Skill은 오래된 이력서, 개인 메모, Git, 선택적으로 연결하는 이슈 트래커에 흩어진 경험을 정리합니다. 각 요건이 **근거 있음, 부분 일치, 공백 있음** 중 무엇인지 표시하고, 여러분이 확인한 개인 기여만으로 문서를 작성합니다. 근거가 없는 수치는 만들지 않으며, 팀의 성과를 개인의 성과처럼 보이게 하지 않습니다.

## 세 단계로 사용하기

1. **한 일 정리하기**: 기존 이력서, 메모, 확인된 경험 목록을 사용합니다. 필요하면 Git이나 선택적 이슈를 참고해 "이 부분이 정말 내가 한 일인지", "결과는 어땠는지"를 확인합니다.
2. **채용 요건 파악하기**: 채용 공고, 공개 채용 링크 또는 희망 직무를 제공합니다. 요건을 확인된 경험과 대조하며, 공고가 없으면 추론임을 분명히 표시합니다.
3. **요건에 맞는 이력서 작성하기**: 직무에 맞게 경험을 고르고 순서를 정합니다. 한국어와 영어 초안을 출력하고, 확인이 필요한 항목은 비공개 검토 페이지에 따로 정리합니다.

**얻는 효과: 정리에 드는 수고를 줄이고, 채용 공고와의 적합성을 더 분명하게 보여 줍니다. 복잡한 템플릿 편집기를 하나 더 얻는 것이 목적이 아닙니다.**

[`resume-from-work` Skill 폴더](.github/skills/resume-from-work)를 Agent Skills를 지원하는 클라이언트에 복사하면 가상의 데이터로 바로 체험해 볼 수 있습니다. 비공개 Git과 이슈는 로컬 터미널에서 읽습니다. 이슈 연동은 선택 사항입니다. 토큰이나 이슈가 없어도 기존 이력서, 메모, Git만으로 사용할 수 있습니다. 기본적으로 Markdown과 로컬에서 인쇄할 수 있는 단일 열 HTML을 생성합니다. 자세한 절차는 [수집 가이드](.github/skills/resume-from-work/references/collection.md)를 참고하세요.

## 선택 사항: AI Job Search와 함께 사용하기

선택적 인계 기능은 경험 근거 부록을 로컬에서만 만들고 검토합니다. 이 프로젝트는 데이터를 업로드하지 않으며 AI Job Search 프로필도 수정하지 않습니다. [AI Job Search](https://github.com/ai-job-search-dev/ai-job-search)의 `/setup`은 검토를 마친 `documents/cv/`의 `.tex` 파일을 가져오지만, 개인 후보자 데이터를 Git으로 추적되는 프로필 파일에 기록합니다. 비공개 작업 복사본을 사용하고, 후보자 데이터를 공개 업스트림 저장소나 공개 포크에 push하지 마세요. `/setup` 이후에는 AI Job Search의 기존 `/apply`, `/interview`, `/outcome` 워크플로를 사용할 수 있습니다. 이는 업스트림 명령이며, 이 프로젝트는 채용 검색, 지원 관리, PDF 검증, 면접 자동화를 제공하지 않습니다. AI Job Search와 제휴하거나 보증받은 관계가 아닙니다. 자세한 내용은 [인계 명령 및 개인정보 보호 안내](.github/skills/resume-from-work/references/tailoring.md)를 참고하세요.

## 아키텍처 개요

Git 수집기가 커밋 근거를 정리 → 선택적인 로컬 SQLite 코드 그래프가 코드 구조 이해를 도움 → 에이전트가 확인된 경험을 목표 직무에 연결 → 로컬 렌더러가 이력서와 별도의 검토 페이지를 생성합니다. **외부 MCP에 의존하지 않고, 서드파티 테마를 내려받지 않습니다. 확실하지 않은 성과 데이터는 추측으로 채우지 않고 여러분이 확인합니다.**

Star를 눌러 주시고 가상 예시를 체험해 보세요. 어떤 단계가 구직에 가장 도움이 되었는지, 무엇을 개선하면 좋을지 알려 주시면 감사하겠습니다.

이 저장소는 MIT 라이선스를 따릅니다. 이 라이선스는 이 프로젝트에만 적용되며 AI Job Search에는 적용되지 않습니다.
