from __future__ import annotations

import json
import subprocess
import tomllib
from pathlib import Path
from uuid import UUID

from pytest import MonkeyPatch
from typer.testing import CliRunner

from tracewise.cli import app

runner = CliRunner()


def create_repository(path: Path) -> Path:
    (path / ".git").mkdir(parents=True)
    return path


def test_init_creates_a_project_local_workspace(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = create_repository(tmp_path / "agent-project")
    monkeypatch.chdir(repository)

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 0
    workspace = repository / ".tracewise"
    config = tomllib.loads((workspace / "config.toml").read_text())
    assert config["project"]["display_name"] == "agent-project"
    assert UUID(config["project"]["id"])
    assert config["project"]["schema_version"] == 1
    assert config["project"]["include_paths"] == ["."]
    assert config["project"]["exclude_paths"] == []
    assert config["project"]["redacted_fields"] == []
    assert config["project"]["supabase_url_env"] == "SUPABASE_URL"
    assert config["project"]["supabase_key_env"] == "SUPABASE_ANON_KEY"
    for directory in ("context", "traces", "cases", "candidates", "cache"):
        assert (workspace / directory).is_dir()


def test_init_adds_a_tracewise_gitignore_section_without_replacing_rules(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = create_repository(tmp_path / "agent-project")
    ignore_path = repository / ".gitignore"
    ignore_path.write_text("node_modules/\n")
    monkeypatch.chdir(repository)

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 0
    assert ignore_path.read_text() == "node_modules/\n\n# Tracewise\n.tracewise/\n"


def test_init_requires_a_git_repository(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 1
    assert "Git repository" in result.output
    assert not (tmp_path / ".tracewise").exists()


def test_init_never_overwrites_an_existing_workspace(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = create_repository(tmp_path / "agent-project")
    config_path = repository / ".tracewise" / "config.toml"
    config_path.parent.mkdir()
    config_path.write_text("user-owned configuration")
    monkeypatch.chdir(repository)

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 1
    assert "already exists" in result.output
    assert config_path.read_text() == "user-owned configuration"


def test_doctor_reports_a_valid_local_configuration(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = create_repository(tmp_path / "agent-project")
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "configuration is valid" in result.output


def test_doctor_reports_an_invalid_local_configuration(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = create_repository(tmp_path / "agent-project")
    config_path = repository / ".tracewise" / "config.toml"
    config_path.parent.mkdir()
    config_path.write_text("[project]\nschema_version = 'invalid'\n")
    monkeypatch.chdir(repository)

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 1
    assert "Invalid Tracewise configuration" in result.output


def test_context_build_creates_a_redacted_file_snapshot(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "agent.py").write_text("print('hello')\n")
    (repository / ".env").write_text("API_KEY=not-for-snapshots\n")
    subprocess.run(["git", "add", "agent.py", "-f", ".env"], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    result = runner.invoke(app, ["context", "build"])

    assert result.exit_code == 0
    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    manifest_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "manifest.json"
    )
    manifest = json.loads(manifest_path.read_text())
    assert [entry["path"] for entry in manifest["files"]] == ["agent.py"]


def test_context_build_extracts_python_symbols_with_provenance(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "agent.py").write_text(
        "class Agent:\n"
        "    def run(self) -> None:\n"
        "        return None\n\n\n"
        "def helper() -> str:\n"
        "    return 'ok'\n"
    )
    subprocess.run(["git", "add", "agent.py"], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    graph_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "graph.jsonl"
    )
    entities = [json.loads(line) for line in graph_path.read_text().splitlines()]
    assert [
        (entity["name"], entity["kind"], entity["line"]) for entity in entities
    ] == [
        ("Agent", "class", 1),
        ("Agent.run", "method", 2),
        ("helper", "function", 6),
    ]


def test_context_build_extracts_python_import_relationships(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "agent.py").write_text("import json\nfrom pathlib import Path\n")
    subprocess.run(["git", "add", "agent.py"], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    graph_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "graph.jsonl"
    )
    entities = [json.loads(line) for line in graph_path.read_text().splitlines()]
    assert [
        (entity["name"], entity["kind"], entity["line"]) for entity in entities
    ] == [
        ("json", "import", 1),
        ("pathlib.Path", "import", 2),
    ]


def test_context_build_pins_the_git_commit_when_available(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.test"], cwd=repository, check=True
    )
    subprocess.run(
        ["git", "config", "user.name", "Tracewise Test"], cwd=repository, check=True
    )
    (repository / "agent.py").write_text("pass\n")
    subprocess.run(["git", "add", "agent.py"], cwd=repository, check=True)
    subprocess.run(["git", "commit", "-m", "fixture"], cwd=repository, check=True)
    expected_commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    manifest_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "manifest.json"
    )
    assert json.loads(manifest_path.read_text())["git_commit"] == expected_commit


def test_context_build_honors_tracewiseignore(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "agent.py").write_text("pass\n")
    (repository / "private.py").write_text("pass\n")
    (repository / ".tracewiseignore").write_text("private.py\n")
    subprocess.run(
        ["git", "add", "agent.py", "private.py", ".tracewiseignore"],
        cwd=repository,
        check=True,
    )
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    manifest_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "manifest.json"
    )
    paths = [entry["path"] for entry in json.loads(manifest_path.read_text())["files"]]
    assert paths == [".tracewiseignore", "agent.py"]


def test_context_build_honors_tracewiseignore_globs(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "fixtures").mkdir()
    (repository / "fixtures" / "trace.py").write_text("pass\n")
    (repository / "agent.py").write_text("pass\n")
    (repository / ".tracewiseignore").write_text("fixtures/**\n")
    subprocess.run(["git", "add", "."], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    manifest_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "manifest.json"
    )
    paths = [entry["path"] for entry in json.loads(manifest_path.read_text())["files"]]
    assert paths == [".tracewiseignore", "agent.py"]


def test_context_build_honors_configured_exclusions(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "agent.py").write_text("pass\n")
    subprocess.run(["git", "add", "agent.py"], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0
    config_path = repository / ".tracewise" / "config.toml"
    config_path.write_text(
        config_path.read_text().replace(
            "exclude_paths = []", 'exclude_paths = ["agent.py"]'
        )
    )

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    manifest_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "manifest.json"
    )
    assert json.loads(manifest_path.read_text())["files"] == []


def test_context_build_honors_configured_include_paths(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "src").mkdir()
    (repository / "src" / "agent.py").write_text("pass\n")
    (repository / "tool.py").write_text("pass\n")
    subprocess.run(["git", "add", "."], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0
    config_path = repository / ".tracewise" / "config.toml"
    config_path.write_text(
        config_path.read_text().replace(
            'include_paths = ["."]', 'include_paths = ["src/**"]'
        )
    )

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    manifest_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "manifest.json"
    )
    paths = [entry["path"] for entry in json.loads(manifest_path.read_text())["files"]]
    assert paths == ["src/agent.py"]


def test_context_build_reuses_an_unchanged_snapshot(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "agent.py").write_text("pass\n")
    subprocess.run(["git", "add", "agent.py"], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["context", "build"]).exit_code == 0
    current_path = repository / ".tracewise" / "context" / "current.toml"
    first_snapshot = tomllib.loads(current_path.read_text())["snapshot"]["id"]

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    assert tomllib.loads(current_path.read_text())["snapshot"]["id"] == first_snapshot


def test_context_build_creates_a_new_snapshot_after_a_file_change(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    source_path = repository / "agent.py"
    source_path.write_text("value = 1\n")
    subprocess.run(["git", "add", "agent.py"], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["context", "build"]).exit_code == 0
    current_path = repository / ".tracewise" / "context" / "current.toml"
    first_snapshot = tomllib.loads(current_path.read_text())["snapshot"]["id"]
    source_path.write_text("value = 2\n")

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    assert tomllib.loads(current_path.read_text())["snapshot"]["id"] != first_snapshot


def test_context_build_records_python_parse_failures(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "broken.py").write_text("def broken(:\n")
    subprocess.run(["git", "add", "broken.py"], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    manifest_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "manifest.json"
    )
    assert json.loads(manifest_path.read_text())["parse_errors"] == [
        {"path": "broken.py", "line": 1}
    ]


def test_context_build_extracts_direct_python_calls(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "agent.py").write_text(
        "def helper() -> None:\n    return None\n\n\ndef run() -> None:\n    helper()\n"
    )
    subprocess.run(["git", "add", "agent.py"], cwd=repository, check=True)
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0

    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    graph_path = (
        repository
        / ".tracewise"
        / "context"
        / "snapshots"
        / current["snapshot"]["id"]
        / "graph.jsonl"
    )
    entities = [json.loads(line) for line in graph_path.read_text().splitlines()]
    assert {
        "source": "run",
        "target": "helper",
        "kind": "calls",
        "line": 6,
        "path": "agent.py",
    } in entities


def test_traces_import_jsonl_persists_a_redacted_snapshot_pinned_report(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    repository = tmp_path / "agent-project"
    repository.mkdir()
    subprocess.run(["git", "init"], cwd=repository, check=True)
    (repository / "agent.py").write_text("pass\n")
    subprocess.run(["git", "add", "agent.py"], cwd=repository, check=True)
    trace_path = repository / "trace.jsonl"
    trace_path.write_text(
        json.dumps(
            {
                "run_id": "run-1",
                "event_type": "model_call",
                "api_key": "sensitive",
            }
        )
        + "\n"
    )
    monkeypatch.chdir(repository)
    assert runner.invoke(app, ["init"]).exit_code == 0
    config_path = repository / ".tracewise" / "config.toml"
    config_path.write_text(
        config_path.read_text().replace(
            "redacted_fields = []", 'redacted_fields = ["api_key"]'
        )
    )
    assert runner.invoke(app, ["context", "build"]).exit_code == 0

    result = runner.invoke(app, ["traces", "import-jsonl", "trace.jsonl"])

    assert result.exit_code == 0
    assert "Imported 1 trace event" in result.output
    imports_path = repository / ".tracewise" / "traces" / "imports"
    report_paths = list(imports_path.glob("*.json"))
    assert len(report_paths) == 1
    report = json.loads(report_paths[0].read_text())
    current = tomllib.loads(
        (repository / ".tracewise" / "context" / "current.toml").read_text()
    )
    assert report["snapshot_id"] == current["snapshot"]["id"]
    assert report["events"][0]["metadata"] == {"api_key": "[REDACTED]"}
