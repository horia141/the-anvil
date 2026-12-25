"""The use case for initializing a project: settle what it should be, then build it.

It coordinates the steps, and knows nothing of terminals or of how the agent works. The
steps go through `InitializeUI` and `AgentSession`.
"""

import asyncio
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import Protocol, Self

from anvil.projects import (
    DESCRIPTION,
    ProjectError,
    find_project,
    is_initialized,
    mark_initialized,
)
from anvil.session import AgentSession, Outcome, SessionConfig, SessionUI, Status

# The text of each file, by its path in the project. `None` if it was removed.
type Files = dict[str, str | None]


@dataclass(frozen=True)
class Question:
    """Something that the user has to say in their own words."""

    title: str
    hint: str
    required: bool = False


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


class InitializeError(Exception):
    """It cannot start, for a reason in words meant for the user."""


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


@dataclass(frozen=True)
class InitializeResult:
    """How the last run of the agent ended, and whether it got to be initialized."""

    outcome: Outcome
    initialized: bool


class SessionView(SessionUI, Protocol):
    """Shows one run of the agent, from start to end."""

    def __enter__(self) -> Self:
        """Start showing it."""

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Stop showing it."""

    def show_outcome(self, outcome: Outcome) -> None:
        """Show how it ended. Called once it is over."""


class InitializeUI(Protocol):
    """What this needs from whoever is initializing a project."""

    @property
    def interactive(self) -> bool:
        """Whether there is somebody who can answer and approve."""

    def show_step(self, title: str) -> None:
        """Say which step comes now."""

    def ask_text(self, question: Question) -> str:
        """Have the user say something. Never empty if the question is required."""

    def review(self, part: str, files: Files) -> str | None:
        """Show files, and have the user approve them (`None`) or say what to change."""

    def open_session(self, config: SessionConfig) -> SessionView:
        """What shows a run of the agent."""


class InitializeUseCase:
    """Settle with the user what a project should be, and have the agent build it.

    The agent describes the application, and the user approves that or has it changed, for
    as long as it takes. All runs of the agent share one budget.
    """

    def __init__(self, ui: InitializeUI) -> None:
        """Set up for somebody at this interface."""
        self._ui = ui

    def execute(self, args: InitializeArgs) -> InitializeResult:
        """Do all the steps, or stop after the first one that does not work out.

        `KeyboardInterrupt` and `EOFError` from the user's answers come through.
        """
        project = find_project(args.project)
        if is_initialized(project):
            raise ProjectError(
                f"'{args.project}' is initialized already. Use `improve` to change it."
            )
        if not self._ui.interactive:
            raise InitializeError(
                "Initializing a project needs somebody at the terminal, to approve what "
                "it will be."
            )

        self._ui.show_step("1 of 4: Say what you want")
        brief = self._get_brief(args)
        runner = _Runner(self._ui, project, args.max_budget_usd, args.model)
        outcome = self._describe(project, brief, runner)
        if outcome.status is not Status.COMPLETED:
            return InitializeResult(outcome, initialized=False)

        # Before the code, as this is settled now. If the code does not get finished,
        # `improve` can go on with it.
        mark_initialized(project)
        self._ui.show_step("4 of 4: Build it")
        return InitializeResult(
            runner.run(AgentSession.improve, build_prompt(brief)), initialized=True
        )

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
                raise InitializeError(
                    "Say what the application is. It cannot be empty."
                )
            answers.append(
                f"## {question.title}\n\n{text.strip() or '(The user left this open.)'}"
            )
        return "\n\n".join(answers)

    def _describe(self, project: Path, brief: str, runner: "_Runner") -> Outcome:
        """Have the agent describe the project until the user approves all of it."""
        self._ui.show_step("2 of 4: Describe it")
        shown: dict[str, Files] = {part: {} for part in DESCRIPTION}
        approved: set[str] = set()
        prompt = describe_prompt(brief)
        while True:
            outcome = runner.run(AgentSession.describe, prompt)
            if outcome.status is not Status.COMPLETED:
                return outcome
            self._ui.show_step("3 of 4: Approve it")
            wishes = {}
            for part in DESCRIPTION:
                files = read_part(project, part)
                # What was approved counts only for as long as it stays the same.
                if part in approved and files == shown[part]:
                    continue
                wish = self._ui.review(part, changes(shown[part], files) or files)
                shown[part] = files
                if wish is None:
                    approved.add(part)
                else:
                    approved.discard(part)
                    wishes[part] = wish
            if not wishes:
                return outcome
            self._ui.show_step("2 of 4: Describe it again")
            prompt = revise_prompt(brief, wishes)


class _Runner:
    """Runs the agent on a project, several times on one budget."""

    def __init__(
        self, ui: InitializeUI, project: Path, max_budget_usd: float, model: str
    ) -> None:
        self._ui = ui
        self._project = project
        self._left_usd = max_budget_usd
        self._model = model

    def run(
        self,
        use: Callable[[AgentSession, str], Coroutine[None, None, Outcome]],
        prompt: str,
    ) -> Outcome:
        """Use the agent, and show it from start to end."""
        config = SessionConfig(self._project, max(self._left_usd, 0), self._model)
        view = self._ui.open_session(config)
        if self._left_usd <= 0:
            outcome = Outcome(
                Status.OUT_OF_BUDGET, "The steps before this one used it all."
            )
        else:
            with view:
                outcome = asyncio.run(use(AgentSession(config, view), prompt))
        self._left_usd -= outcome.cost_usd or 0
        view.show_outcome(outcome)
        return outcome


def read_part(project: Path, part: str) -> Files:
    """The files of one part of the description. Removes those that the agent emptied."""
    files: Files = {}
    for path in sorted((project / part).rglob("*")):
        # Without hidden files, such as the .gitkeep that keeps an empty folder in git.
        if path.name.startswith(".") or path.is_symlink() or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if text.strip():
            files[str(path.relative_to(project))] = text
        else:
            path.unlink()
    return files


def changes(before: Files, after: Files) -> Files:
    """What is new, different or gone."""
    changed: Files = {
        path: text for path, text in after.items() if before.get(path) != text
    }
    return changed | {path: None for path in before if path not in after}


def describe_prompt(brief: str) -> str:
    """Has the agent write the first description."""
    return (
        "Describe the application that the user wants. This is what they said:\n\n"
        f"{brief}"
    )


def revise_prompt(brief: str, wishes: dict[str, str]) -> str:
    """Has the agent change what the user did not approve."""
    wanted = "\n\n".join(f"## {part}\n\n{wish}" for part, wish in wishes.items())
    return (
        "The description of the application is there, but the user wants changes in the "
        "parts below. Make them, and change the rest only where it would disagree "
        f"otherwise.\n\n{wanted}\n\n"
        f"# What the user said at the start\n\n{brief}"
    )


def build_prompt(brief: str) -> str:
    """Has the agent build what was approved."""
    return (
        "Build the first version of this application, with all that its description in "
        "spec, design, stack and legal has. The user just approved that, so follow it, "
        "and change it only where it turns out not to work. Say so at the end if you "
        "did.\n\n"
        "Build on the code and the README that are there. If they are only the example of "
        "the project's template, replace what does not belong to this application, "
        "including names and texts that users see. If they are an application of its own "
        "already, keep it, and change only where it differs from the description. If "
        "legal names a license, add its text as LICENSE, and put it where the packages of "
        "this language note theirs.\n\n"
        f"# What the user said at the start\n\n{brief}"
    )
