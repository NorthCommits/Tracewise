from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict


class TraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    event_type: str
    provider: str | None = None
    model: str | None = None


def import_jsonl(path: Path) -> list[TraceEvent]:
    return [
        TraceEvent.model_validate(json.loads(line))
        for line in path.read_text().splitlines()
        if line.strip()
    ]
