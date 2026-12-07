---
name: skill-creator
description: "Scaffold and validate agent skills so anyone can make a skill that actually triggers. Scaffolds a new skill from a name and description, and lints an existing one for the things that keep it from loading: missing frontmatter, a description that does not say when to use it, a name that breaks the pattern, a SKILL.md too long to load cheaply, and scripts referenced but missing. The description is the trigger, and repeatable steps belong in scripts, not prose. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use before writing a new skill from scratch, or when a skill never triggers."
---

# Skill creator

Most skills fail in one of two ways: nobody can find them, or the
agent never loads them. This skill fixes both. It scaffolds a new
skill with the shape that works, and lints an existing one for the
defects that keep it from triggering.

## When to use it

- Before writing a new skill from scratch.
- When a skill never triggers, or triggers on the wrong tasks.
- When a skill folder has grown messy and you want to know what is
  broken.
- Before publishing a skill, so the first user does not hit a
  missing file.

## How it works

### 1. Name the job in one sentence

One job, one sentence: "turn notes into a quiz", "lint a plan
before building", "find the code your tests never touch". If the
job needs two sentences, it is two skills -- scaffold twice.

### 2. Scaffold

```bash
python scripts/skill_scaffold.py my-skill "Turn rough notes into a checklist"
```

This writes `SKILL.md` (frontmatter name+description, plus When
to use / How it works / Rules / Scripts), a runnable `scripts/`
skeleton, a `tests/` placeholder, `README.md`, `LICENSE`,
`.gitignore`, and `pyproject.toml`. It refuses when the target
directory already exists unless you pass `--force`.

### 3. Write the description as the trigger

The description is not a summary. It is the text the agent reads
to decide when to load the skill. Write what the skill does **and**
when to use it, in one or two sentences. Keep it under 1024
characters -- a trigger should be short enough to match, not long
enough to describe everything.

Good: "Challenge a plan before anyone builds from it. Lint the plan
for missing success criteria, vague wording, no verification step,
no rollback. Use when someone says 'build this' and there is no
plan yet."

Bad: "A skill about plans." The agent cannot tell when that loads.

### 4. Put repeatable steps in scripts, not prose

Anything the skill does the same way every time -- linting, counting,
checking, generating -- belongs in a script under `scripts/`. Prose
drifts between runs; a script runs the same way every time, and it
can be tested. SKILL.md should say when to run the script and how
to read its output, not re-implement the script in words.

### 5. Lint

```bash
python scripts/skill_lint.py my-skill
```

The linter checks seven rules:

| Rule | What it catches | Severity |
| --- | --- | --- |
| SC001 | No SKILL.md | error |
| SC002 | Frontmatter missing name or description | error |
| SC003 | Description longer than 1024 chars | warn |
| SC004 | Name is not lowercase letters, digits and hyphens | warn |
| SC005 | SKILL.md over 500 lines | warn |
| SC006 | No README.md | warn |
| SC007 | A scripts/ file referenced in SKILL.md but missing | warn |

Exit codes: `0` clean, `2` findings, `1` usage error.
`--format json` prints the findings as JSON.

### 6. Test on a real task

A skill that lints clean but never helps on a real task is still a
bad skill. Use it once on the job it was made for. If the agent
does not reach for it, the description is wrong -- rewrite the
description, not the whole skill. If it loads but the result is
wrong, the instructions are wrong -- add a rule or a script, and
lint again.

## Rules

- A skill is one job. If it needs two sentences to explain, it is
  two skills.
- The description decides when the skill loads. Write the trigger,
  not the summary.
- Scripts beat prose for anything repeatable. If you find yourself
  writing the same steps in words twice, write a script.
- Keep SKILL.md under 500 lines. Long skills load slowly and get
  skimmed, not followed.
- Never publish a skill that does not lint clean. SC001 and SC002
  are errors for a reason: without SKILL.md and its frontmatter,
  the skill does not exist to the agent.
- Never reference a script in SKILL.md that is not in the folder.
  The linter catches it (SC007); the user would catch it later,
  angrier.

## Scripts

- `scripts/skill_scaffold.py` -- scaffold a new skill directory
  from a name and description, `--dest`, `--force`, exit
  `0`/`1`/`2`.
- `scripts/skill_lint.py` -- validate a skill directory, rules
  SC001-SC007, `--format json`, exit `0`/`2`/`1`.

Runs on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus two standalone scripts, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/skill-creator/`
- **Codex:** copy it to `~/.codex/skills/skill-creator/`
- **Gemini CLI:** copy it to `~/.gemini/skills/skill-creator/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the scripts in a terminal.
