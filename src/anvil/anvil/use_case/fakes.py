"""Stand-ins for the agent and the user, for the tests of the use cases."""

from collections.abc import Callable
from pathlib import Path
from types import TracebackType
from typing import Self

from claude_agent_sdk import Message

from anvil.changes import Change
from anvil.projects import is_initialized
from anvil.session import Outcome, SessionConfig, Status
from anvil.use_case.make_change import Question

# What one run of the agent does to the project, and how it ends.
type Turn = Callable[[Path], Outcome]


class FakeView:
    """Records how each run ended."""

    interactive = True

    def __init__(self) -> None:
        """Set up without any runs."""
        self.outcomes: list[Outcome] = []

    def __enter__(self) -> Self:
        """Do nothing."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Do nothing."""

    def show(self, message: Message) -> None:
        """Do nothing."""

    def ask(self, question: dict[str, object]) -> str | list[str]:
        """Say nothing."""
        return ""

    def approve(self, tool: str, tool_input: dict[str, object], reason: str) -> bool:
        """Refuse it."""
        return False

    def show_outcome(self, outcome: Outcome) -> None:
        """Record it."""
        self.outcomes.append(outcome)


class FakeUI:
    """Approves everything, but for the wishes it has for a document, in order."""

    def __init__(self, *, interactive: bool = True) -> None:
        """Set up without any wishes."""
        self.interactive = interactive
        self.wishes: dict[str, list[str]] = {}
        self.goes_on_with: str | None = None
        self.offered: list[str] = []
        self.asked: list[str] = []
        self.reviewed: list[tuple[str, str | None]] = []
        self.view = FakeView()

    def show_step(self, title: str) -> None:
        """Do nothing."""

    def choose_change(self, unfinished: list[Change]) -> Change | None:
        """Pick the one it was told to go on with."""
        self.offered = [change.path for change in unfinished]
        for change in unfinished:
            if change.path == self.goes_on_with:
                return change
        return None

    def ask_text(self, question: Question) -> str:
        """Record what was asked."""
        self.asked.append(question.title)
        return "An answer"

    def review(self, title: str, text: str | None) -> str | None:
        """Record what was shown, and say the next wish for it, if there is one."""
        self.reviewed.append((title, text))
        wishes = self.wishes.get(title)
        return wishes.pop(0) if wishes else None

    def open_session(self, config: SessionConfig) -> FakeView:
        """Use the same one for each run."""
        return self.view


class FakeAgent:
    """Does the turns it is given, and records how it was used.

    Without a turn for it, it writes all documents of a draft, and builds nothing.
    """

    def __init__(self) -> None:
        """Set up without any turns."""
        self.turns: list[Turn] = []
        self.uses: list[tuple[str, SessionConfig, str]] = []

    @property
    def kinds(self) -> list[str]:
        """What it was used for, in order."""
        return [kind for kind, _, _ in self.uses]

    def session(self, config: SessionConfig, ui: object) -> "FakeSession":
        """What takes the place of `AgentSession`."""
        return FakeSession(self, config)

    def run(self, turn: Turn, kind: str, config: SessionConfig, prompt: str) -> Outcome:
        """Do the next turn, or else this one."""
        self.uses.append((kind, config, prompt))
        return (self.turns.pop(0) if self.turns else turn)(config.cwd)


class FakeSession:
    """An `AgentSession` of the fake agent."""

    def __init__(self, agent: FakeAgent, config: SessionConfig) -> None:
        """Set up for one run."""
        self._agent = agent
        self._config = config

    async def draft(self, prompt: str, files: list[str]) -> Outcome:
        """Write documents."""

        def turn(project: Path) -> Outcome:
            for file in files:
                (project / file).write_text(f"# The {Path(file).stem}\n")
            return done()

        return self._agent.run(turn, "draft", self._config, prompt)

    async def improve(self, prompt: str) -> Outcome:
        """Build, which happens only once it is settled what the project should be."""
        assert is_initialized(self._config.cwd)
        return self._agent.run(lambda _: done(), "improve", self._config, prompt)


def done(cost_usd: float = 0.1) -> Outcome:
    """A run that went well."""
    return Outcome(Status.COMPLETED, cost_usd=cost_usd)


def writes(**documents: str) -> Turn:
    """A turn that writes documents of the newest change, such as `prd="# Title"`."""

    def turn(project: Path) -> Outcome:
        folder = max((project / "changes").iterdir())
        for name, text in documents.items():
            (folder / f"{name}.md").write_text(text)
        return done()

    return turn
