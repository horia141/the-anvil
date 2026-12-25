"""Tests for reading and copying templates."""

from pathlib import Path

import pytest

from anvil import templates
from anvil.templates import TemplateError

VALID = "name: demo\ndescription: A demo\nversion: 1.2.3\n"


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A valid template, and the only one there is."""
    monkeypatch.setattr(templates, "TEMPLATES_DIR", tmp_path / "templates")
    path = tmp_path / "templates" / "demo"
    (path / "files").mkdir(parents=True)
    (path / "template.yaml").write_text(VALID)
    return path


def test_the_templates_we_have_are_valid() -> None:
    found = templates.list_templates()
    assert templates.DEFAULT_TEMPLATE in [template.name for template in found]


@pytest.mark.parametrize(
    "path",
    [".oxlintrc.json", "mise.toml", "src/*/tsconfig.json", "src/*/vite.config.ts"],
)
def test_the_react_templates_share_their_settings(path: str) -> None:
    """They are copies of each other, and one is easily forgotten in a change."""
    names = ("presentation-site", "single-page-app")
    found = [
        [file.read_text() for file in templates.find_template(name).files.glob(path)]
        for name in names
    ]
    assert len(found[0]) == 1
    assert found[0] == found[1]


@pytest.mark.parametrize(
    ("content", "problem"),
    [
        ("", "has to have a name"),
        ("- a list", "has to have a name"),
        ("name: [", "Cannot read"),
        (VALID.replace("name: demo", "name: other"), "that of its folder"),
        (VALID.replace("A demo", ""), "description"),
        (VALID.replace("1.2.3", "1.2"), "version"),
        (VALID.replace("1.2.3", "latest"), "like 1.2.3"),
    ],
)
def test_a_broken_template_says_what_is_wrong(
    content: str, problem: str, folder: Path
) -> None:
    (folder / "template.yaml").write_text(content)
    with pytest.raises(TemplateError, match=problem):
        templates.list_templates()


def test_a_template_needs_files(folder: Path) -> None:
    (folder / "files").rmdir()
    with pytest.raises(TemplateError, match="There is no folder"):
        templates.find_template("demo")


@pytest.mark.parametrize(
    ("project", "package"),
    [
        ("todo", "todo"),
        ("My-Tool.v2", "my_tool_v2"),
        ("trailing-", "trailing"),
        ("2048", "app_2048"),
        ("calendar", "app_calendar"),
        ("test", "app_test"),
        ("class", "app_class"),
    ],
)
def test_a_package_name_can_be_imported(project: str, package: str) -> None:
    assert templates.package_name(project) == package


def test_placeholders_in_paths_are_filled_in(folder: Path, tmp_path: Path) -> None:
    source = folder / "files" / "{{package}}" / "{{package}}" / "{{name}}.py"
    source.parent.mkdir(parents=True)
    source.write_text("{{package}}")
    project = tmp_path / "my-tool"
    templates.copy_template(templates.find_template("demo"), project)
    files = [path for path in project.rglob("*.py") if path.is_file()]
    assert files == [project / "my_tool" / "my_tool" / "my-tool.py"]
    assert files[0].read_text() == "my_tool"


def test_a_project_gets_a_copy_with_its_own_name(folder: Path, tmp_path: Path) -> None:
    script = folder / "files" / "bin" / "run.sh"
    script.parent.mkdir()
    script.write_text("echo {{name}} and {{name}}, not {{other}}")
    script.chmod(0o755)
    (folder / "files" / "image.png").write_bytes(b"\x89PNG\xff\x00")
    (folder / "files" / ".DS_Store").touch()

    project = tmp_path / "todo"
    templates.copy_template(templates.find_template("demo"), project)

    copied = project / "bin" / "run.sh"
    assert copied.read_text() == "echo todo and todo, not {{other}}"
    assert copied.stat().st_mode & 0o777 == 0o755
    assert (project / "image.png").read_bytes() == b"\x89PNG\xff\x00"
    assert not (project / ".DS_Store").exists()
    assert not (project / "template.yaml").exists()
