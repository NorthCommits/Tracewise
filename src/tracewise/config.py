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
    include_paths: list[str] = Field(default_factory=lambda: ["."])
    exclude_paths: list[str] = Field(default_factory=list)
    redacted_fields: list[str] = Field(default_factory=list)
    supabase_url_env: str = "SUPABASE_URL"
    supabase_key_env: str = "SUPABASE_ANON_KEY"


def render_project_config(config: ProjectConfig) -> str:
    return "\n".join(
        (
            "[project]",
            f"schema_version = {config.schema_version}",
            f'id = "{config.id}"',
            f"display_name = {json.dumps(config.display_name)}",
            f"include_paths = {json.dumps(config.include_paths)}",
            f"exclude_paths = {json.dumps(config.exclude_paths)}",
            f"redacted_fields = {json.dumps(config.redacted_fields)}",
            f"supabase_url_env = {json.dumps(config.supabase_url_env)}",
            f"supabase_key_env = {json.dumps(config.supabase_key_env)}",
            "",
        )
    )


def load_project_config(path: Path) -> ProjectConfig:
    contents = tomllib.loads(path.read_text())
    return ProjectConfig.model_validate(contents.get("project", {}))
