"""Tests for what the Anvil keeps of the changes to a project."""

from pathlib import Path

import pytest
import yaml

from anvil.changes import (
    ChangeStatus,
    list_changes,
    mark_change,
    name_change,
    read_documents,
    slug_of,
    start_change,
)
from anvil.projects import ProjectError


def test_a_change_is_kept_in_a_folder_with_a_number(tmp_path: Path) -> None:
    first = start_change(tmp_path, "One\n\n- süß", "initial")
    second = start_change(tmp_path, "Two")
    assert first.path == "changes/0001.initial"
    assert second.path == "changes/0002.unnamed"
    first = mark_change(first, ChangeStatus.DONE)
    assert list_changes(tmp_path) == [first, second]
    assert (first.folder / "brief.md").read_text() == "One\n\n- süß\n"
    state = yaml.safe_load((first.folder / "change.yaml").read_text())
    assert state == {"status": "done"}


def test_numbers_are_not_used_twice(tmp_path: Path) -> None:
    (tmp_path / "changes" / "0041.by-hand").mkdir(parents=True)
    (tmp_path / "changes" / "notes").mkdir()
    # One that somebody made without the Anvil counts, but is not for it to go on with.
    assert list_changes(tmp_path) == []
    assert start_change(tmp_path, "x").path == "changes/0042.unnamed"


def test_the_title_of_the_prd_names_a_change_once(tmp_path: Path) -> None:
    change = start_change(tmp_path, "x")
    assert name_change(change) == change
    prd = change.folder / "prd.md"
    prd.write_text("Hm.\n\n# Due dates!\n\n## Why\n")
    change = name_change(change)
    assert change.path == "changes/0001.due-dates"
    assert list_changes(tmp_path) == [change]
    (change.folder / "prd.md").write_text("# Something else\n")
    assert name_change(change) == change


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("Due dates", "due-dates"),
        ("../../Etc: Café & the user's `x`", "etc-cafe-the-users-x"),
        ("One two three four five six seven", "one-two-three-four-five-six"),
        ("日本", ""),
    ],
)
def test_slugs_are_safe_as_folders(title: str, slug: str) -> None:
    assert slug_of(title) == slug


def test_a_document_that_was_emptied_is_removed(tmp_path: Path) -> None:
    change = start_change(tmp_path, "x")
    (change.folder / "prd.md").write_text("# A")
    (change.folder / "adr.md").write_text("\n")
    (change.folder / "notes.md").write_text("Not one of them")
    assert read_documents(change) == {"prd.md": "# A"}
    assert not (change.folder / "adr.md").exists()


@pytest.mark.parametrize("state", ["", "status: maybe\n", "- a list\n", "a: [\n"])
def test_a_broken_state_is_an_error(state: str, tmp_path: Path) -> None:
    change = start_change(tmp_path, "x")
    (change.folder / "change.yaml").write_text(state)
    with pytest.raises(ProjectError, match=r"0001\.unnamed"):
        list_changes(tmp_path)


def test_changes_cannot_be_a_link(tmp_path: Path) -> None:
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "changes").symlink_to(tmp_path / "elsewhere")
    with pytest.raises(ProjectError, match="link"):
        start_change(tmp_path, "x")
