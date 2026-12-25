"""The use case for asking about a project: pass the question on to the agent."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass

from anvil.projects import find_project
from anvil.session import AgentSession, Outcome, SessionConfig, SessionView


@dataclass(frozen=True)
class AskArgs:
    """What to ask about which project, within which limits."""

    project: str
    question: str
    max_budget_usd: float
    model: str


class AskUseCase:
    """Have the agent answer a question about a project, without changing it."""

    def __init__(self, open_session: Callable[[SessionConfig], SessionView]) -> None:
        """Set up with what shows a run of the agent."""
        self._open_session = open_session

    def execute(self, args: AskArgs) -> Outcome:
        """Run the agent once, and show it from start to end."""
        project = find_project(args.project)
        config = SessionConfig(project, args.max_budget_usd, args.model)
        view = self._open_session(config)
        with view:
            outcome = asyncio.run(AgentSession(config, view).ask(args.question))
        view.show_outcome(outcome)
        return outcome
