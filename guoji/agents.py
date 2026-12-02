"""Supported AI agents and where their guoji integration lives."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import templates


def _global_base(kind: str) -> Path:
    if kind == "config":
        config_home = os.environ.get("XDG_CONFIG_HOME")
        return Path(config_home) if config_home else Path.home() / ".config"
    return Path.home()


@dataclass(frozen=True)
class Agent:
    id: str
    title: str
    project_path: tuple[str, ...]
    global_path: tuple[str, ...]
    global_base: str
    render: Callable[[], str]

    def target(self, root: Path, global_: bool) -> Path:
        if global_:
            return _global_base(self.global_base).joinpath(*self.global_path)
        return root.joinpath(*self.project_path)


AGENTS: tuple[Agent, ...] = (
    Agent(
        id="opencode",
        title="OpenCode",
        project_path=(".opencode", "commands", "guoji.md"),
        global_path=("opencode", "commands", "guoji.md"),
        global_base="config",
        render=templates.opencode_command,
    ),
    Agent(
        id="claude",
        title="Claude Code",
        project_path=(".claude", "commands", "guoji.md"),
        global_path=(".claude", "commands", "guoji.md"),
        global_base="home",
        render=templates.claude_command,
    ),
    Agent(
        id="codex",
        title="Codex",
        project_path=(".codex", "skills", "guoji", "SKILL.md"),
        global_path=(".codex", "skills", "guoji", "SKILL.md"),
        global_base="home",
        render=templates.codex_skill,
    ),
)


def by_id(agent_id: str) -> Agent | None:
    for agent in AGENTS:
        if agent.id == agent_id:
            return agent
    return None


def parse_ids(raw: str) -> list[Agent] | None:
    """Parse ``"opencode,claude"`` into agents. Returns None on a bad token."""

    chosen: list[Agent] = []
    for token in raw.replace(",", " ").split():
        agent = by_id(token.strip().lower())
        if agent is None:
            return None
        if agent not in chosen:
            chosen.append(agent)
    return chosen
