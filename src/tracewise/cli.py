from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from tracewise.project import (
    GitRepositoryNotFoundError,
    WorkspaceAlreadyExistsError,
    WorkspaceNotFoundError,
    find_git_root,
    initialize_project,
    load_initialized_project,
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
        typer.echo(f"Tracewise workspace already exists at {error}.", err=True)
        raise typer.Exit(code=1) from None

    typer.echo(f"Initialized Tracewise workspace at {workspace}.")


@app.command()
def doctor(
    path: Annotated[
        Path,
        typer.Argument(help="Path inside the target Git repository."),
    ] = Path("."),
) -> None:
    try:
        root = find_git_root(path)
        load_initialized_project(root)
    except GitRepositoryNotFoundError:
        typer.echo("Tracewise doctor requires a Git repository.", err=True)
        raise typer.Exit(code=1) from None
    except WorkspaceNotFoundError:
        typer.echo("Tracewise workspace is not initialized.", err=True)
        raise typer.Exit(code=1) from None
    except (OSError, tomllib.TOMLDecodeError, ValidationError):
        typer.echo("Invalid Tracewise configuration.", err=True)
        raise typer.Exit(code=1) from None

    typer.echo("Tracewise configuration is valid.")
