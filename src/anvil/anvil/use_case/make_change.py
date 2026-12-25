"""How a project gets changed, from what the user wants to code that does it.

This is what initializing and improving have in common: the agent works the change out, the
user approves that, and the agent builds it. It knows nothing of terminals, or of how the
agent works.
"""

import asyncio
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Protocol

from anvil.changes import (
    DOCUMENTS,
    PRD,
    Change,
    ChangeStatus,
    list_changes,
    mark_change,
    name_change,
    read_documents,
)
from anvil.projects import is_initialized, mark_initialized
from anvil.session import AgentSession, Outcome, SessionConfig, SessionView, Status


@dataclass(frozen=True)
class Question:
    """Something that the user has to say in their own words."""

    title: str
    hint: str
    required: bool = False


class ChangeError(Exception):
    """It cannot start, for a reason in words meant for the user."""


@dataclass(frozen=True)
class ChangeResult:
    """How the last run of the agent ended, and how far the change got."""

    outcome: Outcome
    change: Change


class ChangeUI(Protocol):
    """What this needs from whoever wants the change."""

    @property
    def interactive(self) -> bool:
        """Whether there is somebody who can answer and approve."""

    def show_step(self, title: str) -> None:
        """Say which step comes now."""

    def choose_change(self, unfinished: list[Change]) -> Change | None:
        """Have the user pick a change to go on with, or `None` for a new one."""

    def ask_text(self, question: Question) -> str:
        """Have the user say something. Never empty if the question is required."""

    def review(self, title: str, text: str | None) -> str | None:
        """Show a document, and have the user approve it (`None`) or say what to change.

        There is no text if the document was there before, and is gone now.
        """

    def open_session(self, config: SessionConfig) -> SessionView:
        """What shows a run of the agent."""


class ChangeMaker:
    """Takes a change to a project from where it is to its end.

    All runs of the agent share one budget.
    """

    def __init__(
        self, ui: ChangeUI, project: Path, max_budget_usd: float, model: str
    ) -> None:
        """Set up for one project. There has to be somebody who can approve."""
        if not ui.interactive:
            raise ChangeError(
                "This needs somebody at the terminal, to approve the change before it is "
                "made."
            )
        self._ui = ui
        self._project = project
        self._left_usd = max_budget_usd
        self._model = model

    def pick_unfinished(self) -> Change | None:
        """Have the user pick a change that was not finished, if there are any."""
        unfinished = [
            change
            for change in list_changes(self._project)
            if change.status is not ChangeStatus.DONE
        ]
        return self._ui.choose_change(unfinished) if unfinished else None

    def make(self, change: Change) -> ChangeResult:
        """Do the steps that are left, or stop after the first that does not work out.

        `KeyboardInterrupt` and `EOFError` from the user's answers come through.
        """
        if change.status is ChangeStatus.DRAFT:
            outcome, change = self._draft(change)
            if outcome is not None:
                return ChangeResult(outcome, change)
            change = mark_change(change, ChangeStatus.APPROVED)

        # Before the code, as it is settled now what the project should be. If the code
        # does not get finished, `improve` can go on with it.
        if not is_initialized(self._project):
            mark_initialized(self._project)
        self._ui.show_step("4 of 4: Build it")
        outcome = self._run(
            lambda session, prompt: session.improve(prompt), build_prompt(change)
        )
        if outcome.status is Status.COMPLETED:
            change = mark_change(change, ChangeStatus.DONE)
        return ChangeResult(outcome, change)

    def _draft(self, change: Change) -> tuple[Outcome | None, Change]:
        """Have the agent work the change out until the user approves all of it.

        Returns how the agent's run ended if that is what stopped it.
        """
        first = not is_initialized(self._project)
        shown: dict[str, str | None] = {}
        approved: set[str] = set()
        wishes: dict[str, str] = {}
        # What is there already was left from before, and only has to be approved.
        prompt = draft_prompt(change, first=first)
        ready = PRD in read_documents(change)
        while True:
            if not ready:
                self._ui.show_step(f"2 of 4: Work it out{' again' if wishes else ''}")
                outcome = self._run_draft(change, prompt)
                if outcome.status is not Status.COMPLETED:
                    return outcome, change
            ready = False
            change = name_change(change)
            self._ui.show_step(f"3 of 4: Approve it, in {change.path}")
            documents = read_documents(change)
            wishes = {}
            for name, title in DOCUMENTS.items():
                text = documents.get(name)
                if text is None and name not in shown:
                    continue  # This change does without it.
                # What was approved counts only for as long as it stays the same.
                if name in approved and text == shown[name]:
                    continue
                wish = self._ui.review(title, text)
                shown[name] = text
                if wish is None:
                    approved.add(name)
                else:
                    approved.discard(name)
                    wishes[name] = wish
            if not wishes:
                return None, change
            prompt = revise_prompt(change, wishes, first=first)

    def _run_draft(self, change: Change, prompt: str) -> Outcome:
        """Have the agent write the documents of a change, and nothing else."""
        files = [f"{change.path}/{name}" for name in DOCUMENTS]
        return self._run(
            lambda session, prompt: session.draft(prompt, files),
            prompt,
            drafting=change,
        )

    def _run(
        self,
        use: Callable[[AgentSession, str], Coroutine[None, None, Outcome]],
        prompt: str,
        drafting: Change | None = None,
    ) -> Outcome:
        """Use the agent, and show it from start to end.

        If it was to draft a change, it failed if there is no PRD afterwards.
        """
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
        if outcome.status is Status.COMPLETED and drafting:
            if PRD not in read_documents(drafting):
                outcome = replace(
                    outcome, status=Status.FAILED, detail="The agent wrote no PRD."
                )
        view.show_outcome(outcome)
        return outcome


FIRST_CHANGE = (
    "This is the first change of the project, which settles what the application is. So "
    "write all three documents, and cover all of spec, design, stack and legal. What is "
    "in there now is what the project's template says about any application of its type. "
    "Say what stays, what it becomes for this one, and what does not apply.\n\n"
    "If the project has an application of its own already, and not just the template's "
    "example, describe that one as it works now, also where you would have done it "
    "differently. Change only what the user asks for."
)


def draft_prompt(change: Change, *, first: bool) -> str:
    """Has the agent write the documents of a change."""
    return "\n\n".join(
        [
            f"Work out the change that the user wants, and write it to {change.path}/{PRD}, "
            "and to design.md and adr.md next to it if they are needed.",
            *([FIRST_CHANGE] if first else []),
            f"# What the user said\n\n{change.brief}",
        ]
    )


def revise_prompt(change: Change, wishes: dict[str, str], *, first: bool) -> str:
    """Has the agent rewrite what the user did not approve."""
    wanted = "\n\n".join(f"## {name}\n\n{wish}" for name, wish in wishes.items())
    return "\n\n".join(
        [
            f"The documents in {change.path} are there, but the user wants something else "
            "in the ones below. Change that, and touch the others only where they would "
            "disagree otherwise.",
            f"# What the user wants to be different\n\n{wanted}",
            *([FIRST_CHANGE] if first else []),
            f"# What the user said at the start\n\n{change.brief}",
        ]
    )


def build_prompt(change: Change) -> str:
    """Has the agent build what was approved."""
    documents = "\n\n".join(
        f'<document path="{change.path}/{name}">\n{text.strip()}\n</document>'
        for name, text in read_documents(change).items()
    )
    return (
        "Make the change that is described in the documents below. The user approved them, "
        "so follow them, and do something else only where they turn out not to work. Say "
        "so at the end if you did.\n\n"
        "1. Put what they say into spec, design, stack and legal, each where it belongs, "
        'and replace what is no longer true there, such as every "nothing here yet" that '
        "they answer. In spec, each feature is a file in spec/features, and each concept "
        "one in spec/concepts, with a link from spec/README.md. If one of the four folders "
        "is missing, make it, with a README.md. Don't copy the documents themselves "
        "there: a prd.md, design.md or adr.md is only for the change.\n"
        "2. Have the code do it, and check that it does.\n\n"
        "Some of it may be there already, from an attempt that was stopped. Leave "
        f"{change.path} as it is: it is the record of what was approved.\n\n"
        "Build on the code and the README that are there. If they are only the example of "
        "the project's template, replace what does not belong to this application, "
        "including names and texts that users see. If they are an application of its own "
        "already, keep it, and change only what this is about. If the documents name a "
        "license that the project does not have yet, add its text as LICENSE, and put it "
        "where the packages of this language note theirs.\n\n"
        f"{documents}\n\n"
        f"# What the user said at the start\n\n{change.brief}"
    )
