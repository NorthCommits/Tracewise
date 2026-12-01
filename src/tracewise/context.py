from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import subprocess
import tomllib
from pathlib import Path
from uuid import uuid4


def build_snapshot(
    root: Path,
    include_paths: set[str] | None = None,
    excluded_paths: set[str] | None = None,
) -> Path:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True
    )
    files = []
    entities = []
    parse_errors = []
    ignored_paths = tracewise_ignored_paths(root)
    include_paths = include_paths or {"."}
    excluded_paths = excluded_paths or set()
    for raw_path in result.stdout.split(b"\0"):
        if raw_path:
            relative_path = Path(raw_path.decode())
            if (
                relative_path.name != ".env"
                and ".tracewise" not in relative_path.parts
                and not is_tracewise_ignored(relative_path, ignored_paths)
                and not is_tracewise_ignored(relative_path, excluded_paths)
                and is_included(relative_path, include_paths)
            ):
                content = (root / relative_path).read_bytes()
                files.append(
                    {
                        "path": relative_path.as_posix(),
                        "sha256": hashlib.sha256(content).hexdigest(),
                        "bytes": len(content),
                    }
                )
                if relative_path.suffix == ".py":
                    parse_error = python_parse_error(relative_path, content)
                    if parse_error is None:
                        entities.extend(extract_python_symbols(relative_path, content))
                    else:
                        parse_errors.append(parse_error)
    manifest = {
        "git_commit": git_commit(root),
        "files": files,
        "parse_errors": parse_errors,
    }
    checksum = hashlib.sha256(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    current_path = root / ".tracewise" / "context" / "current.toml"
    if current_path.is_file():
        current = tomllib.loads(current_path.read_text()).get("snapshot", {})
        current_id = current.get("id")
        if current_id and current.get("checksum") == checksum:
            return (
                root
                / ".tracewise"
                / "context"
                / "snapshots"
                / current_id
                / "manifest.json"
            )

    snapshot_id = str(uuid4())
    snapshot_directory = root / ".tracewise" / "context" / "snapshots" / snapshot_id
    snapshot_directory.mkdir(parents=True)
    manifest_path = snapshot_directory / "manifest.json"
    manifest_path.write_text(
        json.dumps({"id": snapshot_id, "checksum": checksum, **manifest}, indent=2)
        + "\n"
    )
    (snapshot_directory / "graph.jsonl").write_text(
        "".join(json.dumps(entity) + "\n" for entity in entities)
    )
    current_path.write_text(
        f'[snapshot]\nid = "{snapshot_id}"\nchecksum = "{checksum}"\n'
    )
    return manifest_path


def tracewise_ignored_paths(root: Path) -> set[str]:
    ignore_path = root / ".tracewiseignore"
    if not ignore_path.is_file():
        return set()
    return {
        line
        for line in (item.strip() for item in ignore_path.read_text().splitlines())
        if line and not line.startswith("#")
    }


def is_tracewise_ignored(path: Path, patterns: set[str]) -> bool:
    return any(fnmatch.fnmatch(path.as_posix(), pattern) for pattern in patterns)


def is_included(path: Path, patterns: set[str]) -> bool:
    return "." in patterns or is_tracewise_ignored(path, patterns)


def git_commit(root: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError:
        return None
    return result.stdout.strip()


def extract_python_symbols(path: Path, content: bytes) -> list[dict[str, object]]:
    try:
        tree = ast.parse(content.decode(), filename=path.as_posix())
    except (SyntaxError, UnicodeDecodeError):
        return []

    extractor = PythonSymbolExtractor(path)
    extractor.visit(tree)
    return extractor.entities


def python_parse_error(path: Path, content: bytes) -> dict[str, object] | None:
    try:
        ast.parse(content.decode(), filename=path.as_posix())
    except SyntaxError as error:
        return {"path": path.as_posix(), "line": error.lineno or 0}
    except UnicodeDecodeError:
        return {"path": path.as_posix(), "line": 0}
    return None


class PythonSymbolExtractor(ast.NodeVisitor):
    def __init__(self, path: Path) -> None:
        self.path = path.as_posix()
        self.class_names: list[str] = []
        self.function_names: list[str] = []
        self.entities: list[dict[str, object]] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.entities.append(
            {
                "name": self.qualified_name(node.name),
                "kind": "class",
                "line": node.lineno,
                "path": self.path,
            }
        )
        self.class_names.append(node.name)
        self.generic_visit(node)
        self.class_names.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        name = self.qualified_name(node.name)
        self.entities.append(
            {
                "name": name,
                "kind": "method" if self.class_names else "function",
                "line": node.lineno,
                "path": self.path,
            }
        )
        self.function_names.append(name)
        self.generic_visit(node)
        self.function_names.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Call(self, node: ast.Call) -> None:
        if self.function_names and isinstance(node.func, ast.Name):
            self.entities.append(
                {
                    "source": self.function_names[-1],
                    "target": node.func.id,
                    "kind": "calls",
                    "line": node.lineno,
                    "path": self.path,
                }
            )
        self.generic_visit(node)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.entities.append(
                {
                    "name": alias.name,
                    "kind": "import",
                    "line": node.lineno,
                    "path": self.path,
                }
            )

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            name = ".".join(part for part in (node.module, alias.name) if part)
            self.entities.append(
                {
                    "name": name,
                    "kind": "import",
                    "line": node.lineno,
                    "path": self.path,
                }
            )

    def qualified_name(self, name: str) -> str:
        return ".".join((*self.class_names, name))
