"""Tests for initializing a project, with a scripted agent and user."""

from pathlib import Path

import pytest

from anvil import projects
from anvil.changes import ChangeStatus, list_changes
from anvil.projects import ProjectError
from anvil.session import Outcome, Status
from anvil.use_case import make_change
from anvil.use_case.fakes import FakeAgent, FakeUI, writes
from anvil.use_case.initialize import InitializeArgs, InitializeUseCase
from anvil.use_case.make_change import ChangeError

ARGS = InitializeArgs("demo", 1.0, "a-model", "A todo list", "Calm", "", "MIT")


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(projects, "WORKS_DIR", tmp_path)
    return projects.create_project("demo")


@pytest.fixture
def agent(monkeypatch: pytest.MonkeyPatch) -> FakeAgent:
    fake = FakeAgent()
    monkeypatch.setattr(make_change, "AgentSession", fake.session)
    return fake


def test_it_makes_the_first_change(project: Path, agent: FakeAgent) -> None:
    ui = FakeUI()
    result = InitializeUseCase(ui).execute(ARGS)
    assert result.change.path == "changes/0001.initial"
    assert result.change.status is ChangeStatus.DONE
    assert projects.is_initialized(project)
    assert not ui.asked
    assert "first change" in agent.uses[0][2]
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


def test_it_is_initialized_once_all_is_approved(
    project: Path, agent: FakeAgent
) -> None:
    ui = FakeUI()
    agent.turns = [lambda _: Outcome(Status.INTERRUPTED)]
    InitializeUseCase(ui).execute(ARGS)
    assert not projects.is_initialized(project)

    # It goes on with the same change, and does not ask again what it is about.
    ui.goes_on_with = "changes/0001.initial"
    agent.turns = [writes(prd="# Todo"), lambda _: Outcome(Status.FAILED)]
    result = InitializeUseCase(ui).execute(InitializeArgs("demo", 1.0, "m"))
    assert not ui.asked
    assert "A todo list" in agent.uses[1][2]
    assert result.change.status is ChangeStatus.APPROVED
    assert projects.is_initialized(project)
    assert len(list_changes(project)) == 1


def test_it_happens_only_once(project: Path, agent: FakeAgent) -> None:
    projects.mark_initialized(project)
    with pytest.raises(ProjectError, match="initialized already"):
        InitializeUseCase(FakeUI()).execute(ARGS)
    assert not agent.uses


def test_it_needs_to_know_what_the_application_is(
    project: Path, agent: FakeAgent
) -> None:
    with pytest.raises(ChangeError, match="empty"):
        InitializeUseCase(FakeUI()).execute(InitializeArgs("demo", 1.0, "m", " "))
    assert not agent.uses
    assert not list_changes(project)
