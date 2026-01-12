"""既存スキルの検出を行うモジュール."""
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple

from asma.core.validator import SkillValidator
from asma.models.skill import SkillScope


@dataclass
class DiscoveredSkill:
    """検出されたスキルの情報."""

    name: str
    description: str
    path: Path
    scope: SkillScope
    source: str  # "local:..." 形式


@dataclass
class DiscoveryResult:
    """スキル検出の結果."""

    discovered_skills: List[DiscoveredSkill] = field(default_factory=list)
    skipped_dirs: List[Tuple[Path, str]] = field(default_factory=list)


class SkillDiscovery:
    """既存スキルの検出を行うクラス."""

    # スキャン時に除外するディレクトリ名
    EXCLUDED_DIRS = {'.git', '__pycache__', '.DS_Store', 'node_modules', '.venv', 'venv'}

    def discover_from_directory(
        self,
        directory: Path,
        scope: SkillScope
    ) -> DiscoveryResult:
        """
        指定ディレクトリからスキルを検出.

        Args:
            directory: スキャン対象のディレクトリ
            scope: スキルのスコープ（GLOBAL または PROJECT）

        Returns:
            DiscoveryResult: 検出されたスキルとスキップされたディレクトリの情報
        """
        result = DiscoveryResult()

        # ディレクトリが存在しない場合は空の結果を返す
        if not directory.exists() or not directory.is_dir():
            return result

        # サブディレクトリをスキャン
        for item in directory.iterdir():
            # 特殊ディレクトリを除外
            if item.name in self.EXCLUDED_DIRS:
                continue

            # ディレクトリのみを対象とする（シンボリックリンクも追跡）
            if not item.is_dir():
                continue

            # スキルの検証
            validation_result = SkillValidator.validate(item, strict=False)

            if validation_result.valid:
                # source フィールドの生成
                if scope == SkillScope.GLOBAL:
                    # グローバルスキル: ~/.claude/skills/{skill_name}
                    source = f"local:~/.claude/skills/{item.name}"
                else:
                    # プロジェクトスキル: .claude/skills/{skill_name}
                    source = f"local:.claude/skills/{item.name}"

                # メタデータから name と description を取得
                name = validation_result.metadata.get('name', item.name)
                description = validation_result.metadata.get('description', '')

                discovered_skill = DiscoveredSkill(
                    name=name,
                    description=description,
                    path=item,
                    scope=scope,
                    source=source
                )
                result.discovered_skills.append(discovered_skill)
            else:
                # 検証失敗: スキップリストに追加
                error_msg = ', '.join(validation_result.errors) if validation_result.errors else 'Unknown error'
                result.skipped_dirs.append((item, error_msg))

        return result

    def discover_all(self) -> DiscoveryResult:
        """
        グローバルとプロジェクトスキルをすべて検出.

        Returns:
            DiscoveryResult: 両方のスコープから検出された結果を統合したもの
        """
        combined_result = DiscoveryResult()

        # グローバルスキルの検出
        global_skills_dir = Path.home() / '.claude' / 'skills'
        global_result = self.discover_from_directory(global_skills_dir, SkillScope.GLOBAL)
        combined_result.discovered_skills.extend(global_result.discovered_skills)
        combined_result.skipped_dirs.extend(global_result.skipped_dirs)

        # プロジェクトスキルの検出
        project_skills_dir = Path('.claude') / 'skills'
        project_result = self.discover_from_directory(project_skills_dir, SkillScope.PROJECT)
        combined_result.discovered_skills.extend(project_result.discovered_skills)
        combined_result.skipped_dirs.extend(project_result.skipped_dirs)

        return combined_result
