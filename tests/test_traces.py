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
