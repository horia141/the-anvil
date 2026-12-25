"""The use case for removing a project: have the user confirm it, then delete it."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from anvil.projects import find_project, remove_project


@dataclass(frozen=True)
class RemoveArgs:
    """Which project to remove."""

    project: str


class RemoveUseCase:
    """Delete a project for good, but never without asking."""

    def __init__(self, confirm: Callable[[Path, int], bool]) -> None:
        """Set up with what has the user confirm it.

        It gets the folder and how many files are in it, and says whether to go on.
        """
        self._confirm = confirm

    def execute(self, args: RemoveArgs) -> bool:
        """Remove the project if the user confirms it. Returns whether they did."""
        path = find_project(args.project)
        files = sum(1 for file in path.rglob("*") if not file.is_dir())
        if not self._confirm(path, files):
            return False
        remove_project(args.project)
        return True
