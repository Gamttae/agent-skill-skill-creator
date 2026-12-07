# agent-skill-skill-creator

A portable agent skill for scaffolding and validating new agent
skills, so anyone can make a skill that actually triggers. It
scaffolds a new skill from a name and description, and lints an
existing one for the things that keep it from loading: missing
frontmatter, a description that does not say when to use it, a name
that breaks the pattern, a SKILL.md too long to load cheaply, and
scripts referenced but missing. It works in Claude Code, Codex, and
Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted
playbook.

Most skills fail in one of two ways: nobody can find them, or the
agent never loads them. The description is the trigger, and
repeatable steps belong in scripts, not prose.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-skill-creator.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/skill-creator` |
| Codex | `~/.codex/skills/skill-creator` |
| Gemini CLI | `~/.gemini/skills/skill-creator` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tools.

## Use the scripts directly

No Claude needed — the scripts are plain Python 3.9+, zero dependencies.

```bash
python scripts/skill_scaffold.py my-skill "Turn rough notes into a checklist"
python scripts/skill_lint.py my-skill
python scripts/skill_lint.py my-skill --format json
```

`scaffold` writes `SKILL.md`, a runnable `scripts/` skeleton, a
`tests/` placeholder, `README.md`, `LICENSE`, `.gitignore`, and
`pyproject.toml`. It refuses when the target exists unless you pass
`--force`. Exit codes: `0` created, `1` usage error, `2` write
failure.

`lint` checks seven rules (SC001–SC007): missing SKILL.md, broken
frontmatter, description over 1024 chars, bad name, SKILL.md over
500 lines, missing README, referenced scripts that do not exist.
Exit codes: `0` clean, `2` findings, `1` usage error.

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 30 tests
```

## License

MIT
