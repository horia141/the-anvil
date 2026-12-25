"""Tests for improving a project, with a scripted agent and user."""

from pathlib import Path

import pytest

from anvil import projects
from anvil.changes import ChangeStatus, list_changes, start_change
from anvil.projects import NotInitializedError, ProjectError
from anvil.use_case import make_change
from anvil.use_case.fakes import FakeAgent, FakeUI, writes
from anvil.use_case.improve import ImproveArgs, ImproveUseCase
from anvil.use_case.make_change import ChangeError


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(projects, "WORKS_DIR", tmp_path)
    path = projects.create_project("demo")
    projects.mark_initialized(path)
    return path


@pytest.fixture(autouse=True)
def agent(monkeypatch: pytest.MonkeyPatch) -> FakeAgent:
    fake = FakeAgent()
    monkeypatch.setattr(make_change, "AgentSession", fake.session)
    return fake


@pytest.mark.usefixtures("project")
@pytest.mark.parametrize(
    ("prompt", "asked", "brief"),
    [("Add tests", [], "Add tests"), (None, ["What should change?"], "An answer")],
)
def test_it_makes_a_change(
    prompt: str | None, asked: list[str], brief: str, agent: FakeAgent
) -> None:
    ui = FakeUI()
    agent.turns = [writes(prd="# More tests")]
    result = ImproveUseCase(ui).execute(ImproveArgs("demo", 0.5, "m", prompt))
    assert ui.asked == asked
    assert result.change.brief == brief
    assert result.change.path == "changes/0001.more-tests"
    assert result.change.status is ChangeStatus.DONE
    assert agent.uses[0][1].max_budget_usd == 0.5


def test_it_can_go_on_with_a_change(project: Path, agent: FakeAgent) -> None:
    start_change(project, "Older", "older")
    ui = FakeUI()
    ui.goes_on_with = "changes/0001.older"
    result = ImproveUseCase(ui).execute(ImproveArgs("demo", 1.0, "m"))
    assert not ui.asked
    assert result.change.path == "changes/0001.older"
    assert "Older" in agent.uses[0][2]
    assert len(list_changes(project)) == 1


def test_it_needs_to_know_what_should_change(project: Path, agent: FakeAgent) -> None:
    with pytest.raises(ChangeError, match="empty"):
        ImproveUseCase(FakeUI()).execute(ImproveArgs("demo", 1.0, "m", " "))
    assert not agent.uses
    assert not list_changes(project)


def test_the_project_has_to_be_there_and_initialized(
    project: Path, agent: FakeAgent
) -> None:
    projects.create_project("new")
    ui = FakeUI()
    with pytest.raises(NotInitializedError):
        ImproveUseCase(ui).execute(ImproveArgs("new", 1.0, "m"))
    with pytest.raises(ProjectError):
        ImproveUseCase(ui).execute(ImproveArgs("nope", 1.0, "m"))
    # It is refused before it asks for anything.
    assert not ui.asked
    assert not agent.uses
    assert project.is_dir()
