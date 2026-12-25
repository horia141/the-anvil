"""The use case for improving a project: pass the wish on to the agent."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass

from anvil.projects import find_initialized_project
from anvil.session import AgentSession, Outcome, SessionConfig, SessionView


@dataclass(frozen=True)
class ImproveArgs:
    """What to improve about which project, within which limits."""

    project: str
    prompt: str
    max_budget_usd: float
    model: str


class ImproveUseCase:
    """Have the agent change a project, once it is settled what that should be."""

    def __init__(self, open_session: Callable[[SessionConfig], SessionView]) -> None:
        """Set up with what shows a run of the agent."""
        self._open_session = open_session

    def execute(self, args: ImproveArgs) -> Outcome:
        """Run the agent once, and show it from start to end."""
        project = find_initialized_project(args.project)
        config = SessionConfig(project, args.max_budget_usd, args.model)
        view = self._open_session(config)
        with view:
            outcome = asyncio.run(AgentSession(config, view).improve(args.prompt))
        view.show_outcome(outcome)
        return outcome
