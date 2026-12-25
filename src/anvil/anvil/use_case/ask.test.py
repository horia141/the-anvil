"""Tests for asking about a project, with a scripted agent."""

from pathlib import Path
from types import TracebackType
from typing import Any, Self

import pytest
from claude_agent_sdk import Message

from anvil import projects
from anvil.projects import ProjectError
from anvil.session import Outcome, SessionConfig, Status
from anvil.use_case import ask
from anvil.use_case.ask import AskArgs, AskUseCase

ARGS = AskArgs("demo", "What is this?", 0.5, "a-model")


class FakeView:
    """Records what happens, in order."""

    interactive = True

    def __init__(self) -> None:
        self.events: list[object] = []

    def __enter__(self) -> Self:
        self.events.append("open")
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.events.append("close")

    def show(self, message: Message) -> None: ...

    def ask(self, question: dict[str, Any]) -> str | list[str]:
        return ""

    def approve(self, tool: str, tool_input: dict[str, Any], reason: str) -> bool:
        return False

    def show_outcome(self, outcome: Outcome) -> None:
        self.events.append(outcome)


@pytest.fixture(autouse=True)
def works(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(projects, "WORKS_DIR", tmp_path)
    return tmp_path


@pytest.mark.parametrize("status", [Status.COMPLETED, Status.OUT_OF_BUDGET])
def test_the_question_goes_to_the_agent(
    status: Status, works: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = FakeView()
    outcome = Outcome(status)

    class FakeSession:
        def __init__(self, config: SessionConfig, ui: object) -> None:
            assert config == SessionConfig(works / "demo", 0.5, "a-model")
            assert ui is view

        async def ask(self, question: str) -> Outcome:
            view.events.append(question)
            return outcome

    monkeypatch.setattr(ask, "AgentSession", FakeSession)
    projects.create_project("demo")
    assert AskUseCase(lambda _: view).execute(ARGS) is outcome
    assert view.events == ["open", "What is this?", "close", outcome]


def test_the_project_has_to_exist() -> None:
    view = FakeView()
    with pytest.raises(ProjectError):
        AskUseCase(lambda _: view).execute(ARGS)
    assert not view.events
