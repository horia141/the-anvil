"""Tests for the steps of initializing, with a scripted agent and user."""

from collections.abc import Callable
from pathlib import Path
from types import TracebackType
from typing import Any, Self

import pytest
from claude_agent_sdk import Message

from anvil import projects
from anvil.projects import ProjectError
from anvil.session import Outcome, SessionConfig, Status
from anvil.use_case import initialize
from anvil.use_case.initialize import (
    Files,
    InitializeArgs,
    InitializeError,
    InitializeUseCase,
    Question,
)

# What one run of the agent does to the project, and how it ends.
type Turn = Callable[[Path], Outcome]

ARGS = InitializeArgs("demo", 1.0, "a-model", "A todo list", "Calm", "", "MIT")


class FakeView:
    interactive = True

    def __init__(self) -> None:
        self.outcomes: list[Outcome] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def show(self, message: Message) -> None: ...

    def ask(self, question: dict[str, Any]) -> str | list[str]:
        return ""

    def approve(self, tool: str, tool_input: dict[str, Any], reason: str) -> bool:
        return False

    def show_outcome(self, outcome: Outcome) -> None:
        self.outcomes.append(outcome)


class FakeUI:
    """Approves everything, but for the wishes it has for a part, in order."""

    def __init__(self, interactive: bool = True) -> None:
        self.interactive = interactive
        self.wishes: dict[str, list[str]] = {}
        self.asked: list[str] = []
        self.reviewed: list[tuple[str, Files]] = []
        self.view = FakeView()

    def show_step(self, title: str) -> None: ...

    def ask_text(self, question: Question) -> str:
        self.asked.append(question.title)
        return "An answer"

    def review(self, part: str, files: Files) -> str | None:
        self.reviewed.append((part, files))
        wishes = self.wishes.get(part)
        return wishes.pop(0) if wishes else None

    def open_session(self, config: SessionConfig) -> FakeView:
        return self.view


class Agent:
    """Stands in for the agent. Does the turns it is given, and records its use."""

    def __init__(self) -> None:
        self.turns: list[Turn] = []
        self.uses: list[tuple[str, SessionConfig, str]] = []

    def run(self, use: str, config: SessionConfig, prompt: str) -> Outcome:
        self.uses.append((use, config, prompt))
        turn = self.turns.pop(0) if self.turns else lambda _: done()
        return turn(config.cwd)


def done(cost_usd: float = 0.1) -> Outcome:
    return Outcome(Status.COMPLETED, cost_usd=cost_usd)


def writes(path: str, text: str) -> Turn:
    def turn(project: Path) -> Outcome:
        (project / path).write_text(text)
        return done()

    return turn


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(projects, "WORKS_DIR", tmp_path)
    return projects.create_project("demo")


@pytest.fixture
def agent(monkeypatch: pytest.MonkeyPatch) -> Agent:
    fake = Agent()

    class FakeSession:
        def __init__(self, config: SessionConfig, ui: object) -> None:
            self.config = config

        async def describe(self, prompt: str) -> Outcome:
            # Nothing is settled while it is still being described.
            assert not projects.is_initialized(self.config.cwd)
            return fake.run("describe", self.config, prompt)

        async def improve(self, prompt: str) -> Outcome:
            assert projects.is_initialized(self.config.cwd)
            return fake.run("improve", self.config, prompt)

    monkeypatch.setattr(initialize, "AgentSession", FakeSession)
    return fake


def test_it_describes_has_it_approved_and_builds(project: Path, agent: Agent) -> None:
    ui = FakeUI()
    result = InitializeUseCase(ui).execute(ARGS)
    assert result.initialized
    assert result.outcome.status is Status.COMPLETED
    assert projects.is_initialized(project)
    assert [use for use, _, _ in agent.uses] == ["describe", "improve"]
    assert [part for part, _ in ui.reviewed] == ["spec", "design", "stack", "legal"]
    assert set(ui.reviewed[2][1]) == {"stack/README.md", "stack/components.yaml"}
    assert len(ui.view.outcomes) == 2
    for _, config, prompt in agent.uses:
        assert config.model == "a-model"
        assert all(said in prompt for said in ("A todo list", "Calm", "MIT", "open"))


@pytest.mark.usefixtures("project", "agent")
def test_it_asks_only_for_what_is_not_given() -> None:
    ui = FakeUI()
    InitializeUseCase(ui).execute(InitializeArgs("demo", 1.0, "m", design=""))
    assert ui.asked == [
        "What is the application?",
        "What should it be made with?",
        "What are the legal aspects?",
    ]


@pytest.mark.usefixtures("project")
def test_it_describes_again_until_all_is_approved(agent: Agent) -> None:
    ui = FakeUI()
    ui.wishes = {"design": ["Make it blue", "Bluer"]}
    agent.turns = [
        lambda _: done(),
        writes("design/README.md", "Blue"),
        writes("design/README.md", "Very blue"),
    ]
    InitializeUseCase(ui).execute(ARGS)
    uses = [use for use, _, _ in agent.uses]
    assert uses == ["describe", "describe", "describe", "improve"]
    assert "Make it blue" in agent.uses[1][2]
    assert "Bluer" in agent.uses[2][2]
    # What was approved, and did not change, is not shown again.
    assert ui.reviewed[4:] == [
        ("design", {"design/README.md": "Blue"}),
        ("design", {"design/README.md": "Very blue"}),
    ]


@pytest.mark.usefixtures("project")
def test_what_changed_after_its_approval_needs_another(agent: Agent) -> None:
    ui = FakeUI()
    ui.wishes = {"legal": ["Use the GPL"]}
    agent.turns = [lambda _: done(), writes("spec/features/new.md", "New")]
    InitializeUseCase(ui).execute(ARGS)
    assert ui.reviewed[4] == ("spec", {"spec/features/new.md": "New"})
    # Nothing came of the wish, so it is shown as it is.
    assert ui.reviewed[5] == ui.reviewed[3]
    assert len(ui.reviewed) == 6


def test_a_file_that_the_agent_emptied_is_removed(project: Path, agent: Agent) -> None:
    ui = FakeUI()
    ui.wishes = {"spec": ["Without search"]}
    agent.turns = [
        writes("spec/features/search.md", "Search"),
        writes("spec/features/search.md", ""),
    ]
    InitializeUseCase(ui).execute(ARGS)
    assert not (project / "spec/features/search.md").exists()
    assert (project / "spec/features/.gitkeep").exists()
    assert ui.reviewed[4] == ("spec", {"spec/features/search.md": None})


def test_it_stops_if_the_agent_cannot_describe(project: Path, agent: Agent) -> None:
    ui = FakeUI()
    agent.turns = [lambda _: Outcome(Status.INTERRUPTED)]
    result = InitializeUseCase(ui).execute(ARGS)
    assert not result.initialized
    assert result.outcome.status is Status.INTERRUPTED
    assert not projects.is_initialized(project)
    assert not ui.reviewed


def test_it_stays_settled_if_the_building_fails(project: Path, agent: Agent) -> None:
    agent.turns = [lambda _: done(), lambda _: Outcome(Status.FAILED)]
    result = InitializeUseCase(FakeUI()).execute(ARGS)
    assert result.initialized
    assert result.outcome.status is Status.FAILED
    assert projects.is_initialized(project)


@pytest.mark.usefixtures("project")
def test_all_runs_share_the_budget(agent: Agent) -> None:
    ui = FakeUI()
    ui.wishes = {"spec": ["More"]}
    agent.turns = [lambda _: done(0.25), lambda _: done(0.8)]
    result = InitializeUseCase(ui).execute(ARGS)
    # The second one went over it, so there is nothing left to build with.
    assert [config.max_budget_usd for _, config, _ in agent.uses] == [1.0, 0.75]
    assert result.initialized
    assert result.outcome.status is Status.OUT_OF_BUDGET
    assert ui.view.outcomes[-1] is result.outcome


def test_it_happens_only_once(project: Path, agent: Agent) -> None:
    projects.mark_initialized(project)
    with pytest.raises(ProjectError, match="initialized already"):
        InitializeUseCase(FakeUI()).execute(ARGS)
    assert not agent.uses


@pytest.mark.usefixtures("project")
def test_it_needs_somebody_to_approve(agent: Agent) -> None:
    with pytest.raises(InitializeError, match="somebody"):
        InitializeUseCase(FakeUI(interactive=False)).execute(ARGS)
    assert not agent.uses


@pytest.mark.usefixtures("project")
def test_it_needs_to_know_what_the_application_is(agent: Agent) -> None:
    with pytest.raises(InitializeError, match="empty"):
        InitializeUseCase(FakeUI()).execute(InitializeArgs("demo", 1.0, "m", " "))
    assert not agent.uses
