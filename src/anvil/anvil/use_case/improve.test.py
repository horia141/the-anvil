"""Tests for improving a project, with a scripted agent."""

from pathlib import Path
from types import TracebackType
from typing import Any, Self

import pytest
from claude_agent_sdk import Message

from anvil import projects
from anvil.projects import NotInitializedError, ProjectError
from anvil.session import Outcome, SessionConfig, Status
from anvil.use_case import improve
from anvil.use_case.improve import ImproveArgs, ImproveUseCase

ARGS = ImproveArgs("demo", "Add tests", 0.5, "a-model")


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
def test_the_prompt_goes_to_the_agent(
    status: Status, works: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    view = FakeView()
    outcome = Outcome(status)

    class FakeSession:
        def __init__(self, config: SessionConfig, ui: object) -> None:
            assert config == SessionConfig(works / "demo", 0.5, "a-model")
            assert ui is view

        async def improve(self, prompt: str) -> Outcome:
            view.events.append(prompt)
            return outcome

    monkeypatch.setattr(improve, "AgentSession", FakeSession)
    projects.mark_initialized(projects.create_project("demo"))
    assert ImproveUseCase(lambda _: view).execute(ARGS) is outcome
    assert view.events == ["open", "Add tests", "close", outcome]


def test_the_project_has_to_exist() -> None:
    view = FakeView()
    with pytest.raises(ProjectError):
        ImproveUseCase(lambda _: view).execute(ARGS)
    assert not view.events


def test_the_project_has_to_be_initialized() -> None:
    view = FakeView()
    projects.create_project("demo")
    with pytest.raises(NotInitializedError):
        ImproveUseCase(lambda _: view).execute(ARGS)
    assert not view.events
