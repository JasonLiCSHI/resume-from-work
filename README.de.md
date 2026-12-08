# Resume from Work

[English](README.md) | [中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | **Deutsch**

> **Verwandeln Sie Ihre bisherige Arbeit in einen Lebenslauf, zu dem Sie stehen können, und passen Sie ihn für jede Bewerbung an, ohne von vorn anzufangen.**

[![GitHub stars](https://img.shields.io/github/stars/JasonLiCSHI/resume-from-work?style=social)](https://github.com/JasonLiCSHI/resume-from-work/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Das Schwierigste am Schreiben eines Lebenslaufs ist nicht die Vorlage, sondern sich zu erinnern, was wichtig war, ehrlich zu beurteilen, was man belegen kann, und passende Erfahrungen zur Stelle zu finden. Diese Skill sammelt Erfahrungen, die über alte Lebensläufe, persönliche Notizen, Git und optional Ticket-Systeme verstreut sind. Sie zeigt für jede Anforderung, ob sie **belegt, teilweise abgedeckt oder noch ohne Nachweis** ist, und formuliert nur mit Ihren bestätigten persönlichen Beiträgen. Ungedeckte Zahlen werden nicht erfunden, und Teamergebnisse werden nicht als persönliche Leistungen dargestellt.

## In drei Schritten

1. **Ordnen Sie, was Sie getan haben**: Nutzen Sie Ihren bestehenden Lebenslauf, Notizen oder eine bestätigte Erfahrungsliste. Bei Bedarf prüfen Sie mit Git oder optionalen Tickets, was Ihr Beitrag war und welche Ergebnisse er hatte.
2. **Verstehen Sie die Stelle**: Geben Sie die Stellenausschreibung, einen öffentlichen Link oder einfach die gewünschte Rolle an. Ohne Ausschreibung wird klar gekennzeichnet, dass es sich um Annahmen handelt.
3. **Schreiben Sie eine passendere Version**: Wählen und ordnen Sie die Erfahrungen für diese Rolle und erhalten Sie Entwürfe auf Chinesisch und Englisch. Offene Punkte stehen auf einer separaten, privaten Prüfseite.

**Der Nutzen: weniger Wiederholungsarbeit und eine klarere, ehrlichere Darstellung der Passung, ohne einen weiteren komplizierten Vorlagen-Editor.**

Kopieren Sie den [Ordner `resume-from-work`](.github/skills/resume-from-work) in einen Agent-Skills-kompatiblen Client und probieren Sie ihn mit fiktiven Beispieldaten aus. Private Repositories und Tickets werden lokal im Terminal gelesen; Ticket-Anbindungen sind optional. Ohne Token oder Ticket funktionieren weiterhin Lebenslauf, Notizen und Git. Standardmäßig entstehen Markdown-Dateien und einspaltiges HTML, das lokal gedruckt werden kann. Die vollständigen Schritte finden Sie im [Erfassungsleitfaden](.github/skills/resume-from-work/references/collection.md).

## Optional: Weiter mit AI Job Search

Die optionale Übergabe erstellt und prüft einen Nachweis-Anhang nur lokal. Dieses Projekt lädt keine Daten hoch und ändert keine AI-Job-Search-Profile. Der Befehl `/setup` von [AI Job Search](https://github.com/ai-job-search-dev/ai-job-search) importiert die geprüfte `.tex`-Datei aus `documents/cv/`, schreibt persönliche Bewerberdaten jedoch in Git-verwaltete Profildateien. Verwenden Sie eine private Arbeitskopie und laden Sie keine Bewerberdaten in ein öffentliches Upstream-Repository oder einen öffentlichen Fork hoch. Nach `/setup` können Sie die vorhandenen Befehle `/apply`, `/interview` und `/outcome` von AI Job Search nutzen. Diese stammen aus dem Upstream-Projekt. Dieses Projekt bietet keine Jobsuche, keine Bewerbungsverfolgung, keine PDF-Prüfung und keine Interviewautomatisierung und steht in keiner Verbindung zu AI Job Search und wird nicht von dem Projekt unterstützt. Details finden Sie in den [Schutzmaßnahmen und Befehlen der Übergabe](.github/skills/resume-from-work/references/tailoring.md).

## Architekturüberblick

Git-Sammler → optionaler lokaler SQLite-Codegraph → der Agent ordnet bestätigte Erfahrungen einer Zielstelle zu → der lokale Renderer erzeugt den Lebenslauf und eine separate Prüfseite. **Keine externe MCP-Abhängigkeit und keine Drittanbieter-Designs werden heruntergeladen. Unsichere Leistungsdaten bestätigen Sie selbst; sie werden nie durch Vermutungen ergänzt.**

Geben Sie dem Projekt gern einen Stern, testen Sie das fiktive Beispiel und sagen Sie uns, welcher Schritt Ihnen bei der Jobsuche am meisten hilft und was noch verbessert werden sollte.

Dieses Repository steht unter der MIT-Lizenz. Diese gilt nur für dieses Projekt, nicht für AI Job Search.
