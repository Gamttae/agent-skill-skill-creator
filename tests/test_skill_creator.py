"""Tests for skill-creator: scaffold output and every lint rule."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import pytest  # noqa: E402

from skill_lint import lint_skill  # noqa: E402
from skill_scaffold import main as scaffold_main  # noqa: E402
from skill_scaffold import scaffold  # noqa: E402
from skill_lint import main as lint_main  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DESCRIPTION = "Turn rough notes into a checklist"
LONG_DESCRIPTION = "x" * 1025


def make_skill(tmp_path, name="my-skill", description=DESCRIPTION, body="", readme=True):
    skill = tmp_path / name
    skill.mkdir(parents=True, exist_ok=True)
    (skill / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n\n# {name}\n\n{body}\n"
    )
    if readme:
        (skill / "README.md").write_text(f"# {name}\n")
    return skill


def ids(findings):
    return sorted(f["id"] for f in findings)


# --- scaffold ---


def test_scaffold_creates_all_files(tmp_path):
    target = scaffold("my-skill", DESCRIPTION, tmp_path)
    expected = [
        "SKILL.md",
        "README.md",
        "LICENSE",
        ".gitignore",
        "pyproject.toml",
        "scripts/my_skill.py",
        "tests/test_my_skill.py",
    ]
    for rel in expected:
        assert (target / rel).is_file(), rel


def test_scaffold_frontmatter_has_name_and_description(tmp_path):
    target = scaffold("my-skill", DESCRIPTION, tmp_path)
    text = (target / "SKILL.md").read_text()
    assert text.startswith("---\nname: my-skill\n")
    assert f"description: {DESCRIPTION}" in text


def test_scaffold_skill_has_standard_sections(tmp_path):
    target = scaffold("my-skill", DESCRIPTION, tmp_path)
    text = (target / "SKILL.md").read_text()
    for section in ("## When to use it", "## How it works", "## Rules", "## Scripts"):
        assert section in text
    assert "~/.claude/skills/my-skill" in text
    assert "~/.codex/skills/my-skill" in text
    assert "~/.gemini/skills/my-skill" in text


def test_scaffold_readme_and_pyproject_use_name(tmp_path):
    target = scaffold("my-skill", DESCRIPTION, tmp_path)
    assert "# agent-skill-my-skill" in (target / "README.md").read_text()
    pyproject = (target / "pyproject.toml").read_text()
    assert 'name = "agent-skill-my-skill"' in pyproject
    assert 'version = "0.1.0"' in pyproject
    assert "Copyright (c) 2026 Gamttae" in (target / "LICENSE").read_text()


def test_scaffold_refuses_existing_directory(tmp_path):
    scaffold("my-skill", DESCRIPTION, tmp_path)
    with pytest.raises(FileExistsError):
        scaffold("my-skill", DESCRIPTION, tmp_path)


def test_cli_scaffold_refuses_existing_without_force(tmp_path, capsys):
    scaffold("my-skill", DESCRIPTION, tmp_path)
    code = scaffold_main(["my-skill", DESCRIPTION, "--dest", str(tmp_path)])
    assert code == 1
    assert "already exists" in capsys.readouterr().err


def test_cli_scaffold_force_replaces(tmp_path):
    scaffold("my-skill", DESCRIPTION, tmp_path)
    (tmp_path / "my-skill" / "stale.txt").write_text("stale")
    code = scaffold_main(["my-skill", DESCRIPTION, "--dest", str(tmp_path), "--force"])
    assert code == 0
    assert not (tmp_path / "my-skill" / "stale.txt").exists()


def test_cli_scaffold_rejects_bad_name(tmp_path):
    assert scaffold_main(["Bad_Name", DESCRIPTION, "--dest", str(tmp_path)]) == 1
    assert scaffold_main(["UPPER", DESCRIPTION, "--dest", str(tmp_path)]) == 1


def test_cli_scaffold_exits_zero(tmp_path):
    code = scaffold_main(["my-skill", DESCRIPTION, "--dest", str(tmp_path)])
    assert code == 0
    assert (tmp_path / "my-skill" / "SKILL.md").is_file()


def test_scaffolded_skill_lints_clean(tmp_path):
    target = scaffold("my-skill", DESCRIPTION, tmp_path)
    assert lint_skill(target) == []


def test_scaffolded_script_runs(tmp_path):
    target = scaffold("my-skill", DESCRIPTION, tmp_path)
    result = subprocess.run(
        [sys.executable, str(target / "scripts" / "my_skill.py"), "--version"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "my-skill 0.1.0" in result.stdout


# --- lint rules ---


def test_sc001_missing_skill_md(tmp_path):
    skill = tmp_path / "empty"
    skill.mkdir()
    (skill / "README.md").write_text("# x\n")
    findings = lint_skill(skill)
    assert ids(findings) == ["SC001"]
    assert findings[0]["severity"] == "error"


def test_sc002_missing_name(tmp_path):
    skill = make_skill(tmp_path, name="my-skill")
    text = (skill / "SKILL.md").read_text()
    (skill / "SKILL.md").write_text(text.replace("name: my-skill\n", ""))
    findings = lint_skill(skill)
    assert "SC002" in ids(findings)
    assert [f for f in findings if f["id"] == "SC002"][0]["severity"] == "error"


def test_sc002_missing_description(tmp_path):
    skill = make_skill(tmp_path)
    text = (skill / "SKILL.md").read_text()
    (skill / "SKILL.md").write_text(text.replace(f"description: {DESCRIPTION}\n", ""))
    assert "SC002" in ids(lint_skill(skill))


def test_sc002_no_frontmatter(tmp_path):
    skill = tmp_path / "plain"
    skill.mkdir()
    (skill / "SKILL.md").write_text("# No frontmatter\n")
    (skill / "README.md").write_text("# x\n")
    assert "SC002" in ids(lint_skill(skill))


def test_sc003_long_description(tmp_path):
    skill = make_skill(tmp_path, description=LONG_DESCRIPTION)
    findings = lint_skill(skill)
    assert "SC003" in ids(findings)
    assert "1025" in [f for f in findings if f["id"] == "SC003"][0]["message"]


def test_sc003_exactly_1024_chars_is_clean(tmp_path):
    skill = make_skill(tmp_path, description="x" * 1024)
    assert "SC003" not in ids(lint_skill(skill))


def test_sc004_bad_name(tmp_path):
    skill = make_skill(tmp_path, name="My_Skill")
    assert "SC004" in ids(lint_skill(skill))


def test_sc004_good_name_is_clean(tmp_path):
    assert "SC004" not in ids(lint_skill(make_skill(tmp_path)))


def test_sc005_over_500_lines(tmp_path):
    body = "\n".join(f"line {i}" for i in range(600))
    skill = make_skill(tmp_path, body=body)
    findings = lint_skill(skill)
    assert "SC005" in ids(findings)
    assert [f for f in findings if f["id"] == "SC005"][0]["line"] == 501


def test_sc006_missing_readme(tmp_path):
    skill = make_skill(tmp_path, readme=False)
    assert "SC006" in ids(lint_skill(skill))


def test_sc007_missing_referenced_script(tmp_path):
    skill = make_skill(tmp_path, body="Run `scripts/do_thing.py` to start.\n")
    findings = lint_skill(skill)
    sc007 = [f for f in findings if f["id"] == "SC007"]
    assert len(sc007) == 1
    assert "scripts/do_thing.py" in sc007[0]["message"]


def test_sc007_present_script_is_clean(tmp_path):
    skill = make_skill(tmp_path, body="Run `scripts/do_thing.py` to start.\n")
    (skill / "scripts").mkdir()
    (skill / "scripts" / "do_thing.py").write_text("print('hi')\n")
    assert "SC007" not in ids(lint_skill(skill))


def test_sc007_duplicate_reference_reported_once(tmp_path):
    skill = make_skill(
        tmp_path,
        body="Run `scripts/do_thing.py`.\n\nAgain: `scripts/do_thing.py`.\n",
    )
    findings = lint_skill(skill)
    assert len([f for f in findings if f["id"] == "SC007"]) == 1


def test_clean_skill_has_no_findings(tmp_path):
    assert lint_skill(make_skill(tmp_path)) == []


# --- lint CLI ---


def test_cli_lint_clean_exits_zero(tmp_path, capsys):
    skill = make_skill(tmp_path)
    assert lint_main([str(skill)]) == 0
    assert "Skill is clean." in capsys.readouterr().out


def test_cli_lint_findings_exit_two(tmp_path):
    skill = tmp_path / "empty"
    skill.mkdir()
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "skill_lint.py"), str(skill)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "SC001" in result.stdout


def test_cli_lint_json_output(tmp_path):
    skill = make_skill(tmp_path, readme=False)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "skill_lint.py"), str(skill), "--format", "json"],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert any(f["id"] == "SC006" for f in data)


def test_cli_lint_missing_dir_exits_one(tmp_path):
    assert lint_main([str(tmp_path / "nope")]) == 1


def test_self_lint_is_clean():
    assert lint_skill(PROJECT_ROOT) == []
