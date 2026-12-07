"""Validate an agent skill directory.

Checks a skill for the things that keep it from loading or being
found: missing SKILL.md, broken frontmatter, a description too long
to be a good trigger, a bad name, a SKILL.md too long to load
cheaply, a missing README, and scripts referenced in SKILL.md that
do not exist. Each finding carries a rule id (SC001-SC007), a
severity, and a line.

Exit codes: 0 = clean, 2 = findings, 1 = usage error.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

MAX_DESCRIPTION_CHARS = 1024
MAX_SKILL_LINES = 500

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SCRIPT_REF_RE = re.compile(r"scripts/([A-Za-z0-9_./-]+\.py)")


def read_frontmatter(text: str) -> dict | None:
    """Parse the YAML frontmatter of SKILL.md; None when it is missing."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def lint_skill(skill_dir: pathlib.Path) -> list[dict]:
    findings: list[dict] = []
    skill_md = skill_dir / "SKILL.md"

    if not (skill_dir / "README.md").is_file():
        findings.append(
            {
                "id": "SC006",
                "severity": "warn",
                "line": 1,
                "message": "No README.md: add install steps and script usage.",
            }
        )

    if not skill_md.is_file():
        findings.append(
            {
                "id": "SC001",
                "severity": "error",
                "line": 1,
                "message": "No SKILL.md: the skill cannot load without one.",
            }
        )
        return findings

    text = skill_md.read_text(errors="ignore")
    lines = text.splitlines()

    fields = read_frontmatter(text)
    name = ""
    description = ""
    if fields is None:
        findings.append(
            {
                "id": "SC002",
                "severity": "error",
                "line": 1,
                "message": "SKILL.md has no YAML frontmatter: add name and description.",
            }
        )
    else:
        name = fields.get("name", "")
        description = fields.get("description", "")
        if not name or not description:
            missing = "name" if not name else "description"
            findings.append(
                {
                    "id": "SC002",
                    "severity": "error",
                    "line": 1,
                    "message": f"Frontmatter has no {missing}: the agent cannot tell when to load this skill.",
                }
            )

        if len(description) > MAX_DESCRIPTION_CHARS:
            findings.append(
                {
                    "id": "SC003",
                    "severity": "warn",
                    "line": 1,
                    "message": f"Description is {len(description)} chars (over {MAX_DESCRIPTION_CHARS}): a trigger should be short.",
                }
            )

        if name and not NAME_RE.match(name):
            findings.append(
                {
                    "id": "SC004",
                    "severity": "warn",
                    "line": 1,
                    "message": "Name is not lowercase letters, digits and hyphens.",
                }
            )

    if len(lines) > MAX_SKILL_LINES:
        findings.append(
            {
                "id": "SC005",
                "severity": "warn",
                "line": MAX_SKILL_LINES + 1,
                "message": f"SKILL.md is {len(lines)} lines (over {MAX_SKILL_LINES}): trim it so it loads cheaply.",
            }
        )

    seen: set[str] = set()
    for number, line in enumerate(lines, start=1):
        for ref in SCRIPT_REF_RE.findall(line):
            if ref in seen:
                continue
            seen.add(ref)
            if not (skill_dir / "scripts" / ref).is_file():
                findings.append(
                    {
                        "id": "SC007",
                        "severity": "warn",
                        "line": number,
                        "message": f"Referenced script is missing: scripts/{ref}.",
                    }
                )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="skill-lint",
        description="Validate an agent skill directory.",
    )
    parser.add_argument("skill_dir", help="path to the skill directory")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    path = pathlib.Path(args.skill_dir)
    if not path.is_dir():
        print(f"skill-lint: not a directory: {args.skill_dir}", file=sys.stderr)
        return 1
    findings = lint_skill(path)

    if args.format == "json":
        print(json.dumps(findings, indent=2))
    else:
        for finding in findings:
            print(f"{finding['id']} [{finding['severity']}] line {finding['line']}: {finding['message']}")
        if findings:
            errors = sum(1 for f in findings if f["severity"] == "error")
            print(f"{len(findings)} finding(s), {errors} error(s)")
        else:
            print("Skill is clean.")
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
