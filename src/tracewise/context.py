from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import subprocess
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
                    entities.extend(extract_python_symbols(relative_path, content))
    snapshot_id = str(uuid4())
    snapshot_directory = root / ".tracewise" / "context" / "snapshots" / snapshot_id
    snapshot_directory.mkdir(parents=True)
    manifest_path = snapshot_directory / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {"id": snapshot_id, "git_commit": git_commit(root), "files": files},
            indent=2,
        )
        + "\n"
    )
    (snapshot_directory / "graph.jsonl").write_text(
        "".join(json.dumps(entity) + "\n" for entity in entities)
    )
    (root / ".tracewise" / "context" / "current.toml").write_text(
        f'[snapshot]\nid = "{snapshot_id}"\n'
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
