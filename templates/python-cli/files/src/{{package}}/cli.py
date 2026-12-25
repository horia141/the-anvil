"""The commands, and what they show."""

from importlib.metadata import version
from typing import Annotated

import typer
from rich.console import Console

app = typer.Typer(no_args_is_help=True)
console = Console()


def show_version(wanted: bool) -> None:
    """Print the version and stop, if that is what was asked for."""
    if wanted:
        console.print(version("{{package}}"), highlight=False)
        raise typer.Exit


@app.callback()
def main(
    _version: Annotated[
        bool,
        typer.Option(
            "--version", callback=show_version, is_eager=True, help="Show the version."
        ),
    ] = False,
) -> None:
    """The {{name}} command."""
