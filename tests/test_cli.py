"""Tests for CLI commands."""
import io
import tarfile
import pytest
from pathlib import Path
from unittest.mock import patch
from click.testing import CliRunner
from asma.cli.main import cli
from asma import __version__


class TestVersionCommand:
    """Test 'asma version' command."""

    def test_version_command(self):
        """Test that version command outputs version number."""
        # Given: CLI runner
        runner = CliRunner()

        # When: we run 'asma version'
        result = runner.invoke(cli, ['version'])

        # Then: should succeed and show version
        assert result.exit_code == 0
        assert __version__ in result.output


class TestInitCommand:
    """Test 'asma init' command."""

    def test_init_creates_skillset_file(self):
        """Test that init command creates skillset.yaml."""
        # Given: temporary directory without skillset.yaml
        runner = CliRunner()

        with runner.isolated_filesystem():
            # When: we run 'asma init'
            result = runner.invoke(cli, ['init'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Created skillset.yaml" in result.output

            # And: skillset.yaml should exist
            assert Path("skillset.yaml").exists()

            # And: file should have template content
            content = Path("skillset.yaml").read_text()
            assert "global:" in content
            assert "project:" in content

    def test_init_fails_if_file_exists(self):
        """Test that init fails if skillset.yaml already exists."""
        # Given: existing skillset.yaml
        runner = CliRunner()

        with runner.isolated_filesystem():
            Path("skillset.yaml").write_text("existing content")

            # When: we run 'asma init'
            result = runner.invoke(cli, ['init'])

            # Then: should fail
            assert result.exit_code != 0
            assert "already exists" in result.output.lower()

    def test_init_with_force_overwrites(self, tmp_path, monkeypatch):
        """Test that init --force overwrites existing file."""
        # Given: existing skillset.yaml
        runner = CliRunner()

        # Mock home directory to empty location to avoid detecting real skills
        monkeypatch.setattr(Path, 'home', lambda: tmp_path)

        with runner.isolated_filesystem():
            # Create existing skillset.yaml with old skill entry
            Path("skillset.yaml").write_text("""
global:
  old-skill:
    source: github:old/repo
project: {}
""")

            # When: we run 'asma init --force'
            result = runner.invoke(cli, ['init', '--force'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Updated skillset.yaml" in result.output

            # And: file should preserve existing entries
            content = Path("skillset.yaml").read_text()
            assert "global:" in content
            assert "old-skill" in content


class TestInitWithDiscovery:
    """Test 'asma init' command with skill discovery."""

    def test_init_discovers_project_skills(self):
        """Test that init discovers existing project skills."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            # Create existing project skill
            skill_dir = Path(".claude/skills/test-skill")
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: A test skill for discovery
---

# Test Skill
""")

            # When: we run 'asma init'
            result = runner.invoke(cli, ['init'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Scanning for existing skills..." in result.output
            assert "project skill(s)" in result.output
            assert "Created skillset.yaml" in result.output
            assert "test-skill (project)" in result.output

            # And: skillset.yaml should contain the discovered skill
            content = Path("skillset.yaml").read_text()
            assert "test-skill" in content
            assert "local:.claude/skills/test-skill" in content

    def test_init_discovers_global_skills(self, tmp_path, monkeypatch):
        """Test that init discovers existing global skills."""
        runner = CliRunner()

        # Mock home directory
        monkeypatch.setattr(Path, 'home', lambda: tmp_path)

        # Create existing global skill
        global_skill_dir = tmp_path / ".claude/skills/global-test-skill"
        global_skill_dir.mkdir(parents=True)
        (global_skill_dir / "SKILL.md").write_text("""---
name: global-test-skill
description: A global test skill
---

# Global Test Skill
""")

        with runner.isolated_filesystem():
            # When: we run 'asma init'
            result = runner.invoke(cli, ['init'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "global skill(s)" in result.output
            assert "global-test-skill (global)" in result.output

            # And: skillset.yaml should contain the discovered skill
            content = Path("skillset.yaml").read_text()
            assert "global-test-skill" in content
            assert "local:~/.claude/skills/global-test-skill" in content

    def test_init_skips_invalid_skills_with_warning(self):
        """Test that init skips invalid skills and shows warning."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            # Create valid skill
            valid_dir = Path(".claude/skills/valid-skill")
            valid_dir.mkdir(parents=True)
            (valid_dir / "SKILL.md").write_text("""---
name: valid-skill
description: A valid skill
---

# Valid Skill
""")

            # Create invalid skill (missing description)
            invalid_dir = Path(".claude/skills/invalid-skill")
            invalid_dir.mkdir(parents=True)
            (invalid_dir / "SKILL.md").write_text("""---
name: invalid-skill
---

# Invalid Skill
""")

            # When: we run 'asma init'
            result = runner.invoke(cli, ['init'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Skipped" in result.output
            assert "valid-skill (project)" in result.output

            # And: only valid skill should be in skillset.yaml
            content = Path("skillset.yaml").read_text()
            assert "valid-skill" in content
            assert "invalid-skill" not in content

    def test_init_merges_with_existing_yaml(self):
        """Test that init --force merges discovered skills with existing entries."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            # Create existing skillset.yaml with a skill
            Path("skillset.yaml").write_text("""
global:
  existing-skill:
    source: github:owner/repo
project: {}
""")

            # Create new project skill
            skill_dir = Path(".claude/skills/new-skill")
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: new-skill
description: A new skill
---

# New Skill
""")

            # When: we run 'asma init --force'
            result = runner.invoke(cli, ['init', '--force'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Updated skillset.yaml" in result.output

            # And: both skills should be in skillset.yaml
            content = Path("skillset.yaml").read_text()
            assert "existing-skill" in content
            assert "new-skill" in content

    def test_init_respects_existing_entries(self):
        """Test that init does not overwrite existing skill entries."""
        runner = CliRunner()

        with runner.isolated_filesystem():
            # Create existing skillset.yaml with custom config
            Path("skillset.yaml").write_text("""
global: {}
project:
  test-skill:
    source: github:custom/repo
    version: v1.0.0
""")

            # Create local project skill with same name
            skill_dir = Path(".claude/skills/test-skill")
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: Local version
---

# Local Skill
""")

            # When: we run 'asma init --force'
            result = runner.invoke(cli, ['init', '--force'])

            # Then: should succeed
            assert result.exit_code == 0

            # And: existing entry should be preserved (not replaced)
            content = Path("skillset.yaml").read_text()
            assert "github:custom/repo" in content
            # The local source should NOT appear since the skill already exists
            assert content.count("test-skill") == 1 or "local:.claude/skills/test-skill" not in content

    def test_init_no_skills_found(self, tmp_path, monkeypatch):
        """Test init when no existing skills are found."""
        runner = CliRunner()

        # Mock home directory to empty location to avoid detecting real skills
        monkeypatch.setattr(Path, 'home', lambda: tmp_path)

        with runner.isolated_filesystem():
            # When: we run 'asma init' with no existing skills
            result = runner.invoke(cli, ['init'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Found 0 global skill(s), 0 project skill(s)" in result.output
            assert "Created skillset.yaml" in result.output

            # And: skillset.yaml should have template content
            content = Path("skillset.yaml").read_text()
            assert "global:" in content
            assert "project:" in content

    def test_init_duplicate_skill_names_different_scopes(self, tmp_path, monkeypatch):
        """Test init when same skill name exists in both scopes."""
        runner = CliRunner()

        # Create temporary home directory
        home_dir = tmp_path / "home"
        home_dir.mkdir()
        monkeypatch.setattr(Path, 'home', lambda: home_dir)

        # Create global skill
        global_skills = home_dir / '.claude' / 'skills'
        global_skills.mkdir(parents=True)
        global_skill = global_skills / 'same-skill'
        global_skill.mkdir()
        (global_skill / 'SKILL.md').write_text("""---
name: same-skill
description: Global version
---

# Global Skill
""")

        with runner.isolated_filesystem():
            # Create project skill with same name
            project_skill = Path('.claude/skills/same-skill')
            project_skill.mkdir(parents=True)
            (project_skill / 'SKILL.md').write_text("""---
name: same-skill
description: Project version
---

# Project Skill
""")

            # When: we run 'asma init'
            result = runner.invoke(cli, ['init'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Added 2 skill(s)" in result.output

            # And: both skills should be in skillset.yaml with their respective sources
            content = Path("skillset.yaml").read_text()
            # Verify both global and project sections have the skill
            assert "global:" in content
            assert "project:" in content
            assert "local:~/.claude/skills/same-skill" in content
            assert "local:.claude/skills/same-skill" in content

    def test_init_global_skills_only(self, tmp_path, monkeypatch):
        """Test init when only global skills exist."""
        runner = CliRunner()

        # Create temporary home directory
        home_dir = tmp_path / "home"
        home_dir.mkdir()
        monkeypatch.setattr(Path, 'home', lambda: home_dir)

        # Create global skills
        global_skills = home_dir / '.claude' / 'skills'
        global_skills.mkdir(parents=True)
        for i in range(2):
            skill = global_skills / f'global-skill-{i}'
            skill.mkdir()
            (skill / 'SKILL.md').write_text(f"""---
name: global-skill-{i}
description: Global skill {i}
---

# Global Skill {i}
""")

        with runner.isolated_filesystem():
            # When: we run 'asma init' without project skills
            result = runner.invoke(cli, ['init'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Found 2 global skill(s), 0 project skill(s)" in result.output
            assert "Added 2 skill(s)" in result.output
            assert "global-skill-0 (global)" in result.output
            assert "global-skill-1 (global)" in result.output

    def test_init_all_existing_skills_already_in_skillset(self, tmp_path, monkeypatch):
        """Test init when all discovered skills are already in skillset.yaml."""
        runner = CliRunner()

        # Create temporary home directory
        home_dir = tmp_path / "home"
        home_dir.mkdir()
        monkeypatch.setattr(Path, 'home', lambda: home_dir)

        with runner.isolated_filesystem():
            # Create existing skillset with skills
            Path("skillset.yaml").write_text("""
global:
  existing-skill:
    source: github:owner/repo
project:
  project-skill:
    source: github:owner/repo2
""")

            # Create local skills that match existing entries
            project_skill = Path('.claude/skills/project-skill')
            project_skill.mkdir(parents=True)
            (project_skill / 'SKILL.md').write_text("""---
name: project-skill
description: Project skill
---

# Project Skill
""")

            # When: we run 'asma init --force'
            result = runner.invoke(cli, ['init', '--force'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "Updated skillset.yaml" in result.output
            # Existing entries are preserved
            content = Path("skillset.yaml").read_text()
            assert "existing-skill" in content
            assert "project-skill" in content

    def test_init_prints_correct_scope_labels(self, tmp_path, monkeypatch):
        """Test that init shows correct scope labels (global/project) for skills."""
        runner = CliRunner()

        # Create temporary home directory
        home_dir = tmp_path / "home"
        home_dir.mkdir()
        monkeypatch.setattr(Path, 'home', lambda: home_dir)

        # Create global skill
        global_skills = home_dir / '.claude' / 'skills'
        global_skills.mkdir(parents=True)
        global_skill = global_skills / 'test-global'
        global_skill.mkdir()
        (global_skill / 'SKILL.md').write_text("""---
name: test-global
description: Global test
---

# Global
""")

        with runner.isolated_filesystem():
            # Create project skill
            project_skill = Path('.claude/skills/test-project')
            project_skill.mkdir(parents=True)
            (project_skill / 'SKILL.md').write_text("""---
name: test-project
description: Project test
---

# Project
""")

            # When: we run 'asma init'
            result = runner.invoke(cli, ['init'])

            # Then: correct scope labels should be displayed
            assert "test-global (global)" in result.output
            assert "test-project (project)" in result.output


class TestMainCLI:
    """Test main CLI entry point."""

    def test_cli_help(self):
        """Test that CLI shows help message."""
        # Given: CLI runner
        runner = CliRunner()

        # When: we run 'asma --help'
        result = runner.invoke(cli, ['--help'])

        # Then: should show help
        assert result.exit_code == 0
        assert "asma" in result.output.lower()
        assert "Usage:" in result.output

    def test_cli_without_arguments(self):
        """Test that CLI without arguments shows usage."""
        # Given: CLI runner
        runner = CliRunner()

        # When: we run 'asma' with no args
        result = runner.invoke(cli, [])

        # Then: should show usage message (click behavior)
        assert "Usage:" in result.output


class TestInstallCommand:
    """Test 'asma install' command."""

    def test_install_from_skillset(self):
        """Test installing skills from skillset.yaml."""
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

            # Create skillset.yaml (use project scope to stay within isolated filesystem)
            skillset = fs_path / "skillset.yaml"
            skillset.write_text(f"""
project:
  - name: test-skill
    source: local:{source_dir}
""")

            # When: we run 'asma install'
            result = runner.invoke(cli, ['install'])

            # Then: should succeed
            assert result.exit_code == 0
            assert "test-skill" in result.output
            assert "Successfully installed" in result.output or "✓" in result.output

    def test_install_no_skillset_file(self):
        """Test that install fails if skillset.yaml not found."""
        # Given: no skillset.yaml
        runner = CliRunner()

        with runner.isolated_filesystem():
            # When: we run 'asma install'
            result = runner.invoke(cli, ['install'])

            # Then: should fail with helpful message
            assert result.exit_code != 0
            assert "skillset.yaml" in result.output.lower()
            assert "not found" in result.output.lower()

    def test_install_with_custom_file(self):
        """Test installing from custom file path."""
        # Given: custom skillset file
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

            custom_file = fs_path / "custom.yaml"
            custom_file.write_text(f"""
project:
  - name: test-skill
    source: local:{source_dir}
""")

            # When: we run with --file option
            result = runner.invoke(cli, ['install', '--file', str(custom_file)])

            # Then: should succeed
            assert result.exit_code == 0

    def test_install_unsupported_source(self):
        """Test that unsupported source types are handled gracefully."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            skillset = fs_path / "skillset.yaml"
            skillset.write_text("""
global:
  - name: test-skill
    source: unknown:some/path
""")

            result = runner.invoke(cli, ['install'])

            # Should fail with invalid source format error
            # (Skill model validates source prefix at load time)
            assert "invalid source format" in result.output.lower()

    def test_install_no_skills_in_skillset(self):
        """Test that empty skillset is handled gracefully."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            skillset = fs_path / "skillset.yaml"
            skillset.write_text("""
global: []
project: []
""")

            result = runner.invoke(cli, ['install'])

            assert result.exit_code == 0
            assert "No skills to install" in result.output

    def test_install_git_source_unsupported(self):
        """Test that git: source (not yet implemented) shows unsupported message."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            skillset = fs_path / "skillset.yaml"
            skillset.write_text("""
global:
  - name: test-skill
    source: git:https://example.com/repo.git
""")

            result = runner.invoke(cli, ['install'])

            assert result.exit_code == 0
            assert "unsupported source" in result.output

    def test_install_creates_lock_file(self):
        """Test that install command creates skillset.lock."""
        runner = CliRunner()

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            # Create a local skill
            source_dir = fs_path / "source"
            source_dir.mkdir()
            (source_dir / "SKILL.md").write_text("""---
name: test-skill
description: Test skill
---
# Test Skill
""")

            skillset = fs_path / "skillset.yaml"
            skillset.write_text(f"""
project:
  - name: test-skill
    source: local:{source_dir}
""")

            result = runner.invoke(cli, ['install', '--force'])

            # Should succeed
            assert result.exit_code == 0
            assert "✓ test-skill" in result.output

            # Lock file should be created
            lock_file = fs_path / "skillset.lock"
            assert lock_file.exists()

            # Lock file should contain the skill
            lock_content = lock_file.read_text()
            assert "test-skill" in lock_content
            assert "local:" in lock_content
            assert "checksum:" in lock_content
            assert "symlink: true" in lock_content


class TestInstallCommandGitHub:
    """Test 'asma install' command with GitHub sources."""

    def _create_mock_tarball(self) -> bytes:
        """Create a mock tarball with SKILL.md."""
        tar_buffer = io.BytesIO()
        with tarfile.open(fileobj=tar_buffer, mode="w:gz") as tar:
            dir_info = tarfile.TarInfo(name="repo-main/")
            dir_info.type = tarfile.DIRTYPE
            dir_info.mode = 0o755
            tar.addfile(dir_info)

            skill_content = b"---\nname: test-skill\ndescription: Test\n---\n# Test"
            skill_info = tarfile.TarInfo(name="repo-main/SKILL.md")
            skill_info.size = len(skill_content)
            skill_info.mode = 0o644
            tar.addfile(skill_info, io.BytesIO(skill_content))

        return tar_buffer.getvalue()

    def test_install_github_source(self, requests_mock):
        """Test installing skill from GitHub source."""
        runner = CliRunner()

        # Mock GitHub API
        requests_mock.get(
            "https://api.github.com/repos/owner/repo",
            json={"default_branch": "main"}
        )
        requests_mock.get(
            "https://api.github.com/repos/owner/repo/tarball/main",
            content=self._create_mock_tarball()
        )

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            skillset = fs_path / "skillset.yaml"
            skillset.write_text("""
global:
  - name: test-skill
    source: github:owner/repo
""")

            result = runner.invoke(cli, ['install'])

            assert result.exit_code == 0
            assert "test-skill" in result.output

    def test_install_github_with_ref(self, requests_mock):
        """Test installing skill from GitHub with specific ref."""
        runner = CliRunner()

        # Mock GitHub API (no need to mock repo endpoint when ref is specified)
        requests_mock.get(
            "https://api.github.com/repos/owner/repo/tarball/v1.0.0",
            content=self._create_mock_tarball()
        )

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            skillset = fs_path / "skillset.yaml"
            skillset.write_text("""
global:
  - name: test-skill
    source: github:owner/repo
    version: v1.0.0
""")

            result = runner.invoke(cli, ['install'])

            assert result.exit_code == 0
            assert "test-skill" in result.output

    def test_install_github_repo_not_found(self, requests_mock):
        """Test handling GitHub repo not found."""
        runner = CliRunner()

        requests_mock.get(
            "https://api.github.com/repos/nonexistent/repo",
            status_code=404,
            json={"message": "Not Found"}
        )

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            skillset = fs_path / "skillset.yaml"
            skillset.write_text("""
global:
  - name: test-skill
    source: github:nonexistent/repo
""")

            result = runner.invoke(cli, ['install'])

            # Should complete but report failure
            assert "Failed" in result.output or "✗" in result.output

    def test_install_github_with_token(self, requests_mock):
        """Test that GITHUB_TOKEN environment variable is used."""
        runner = CliRunner()

        requests_mock.get(
            "https://api.github.com/repos/owner/private-repo",
            json={"default_branch": "main"}
        )
        requests_mock.get(
            "https://api.github.com/repos/owner/private-repo/tarball/main",
            content=self._create_mock_tarball()
        )

        with runner.isolated_filesystem() as fs:
            fs_path = Path(fs)

            skillset = fs_path / "skillset.yaml"
            skillset.write_text("""
global:
  - name: test-skill
    source: github:owner/private-repo
""")

            # Run with GITHUB_TOKEN environment variable
            result = runner.invoke(
                cli,
                ['install'],
                env={"GITHUB_TOKEN": "test-token"}
            )

            assert result.exit_code == 0

            # Verify token was used in requests
            for request in requests_mock.request_history:
                if "api.github.com" in request.url:
                    assert request.headers.get("Authorization") == "token test-token"

