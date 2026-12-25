"""The use case for creating a project from a template."""

from dataclasses import dataclass
from pathlib import Path

from anvil.projects import create_project
from anvil.templates import DEFAULT_TEMPLATE


@dataclass(frozen=True)
class CreateArgs:
    """What to call the project, and what to start it from."""

    project: str
    template: str = DEFAULT_TEMPLATE


class CreateUseCase:
    """Start a new project, which is not initialized yet."""

    def execute(self, args: CreateArgs) -> Path:
        """Create the project. Returns its folder."""
        return create_project(args.project, args.template)
