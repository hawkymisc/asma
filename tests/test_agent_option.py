"""Tests for --agent option (claude/codex switching)."""
import pytest
from pathlib import Path
from unittest.mock import patch
from click.testing import CliRunner
from asma.cli.main import cli
from asma.models.skill import Skill, SkillScope


class TestAgentOptionInSkillModel:
    """Test Skill model with agent field."""

    def test_skill_default_agent_is_claude(self):
        """Test that default agent is 'claude'."""
        # Given: skill without agent specified
        skill = Skill(
            name="test-skill",
            source="github:test/repo",
            scope=SkillScope.GLOBAL
        )

        # Then: agent should be claude
        assert skill.agent == "claude"

    def test_skill_can_have_codex_agent(self):
        """Test that skill can be assigned codex agent."""
        # Given: skill with codex agent
        skill = Skill(
            name="test-skill",
            source="github:test/repo",
            scope=SkillScope.GLOBAL,
            agent="codex"
        )

        # Then: agent should be codex
        assert skill.agent == "codex"

    def test_skill_agent_validation(self):
        """Test that agent must be 'claude' or 'codex'."""
        # Given: invalid agent
        # When/Then: should raise ValueError
        with pytest.raises(ValueError, match="Invalid agent"):
            Skill(
                name="test-skill",
                source="github:test/repo",
                scope=SkillScope.GLOBAL,
                agent="invalid-agent"
            )

    def test_skill_install_path_uses_agent_global(self):
        """Test that install_path uses agent for global scope."""
        # Given: global skill with claude agent
        skill_claude = Skill(
            name="test-skill",
            source="github:test/repo",
            scope=SkillScope.GLOBAL,
            agent="claude"
        )

        # Then: should use .claude directory
        expected_claude = Path.home() / ".claude/skills" / "test-skill"
        assert skill_claude.install_path == expected_claude

        # Given: global skill with codex agent
        skill_codex = Skill(
            name="test-skill",
            source="github:test/repo",
            scope=SkillScope.GLOBAL,
            agent="codex"
        )

        # Then: should use .codex directory
        expected_codex = Path.home() / ".codex/skills" / "test-skill"
        assert skill_codex.install_path == expected_codex

    def test_skill_install_path_uses_agent_project(self):
        """Test that install_path uses agent for project scope."""
        # Given: project skill with claude agent
        skill_claude = Skill(
            name="test-skill",
            source="github:test/repo",
            scope=SkillScope.PROJECT,
            agent="claude"
        )

        # Then: should use .claude directory
        expected_claude = Path.cwd() / ".claude/skills" / "test-skill"
        assert skill_claude.install_path == expected_claude

        # Given: project skill with codex agent
        skill_codex = Skill(
            name="test-skill",
            source="github:test/repo",
            scope=SkillScope.PROJECT,
            agent="codex"
        )

        # Then: should use .codex directory
        expected_codex = Path.cwd() / ".codex/skills" / "test-skill"
        assert skill_codex.install_path == expected_codex


class TestAgentOptionInCLI:
    """Test --agent option in CLI commands."""

    def test_cli_has_agent_option(self):
        """Test that CLI has --agent option."""
        # Given: CLI runner
        runner = CliRunner()

        # When: we run 'asma --help'
        result = runner.invoke(cli, ['--help'])

        # Then: should show --agent option
        assert result.exit_code == 0
        assert "--agent" in result.output

    def test_cli_agent_option_accepts_claude(self):
        """Test that --agent accepts 'claude' value."""
        # Given: CLI runner
        runner = CliRunner()

        with runner.isolated_filesystem():
            # When: we run 'asma --agent claude version'
            result = runner.invoke(cli, ['--agent', 'claude', 'version'])

            # Then: should succeed
            assert result.exit_code == 0

    def test_cli_agent_option_accepts_codex(self):
        """Test that --agent accepts 'codex' value."""
        # Given: CLI runner
        runner = CliRunner()

        with runner.isolated_filesystem():
            # When: we run 'asma --agent codex version'
            result = runner.invoke(cli, ['--agent', 'codex', 'version'])

            # Then: should succeed
            assert result.exit_code == 0

    def test_cli_agent_option_rejects_invalid(self):
        """Test that --agent rejects invalid values."""
        # Given: CLI runner
        runner = CliRunner()

        with runner.isolated_filesystem():
            # When: we run 'asma --agent invalid version'
            result = runner.invoke(cli, ['--agent', 'invalid', 'version'])

            # Then: should fail with error
            assert result.exit_code != 0
            assert "invalid" in result.output.lower() or "error" in result.output.lower()

    def test_install_with_agent_codex(self):
        """Test installing skill with --agent codex option."""
        # Given: skillset.yaml with a local skill
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            # Create source skill
            source_dir = fs_path / "my-skill"
            source_dir.mkdir()
            (source_dir / "SKILL.md").write_text("""---
name: test-skill
description: A test skill for installation
---
# Test Skill
""")

            # Create skillset.yaml
            skillset = fs_path / "skillset.yaml"
            skillset.write_text(f"""
project:
  - name: test-skill
    source: local:{source_dir}
""")

            # When: we run 'asma --agent codex install'
            result = runner.invoke(cli, ['--agent', 'codex', 'install'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "test-skill" in result.output

            # And: skill should be installed to .codex/skills
            codex_skill_path = fs_path / ".codex/skills/test-skill"
            assert codex_skill_path.exists()

    def test_install_with_agent_claude_explicit(self):
        """Test installing skill with --agent claude option explicitly."""
        # Given: skillset.yaml with a local skill
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            # Create source skill
            source_dir = fs_path / "my-skill"
            source_dir.mkdir()
            (source_dir / "SKILL.md").write_text("""---
name: test-skill
description: A test skill
---
# Test Skill
""")

            # Create skillset.yaml
            skillset = fs_path / "skillset.yaml"
            skillset.write_text(f"""
project:
  - name: test-skill
    source: local:{source_dir}
""")

            # When: we run 'asma --agent claude install'
            result = runner.invoke(cli, ['--agent', 'claude', 'install'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "test-skill" in result.output

            # And: skill should be installed to .claude/skills
            claude_skill_path = fs_path / ".claude/skills/test-skill"
            assert claude_skill_path.exists()

    def test_init_with_agent_codex(self):
        """Test that init command respects --agent option."""
        # Given: CLI runner
        runner = CliRunner()

        with runner.isolated_filesystem():
            # When: we run 'asma --agent codex init'
            result = runner.invoke(cli, ['--agent', 'codex', 'init'])

            # Then: should succeed
            assert result.exit_code == 0

            # And: skillset.yaml should mention codex
            content = Path("skillset.yaml").read_text()
            assert ".codex/skills" in content


class TestAgentOptionYAMLConfig:
    """Test agent configuration in skillset.yaml."""

    def test_skillset_yaml_can_specify_default_agent(self):
        """Test that skillset.yaml can specify default agent."""
        # This tests if config section can have agent field
        from asma.core.config import load_skillset, SkillsetConfig

        # Given: skillset.yaml with agent config
        runner = CliRunner()

        with runner.isolated_filesystem():
            skillset = Path("skillset.yaml")
            skillset.write_text("""
config:
  agent: codex

global:
  - name: test-skill
    source: github:test/repo
""")

            # When: we load the skillset
            loaded = load_skillset(skillset)

            # Then: config should have agent set
            assert loaded.config.agent == "codex"

    def test_skillset_yaml_default_agent_is_claude(self):
        """Test that default agent in config is 'claude'."""
        from asma.core.config import SkillsetConfig

        # Given: config without agent
        config = SkillsetConfig()

        # Then: agent should default to claude
        assert config.agent == "claude"

    def test_skill_inherits_agent_from_config(self):
        """Test that skill inherits agent from config if not specified."""
        from asma.core.config import load_skillset

        runner = CliRunner()

        with runner.isolated_filesystem():
            skillset = Path("skillset.yaml")
            skillset.write_text("""
config:
  agent: codex

global:
  - name: test-skill
    source: github:test/repo
""")

            # When: we load the skillset
            loaded = load_skillset(skillset)

            # Then: skill should inherit agent from config
            assert len(loaded.global_skills) == 1
            skill = loaded.global_skills[0]
            assert skill.agent == "codex"

    def test_skill_can_override_config_agent(self):
        """Test that skill can override default agent from config."""
        from asma.core.config import load_skillset

        runner = CliRunner()

        with runner.isolated_filesystem():
            skillset = Path("skillset.yaml")
            skillset.write_text("""
config:
  agent: codex

global:
  - name: claude-skill
    source: github:test/repo
    agent: claude
""")

            # When: we load the skillset
            loaded = load_skillset(skillset)

            # Then: skill should have its own agent
            assert len(loaded.global_skills) == 1
            skill = loaded.global_skills[0]
            assert skill.agent == "claude"
