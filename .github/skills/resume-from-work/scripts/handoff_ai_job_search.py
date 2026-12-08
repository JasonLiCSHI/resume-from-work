import argparse
import sys
from pathlib import Path


SCRIPT_DIRECTORY = Path(__file__).resolve().parent
if str(SCRIPT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIRECTORY))

from render_resume import (  # noqa: E402
    confirmed_achievements,
    localized,
    match_requirements,
    optional_text,
    read_input,
    records,
)


SECTION_HEADINGS = {
    "zh": "工作经历",
    "en": "Professional Experience",
}

TEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "%": r"\%",
    "_": r"\_",
    "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}",
}


def escape_tex(value):
    return "".join(TEX_ESCAPES.get(character, character) for character in value)


def render_addendum(bank, target, language):
    if language not in SECTION_HEADINGS:
        raise ValueError("language must be zh or en.")

    job_kinds = {}
    for index, (job_label, job) in enumerate(records(bank.get("jobs"), "experience.jobs")):
        kind = job.get("kind")
        if "kind" in job and kind not in ("employment", "project"):
            raise ValueError(f"{job_label}.kind must be employment or project.")
        job_kinds[index] = kind

    role = localized(target.get("role"), language, "target.role")
    confirmed = confirmed_achievements(bank)
    selected, _ = match_requirements(target, confirmed, {language: role})

    grouped = {}
    for index, job_label, job, achievement_label, achievement in selected.values():
        if job_kinds.get(index) != "employment":
            continue
        if index not in grouped:
            title = localized(job.get("title"), language, f"{job_label}.title")
            organization = optional_text(job, "organization", job_label)
            period = optional_text(job, "period", job_label)
            heading = title
            if organization:
                heading += f" -- {organization}"
            if period:
                heading += f" ({period})"
            grouped[index] = (heading, [])
        grouped[index][1].append(
            localized(achievement.get("bullet"), language, f"{achievement_label}.bullet")
        )

    if not grouped:
        raise ValueError("No supported, confirmed employment achievements are eligible for this addendum.")

    lines = [rf"\section*{{{SECTION_HEADINGS[language]}}}"]
    for _, (heading, bullets) in sorted(grouped.items()):
        lines.extend(
            (
                "",
                rf"\subsection*{{{escape_tex(heading)}}}",
                r"\begin{itemize}",
                *(f"  \\item {escape_tex(bullet)}" for bullet in bullets),
                r"\end{itemize}",
            )
        )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Render confirmed employment achievements as a LaTeX addendum.")
    parser.add_argument("--experience", required=True, type=Path, help="Reusable experience bank JSON")
    parser.add_argument("--target", required=True, type=Path, help="Target role and requirement mapping JSON")
    parser.add_argument("--language", choices=("zh", "en"), default="en")
    args = parser.parse_args()
    try:
        bank = read_input(args.experience.expanduser(), "The experience bank")
        target = read_input(args.target.expanduser(), "The target")
        print(render_addendum(bank, target, args.language), end="")
    except OSError as error:
        parser.exit(1, f"Cannot read input: {error.strerror or 'file unavailable'}.\n")
    except ValueError as error:
        parser.exit(1, f"Cannot render addendum: {error}\n")


if __name__ == "__main__":
    main()
