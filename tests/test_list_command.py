"""Tests for 'asma list' command."""
from datetime import datetime
from pathlib import Path

from click.testing import CliRunner

from asma.cli.main import cli
from asma.models.lock import LockEntry, Lockfile
from asma.models.skill import SkillScope


class TestListCommand:
    """Test 'asma list' command."""

    def test_list_with_no_skill_directories(self, monkeypatch):
        """Show empty message when no supported directories exist."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            monkeypatch.setattr("asma.core.installed_skills.Path.home", lambda: Path.cwd())
            result = runner.invoke(cli, ["list"])

            assert result.exit_code == 0
            assert "No skills installed" in result.output

    def test_list_shows_claude_and_codex_project_skills(self, monkeypatch):
        """List skills grouped by agent from project directories."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)
            monkeypatch.setattr("asma.core.installed_skills.Path.home", lambda: fs_path / "home")
            claude_skill = fs_path / ".claude/skills/claude-skill"
            codex_skill = fs_path / ".codex/skills/codex-skill"
            claude_skill.mkdir(parents=True)
            codex_skill.mkdir(parents=True)
            (claude_skill / "SKILL.md").write_text("# Claude Skill\n")
            (codex_skill / "SKILL.md").write_text("# Codex Skill\n")

            result = runner.invoke(cli, ["list"])

            assert result.exit_code == 0
            assert "Claude Skills:" in result.output
            assert "Project (.claude/skills):" in result.output
            assert "claude-skill" in result.output
            assert "Codex Skills:" in result.output
            assert "Project (.codex/skills):" in result.output
            assert "codex-skill" in result.output

    def test_list_marks_missing_skill_md(self, monkeypatch):
        """Show warning when a skill directory has no SKILL.md."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)
            monkeypatch.setattr("asma.core.installed_skills.Path.home", lambda: fs_path / "home")
            missing_md = fs_path / ".codex/skills/no-frontmatter"
            missing_md.mkdir(parents=True)

            result = runner.invoke(cli, ["list"])

            assert result.exit_code == 0
            assert "no-frontmatter" in result.output
            assert "SKILL.md missing" in result.output

    def test_list_scope_project(self, monkeypatch):
        """Project scope should return discovered skills."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)
            home_path = fs_path / "home"
            monkeypatch.setattr("asma.core.installed_skills.Path.home", lambda: home_path)
            skill_dir = fs_path / ".claude/skills/project-skill"
            global_skill_dir = home_path / ".claude/skills/global-skill"
            skill_dir.mkdir(parents=True)
            global_skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("# Skill\n")
            (global_skill_dir / "SKILL.md").write_text("# Skill\n")

            result = runner.invoke(cli, ["list", "--scope", "project"])

            assert result.exit_code == 0
            assert "project-skill" in result.output
            assert "global-skill" not in result.output

    def test_list_scope_global(self, monkeypatch):
        """Global scope should list only global skills."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)
            home_path = fs_path / "home"
            monkeypatch.setattr("asma.core.installed_skills.Path.home", lambda: home_path)
            project_skill = fs_path / ".claude/skills/project-skill"
            global_skill = home_path / ".codex/skills/global-skill"
            project_skill.mkdir(parents=True)
            global_skill.mkdir(parents=True)
            (project_skill / "SKILL.md").write_text("# Skill\n")
            (global_skill / "SKILL.md").write_text("# Skill\n")

            result = runner.invoke(cli, ["list", "--scope", "global"])

            assert result.exit_code == 0
            assert "global-skill" in result.output
            assert "Global (~/.codex/skills):" in result.output
            assert "project-skill" not in result.output

    def test_list_ignores_lock_file_entries(self, monkeypatch):
        """list should use filesystem and ignore lock-only skills."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)
            monkeypatch.setattr("asma.core.installed_skills.Path.home", lambda: fs_path / "home")
            lockfile = Lockfile()
            lockfile.add_entry(
                LockEntry(
                    name="lock-only-skill",
                    scope=SkillScope.PROJECT,
                    source="github:owner/repo",
                    resolved_version="v1.0.0",
                    resolved_commit="abc123",
                    installed_at=datetime.now(),
                    checksum="sha256:test",
                )
            )
            lockfile.save(fs_path / "skillset.lock")

            result = runner.invoke(cli, ["list"])

            assert result.exit_code == 0
            assert "No skills installed" in result.output
            assert "lock-only-skill" not in result.output

    def test_list_sorts_skills_by_name(self, monkeypatch):
        """Skills are listed in stable alphabetical order."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)
            monkeypatch.setattr("asma.core.installed_skills.Path.home", lambda: fs_path / "home")
            for name in ["zeta-skill", "alpha-skill"]:
                skill_dir = fs_path / f".claude/skills/{name}"
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text("# Skill\n")

            result = runner.invoke(cli, ["list"])

            assert result.exit_code == 0
            assert result.output.index("alpha-skill") < result.output.index("zeta-skill")
