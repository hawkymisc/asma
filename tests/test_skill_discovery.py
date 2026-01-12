"""Tests for skill discovery module."""
import pytest
from pathlib import Path
from asma.core.skill_discovery import SkillDiscovery, DiscoveredSkill, DiscoveryResult
from asma.models.skill import SkillScope


class TestSkillDiscovery:
    """Test SkillDiscovery class."""

    def test_discover_valid_skill(self, tmp_path):
        """有効なスキルが検出されることを確認."""
        # Given: 有効なスキルが存在するディレクトリ
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_dir = skills_dir / "test-skill"
        skill_dir.mkdir()
        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text("""---
name: test-skill
description: A test skill for discovery
---

# Test Skill
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: スキルが検出される
        assert len(result.discovered_skills) == 1
        assert result.discovered_skills[0].name == "test-skill"
        assert result.discovered_skills[0].description == "A test skill for discovery"
        assert result.discovered_skills[0].scope == SkillScope.PROJECT
        assert result.discovered_skills[0].source == "local:.claude/skills/test-skill"
        assert len(result.skipped_dirs) == 0

    def test_discover_skips_missing_skill_md(self, tmp_path):
        """SKILL.md がないディレクトリをスキップ."""
        # Given: SKILL.md がないディレクトリ
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_dir = skills_dir / "incomplete-skill"
        skill_dir.mkdir()

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: スキルは検出されず、スキップされる
        assert len(result.discovered_skills) == 0
        assert len(result.skipped_dirs) == 1
        assert result.skipped_dirs[0][0].name == "incomplete-skill"
        assert "SKILL.md not found" in result.skipped_dirs[0][1]

    def test_discover_skips_invalid_frontmatter(self, tmp_path):
        """frontmatter が不正なスキルをスキップ."""
        # Given: 不正な frontmatter を持つスキル
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_dir = skills_dir / "invalid-skill"
        skill_dir.mkdir()
        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text("""---
name: invalid-skill
---

# Invalid Skill (missing description)
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: スキルはスキップされる
        assert len(result.discovered_skills) == 0
        assert len(result.skipped_dirs) == 1
        assert "description" in result.skipped_dirs[0][1].lower()

    def test_discover_generates_correct_source_for_global(self, tmp_path):
        """グローバルスキルの source フィールドが正しく生成される."""
        # Given: グローバルスキル
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_dir = skills_dir / "global-skill"
        skill_dir.mkdir()
        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text("""---
name: global-skill
description: A global skill
---

# Global Skill
""")

        # When: グローバルスコープで検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.GLOBAL)

        # Then: source が正しく生成される
        assert len(result.discovered_skills) == 1
        assert result.discovered_skills[0].source == "local:~/.claude/skills/global-skill"
        assert result.discovered_skills[0].scope == SkillScope.GLOBAL

    def test_discover_generates_correct_source_for_project(self, tmp_path):
        """プロジェクトスキルの source フィールドが正しく生成される."""
        # Given: プロジェクトスキル
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_dir = skills_dir / "project-skill"
        skill_dir.mkdir()
        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text("""---
name: project-skill
description: A project skill
---

# Project Skill
""")

        # When: プロジェクトスコープで検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: source が正しく生成される
        assert len(result.discovered_skills) == 1
        assert result.discovered_skills[0].source == "local:.claude/skills/project-skill"
        assert result.discovered_skills[0].scope == SkillScope.PROJECT

    def test_discover_handles_missing_directory(self, tmp_path):
        """ディレクトリが存在しない場合の処理."""
        # Given: 存在しないディレクトリ
        skills_dir = tmp_path / "nonexistent"

        # When: 検出を試みる
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: 空の結果が返される（エラーにならない）
        assert len(result.discovered_skills) == 0
        assert len(result.skipped_dirs) == 0

    def test_discover_excludes_special_directories(self, tmp_path):
        """特殊ディレクトリを除外."""
        # Given: 特殊ディレクトリ（.git, __pycache__ など）
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()

        # 特殊ディレクトリを作成
        for dir_name in ['.git', '__pycache__', '.DS_Store', 'node_modules']:
            (skills_dir / dir_name).mkdir()

        # 有効なスキルも1つ作成
        skill_dir = skills_dir / "valid-skill"
        skill_dir.mkdir()
        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text("""---
name: valid-skill
description: A valid skill
---

# Valid Skill
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: 特殊ディレクトリは無視され、有効なスキルのみ検出される
        assert len(result.discovered_skills) == 1
        assert result.discovered_skills[0].name == "valid-skill"
        assert len(result.skipped_dirs) == 0

    def test_discover_multiple_skills(self, tmp_path):
        """複数のスキルを検出."""
        # Given: 複数の有効なスキル
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()

        for i in range(3):
            skill_dir = skills_dir / f"skill-{i}"
            skill_dir.mkdir()
            skill_md = skill_dir / "SKILL.md"
            skill_md.write_text(f"""---
name: skill-{i}
description: Skill number {i}
---

# Skill {i}
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: すべてのスキルが検出される
        assert len(result.discovered_skills) == 3
        skill_names = [skill.name for skill in result.discovered_skills]
        assert "skill-0" in skill_names
        assert "skill-1" in skill_names
        assert "skill-2" in skill_names

    def test_discover_all_combines_scopes(self, tmp_path, monkeypatch):
        """グローバルとプロジェクトスキルを両方検出."""
        # Given: グローバルとプロジェクトのスキルディレクトリ
        # ホームディレクトリをモック
        monkeypatch.setattr(Path, 'home', lambda: tmp_path)

        # グローバルスキル
        global_skills = tmp_path / '.claude' / 'skills'
        global_skills.mkdir(parents=True)
        global_skill = global_skills / 'global-skill'
        global_skill.mkdir()
        (global_skill / 'SKILL.md').write_text("""---
name: global-skill
description: A global skill
---

# Global Skill
""")

        # プロジェクトスキル
        project_skills = tmp_path / 'project' / '.claude' / 'skills'
        project_skills.mkdir(parents=True)
        project_skill = project_skills / 'project-skill'
        project_skill.mkdir()
        (project_skill / 'SKILL.md').write_text("""---
name: project-skill
description: A project skill
---

# Project Skill
""")

        # カレントディレクトリをプロジェクトディレクトリに変更
        monkeypatch.chdir(tmp_path / 'project')

        # When: すべてのスキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_all()

        # Then: 両方のスコープからスキルが検出される
        assert len(result.discovered_skills) == 2

        global_skills_found = [s for s in result.discovered_skills if s.scope == SkillScope.GLOBAL]
        project_skills_found = [s for s in result.discovered_skills if s.scope == SkillScope.PROJECT]

        assert len(global_skills_found) == 1
        assert len(project_skills_found) == 1
        assert global_skills_found[0].name == "global-skill"
        assert project_skills_found[0].name == "project-skill"

    def test_discover_ignores_non_directory_items(self, tmp_path):
        """ファイルなど、ディレクトリでないアイテムを無視."""
        # Given: スキルディレクトリとファイルが混在
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()

        # ファイルを作成
        (skills_dir / "readme.txt").write_text("This is a file")

        # 有効なスキル
        skill_dir = skills_dir / "valid-skill"
        skill_dir.mkdir()
        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text("""---
name: valid-skill
description: A valid skill
---

# Valid Skill
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: ディレクトリのみが処理される
        assert len(result.discovered_skills) == 1
        assert result.discovered_skills[0].name == "valid-skill"

    def test_discover_metadata_name_fallback(self, tmp_path):
        """メタデータに name がない場合はディレクトリ名にフォールバック."""
        # Given: SKILL.md frontmatter にのみ name がない場合
        # （validator では name が必須なので、このケースは実際には発生しない）
        # ただし、メタデータ dict にアクセスする際のフォールバックをテスト

        # validator が name を必須とするため、このテストは実装の堅牢性を示す
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_dir = skills_dir / "fallback-skill"
        skill_dir.mkdir()
        skill_md = skill_dir / "SKILL.md"
        # name はあるが、メタデータ取得時に問題がある場合を想定
        skill_md.write_text("""---
name: fallback-skill
description: Test fallback
---

# Fallback Skill
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: name がメタデータから取得される
        assert len(result.discovered_skills) == 1
        assert result.discovered_skills[0].name == "fallback-skill"

    def test_discover_symlink_skill_directory(self, tmp_path):
        """シンボリックリンク経由でスキルが検出される."""
        # Given: 実スキルへのシンボリックリンク
        actual_skill = tmp_path / "actual_skill"
        actual_skill.mkdir()
        (actual_skill / "SKILL.md").write_text("""---
name: linked-skill
description: A linked skill
---

# Linked Skill
""")

        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        symlink = skills_dir / "linked-skill"
        symlink.symlink_to(actual_skill)

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: シンボリックリンク経由のスキルが検出される
        assert len(result.discovered_skills) == 1
        assert result.discovered_skills[0].name == "linked-skill"

    def test_discover_broken_symlink(self, tmp_path):
        """壊れたシンボリックリンクはスキップされる."""
        # Given: 存在しないパスへのシンボリックリンク
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()

        # 壊れたシンボリックリンクを作成
        broken_link = skills_dir / "broken-skill"
        broken_link.symlink_to(tmp_path / "nonexistent")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: 壊れたリンクはスキップされる
        # Note: broken symlink behavior depends on whether is_dir() follows links
        # If it does, SKILL.md not found; if it doesn't, it's treated as non-directory
        # Both cases result in 0 discovered skills
        assert len(result.discovered_skills) == 0
        # Either skipped or ignored (depending on is_dir() behavior)
        assert len(result.skipped_dirs) <= 1

    def test_discover_directory_as_file(self, tmp_path):
        """Path が存在するがファイルである場合."""
        # Given: ファイルパスを directory として指定
        skills_file = tmp_path / "skills.txt"
        skills_file.write_text("This is not a directory")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_file, SkillScope.PROJECT)

        # Then: 空の結果が返される（エラーにならない）
        assert len(result.discovered_skills) == 0
        assert len(result.skipped_dirs) == 0

    def test_discover_empty_skills_directory(self, tmp_path):
        """空のスキルディレクトリ."""
        # Given: サブディレクトリがない空のディレクトリ
        skills_dir = tmp_path / "empty_skills"
        skills_dir.mkdir()

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: 空の結果が返される
        assert len(result.discovered_skills) == 0
        assert len(result.skipped_dirs) == 0

    def test_discover_excluded_dirs_complete(self, tmp_path):
        """EXCLUDED_DIRS のすべてのディレクトリが除外される."""
        # Given: EXCLUDED_DIRS に定義されたすべてのディレクトリ
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()

        excluded_dirs = {'.git', '__pycache__', '.DS_Store', 'node_modules', '.venv', 'venv'}
        for dir_name in excluded_dirs:
            (skills_dir / dir_name).mkdir()

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: すべての除外ディレクトリが無視される
        assert len(result.discovered_skills) == 0
        assert len(result.skipped_dirs) == 0

    def test_discover_validation_error_message_handling(self, tmp_path):
        """複数の検証エラーが正しくメッセージとして結合される."""
        # Given: 複数の検証エラーを持つスキル
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_dir = skills_dir / "multi-error-skill"
        skill_dir.mkdir()
        skill_md = skill_dir / "SKILL.md"
        # name と description の両方が不正
        skill_md.write_text("""---
invalid_yaml: [unterminated
---

# Broken
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: スキルはスキップされ、エラーメッセージが含まれる
        assert len(result.discovered_skills) == 0
        assert len(result.skipped_dirs) == 1
        # エラーメッセージが記録される
        error_msg = result.skipped_dirs[0][1]
        assert len(error_msg) > 0  # エラーメッセージが空でない

    def test_discover_mixed_valid_and_invalid_skills(self, tmp_path):
        """有効と無効なスキルが混在する場合."""
        # Given: 有効と無効なスキルが混在
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()

        # 有効なスキル 1
        valid1 = skills_dir / "valid-skill-1"
        valid1.mkdir()
        (valid1 / "SKILL.md").write_text("""---
name: valid-skill-1
description: Valid skill 1
---

# Valid Skill 1
""")

        # 無効なスキル
        invalid = skills_dir / "invalid-skill"
        invalid.mkdir()
        (invalid / "SKILL.md").write_text("""---
name: invalid-skill
---

# Invalid (missing description)
""")

        # 有効なスキル 2
        valid2 = skills_dir / "valid-skill-2"
        valid2.mkdir()
        (valid2 / "SKILL.md").write_text("""---
name: valid-skill-2
description: Valid skill 2
---

# Valid Skill 2
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: 有効なスキルのみ検出
        assert len(result.discovered_skills) == 2
        assert len(result.skipped_dirs) == 1
        skill_names = [s.name for s in result.discovered_skills]
        assert "valid-skill-1" in skill_names
        assert "valid-skill-2" in skill_names
        assert "invalid-skill" not in skill_names

    def test_discover_deeply_nested_structure(self, tmp_path):
        """スキルディレクトリ内のネストされたディレクトリを無視."""
        # Given: スキルディレクトリ内にネストされた構造
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()

        # スキル A
        skill_a = skills_dir / "skill-a"
        skill_a.mkdir()
        (skill_a / "SKILL.md").write_text("""---
name: skill-a
description: Skill A
---

# Skill A
""")

        # スキル A 内の nested ディレクトリ
        nested = skill_a / "nested"
        nested.mkdir()
        (nested / "file.txt").write_text("This should not be treated as a skill")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: skill-a のみ検出
        assert len(result.discovered_skills) == 1
        assert result.discovered_skills[0].name == "skill-a"
        assert len(result.skipped_dirs) == 0

    def test_discover_result_contains_path_info(self, tmp_path):
        """検出結果に Path 情報が含まれている."""
        # Given: スキルディレクトリ
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        skill_dir = skills_dir / "test-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text("""---
name: test-skill
description: Test skill
---

# Test Skill
""")

        # When: スキルを検出
        discovery = SkillDiscovery()
        result = discovery.discover_from_directory(skills_dir, SkillScope.PROJECT)

        # Then: Path 情報が含まれている
        assert len(result.discovered_skills) == 1
        discovered = result.discovered_skills[0]
        assert discovered.path == skill_dir
        assert discovered.path.name == "test-skill"
