from __future__ import annotations

import json
from pathlib import Path


def test_jsonl_import_normalizes_a_run_and_model_call(tmp_path: Path) -> None:
    trace_path = tmp_path / "trace.jsonl"
    trace_path.write_text(
        json.dumps(
            {
                "run_id": "run-1",
                "event_type": "model_call",
                "provider": "example",
                "model": "model-1",
            }
        )
        + "\n"
    )

    from tracewise.traces import import_jsonl

    events = import_jsonl(trace_path)

    assert len(events) == 1
    assert events[0].run_id == "run-1"
    assert events[0].event_type == "model_call"
    assert events[0].provider == "example"


def test_jsonl_import_redacts_configured_fields(tmp_path: Path) -> None:
    trace_path = tmp_path / "trace.jsonl"
    trace_path.write_text(
        json.dumps(
            {
                "run_id": "run-1",
                "event_type": "model_call",
                "provider": "example",
                "api_key": "sensitive",
            }
        )
        + "\n"
    )

    from tracewise.traces import import_jsonl

    event = import_jsonl(trace_path, redacted_fields={"api_key"})[0]

    assert event.metadata == {"api_key": "[REDACTED]"}


def test_jsonl_import_reports_invalid_line_numbers(tmp_path: Path) -> None:
    trace_path = tmp_path / "trace.jsonl"
    trace_path.write_text('{"run_id":"run-1","event_type":"run"}\nnot-json\n')

    from tracewise.traces import import_jsonl_with_report

    events, invalid_lines = import_jsonl_with_report(trace_path)

    assert [event.run_id for event in events] == ["run-1"]
    assert invalid_lines == [2]


def test_jsonl_import_preserves_span_and_snapshot_provenance(tmp_path: Path) -> None:
    trace_path = tmp_path / "trace.jsonl"
    trace_path.write_text(
        json.dumps(
            {
                "run_id": "run-1",
                "span_id": "span-1",
                "parent_span_id": "root",
                "snapshot_id": "snapshot-1",
                "event_type": "tool_call",
            }
        )
        + "\n"
    )

    from tracewise.traces import import_jsonl

    event = import_jsonl(trace_path)[0]

    assert event.span_id == "span-1"
    assert event.parent_span_id == "root"
    assert event.snapshot_id == "snapshot-1"


def test_jsonl_ingestion_redacts_deduplicates_and_persists_a_report(
    tmp_path: Path,
) -> None:
    trace_path = tmp_path / "trace.jsonl"
    trace_path.write_text(
        "\n".join(
            (
                json.dumps(
                    {
                        "run_id": "run-1",
                        "event_type": "model_call",
                        "api_key": "sensitive",
                    }
                ),
                json.dumps(
                    {
                        "run_id": "run-1",
                        "event_type": "model_call",
                        "api_key": "sensitive",
                    }
                ),
                "not-json",
            )
        )
        + "\n"
    )

    from tracewise.traces import LocalTraceImportStore, TraceImportStore, ingest_jsonl

    report = ingest_jsonl(
        trace_path,
        snapshot_id="snapshot-1",
        redacted_fields={"api_key"},
    )
    store: TraceImportStore = LocalTraceImportStore(tmp_path)
    report_path = store.save(report)

    assert report.snapshot_id == "snapshot-1"
    assert report.invalid_lines == [3]
    assert report.duplicate_lines == [2]
    assert len(report.events) == 1
    assert report.events[0].source_line == 1
    assert report.events[0].metadata == {"api_key": "[REDACTED]"}
    saved_report = json.loads(report_path.read_text())
    assert saved_report["snapshot_id"] == "snapshot-1"
    assert saved_report["events"][0]["metadata"] == {"api_key": "[REDACTED]"}


def test_jsonl_ingestion_pins_events_to_the_supplied_snapshot(tmp_path: Path) -> None:
    trace_path = tmp_path / "trace.jsonl"
    trace_path.write_text(
        json.dumps(
            {
                "run_id": "run-1",
                "snapshot_id": "untrusted-snapshot",
                "event_type": "tool_call",
            }
        )
        + "\n"
    )

    from tracewise.traces import ingest_jsonl

    report = ingest_jsonl(trace_path, snapshot_id="snapshot-1")

    assert report.events[0].snapshot_id == "snapshot-1"
