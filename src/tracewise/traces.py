from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class TraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    event_type: str
    provider: str | None = None
    model: str | None = None
    metadata: dict[str, object] = Field(default_factory=dict)


def import_jsonl(
    path: Path, redacted_fields: set[str] | None = None
) -> list[TraceEvent]:
    return [
        normalize_event(json.loads(line), redacted_fields or set())
        for line in path.read_text().splitlines()
        if line.strip()
    ]


def normalize_event(record: dict[str, object], redacted_fields: set[str]) -> TraceEvent:
    fields = {"run_id", "event_type", "provider", "model"}
    metadata = {
        name: "[REDACTED]" if name in redacted_fields else value
        for name, value in record.items()
        if name not in fields
    }
    return TraceEvent.model_validate(
        {name: value for name, value in record.items() if name in fields}
        | {"metadata": metadata}
    )
