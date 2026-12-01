from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class TraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    span_id: str | None = None
    parent_span_id: str | None = None
    snapshot_id: str | None = None
    source_line: int | None = None
    event_type: str
    provider: str | None = None
    model: str | None = None
    metadata: dict[str, object] = Field(default_factory=dict)


class TraceImportReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: UUID
    source_path: str
    snapshot_id: str
    imported_at: datetime
    events: tuple[TraceEvent, ...]
    invalid_lines: list[int]
    duplicate_lines: list[int]


class TraceImportStore(Protocol):
    def save(self, report: TraceImportReport) -> Path: ...


@dataclass(frozen=True)
class LocalTraceImportStore:
    root: Path

    def save(self, report: TraceImportReport) -> Path:
        report_path = (
            self.root / ".tracewise" / "traces" / "imports" / f"{report.id}.json"
        )
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(report.model_dump(mode="json"), indent=2) + "\n"
        )
        return report_path


def import_jsonl(
    path: Path, redacted_fields: set[str] | None = None
) -> list[TraceEvent]:
    return [
        normalize_event(json.loads(line), redacted_fields or set())
        for line in path.read_text().splitlines()
        if line.strip()
    ]


def import_jsonl_with_report(path: Path) -> tuple[list[TraceEvent], list[int]]:
    events: list[TraceEvent] = []
    invalid_lines: list[int] = []
    for line_number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            events.append(
                normalize_event(json.loads(line), set(), source_line=line_number)
            )
        except (json.JSONDecodeError, ValueError):
            invalid_lines.append(line_number)
    return events, invalid_lines


def ingest_jsonl(
    path: Path,
    snapshot_id: str,
    redacted_fields: set[str] | None = None,
) -> TraceImportReport:
    events: list[TraceEvent] = []
    invalid_lines: list[int] = []
    duplicate_lines: list[int] = []
    fingerprints: set[str] = set()
    for line_number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            event = normalize_event(
                json.loads(line),
                redacted_fields or set(),
                snapshot_id=snapshot_id,
                source_line=line_number,
            )
        except (json.JSONDecodeError, ValueError):
            invalid_lines.append(line_number)
            continue
        fingerprint = event_fingerprint(event)
        if fingerprint in fingerprints:
            duplicate_lines.append(line_number)
            continue
        fingerprints.add(fingerprint)
        events.append(event)
    return TraceImportReport(
        id=uuid4(),
        source_path=path.name,
        snapshot_id=snapshot_id,
        imported_at=datetime.now(UTC),
        events=tuple(events),
        invalid_lines=invalid_lines,
        duplicate_lines=duplicate_lines,
    )


def write_import_report(root: Path, report: TraceImportReport) -> Path:
    return LocalTraceImportStore(root).save(report)


def normalize_event(
    record: object,
    redacted_fields: set[str],
    snapshot_id: str | None = None,
    source_line: int | None = None,
) -> TraceEvent:
    if not isinstance(record, dict):
        raise ValueError("Trace records must be JSON objects.")
    fields = {
        "run_id",
        "span_id",
        "parent_span_id",
        "snapshot_id",
        "event_type",
        "provider",
        "model",
    }
    metadata = {
        name: "[REDACTED]" if name in redacted_fields else value
        for name, value in record.items()
        if name not in fields
    }
    values = {name: value for name, value in record.items() if name in fields}
    if snapshot_id is not None:
        values["snapshot_id"] = snapshot_id
    if source_line is not None:
        values["source_line"] = source_line
    return TraceEvent.model_validate(values | {"metadata": metadata})


def event_fingerprint(event: TraceEvent) -> str:
    payload = json.dumps(
        event.model_dump(mode="json", exclude={"source_line"}),
        sort_keys=True,
        separators=(",", ":"),
    )
    return sha256(payload.encode()).hexdigest()
