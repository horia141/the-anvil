"""Tests for removing a project."""

from pathlib import Path

import pytest

from anvil import projects
from anvil.projects import ProjectError
from anvil.use_case.remove import RemoveArgs, RemoveUseCase


@pytest.fixture(autouse=True)
def works(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(projects, "WORKS_DIR", tmp_path)
    return tmp_path


@pytest.mark.parametrize("confirmed", [True, False])
def test_it_removes_only_what_is_confirmed(confirmed: bool, works: Path) -> None:
    project = works / "demo"
    (project / "src").mkdir(parents=True)
    (project / "README.md").touch()
    (project / "src" / "main.py").touch()
    asked: list[tuple[Path, int]] = []

    def confirm(path: Path, files: int) -> bool:
        assert path.is_dir()
        asked.append((path, files))
        return confirmed

    assert RemoveUseCase(confirm).execute(RemoveArgs("demo")) is confirmed
    assert asked == [(project, 2)]
    assert project.exists() is not confirmed


def test_there_is_nothing_to_confirm_without_a_project() -> None:
    def confirm(path: Path, files: int) -> bool:
        raise AssertionError

    with pytest.raises(ProjectError):
        RemoveUseCase(confirm).execute(RemoveArgs("demo"))
