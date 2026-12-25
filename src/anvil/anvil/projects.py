"""The projects in `the-works`."""

import re
import shutil
from pathlib import Path

import yaml

from anvil.templates import DEFAULT_TEMPLATE, copy_template, find_template

WORKS_DIR = Path(__file__).resolve().parents[3] / "the-works"

# No separators and no leading dot or dash, so that a name is always a direct child
# of `the-works` and never looks like an option.
NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

# The folders that say what a project should be, in the order they are decided.
DESCRIPTION = ("spec", "design", "stack", "legal")

# What the Anvil knows about a project.
STATE_FILE = "anvil.yaml"


class ProjectError(Exception):
    """Something is wrong with a project, in words meant for the user."""


class NotInitializedError(ProjectError):
    """It is not settled yet what a project should be."""


def project_path(name: str) -> Path:
    """Where a project with this name goes, whether or not it exists."""
    if not NAME_PATTERN.fullmatch(name):
        raise ProjectError(
            f"'{name}' is not a valid project name. Use letters, digits, dots, "
            "dashes and underscores, starting with a letter or digit."
        )
    return WORKS_DIR / name


def find_project(name: str) -> Path:
    """The folder of an existing project."""
    path = project_path(name)
    # A link could lead the agent, or a removal, out of `the-works`.
    if path.is_symlink() or not path.is_dir():
        existing = ", ".join(list_projects()) or "none yet"
        raise ProjectError(f"There is no project '{name}'. Projects: {existing}.")
    return path


def list_projects() -> list[str]:
    """The names of all projects."""
    if not WORKS_DIR.is_dir():
        return []
    return sorted(
        path.name
        for path in WORKS_DIR.iterdir()
        if path.is_dir() and not path.is_symlink() and NAME_PATTERN.fullmatch(path.name)
    )


def create_project(name: str, template: str = DEFAULT_TEMPLATE) -> Path:
    """Make a new project from a template."""
    path = project_path(name)
    source = find_template(template)
    try:
        copy_template(source, path)
    except FileExistsError:
        raise ProjectError(f"'{name}' already exists.") from None
    origin = {"name": source.name, "version": source.version}
    write_state(path, {"initialized": False, "template": origin})
    return path


def is_initialized(project: Path) -> bool:
    """Whether it was settled what a project should be. If it doesn't say, it wasn't."""
    initialized = read_state(project).get("initialized", False)
    if not isinstance(initialized, bool):
        raise ProjectError(
            f"`initialized` in {project / STATE_FILE} has to be true or false."
        )
    return initialized


def find_initialized_project(name: str) -> Path:
    """The folder of an existing project, if it is settled what it should be."""
    path = find_project(name)
    if not is_initialized(path):
        raise NotInitializedError(f"'{name}' is not initialized yet.")
    return path


def mark_initialized(project: Path) -> None:
    """Note that it is settled what a project should be."""
    write_state(project, {**read_state(project), "initialized": True})


def read_state(project: Path) -> dict[str, object]:
    """What the Anvil knows about a project. Nothing, if it did not create it."""
    source = project / STATE_FILE
    try:
        data = yaml.safe_load(source.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ProjectError(f"Cannot read {source}: {error}") from None
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ProjectError(f"{source} has to have settings with names.")
    return data


def write_state(project: Path, state: dict[str, object]) -> None:
    """Replace what the Anvil knows about a project."""
    (project / STATE_FILE).write_text(
        "---\n# What the Anvil knows about this project. It writes this file itself.\n"
        + yaml.safe_dump(state),
        encoding="utf-8",
    )


def remove_project(name: str) -> None:
    """Delete a project for good."""
    shutil.rmtree(find_project(name))
