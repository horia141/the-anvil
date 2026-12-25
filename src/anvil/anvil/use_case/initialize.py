"""The use case for initializing a project: its first change settles what it should be."""

from dataclasses import dataclass

from anvil.changes import start_change
from anvil.projects import ProjectError, find_project, is_initialized
from anvil.use_case.make_change import (
    ChangeError,
    ChangeMaker,
    ChangeResult,
    ChangeUI,
    Question,
)

ABOUT = Question(
    "What is the application?",
    "Its name, what it does and for whom, and what the first version has to have.",
    required=True,
)
DESIGN = Question(
    "How should it look and feel?",
    "Such as the mood, the colors, or something it should be like. Leave it empty to keep "
    "to the template.",
)
STACK = Question(
    "What should it be made with?",
    "Such as what to use or avoid, and where its data is kept. Leave it empty to keep to "
    "the template.",
)
LEGAL = Question(
    "What are the legal aspects?",
    "Such as the license, who owns it, and personal data. Leave it empty to decide later.",
)


@dataclass(frozen=True)
class InitializeArgs:
    """What to initialize, within which limits. What is `None` is asked for."""

    project: str
    max_budget_usd: float
    model: str
    about: str | None = None
    design: str | None = None
    stack: str | None = None
    legal: str | None = None


class InitializeUseCase:
    """Settle with the user what a project should be, and have the agent build it."""

    def __init__(self, ui: ChangeUI) -> None:
        """Set up for somebody at this interface."""
        self._ui = ui

    def execute(self, args: InitializeArgs) -> ChangeResult:
        """Make the first change, or go on with it if it was not approved yet.

        `KeyboardInterrupt` and `EOFError` from the user's answers come through.
        """
        project = find_project(args.project)
        if is_initialized(project):
            raise ProjectError(
                f"'{args.project}' is initialized already. Use `improve` to change it."
            )
        maker = ChangeMaker(self._ui, project, args.max_budget_usd, args.model)
        change = maker.pick_unfinished()
        if change is None:
            self._ui.show_step("1 of 4: Say what you want")
            change = start_change(project, self._get_brief(args), "initial")
        return maker.make(change)

    def _get_brief(self, args: InitializeArgs) -> str:
        """What the user wants, for the agent. Asks for what is not in the arguments."""
        answers = []
        for question, answer in (
            (ABOUT, args.about),
            (DESIGN, args.design),
            (STACK, args.stack),
            (LEGAL, args.legal),
        ):
            text = self._ui.ask_text(question) if answer is None else answer
            if question.required and not text.strip():
                raise ChangeError("Say what the application is. It cannot be empty.")
            answers.append(
                f"## {question.title}\n\n{text.strip() or '(The user left this open.)'}"
            )
        return "\n\n".join(answers)
