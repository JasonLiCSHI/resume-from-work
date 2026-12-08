import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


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

PUBLIC_UPSTREAM = "github.com/ai-job-search-dev/ai-job-search"
PUBLIC_UPSTREAM_PATH = "/ai-job-search-dev/ai-job-search"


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


def normalize_remote(remote):
    remote = remote.strip()
    scp_match = re.fullmatch(
        r"(?P<user>[^@/]+)@(?P<host>[^/:]+):(?P<path>.+)",
        remote,
        re.IGNORECASE,
    )
    if scp_match:
        if (
            scp_match.group("user").casefold() == "git"
            and scp_match.group("host").casefold() == "github.com"
            and _is_canonical_path(scp_match.group("path"))
        ):
            return PUBLIC_UPSTREAM
        return None

    try:
        parsed = urlsplit(remote)
    except ValueError:
        return None
    scheme = parsed.scheme.casefold()
    if parsed.hostname is None or parsed.hostname.casefold() != "github.com":
        return None
    if "?" in remote or "#" in remote or not _is_canonical_path(parsed.path):
        return None
    if scheme == "https" and parsed.netloc.casefold() == "github.com":
        return PUBLIC_UPSTREAM
    if scheme == "ssh" and parsed.netloc.casefold() == "git@github.com":
        return PUBLIC_UPSTREAM
    return None


def _is_canonical_path(path):
    if not path.startswith("/"):
        path = f"/{path}"
    return path.casefold() in (
        PUBLIC_UPSTREAM_PATH,
        f"{PUBLIC_UPSTREAM_PATH}.git",
    )


def _targets_public_upstream(remote):
    if normalize_remote(remote) == PUBLIC_UPSTREAM:
        return True

    scp_match = re.fullmatch(
        r"(?P<user>[^@/]+)@(?P<host>[^/:]+):(?P<path>.*)",
        remote.strip(),
        re.IGNORECASE,
    )
    if scp_match:
        path = re.split(r"[?#]", scp_match.group("path"), maxsplit=1)[0]
        return (
            scp_match.group("host").casefold() == "github.com"
            and _path_targets_upstream(path)
        )

    try:
        parsed = urlsplit(remote.strip())
    except ValueError:
        return False
    return (
        parsed.hostname is not None
        and parsed.hostname.casefold() == "github.com"
        and _path_targets_upstream(parsed.path)
    )


def _path_targets_upstream(path):
    path = unquote(path).rstrip("/").casefold()
    if not path.startswith("/"):
        path = f"/{path}"
    if path.endswith(".git"):
        path = path[:-4]
    return path == PUBLIC_UPSTREAM_PATH


def effective_push_destination(root):
    branch = git_output(root, "branch", "--show-current")
    if branch:
        destination = git_output(
            root,
            "config",
            "--get",
            f"branch.{branch}.pushRemote",
            allow_missing=True,
        )
        if destination:
            return destination

    destination = git_output(
        root,
        "config",
        "--get",
        "remote.pushDefault",
        allow_missing=True,
    )
    if destination:
        return destination

    if branch:
        destination = git_output(
            root,
            "config",
            "--get",
            f"branch.{branch}.remote",
            allow_missing=True,
        )
        if destination:
            return destination

    return "origin"


def git_output(root, *arguments, allow_missing=False):
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except (OSError, UnicodeError):
        raise ValueError("Git validation could not run.") from None
    if result.returncode:
        if allow_missing and result.returncode == 1:
            return ""
        raise ValueError("Git validation failed.")
    return result.stdout.strip()


def validate_destination(destination, language, private_copy):
    try:
        selected_root = destination.expanduser().resolve(strict=True)
    except OSError:
        raise ValueError("The AI Job Search destination must be an existing Git worktree root.") from None
    if not selected_root.is_dir():
        raise ValueError("The AI Job Search destination must be an existing Git worktree root.")

    worktree_text = git_output(selected_root, "rev-parse", "--show-toplevel")
    try:
        worktree_root = Path(worktree_text).resolve(strict=True)
    except OSError:
        raise ValueError("Git did not return a valid worktree root.") from None
    if selected_root != worktree_root:
        raise ValueError("The AI Job Search destination must resolve to the Git worktree root.")

    cv_directory = worktree_root / "documents" / "cv"
    if not cv_directory.is_dir():
        raise ValueError("The existing documents/cv directory is required.")

    output = cv_directory / f"resume-from-work-{language}.tex"
    resolved_output = output.resolve(strict=False)
    try:
        resolved_output.relative_to(worktree_root)
    except ValueError:
        raise ValueError("The final output must be inside the Git worktree.") from None

    ignored = subprocess.run(
        [
            "git",
            "-C",
            str(worktree_root),
            "check-ignore",
            "--quiet",
            "--",
            f"documents/cv/{output.name}",
        ],
        capture_output=True,
        check=False,
    )
    if ignored.returncode != 0:
        if ignored.returncode == 1:
            raise ValueError("The final output path must be ignored by Git.")
        raise ValueError("Git could not validate the output ignore rule.")

    if private_copy:
        push_destination = effective_push_destination(worktree_root)
        remote_names = git_output(worktree_root, "remote").splitlines()
        if push_destination != "." and push_destination in remote_names:
            push_urls = git_output(
                worktree_root,
                "config",
                "--local",
                "--get-all",
                f"remote.{push_destination}.pushurl",
                allow_missing=True,
            ).splitlines()
            effective_push_urls = git_output(
                worktree_root,
                "remote",
                "get-url",
                "--push",
                "--all",
                push_destination,
            ).splitlines()
            if any(_targets_public_upstream(url) for url in push_urls + effective_push_urls):
                raise ValueError(
                    "Private-copy mode cannot push to the canonical public upstream or an ambiguous variant."
                )

    return output


def write_exclusive(output, content):
    created = False
    try:
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            created = True
            stream.write(content)
    except OSError:
        if created:
            try:
                output.unlink()
            except OSError:
                pass
        raise


def main():
    parser = argparse.ArgumentParser(description="Render confirmed employment achievements as a LaTeX addendum.")
    parser.add_argument("--experience", required=True, type=Path, help="Reusable experience bank JSON")
    parser.add_argument("--target", required=True, type=Path, help="Target role and requirement mapping JSON")
    parser.add_argument("--ai-job-search", required=True, type=Path, help="AI Job Search Git worktree root")
    parser.add_argument("--language", choices=("zh", "en"), default="en")
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Render the addendum to stdout without writing files or requiring export attestations",
    )
    parser.add_argument(
        "--confirm-content-reviewed",
        action="store_true",
        help="Confirm the preview was reviewed and the addendum is approved for writing",
    )
    destination_attestation = parser.add_mutually_exclusive_group()
    destination_attestation.add_argument(
        "--confirm-private-copy",
        action="store_true",
        help="Attest that the selected destination is a private copy",
    )
    destination_attestation.add_argument(
        "--confirm-local-only",
        action="store_true",
        help="Attest that the addendum will remain local and will not be pushed",
    )
    args = parser.parse_args()
    has_destination_attestation = args.confirm_private_copy or args.confirm_local_only
    if args.preview:
        if args.confirm_content_reviewed or has_destination_attestation:
            parser.error("--preview cannot be combined with write-confirmation options.")
    else:
        if not args.confirm_content_reviewed:
            parser.error("normal export requires --confirm-content-reviewed; use --preview to review first.")
        if not has_destination_attestation:
            parser.error("normal export requires exactly one destination attestation.")

    try:
        output = validate_destination(
            args.ai_job_search,
            args.language,
            args.confirm_private_copy and not args.preview,
        )
        bank = read_input(args.experience.expanduser(), "The experience bank")
        target = read_input(args.target.expanduser(), "The target")
        rendered = render_addendum(bank, target, args.language)
        if args.preview:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(rendered)
            return
        write_exclusive(output, rendered)
    except OSError as error:
        parser.exit(1, f"Cannot create addendum: {error.strerror or 'file unavailable'}.\n")
    except ValueError as error:
        parser.exit(1, f"Cannot create addendum: {error}\n")

    if args.confirm_local_only:
        print("Warning: local-only attestation selected; do not push this addendum or repository.", file=sys.stderr)
    print(f"Generated addendum for review: {output.name}")


if __name__ == "__main__":
    main()
