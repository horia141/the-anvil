"""Tests for taking a change through its steps, with a scripted agent and user."""

from pathlib import Path

import pytest

from anvil import projects
from anvil.changes import Change, ChangeStatus, list_changes, mark_change, start_change
from anvil.session import Outcome, Status
from anvil.use_case import make_change
from anvil.use_case.fakes import FakeAgent, FakeUI, Turn, done, writes
from anvil.use_case.make_change import ChangeError, ChangeMaker, ChangeResult


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(projects, "WORKS_DIR", tmp_path)
    path = projects.create_project("demo")
    projects.mark_initialized(path)
    return path


@pytest.fixture
def agent(monkeypatch: pytest.MonkeyPatch) -> FakeAgent:
    fake = FakeAgent()
    monkeypatch.setattr(make_change, "AgentSession", fake.session)
    return fake


@pytest.fixture
def change(project: Path) -> Change:
    return start_change(project, "Add due dates")


def make(change: Change, ui: FakeUI) -> ChangeResult:
    return ChangeMaker(ui, change.folder.parents[1], 1.0, "a-model").make(change)


def test_it_is_drafted_approved_and_built(change: Change, agent: FakeAgent) -> None:
    ui = FakeUI()
    agent.turns = [writes(prd="# Due dates\n\nA PRD.", design="Red", adr="SQLite")]
    result = make(change, ui)
    assert result.outcome.status is Status.COMPLETED
    assert result.change.path == "changes/0001.due-dates"
    assert result.change.status is ChangeStatus.DONE
    assert list_changes(change.folder.parents[1]) == [result.change]
    assert agent.kinds == ["draft", "improve"]
    assert [title for title, _ in ui.reviewed] == ["PRD", "design", "ADR"]
    assert len(ui.view.outcomes) == 2
    drafting, building = (prompt for _, _, prompt in agent.uses)
    assert "Add due dates" in drafting
    assert "first change" not in drafting
    # All that was approved goes along, and what the user said.
    for text in ("A PRD.", "Red", "SQLite", "Add due dates", result.change.path):
        assert text in building


def test_a_change_can_do_with_a_prd(change: Change, agent: FakeAgent) -> None:
    ui = FakeUI()
    agent.turns = [writes(prd="# Typo", adr=" \n")]
    result = make(change, ui)
    assert ui.reviewed == [("PRD", "# Typo")]
    assert not (result.change.folder / "adr.md").exists()


def test_it_is_drafted_again_until_all_is_approved(
    change: Change, agent: FakeAgent
) -> None:
    ui = FakeUI()
    ui.wishes = {"design": ["Make it blue", "Bluer"]}
    agent.turns = [
        writes(prd="# A", design="Red"),
        writes(design="Blue"),
        writes(design="Very blue"),
    ]
    make(change, ui)
    assert agent.kinds == ["draft", "draft", "draft", "improve"]
    assert "Make it blue" in agent.uses[1][2]
    assert "Bluer" in agent.uses[2][2]
    # What was approved, and did not change, is not shown again.
    assert ui.reviewed == [
        ("PRD", "# A"),
        ("design", "Red"),
        ("design", "Blue"),
        ("design", "Very blue"),
    ]


def test_what_changed_after_its_approval_needs_another(
    change: Change, agent: FakeAgent
) -> None:
    ui = FakeUI()
    ui.wishes = {"ADR": ["Keep it in a file"]}
    agent.turns = [
        writes(prd="# A", design="Red", adr="SQLite"),
        writes(prd="# B", design=""),
    ]
    make(change, ui)
    assert ui.reviewed[3:] == [
        ("PRD", "# B"),
        ("design", None),
        # Nothing came of the wish, so it is shown as it is.
        ("ADR", "SQLite"),
    ]


@pytest.mark.parametrize(
    ("turn", "status"),
    [
        (lambda _: Outcome(Status.INTERRUPTED), Status.INTERRUPTED),
        (lambda _: done(), Status.FAILED),
        (writes(prd=" "), Status.FAILED),
    ],
)
def test_nothing_is_built_without_a_draft(
    turn: Turn,
    status: Status,
    change: Change,
    agent: FakeAgent,
) -> None:
    ui = FakeUI()
    agent.turns = [turn]
    result = make(change, ui)
    assert result.outcome.status is status
    assert ui.view.outcomes == [result.outcome]
    assert result.change.status is ChangeStatus.DRAFT
    assert not ui.reviewed


def test_a_draft_that_is_there_only_has_to_be_approved(
    change: Change, agent: FakeAgent
) -> None:
    (change.folder / "prd.md").write_text("# Written by hand")
    ui = FakeUI()
    result = make(change, ui)
    assert ui.reviewed == [("PRD", "# Written by hand")]
    assert agent.kinds == ["improve"]
    assert result.change.path == "changes/0001.written-by-hand"


def test_an_approved_change_only_has_to_be_built(
    change: Change, agent: FakeAgent
) -> None:
    ui = FakeUI()
    agent.turns = [writes(prd="# A"), lambda _: Outcome(Status.FAILED)]
    failed = make(change, ui)
    assert failed.outcome.status is Status.FAILED
    assert failed.change.status is ChangeStatus.APPROVED
    result = make(failed.change, ui)
    assert agent.kinds == ["draft", "improve", "improve"]
    assert len(ui.reviewed) == 1
    assert result.change.status is ChangeStatus.DONE


def test_all_runs_share_the_budget(change: Change, agent: FakeAgent) -> None:
    ui = FakeUI()
    ui.wishes = {"PRD": ["More"]}
    agent.turns = [writes(prd="# A"), lambda _: done(0.95)]
    result = make(change, ui)
    # The second one went over it, so there is nothing left to build with.
    budgets = [config.max_budget_usd for _, config, _ in agent.uses]
    assert budgets == [1.0, 0.9]
    assert result.change.status is ChangeStatus.APPROVED
    assert result.outcome.status is Status.OUT_OF_BUDGET
    assert ui.view.outcomes[-1] is result.outcome


def test_only_what_is_not_finished_is_offered(project: Path) -> None:
    ui = FakeUI()
    maker = ChangeMaker(ui, project, 1.0, "a-model")
    assert maker.pick_unfinished() is None
    assert not ui.offered
    mark_change(start_change(project, "a", "one"), ChangeStatus.DONE)
    mark_change(start_change(project, "b", "two"), ChangeStatus.APPROVED)
    start_change(project, "c", "three")
    ui.goes_on_with = "changes/0003.three"
    picked = maker.pick_unfinished()
    assert ui.offered == ["changes/0002.two", "changes/0003.three"]
    assert picked is not None
    assert picked.brief == "c"


def test_it_needs_somebody_to_approve(project: Path) -> None:
    with pytest.raises(ChangeError, match="somebody"):
        ChangeMaker(FakeUI(interactive=False), project, 1.0, "a-model")
