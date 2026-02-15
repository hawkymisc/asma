"""Filesystem-based discovery for installed agent skills."""
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, List

from asma.models.skill import SkillScope

AgentType = Literal["claude", "codex"]


@dataclass(frozen=True)
class InstalledSkill:
    """Represents one discovered installed skill directory."""

    name: str
    agent: AgentType
    scope: SkillScope
    path: Path
    has_skill_md: bool


class InstalledSkillScanner:
    """Discover installed skills from project-local directories."""

    def __init__(self, base_path: Path | None = None) -> None:
        self.base_path = base_path or Path.cwd()

    def scan_project_skills(self) -> List[InstalledSkill]:
        """Scan `.claude/skills` and `.codex/skills` under the project root."""
        discovered: List[InstalledSkill] = []
        scan_targets: list[tuple[AgentType, Path]] = [
            ("claude", self.base_path / ".claude/skills"),
            ("codex", self.base_path / ".codex/skills"),
        ]

        for agent, skills_dir in scan_targets:
            if not skills_dir.exists() or not skills_dir.is_dir():
                continue

            for child in sorted(skills_dir.iterdir(), key=lambda p: p.name):
                if not child.is_dir():
                    continue
                discovered.append(
                    InstalledSkill(
                        name=child.name,
                        agent=agent,
                        scope=SkillScope.PROJECT,
                        path=child,
                        has_skill_md=(child / "SKILL.md").exists(),
                    )
                )

        return discovered
