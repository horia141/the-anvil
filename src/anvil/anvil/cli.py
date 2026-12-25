"""The `anvil` command."""

import math
from enum import StrEnum
from functools import partial
from pathlib import Path
from typing import Annotated

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.prompt import Confirm
from rich.table import Table
from rich.text import Text

from anvil.projects import (
    NotInitializedError,
    ProjectError,
    find_initialized_project,
)
from anvil.session import Outcome, Status
from anvil.templates import DEFAULT_TEMPLATE, TemplateError
from anvil.terminal import TerminalInitializeUI, TerminalUI, count
from anvil.use_case.ask import AskArgs, AskUseCase
from anvil.use_case.create import CreateArgs, CreateUseCase
from anvil.use_case.improve import ImproveArgs, ImproveUseCase
from anvil.use_case.initialize import (
    InitializeArgs,
    InitializeError,
    InitializeUseCase,
)
from anvil.use_case.list_templates import ListTemplatesUseCase
from anvil.use_case.remove import RemoveArgs, RemoveUseCase

SECRETS_FILE = Path(__file__).resolve().parents[3] / "secrets" / "Config.secrets"

app = typer.Typer(no_args_is_help=True)
console = Console()

PROJECT_HELP = "The name of a folder in the-works."


def check_initialized(project: str) -> str:
    """Refuse a project for which it is not settled yet what it should be."""
    try:
        find_initialized_project(project)
    except NotInitializedError as error:
        raise typer.BadParameter(
            f"{error} First say what it should be with: anvil initialize {project}",
            param_hint="PROJECT",
        ) from None
    except ProjectError as error:
        raise typer.BadParameter(str(error), param_hint="PROJECT") from None
    return project


Project = Annotated[str, typer.Argument(help=PROJECT_HELP)]
# Improving checks this itself. It is also checked as an argument, so that nobody types a
# prompt only to be refused after it.
InitializedProject = Annotated[
    str, typer.Argument(help=PROJECT_HELP, callback=check_initialized)
]
MaxBudgetUsd = Annotated[
    float,
    typer.Option(
        envvar="ANVIL_MAX_BUDGET_USD",
        help="Stop the agent once it has spent this much.",
    ),
]


class Model(StrEnum):
    """The Claude models that the agent can use, from cheap to capable."""

    HAIKU = "claude-haiku-5-5"
    SONNET = "claude-sonnet-5-6"
    OPUS = "claude-opus-5-6"


ModelOption = Annotated[
    Model, typer.Option(envvar="ANVIL_MODEL", help="The Claude model the agent uses.")
]
DEFAULT_MODEL = Model.HAIKU


@app.callback()
def main() -> None:
    """Create projects, say what they should be, improve them, and ask about them.

    Settings are environment variables: ANTHROPIC_API_KEY, ANVIL_MAX_BUDGET_USD and
    ANVIL_MODEL. They can also go in secrets/Config.secrets, but the environment wins.
    """
    load_dotenv(SECRETS_FILE, override=False)


@app.command()
def templates() -> None:
    """List the templates that a new project can start from."""
    table = Table(box=None, padding=(0, 2, 0, 0))
    for heading in ("Template", "Version", "Description"):
        table.add_column(heading, header_style="dim")
    try:
        for template in ListTemplatesUseCase().execute():
            name = Text(template.name, style="bold")
            table.add_row(name, Text(template.version), Text(template.description))
    except TemplateError as error:
        raise typer.BadParameter(str(error), param_hint="templates") from None
    console.print(table)


@app.command()
def create(
    project: Project,
    template: Annotated[
        str,
        typer.Option(
            "--template",
            "-t",
            help="What to start from. `anvil templates` lists what there is.",
        ),
    ] = DEFAULT_TEMPLATE,
) -> None:
    """Create a new project from a template."""
    try:
        path = CreateUseCase().execute(CreateArgs(project, template))
    except ProjectError as error:
        raise typer.BadParameter(str(error), param_hint="PROJECT") from None
    except TemplateError as error:
        raise typer.BadParameter(str(error), param_hint="--template") from None
    console.print(Text(f"✔ Created {path}", style="green"))
    console.print(Text(f"Say what it should be with: anvil initialize {project}"))


@app.command()
def initialize(
    project: Project,
    about: Annotated[
        str | None,
        typer.Option(help="What the application is: its name, what it does, for whom."),
    ] = None,
    design: Annotated[
        str | None, typer.Option(help="How it should look and feel.")
    ] = None,
    stack: Annotated[
        str | None, typer.Option(help="What it should be made with.")
    ] = None,
    legal: Annotated[
        str | None, typer.Option(help="The license, who owns it, and personal data.")
    ] = None,
    max_budget_usd: MaxBudgetUsd = 1.0,
    model: ModelOption = DEFAULT_MODEL,
) -> None:
    """Say what a project should be, approve how the agent puts it, and have it built.

    Asks for what the options leave out. An empty one is left to the template.
    """
    check_budget(max_budget_usd)
    use_case = InitializeUseCase(TerminalInitializeUI(console))
    args = InitializeArgs(
        project, max_budget_usd, model.value, about, design, stack, legal
    )
    try:
        result = use_case.execute(args)
    except ProjectError as error:
        raise typer.BadParameter(str(error), param_hint="PROJECT") from None
    except InitializeError as error:
        raise typer.BadParameter(str(error)) from None
    except (KeyboardInterrupt, EOFError):
        console.print(Text(f"\nStopped. {project} is not initialized.", style="yellow"))
        raise typer.Exit(130) from None
    if result.initialized and result.outcome.status is not Status.COMPLETED:
        console.print(
            "What it should be is settled, but not all of it is built. Go on with:"
        )
        prompt = "Build what the spec describes and is not there yet"
        console.print(Text(f'anvil improve {project} --prompt "{prompt}"'))
    exit_as(result.outcome)


@app.command()
def ask(
    project: Project,
    prompt: Annotated[
        str,
        typer.Option("--prompt", "-p", prompt=True, help="What to find out."),
    ],
    max_budget_usd: MaxBudgetUsd = 1.0,
    model: ModelOption = DEFAULT_MODEL,
) -> None:
    """Have an agent answer a question about a project, without changing it."""
    check_prompt(prompt)
    check_budget(max_budget_usd)
    use_case = AskUseCase(partial(TerminalUI, console))
    try:
        outcome = use_case.execute(
            AskArgs(project, prompt, max_budget_usd, model.value)
        )
    except ProjectError as error:
        raise typer.BadParameter(str(error), param_hint="PROJECT") from None
    exit_as(outcome)


@app.command()
def improve(
    project: InitializedProject,
    prompt: Annotated[
        str,
        typer.Option("--prompt", "-p", prompt=True, help="What to improve."),
    ],
    max_budget_usd: MaxBudgetUsd = 1.0,
    model: ModelOption = DEFAULT_MODEL,
) -> None:
    """Have an agent improve an initialized project, without supervision."""
    check_prompt(prompt)
    check_budget(max_budget_usd)
    use_case = ImproveUseCase(partial(TerminalUI, console))
    try:
        outcome = use_case.execute(
            ImproveArgs(project, prompt, max_budget_usd, model.value)
        )
    except ProjectError as error:
        raise typer.BadParameter(str(error), param_hint="PROJECT") from None
    exit_as(outcome)


@app.command()
def remove(project: Project) -> None:
    """Remove a project for good, after asking."""
    try:
        removed = RemoveUseCase(confirm_removal).execute(RemoveArgs(project))
    except ProjectError as error:
        raise typer.BadParameter(str(error), param_hint="PROJECT") from None
    if not removed:
        console.print("Nothing was removed.")
        raise typer.Exit(1)
    console.print(Text(f"✔ Removed {project}", style="green"))


def confirm_removal(path: Path, files: int) -> bool:
    """Say what is about to be deleted, and ask whether to go on."""
    console.print(Text(f"This deletes {path}, with {count(files, 'file')} in it."))
    console.print("It cannot be undone: the-works is not in git.", style="yellow")
    return Confirm.ask("Remove it?", console=console, default=False)


def check_prompt(prompt: str) -> None:
    """Refuse a prompt that says nothing."""
    if not prompt.strip():
        raise typer.BadParameter("It cannot be empty.", param_hint="--prompt")


def check_budget(max_budget_usd: float) -> None:
    """Refuse a budget that is not an amount."""
    if not (math.isfinite(max_budget_usd) and max_budget_usd > 0):
        raise typer.BadParameter(
            "It has to be more than 0.", param_hint="ANVIL_MAX_BUDGET_USD"
        )


def exit_as(outcome: Outcome) -> None:
    """Exit with a code that says how a run of the agent went."""
    if outcome.status is Status.INTERRUPTED:
        raise typer.Exit(130)
    if outcome.status is not Status.COMPLETED:
        raise typer.Exit(1)
