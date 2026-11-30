from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from uuid import uuid4


def build_snapshot(root: Path) -> Path:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True
    )
    files = []
    for raw_path in result.stdout.split(b"\0"):
        if raw_path:
            relative_path = Path(raw_path.decode())
            if relative_path.name != ".env" and ".tracewise" not in relative_path.parts:
                content = (root / relative_path).read_bytes()
                files.append(
                    {
                        "path": relative_path.as_posix(),
                        "sha256": hashlib.sha256(content).hexdigest(),
                        "bytes": len(content),
                    }
                )
    snapshot_id = str(uuid4())
    snapshot_directory = root / ".tracewise" / "context" / "snapshots" / snapshot_id
    snapshot_directory.mkdir(parents=True)
    manifest_path = snapshot_directory / "manifest.json"
    manifest_path.write_text(
        json.dumps({"id": snapshot_id, "files": files}, indent=2) + "\n"
    )
    (root / ".tracewise" / "context" / "current.toml").write_text(
        f'[snapshot]\nid = "{snapshot_id}"\n'
    )
    return manifest_path
