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


class TestAgentOptionEdgeCases:
    """Test edge cases for agent option."""

    def test_skill_agent_empty_string_raises_error(self):
        """Test that empty agent string raises ValueError."""
        with pytest.raises(ValueError, match="Invalid agent"):
            Skill(
                name="test-skill",
                source="github:test/repo",
                scope=SkillScope.GLOBAL,
                agent=""
            )

    def test_skill_agent_case_sensitive(self):
        """Test that agent validation is case-sensitive."""
        # Uppercase should fail
        with pytest.raises(ValueError, match="Invalid agent"):
            Skill(
                name="test-skill",
                source="github:test/repo",
                scope=SkillScope.GLOBAL,
                agent="CLAUDE"
            )

        with pytest.raises(ValueError, match="Invalid agent"):
            Skill(
                name="test-skill",
                source="github:test/repo",
                scope=SkillScope.GLOBAL,
                agent="CODEX"
            )

    def test_skill_agent_with_whitespace_raises_error(self):
        """Test that agent with whitespace raises ValueError."""
        with pytest.raises(ValueError, match="Invalid agent"):
            Skill(
                name="test-skill",
                source="github:test/repo",
                scope=SkillScope.GLOBAL,
                agent=" claude"
            )

        with pytest.raises(ValueError, match="Invalid agent"):
            Skill(
                name="test-skill",
                source="github:test/repo",
                scope=SkillScope.GLOBAL,
                agent="claude "
            )

    def test_install_path_with_alias_and_codex_agent(self):
        """Test that install_path uses alias with codex agent."""
        skill = Skill(
            name="test-skill",
            source="github:test/repo",
            scope=SkillScope.GLOBAL,
            agent="codex",
            alias="my-alias"
        )

        expected = Path.home() / ".codex/skills/my-alias"
        assert skill.install_path == expected


class TestAgentOptionInitCommand:
    """Test init command with agent option."""

    def test_init_claude_template_content(self):
        """Test that init creates correct claude template."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            result = runner.invoke(cli, ['--agent', 'claude', 'init'])

            assert result.exit_code == 0
            content = Path("skillset.yaml").read_text()

            # Should NOT have agent: codex
            assert "agent: codex" not in content
            # Should mention .claude/skills
            assert ".claude/skills" in content

    def test_init_codex_template_content(self):
        """Test that init creates correct codex template."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            result = runner.invoke(cli, ['--agent', 'codex', 'init'])

            assert result.exit_code == 0
            content = Path("skillset.yaml").read_text()

            # Should have agent: codex in config
            assert "agent: codex" in content
            # Should mention .codex/skills
            assert ".codex/skills" in content

    def test_init_force_with_agent_codex(self):
        """Test that init --force works with --agent codex."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            # Create existing file
            Path("skillset.yaml").write_text("old content")

            result = runner.invoke(cli, ['--agent', 'codex', 'init', '--force'])

            assert result.exit_code == 0
            content = Path("skillset.yaml").read_text()
            assert "agent: codex" in content
            assert "old content" not in content

    def test_init_shows_agent_in_output(self):
        """Test that init shows the agent in output message."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            result = runner.invoke(cli, ['--agent', 'codex', 'init'])

            assert result.exit_code == 0
            assert "agent: codex" in result.output


class TestAgentOptionYAMLAdvanced:
    """Advanced YAML configuration tests."""

    def test_project_skills_inherit_agent(self):
        """Test that project skills also inherit agent from config."""
        from asma.core.config import load_skillset

        runner = CliRunner()

        with runner.isolated_filesystem():
            skillset = Path("skillset.yaml")
            skillset.write_text("""
config:
  agent: codex

project:
  - name: test-skill
    source: github:test/repo
""")

            loaded = load_skillset(skillset)

            assert len(loaded.project_skills) == 1
            skill = loaded.project_skills[0]
            assert skill.agent == "codex"

    def test_dict_of_dicts_format_with_agent(self):
        """Test dict-of-dicts YAML format with agent inheritance."""
        from asma.core.config import load_skillset

        runner = CliRunner()

        with runner.isolated_filesystem():
            skillset = Path("skillset.yaml")
            skillset.write_text("""
config:
  agent: codex

global:
  test-skill:
    source: github:test/repo
""")

            loaded = load_skillset(skillset)

            assert len(loaded.global_skills) == 1
            skill = loaded.global_skills[0]
            assert skill.agent == "codex"

    def test_mixed_agents_in_skillset(self):
        """Test skillset with mixed agents (some inherit, some override)."""
        from asma.core.config import load_skillset

        runner = CliRunner()

        with runner.isolated_filesystem():
            skillset = Path("skillset.yaml")
            skillset.write_text("""
config:
  agent: codex

global:
  - name: codex-skill
    source: github:test/repo
  - name: claude-skill
    source: github:test/repo
    agent: claude
""")

            loaded = load_skillset(skillset)

            assert len(loaded.global_skills) == 2
            codex_skill = next(s for s in loaded.global_skills if s.name == "codex-skill")
            claude_skill = next(s for s in loaded.global_skills if s.name == "claude-skill")

            assert codex_skill.agent == "codex"
            assert claude_skill.agent == "claude"

    def test_global_and_project_different_agents(self):
        """Test global and project skills can have different agents."""
        from asma.core.config import load_skillset

        runner = CliRunner()

        with runner.isolated_filesystem():
            skillset = Path("skillset.yaml")
            skillset.write_text("""
config:
  agent: codex

global:
  - name: global-skill
    source: github:test/repo

project:
  - name: project-skill
    source: github:test/repo
    agent: claude
""")

            loaded = load_skillset(skillset)

            global_skill = loaded.global_skills[0]
            project_skill = loaded.project_skills[0]

            assert global_skill.agent == "codex"
            assert project_skill.agent == "claude"

    def test_install_path_reflects_individual_agent(self):
        """Test that each skill's install_path reflects its own agent."""
        from asma.core.config import load_skillset

        runner = CliRunner()

        with runner.isolated_filesystem():
            skillset = Path("skillset.yaml")
            skillset.write_text("""
config:
  agent: codex

global:
  - name: codex-skill
    source: github:test/repo
  - name: claude-skill
    source: github:test/repo
    agent: claude
""")

            loaded = load_skillset(skillset)

            codex_skill = next(s for s in loaded.global_skills if s.name == "codex-skill")
            claude_skill = next(s for s in loaded.global_skills if s.name == "claude-skill")

            # Check install paths
            assert ".codex/skills" in str(codex_skill.install_path)
            assert ".claude/skills" in str(claude_skill.install_path)


class TestAgentOptionCLIOverrides:
    """Test that CLI --agent option overrides YAML config."""

    def test_cli_agent_overrides_yaml_config(self):
        """Test that CLI --agent overrides config.agent in YAML."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            # Create source skill
            source_dir = fs_path / "my-skill"
            source_dir.mkdir()
            (source_dir / "SKILL.md").write_text("""---
name: test-skill
description: Test
---
# Test
""")

            # Create skillset.yaml with codex config
            skillset = fs_path / "skillset.yaml"
            skillset.write_text(f"""
config:
  agent: codex

project:
  - name: test-skill
    source: local:{source_dir}
""")

            # Run with --agent claude (overrides YAML)
            result = runner.invoke(cli, ['--agent', 'claude', 'install'])

            assert result.exit_code == 0

            # Should install to .claude/skills despite YAML config
            claude_path = fs_path / ".claude/skills/test-skill"
            codex_path = fs_path / ".codex/skills/test-skill"

            assert claude_path.exists()
            assert not codex_path.exists()

    def test_cli_agent_codex_overrides_claude_config(self):
        """Test that --agent codex overrides claude config."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            source_dir = fs_path / "my-skill"
            source_dir.mkdir()
            (source_dir / "SKILL.md").write_text("""---
name: test-skill
description: Test
---
# Test
""")

            # skillset.yaml with claude config (default)
            skillset = fs_path / "skillset.yaml"
            skillset.write_text(f"""
project:
  - name: test-skill
    source: local:{source_dir}
""")

            # Run with --agent codex
            result = runner.invoke(cli, ['--agent', 'codex', 'install'])

            assert result.exit_code == 0

            codex_path = fs_path / ".codex/skills/test-skill"
            assert codex_path.exists()


class TestAgentOptionInstallMultiple:
    """Test installing multiple skills with agent option."""

    def test_install_multiple_skills_to_codex(self):
        """Test installing multiple skills to codex directory."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            # Create two source skills
            for i in range(2):
                source_dir = fs_path / f"skill-{i}"
                source_dir.mkdir()
                (source_dir / "SKILL.md").write_text(f"""---
name: skill-{i}
description: Test skill {i}
---
# Test
""")

            skillset = fs_path / "skillset.yaml"
            skillset.write_text(f"""
project:
  - name: skill-0
    source: local:{fs_path}/skill-0
  - name: skill-1
    source: local:{fs_path}/skill-1
""")

            result = runner.invoke(cli, ['--agent', 'codex', 'install'])

            assert result.exit_code == 0
            assert "skill-0" in result.output
            assert "skill-1" in result.output

            # Both should be in .codex/skills
            assert (fs_path / ".codex/skills/skill-0").exists()
            assert (fs_path / ".codex/skills/skill-1").exists()
