"""Scaffold a new agent skill directory from a name and description.

Writes SKILL.md (YAML frontmatter name+description, plus the
standard sections), a runnable scripts/ skeleton, a tests/
placeholder, README.md, LICENSE, .gitignore and pyproject.toml.

Exit codes: 0 = created, 1 = usage error (bad name, target exists
without --force), 2 = write failure.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

LICENSE_TEXT = """MIT License

Copyright (c) 2026 Gamttae

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

GITIGNORE_TEXT = """__pycache__/
*.pyc
.pytest_cache/
.venv/
"""

SKILL_TEMPLATE = """---
name: {name}
description: {description}
---

# {title}

TODO: one paragraph on what this skill does and who it is for.

## When to use it

- TODO: the situation that triggers this skill.
- TODO: a second situation, or delete this line.

## How it works

### 1. TODO: first step

Describe the first step here.

### 2. TODO: second step

Describe the next step here.

## Rules

- A skill is one job. If it needs two sentences to explain, it is
  two skills.
- The description is the trigger: it decides when the agent loads
  this skill. Write what it does and when to use it, not what it is.
- Put repeatable steps in scripts, not prose. Prose drifts; a script
  runs the same way every time.
- Keep SKILL.md under 500 lines. Long skills load slowly and get
  skimmed, not followed.

## Scripts

- `scripts/{slug}.py` -- TODO: describe what this script does.

Runs on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus standalone scripts, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/{name}/`
- **Codex:** copy it to `~/.codex/skills/{name}/`
- **Gemini CLI:** copy it to `~/.gemini/skills/{name}/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the scripts in a terminal.
"""

README_TEMPLATE = """# agent-skill-{name}

{description}

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-{name}.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/{name}` |
| Codex | `~/.codex/skills/{name}` |
| Gemini CLI | `~/.gemini/skills/{name}` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tools.

## Use the script directly

No Claude needed — the script is plain Python 3.9+, zero dependencies.

```bash
python scripts/{slug}.py --version
```

## Development

```bash
python -m pytest          # 1 test
```

## License

MIT
"""

PYPROJECT_TEMPLATE = """[build-system]
requires = ["setuptools>=61"]
build-backend = "setuptools.build_meta"

[project]
name = "agent-skill-{name}"
version = "0.1.0"
description = {description_json}
readme = "README.md"
license = {{ text = "MIT" }}
requires-python = ">=3.9"

[project.optional-dependencies]
dev = ["pytest"]

[tool.setuptools]
packages = []
"""

SCRIPT_TEMPLATE = '''"""{name}: {description}

TODO: describe what this tool does.
"""

from __future__ import annotations

import argparse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog={name_repr}, description={description_repr})
    parser.add_argument("--version", action="store_true", help="print version and exit")
    args = parser.parse_args(argv)
    if args.version:
        print({version_repr})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

TEST_TEMPLATE = '''"""Tests for {name}."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from {slug} import main  # noqa: E402


def test_version_exits_zero(capsys):
    assert main(["--version"]) == 0
    assert "{name} 0.1.0" in capsys.readouterr().out
'''


def slug_of(name: str) -> str:
    return name.replace("-", "_")


def scaffold(name: str, description: str, dest: pathlib.Path) -> pathlib.Path:
    """Create the skill directory; raises FileExistsError when it exists."""
    target = dest / name
    if target.exists():
        raise FileExistsError(f"already exists: {target}")
    slug = slug_of(name)
    title = name.replace("-", " ").title()
    target.mkdir(parents=True)
    (target / "scripts").mkdir()
    (target / "tests").mkdir()
    (target / "SKILL.md").write_text(
        SKILL_TEMPLATE.format(
            name=name, description=description, title=title, slug=slug
        )
    )
    (target / "README.md").write_text(
        README_TEMPLATE.format(name=name, description=description, slug=slug)
    )
    (target / "LICENSE").write_text(LICENSE_TEXT)
    (target / ".gitignore").write_text(GITIGNORE_TEXT)
    (target / "pyproject.toml").write_text(
        PYPROJECT_TEMPLATE.format(
            name=name, description_json=json.dumps(description)
        )
    )
    (target / "scripts" / f"{slug}.py").write_text(
        SCRIPT_TEMPLATE.format(
            name=name,
            description=description,
            name_repr=repr(name),
            description_repr=repr(description),
            version_repr=repr(f"{name} 0.1.0"),
        )
    )
    (target / "tests" / f"test_{slug}.py").write_text(
        TEST_TEMPLATE.format(name=name, slug=slug)
    )
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="skill-scaffold",
        description="Scaffold a new agent skill directory.",
    )
    parser.add_argument("name", help="skill name, lowercase letters/digits/hyphens")
    parser.add_argument("description", help="one-sentence description, the trigger")
    parser.add_argument("--dest", default=".", help="parent directory (default: .)")
    parser.add_argument("--force", action="store_true", help="replace an existing directory")
    args = parser.parse_args(argv)

    if not NAME_RE.match(args.name):
        print(
            "skill-scaffold: name must be lowercase letters, digits and hyphens",
            file=sys.stderr,
        )
        return 1
    dest = pathlib.Path(args.dest)
    if not dest.is_dir():
        print(f"skill-scaffold: not a directory: {args.dest}", file=sys.stderr)
        return 1
    target = dest / args.name
    if target.exists():
        if not args.force:
            print(
                f"skill-scaffold: already exists: {target} (use --force to replace)",
                file=sys.stderr,
            )
            return 1
        import shutil

        shutil.rmtree(target)
    try:
        scaffold(args.name, args.description, dest)
    except OSError as exc:
        print(f"skill-scaffold: {exc}", file=sys.stderr)
        return 2
    print(f"created {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
