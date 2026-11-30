from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from tracewise.config import ProjectConfig, load_project_config, render_project_config

WORKSPACE_DIRECTORIES = ("context", "traces", "cases", "candidates", "cache")
GITIGNORE_SECTION = "# Tracewise\n.tracewise/\n"


class GitRepositoryNotFoundError(ValueError):
    pass


class WorkspaceAlreadyExistsError(FileExistsError):
    pass


class WorkspaceNotFoundError(FileNotFoundError):
    pass


def find_git_root(start: Path) -> Path:
    resolved_start = start.resolve()
    for candidate in (resolved_start, *resolved_start.parents):
        if (candidate / ".git").exists():
            return candidate
    raise GitRepositoryNotFoundError(resolved_start)


def initialize_project(root: Path) -> Path:
    workspace = root / ".tracewise"
    if workspace.exists():
        raise WorkspaceAlreadyExistsError(workspace)

    workspace.mkdir()
    for directory in WORKSPACE_DIRECTORIES:
        (workspace / directory).mkdir()

    config = ProjectConfig.model_validate(
        {
            "id": uuid4(),
            "display_name": root.name,
        }
    )
    (workspace / "config.toml").write_text(render_project_config(config))
    add_workspace_to_gitignore(root)
    return workspace


def load_initialized_project(root: Path) -> ProjectConfig:
    config_path = root / ".tracewise" / "config.toml"
    if not config_path.is_file():
        raise WorkspaceNotFoundError(config_path)
    return load_project_config(config_path)


def add_workspace_to_gitignore(root: Path) -> None:
    ignore_path = root / ".gitignore"
    existing = ignore_path.read_text() if ignore_path.exists() else ""
    if GITIGNORE_SECTION in existing or ".tracewise/" in existing.splitlines():
        return

    separator = "" if not existing else "\n" if existing.endswith("\n") else "\n\n"
    ignore_path.write_text(f"{existing}{separator}{GITIGNORE_SECTION}")
