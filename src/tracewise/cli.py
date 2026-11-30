from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from tracewise.project import (
    GitRepositoryNotFoundError,
    WorkspaceAlreadyExistsError,
    find_git_root,
    initialize_project,
)

app = typer.Typer(add_completion=False, no_args_is_help=True)


@app.command()
def init(
    path: Annotated[
        Path,
        typer.Argument(help="Path inside the target Git repository."),
    ] = Path("."),
) -> None:
    try:
        root = find_git_root(path)
        workspace = initialize_project(root)
    except GitRepositoryNotFoundError:
        typer.echo("Tracewise init requires a Git repository.", err=True)
        raise typer.Exit(code=1) from None
    except WorkspaceAlreadyExistsError as error:
        typer.echo(f"Tracewise workspace already exists at {error.filename}.", err=True)
        raise typer.Exit(code=1) from None

    typer.echo(f"Initialized Tracewise workspace at {workspace}.")
