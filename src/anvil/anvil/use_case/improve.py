"""The use case for improving a project: work out a change, and have it approved and made."""

from dataclasses import dataclass

from anvil.changes import start_change
from anvil.projects import find_initialized_project
from anvil.use_case.make_change import (
    ChangeError,
    ChangeMaker,
    ChangeResult,
    ChangeUI,
    Question,
)

CHANGE = Question(
    "What should change?",
    "What it is about, for whom, and anything you already know about how it should be.",
    required=True,
)


@dataclass(frozen=True)
class ImproveArgs:
    """What to improve about which project, within which limits. `None` is asked for."""

    project: str
    max_budget_usd: float
    model: str
    prompt: str | None = None


class ImproveUseCase:
    """Settle with the user how a project should change, and have the agent build it."""

    def __init__(self, ui: ChangeUI) -> None:
        """Set up for somebody at this interface."""
        self._ui = ui

    def execute(self, args: ImproveArgs) -> ChangeResult:
        """Make a new change, or go on with one that was not finished.

        `KeyboardInterrupt` and `EOFError` from the user's answers come through.
        """
        project = find_initialized_project(args.project)
        maker = ChangeMaker(self._ui, project, args.max_budget_usd, args.model)
        change = maker.pick_unfinished()
        if change is None:
            self._ui.show_step("1 of 4: Say what you want")
            wish = self._ui.ask_text(CHANGE) if args.prompt is None else args.prompt
            if not wish.strip():
                raise ChangeError("Say what should change. It cannot be empty.")
            change = start_change(project, wish.strip())
        return maker.make(change)
