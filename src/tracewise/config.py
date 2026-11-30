from __future__ import annotations

import json
import tomllib
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProjectConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: int = Field(default=1, ge=1)
    id: UUID
    display_name: str = Field(min_length=1, max_length=200)


def render_project_config(config: ProjectConfig) -> str:
    return "\n".join(
        (
            "[project]",
            f"schema_version = {config.schema_version}",
            f'id = "{config.id}"',
            f"display_name = {json.dumps(config.display_name)}",
            "",
        )
    )


def load_project_config(path: Path) -> ProjectConfig:
    contents = tomllib.loads(path.read_text())
    return ProjectConfig.model_validate(contents.get("project", {}))
