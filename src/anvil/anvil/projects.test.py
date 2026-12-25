"""Tests for what the Anvil knows about a project."""

from pathlib import Path

import pytest
import yaml

from anvil import projects
from anvil.projects import NotInitializedError, ProjectError
from anvil.templates import find_template


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A new project, from the empty template."""
    monkeypatch.setattr(projects, "WORKS_DIR", tmp_path)
    return projects.create_project("demo")


def test_a_new_project_is_not_initialized_and_knows_its_template(project: Path) -> None:
    template = find_template("empty")
    assert yaml.safe_load((project / "anvil.yaml").read_text()) == {
        "initialized": False,
        "template": {"name": "empty", "version": template.version},
    }
    assert not projects.is_initialized(project)


def test_marking_keeps_the_rest(project: Path) -> None:
    source = project / "anvil.yaml"
    before = yaml.safe_load(source.read_text())
    projects.mark_initialized(project)
    assert projects.is_initialized(project)
    assert yaml.safe_load(source.read_text()) == before | {"initialized": True}


def test_only_an_initialized_project_is_found_as_one(project: Path) -> None:
    with pytest.raises(NotInitializedError):
        projects.find_initialized_project("demo")
    projects.mark_initialized(project)
    assert projects.find_initialized_project("demo") == project


@pytest.mark.parametrize("state", [None, "", "template: {name: empty}\n"])
def test_a_project_that_does_not_say_is_not_initialized(
    state: str | None, project: Path
) -> None:
    source = project / "anvil.yaml"
    if state is None:
        source.unlink()
    else:
        source.write_text(state)
    assert not projects.is_initialized(project)
    projects.mark_initialized(project)
    assert projects.is_initialized(project)


@pytest.mark.parametrize("state", ["initialized: 'no'\n", "- a list\n", "a: [\n"])
def test_a_broken_state_is_an_error(state: str, project: Path) -> None:
    (project / "anvil.yaml").write_text(state)
    with pytest.raises(ProjectError, match=r"anvil\.yaml"):
        projects.is_initialized(project)
