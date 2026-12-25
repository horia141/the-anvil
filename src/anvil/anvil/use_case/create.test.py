"""Tests for creating a project."""

from pathlib import Path

import pytest

from anvil import projects
from anvil.projects import ProjectError
from anvil.templates import TemplateError
from anvil.use_case.create import CreateArgs, CreateUseCase


@pytest.fixture(autouse=True)
def works(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(projects, "WORKS_DIR", tmp_path)
    return tmp_path


def test_it_starts_from_the_template(works: Path) -> None:
    path = CreateUseCase().execute(CreateArgs("demo", "python-cli"))
    assert path == works / "demo"
    template = projects.read_state(path)["template"]
    assert isinstance(template, dict)
    assert template["name"] == "python-cli"
    assert not projects.is_initialized(path)


def test_the_name_has_to_be_free_and_the_template_has_to_exist(works: Path) -> None:
    (works / "taken").mkdir()
    with pytest.raises(ProjectError):
        CreateUseCase().execute(CreateArgs("taken"))
    with pytest.raises(TemplateError):
        CreateUseCase().execute(CreateArgs("demo", "nope"))
    assert [path.name for path in works.iterdir()] == ["taken"]
