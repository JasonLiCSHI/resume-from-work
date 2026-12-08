import argparse
import json
import re
from html import escape
from pathlib import Path


LABELS = {
    "zh": ("zh-CN", "工作与项目经历", "教育经历", "目标岗位", "[姓名]", "[联系方式]"),
    "en": ("en", "Experience", "Education", "Target role", "[Name]", "[Contact details]"),
}

PRINT_CSS = """
body { margin: 0 auto; max-width: 48rem; padding: 1.5rem; color: #111;
       font: 1rem/1.5 system-ui, "Microsoft YaHei", "PingFang SC", sans-serif; }
h1, h2, h3 { line-height: 1.2; margin: 1rem 0 .3rem; }
p, ul { margin: .3rem 0 .6rem; }
li { margin: .2rem 0; }
@page { margin: 16mm; }
@media print {
  body { max-width: none; margin: 0; padding: 0; font-size: 10.5pt; }
  h1, h2, h3 { break-after: avoid; }
  p, li { orphans: 2; widows: 2; }
}
"""


def text(value, field):
    if isinstance(value, str) and value.strip() and not re.search(r"[\x00-\x08\x0e-\x1f\ud800-\udfff]", value):
        return " ".join(value.split())
    raise ValueError(f"{field} must be nonempty text.")


def optional_text(data, key, context):
    return text(data[key], f"{context}.{key}") if key in data else ""


def localized(value, language, field):
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object with language keys.")
    return text(value.get(language), f"{field}.{language}")


def sequence(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a list.")
    return value


def records(value, field):
    for index, entry in enumerate(sequence(value, field)):
        label = f"{field}[{index}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{label} must be an object.")
        yield label, entry


def read_input(path, label):
    try:
        result = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{label} has invalid JSON at line {error.lineno}, column {error.colno}.") from None
    except UnicodeDecodeError:
        raise ValueError(f"{label} must be encoded in UTF-8.") from None
    if not isinstance(result, dict):
        raise ValueError(f"{label} must be a JSON object.")
    return result


def confirmed_achievements(bank):
    confirmed = {}
    seen = set()
    for index, (job_label, job) in enumerate(records(bank.get("jobs"), "experience.jobs")):
        for label, achievement in records(job.get("achievements"), f"{job_label}.achievements"):
            identifier = text(achievement.get("id"), f"{label}.id")
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", identifier) or identifier in seen:
                raise ValueError(f"{label}.id must be a unique identifier (letters, numbers, - or _).")
            seen.add(identifier)
            status = achievement.get("status")
            if status not in ("confirmed", "pending"):
                raise ValueError(f"{label}.status must be confirmed or pending.")
            if status == "confirmed":
                confirmed[identifier] = (index, job_label, job, label, achievement)
    return confirmed


def match_requirements(target, confirmed, roles):
    source = target.get("source")
    if source not in ("jd", "role"):
        raise ValueError("target.source must be jd (job description) or role (inferred).")
    selected = {}
    language = next(iter(roles))
    review = [
        "# Private resume review — do not submit",
        "",
        f"Target: {' / '.join(md(role) for role in roles.values())}",
        "",
        "Source: job description." if source == "jd" else "Source: inferred from the role, not employer requirements.",
        "",
        "Only supported rows select achievements for the resume. Partial and gap rows are for follow-up.",
        "",
    ]
    for label, row in records(target.get("requirements"), "target.requirements"):
        requirement = text(row.get("requirement"), f"{label}.requirement")
        status = row.get("status")
        if status not in ("supported", "partial", "gap"):
            raise ValueError(f"{label}.status must be supported, partial or gap.")
        ids = sequence(row.get("ids"), f"{label}.ids")
        if (status == "gap" and ids) or (status != "gap" and not ids):
            raise ValueError(f"{label}.ids must be empty for a gap and nonempty otherwise.")
        review.append(f"- **{status}** — {md(requirement)}")
        for identifier in ids:
            if not isinstance(identifier, str) or identifier not in confirmed:
                raise ValueError(f"{label} references an achievement that is not confirmed in the experience bank.")
            _, _, _, achievement_label, achievement = confirmed[identifier]
            bullet = localized(achievement.get("bullet"), language, f"{achievement_label}.bullet")
            evidence = optional_text(achievement, "evidence", achievement_label)
            review.append(f"  - **{md(identifier)}**: {md(bullet)}" + (f" — {md(evidence)}" if evidence else ""))
            if status == "supported":
                selected[identifier] = confirmed[identifier]
    if not selected:
        review.extend(("", "No resume was generated: no supported requirements selected an achievement."))
    return selected, "\n".join(review) + "\n"


def md(value):
    return re.sub(r"([\\`*_\[\]|])", r"\\\1", escape(value, quote=False))


def render(bank, role, selected, language):
    locale, experience, education, target, default_name, default_contact = LABELS[language]
    name = optional_text(bank, "name", "experience") or default_name
    contact = optional_text(bank, "contact", "experience") or default_contact
    role_line = f"{target}: {role}"
    markdown = [f"# {md(name)}", "", md(contact), "", md(role_line), "", f"## {experience}"]
    body = [f"<h1>{escape(name)}</h1>", f"<p>{escape(contact)}</p>", f"<p>{escape(role_line)}</p>",
            f"<h2>{experience}</h2>"]
    groups = {}
    for index, job_label, job, label, achievement in selected.values():
        if index not in groups:
            heading = " · ".join(filter(None, (
                localized(job.get("title"), language, f"{job_label}.title"),
                optional_text(job, "organization", job_label),
                optional_text(job, "period", job_label),
            )))
            groups[index] = (heading, [])
        groups[index][1].append(localized(achievement.get("bullet"), language, f"{label}.bullet"))

    for _, (heading, bullets) in sorted(groups.items()):
        markdown.extend(("", f"### {md(heading)}", "", *(f"- {md(bullet)}" for bullet in bullets)))
        body.extend((f"<h3>{escape(heading)}</h3>", "<ul>", *(f"<li>{escape(bullet)}</li>" for bullet in bullets), "</ul>"))

    entries = [localized(item, language, f"experience.education[{index}]")
               for index, item in enumerate(sequence(bank.get("education", []), "experience.education"))]
    if entries:
        markdown.extend(("", f"## {education}", "", *(f"- {md(entry)}" for entry in entries)))
        body.extend((f"<h2>{education}</h2>", "<ul>", *(f"<li>{escape(entry)}</li>" for entry in entries), "</ul>"))

    html = [
        "<!doctype html>", f'<html lang="{locale}">', "<head>", '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{escape(name)} · {escape(role)}</title>", f"<style>{PRINT_CSS}</style>",
        "</head>", "<body>", "<main>", *body, "</main>", "</body>", "</html>",
    ]
    return "\n".join(markdown) + "\n", "\n".join(html) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Render a tailored resume and separate private review without a network.")
    parser.add_argument("--experience", required=True, type=Path, help="Reusable experience bank JSON")
    parser.add_argument("--target", required=True, type=Path, help="Target role and requirement mapping JSON")
    parser.add_argument("--output-dir", required=True, type=Path, help="New directory under an existing private directory")
    parser.add_argument("--language", choices=("both", "zh", "en"), default="both")
    args = parser.parse_args()
    languages = ("zh", "en") if args.language == "both" else (args.language,)
    try:
        bank = read_input(args.experience.expanduser(), "The experience bank")
        target = read_input(args.target.expanduser(), "The target")
        roles = {language: localized(target.get("role"), language, "target.role") for language in languages}
        selected, review = match_requirements(target, confirmed_achievements(bank), roles)
        outputs = {"resume-review.md": review}
        if selected:
            for language, role in roles.items():
                markdown, html = render(bank, role, selected, language)
                outputs[f"resume-{language}.md"] = markdown
                outputs[f"resume-{language}.html"] = html
        directory = args.output_dir.expanduser()
        directory.mkdir(mode=0o700)
        for name, content in outputs.items():
            with (directory / name).open("x", encoding="utf-8") as file:
                file.write(content)
    except FileExistsError:
        parser.exit(1, "Export refused to overwrite existing output. Choose a new output directory.\n")
    except OSError as error:
        parser.exit(1, f"Cannot read input or write the private output: {error.strerror or 'file unavailable'}.\n")
    except ValueError as error:
        parser.exit(1, f"Cannot render resume: {error}\n")
    if selected:
        print(f"Saved {len(languages)} language draft(s) in Markdown and HTML, plus a private review.")
    else:
        print("No resume was generated: no supported requirements. Saved only the private review.")


if __name__ == "__main__":
    main()
