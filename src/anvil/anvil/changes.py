"""The changes to a project: what was wanted, what was approved, and how far it got.

Each one is a folder in the project's `changes`, such as `changes/0002.due-dates`.
"""

import re
import unicodedata
from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import Path

import yaml

from anvil.projects import ProjectError

CHANGES_DIR = "changes"

# What the Anvil knows about a change, and what the user said at its start.
CHANGE_FILE = "change.yaml"
BRIEF_FILE = "brief.md"

# The documents of a change and what they are called, in the order they are decided. Only
# the first is always there.
PRD = "prd.md"
DOCUMENTS = {PRD: "PRD", "design.md": "design", "adr.md": "ADR"}

# Until the PRD gives it one.
NO_NAME = "unnamed"

FOLDER_PATTERN = re.compile(r"(\d{4,})\.([a-z0-9-]+)")


class ChangeStatus(StrEnum):
    """How far a change got."""

    DRAFT = "draft"
    APPROVED = "approved"
    DONE = "done"


@dataclass(frozen=True)
class Change:
    """One change to a project. The brief is what the user said they want."""

    folder: Path
    status: ChangeStatus
    brief: str

    @property
    def path(self) -> str:
        """Where it is in the project, such as `changes/0002.due-dates`."""
        return f"{CHANGES_DIR}/{self.folder.name}"


def list_changes(project: Path) -> list[Change]:
    """The changes that the Anvil made or is making to a project, oldest first."""
    return [
        read_change(folder)
        for _, folder in numbered_folders(project)
        if (folder / CHANGE_FILE).is_file()
    ]


def start_change(project: Path, brief: str, name: str = NO_NAME) -> Change:
    """Make the folder of a new change, with the next number."""
    number = max((number for number, _ in numbered_folders(project)), default=0) + 1
    folder = project / CHANGES_DIR / f"{number:04}.{name}"
    folder.mkdir(parents=True)
    (folder / BRIEF_FILE).write_text(f"{brief}\n", encoding="utf-8")
    return mark_change(Change(folder, ChangeStatus.DRAFT, brief), ChangeStatus.DRAFT)


def name_change(change: Change) -> Change:
    """Name a change after the title of its PRD, if it has no name yet."""
    number, _, name = change.folder.name.partition(".")
    if name != NO_NAME:
        return change
    title = re.search(r"^# (.+)$", read_documents(change).get(PRD, ""), re.MULTILINE)
    slug = slug_of(title[1]) if title else ""
    if not slug:
        return change
    folder = change.folder.with_name(f"{number}.{slug}")
    return replace(change, folder=change.folder.rename(folder))


def mark_change(change: Change, status: ChangeStatus) -> Change:
    """Note how far a change got."""
    (change.folder / CHANGE_FILE).write_text(
        "---\n# What the Anvil knows about this change. It writes this file itself.\n"
        + yaml.safe_dump({"status": status.value}),
        encoding="utf-8",
    )
    return replace(change, status=status)


def read_documents(change: Change) -> dict[str, str]:
    """The text of each document that is there. Removes those that the agent emptied."""
    documents = {}
    for name in DOCUMENTS:
        path = change.folder / name
        if path.is_symlink() or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if text.strip():
            documents[name] = text
        else:
            path.unlink()
    return documents


def read_change(folder: Path) -> Change:
    """Read what the Anvil knows about a change."""
    source = folder / CHANGE_FILE
    try:
        data = yaml.safe_load(source.read_text(encoding="utf-8"))
        brief = (folder / BRIEF_FILE).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ProjectError(f"Cannot read {folder}: {error}") from None
    try:
        return Change(folder, ChangeStatus(data["status"]), brief)
    except (KeyError, TypeError, ValueError):
        statuses = ", ".join(ChangeStatus)
        raise ProjectError(
            f"{source} has to have a `status` that is one of: {statuses}."
        ) from None


def numbered_folders(project: Path) -> list[tuple[int, Path]]:
    """The folders of all changes, also of those that somebody made by hand, in order."""
    changes = project / CHANGES_DIR
    # A link could lead the agent out of the project.
    if changes.is_symlink():
        raise ProjectError(f"{changes} cannot be a link.")
    if not changes.is_dir():
        return []
    return sorted(
        (int(match[1]), folder)
        for folder in changes.iterdir()
        if (match := FOLDER_PATTERN.fullmatch(folder.name))
        and folder.is_dir()
        and not folder.is_symlink()
    )


def slug_of(title: str) -> str:
    """The name of a folder for a title, such as `due-dates` for `Due dates`."""
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    words = re.findall(r"[a-z0-9]+", plain.lower().replace("'", ""))
    return "-".join(words[:6])
