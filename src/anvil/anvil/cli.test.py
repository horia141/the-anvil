"""Tests for the commands, against a temporary `the-works`."""

import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from anvil import cli, projects
from anvil.changes import Change, ChangeStatus
from anvil.session import Outcome, SessionConfig, Status
from anvil.templates import find_template, list_templates
from anvil.use_case import ask, make_change
from anvil.use_case.fakes import FakeUI
from anvil.use_case.initialize import InitializeArgs
from anvil.use_case.make_change import ChangeResult

runner = CliRunner()

# Which method of the session was used, on what, and with which prompt.
type Run = tuple[str, SessionConfig, str]


@pytest.fixture(autouse=True)
def works(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "the-works"
    monkeypatch.setattr(projects, "WORKS_DIR", path)
    monkeypatch.setattr(cli, "SECRETS_FILE", tmp_path / "Config.secrets")
    # A copy, so that what a command loads does not leak into the next test.
    monkeypatch.setattr(os, "environ", os.environ.copy())
    os.environ.pop("ANVIL_MAX_BUDGET_USD", None)
    os.environ.pop("ANVIL_MODEL", None)
    return path


@pytest.fixture
def runs(monkeypatch: pytest.MonkeyPatch) -> list[Run]:
    """Stands in for the agent, and records what it was asked to do.

    There is somebody at the terminal, who approves everything.
    """
    recorded: list[Run] = []

    class FakeSession:
        def __init__(self, config: SessionConfig, ui: object) -> None:
            self.config = config

        async def draft(self, prompt: str, files: list[str]) -> Outcome:
            recorded.append(("draft", self.config, prompt))
            (self.config.cwd / files[0]).write_text("# More tests")
            return Outcome(Status.COMPLETED)

        async def improve(self, prompt: str) -> Outcome:
            recorded.append(("improve", self.config, prompt))
            return Outcome(Status.COMPLETED)

        async def ask(self, question: str) -> Outcome:
            recorded.append(("ask", self.config, question))
            return Outcome(Status.COMPLETED)

    monkeypatch.setattr(ask, "AgentSession", FakeSession)
    monkeypatch.setattr(make_change, "AgentSession", FakeSession)
    monkeypatch.setattr(cli, "TerminalChangeUI", lambda _: FakeUI())
    return recorded


@pytest.fixture
def demo(works: Path) -> Path:
    """A project that is ready to be improved."""
    path = projects.create_project("demo")
    projects.mark_initialized(path)
    assert path == works / "demo"
    return path


@pytest.mark.parametrize("extra", [[], ["--template", "empty"]])
def test_create_starts_from_the_empty_template(extra: list[str], works: Path) -> None:
    assert runner.invoke(cli.app, ["create", "demo", *extra]).exit_code == 0
    project = works / "demo"
    assert sorted(path.name for path in project.iterdir()) == [
        "AGENTS.md",
        "README.md",
        "anvil.yaml",
        "design",
        "legal",
        "mise.toml",
        "spec",
        "src",
        "stack",
        "tasks",
    ]
    assert (project / "README.md").read_text().startswith("# demo\n")


@pytest.mark.parametrize("template", [each.name for each in list_templates()])
def test_every_template_makes_a_whole_project(template: str, works: Path) -> None:
    result = runner.invoke(cli.app, ["create", "my-tool", "--template", template])
    assert result.exit_code == 0
    project = works / "my-tool"
    for place in ("spec", "stack", "design", "legal"):
        assert (project / place / "README.md").is_file()
    for task in ("install", "check", "lint/fix", "test"):
        assert os.access(project / "tasks" / f"{task}.sh", os.X_OK)
    for path in project.rglob("*"):
        # Not `{{ config_root }}`, with spaces, which is for mise to fill in.
        assert "{{name}}" not in path.name
        assert "{{package}}" not in path.name
        if path.is_file():
            assert "{{name}}" not in path.read_text()
            assert "{{package}}" not in path.read_text()


@pytest.mark.parametrize("name", ["nope", "", "..", "../templates/empty"])
def test_create_needs_a_template_that_exists(name: str, works: Path) -> None:
    result = runner.invoke(cli.app, ["create", "demo", "--template", name])
    assert result.exit_code == 2
    assert "empty" in result.output
    assert not works.exists()


def test_templates_are_listed() -> None:
    result = runner.invoke(cli.app, ["templates"])
    assert result.exit_code == 0
    assert "empty" in result.output
    assert find_template("empty").version in result.output


def test_create_leaves_an_existing_project_alone(works: Path) -> None:
    (works / "demo").mkdir(parents=True)
    assert runner.invoke(cli.app, ["create", "demo"]).exit_code == 2
    assert list((works / "demo").iterdir()) == []


@pytest.mark.parametrize("command", ["create", "ask", "improve", "remove"])
@pytest.mark.parametrize("name", ["..", ".", "", "../other", "/etc", "a/b", ".git"])
def test_names_cannot_leave_the_works(command: str, name: str, runs: list[Run]) -> None:
    extra = ["-p", "x"] if command in ("ask", "improve") else []
    result = runner.invoke(cli.app, [command, name, *extra], input="y\n")
    assert result.exit_code == 2
    assert not runs


@pytest.mark.parametrize("command", ["ask", "improve", "remove"])
def test_links_are_not_projects(command: str, works: Path, tmp_path: Path) -> None:
    target = tmp_path / "precious"
    target.mkdir()
    works.mkdir()
    (works / "link").symlink_to(target)
    extra = ["-p", "x"] if command in ("ask", "improve") else []
    result = runner.invoke(cli.app, [command, "link", *extra], input="y\n")
    assert result.exit_code == 2
    assert target.is_dir()


@pytest.mark.parametrize(("reply", "removed"), [("y", True), ("n", False), ("", False)])
def test_remove_asks_first(reply: str, removed: bool, works: Path) -> None:
    runner.invoke(cli.app, ["create", "demo"])
    result = runner.invoke(cli.app, ["remove", "demo"], input=f"{reply}\n")
    assert result.exit_code == (0 if removed else 1)
    assert (works / "demo").exists() is not removed


@pytest.mark.parametrize(
    ("env", "budget"), [({}, 1.0), ({"ANVIL_MAX_BUDGET_USD": "0.25"}, 0.25)]
)
def test_improve_takes_its_budget_from_the_environment(
    env: dict[str, str],
    budget: float,
    demo: Path,
    runs: list[Run],
) -> None:
    result = runner.invoke(cli.app, ["improve", "demo", "-p", "add tests"], env=env)
    assert result.exit_code == 0
    config = SessionConfig(demo, budget, "claude-haiku-5-5")
    assert [use for use, _, _ in runs] == ["draft", "improve"]
    assert runs[0][1] == config
    assert all("add tests" in prompt for _, _, prompt in runs)
    assert "Made the change in changes/0001.more-tests" in result.output


@pytest.mark.usefixtures("demo")
@pytest.mark.parametrize(
    ("extra", "model"),
    [([], "claude-sonnet-5-6"), (["--model", "claude-opus-5-6"], "claude-opus-5-6")],
)
def test_improve_can_use_another_model(
    extra: list[str], model: str, runs: list[Run]
) -> None:
    args = ["improve", "demo", "-p", "x", *extra]
    runner.invoke(cli.app, args, env={"ANVIL_MODEL": "claude-sonnet-5-6"})
    assert {config.model for _, config, _ in runs} == {model}


@pytest.mark.usefixtures("demo")
@pytest.mark.parametrize("command", ["ask", "improve"])
@pytest.mark.parametrize(
    ("extra", "env"),
    [(["--model", "claude-nope"], {}), ([], {"ANVIL_MODEL": "claude-nope"})],
)
def test_other_models_are_refused(
    command: str, extra: list[str], env: dict[str, str], runs: list[Run]
) -> None:
    result = runner.invoke(cli.app, [command, "demo", "-p", "x", *extra], env=env)
    assert result.exit_code == 2
    assert all(model.value in result.output for model in cli.Model)
    assert not runs


@pytest.mark.usefixtures("demo")
@pytest.mark.parametrize(
    ("env", "budget"), [({}, 0.25), ({"ANVIL_MAX_BUDGET_USD": "0.5"}, 0.5)]
)
def test_settings_come_from_the_secrets_file_unless_in_the_environment(
    env: dict[str, str],
    budget: float,
    tmp_path: Path,
    runs: list[Run],
) -> None:
    (tmp_path / "Config.secrets").write_text("ANVIL_MAX_BUDGET_USD=0.25\n")
    runner.invoke(cli.app, ["improve", "demo", "-p", "x"], env=env)
    assert runs[0][1].max_budget_usd == budget


@pytest.mark.usefixtures("demo")
@pytest.mark.parametrize("budget", ["0", "-1", "nan", "inf", "lots"])
def test_improve_needs_a_real_budget(budget: str, runs: list[Run]) -> None:
    env = {"ANVIL_MAX_BUDGET_USD": budget}
    result = runner.invoke(cli.app, ["improve", "demo", "-p", "x"], env=env)
    assert result.exit_code == 2
    assert not runs


@pytest.mark.usefixtures("demo")
def test_ask_passes_the_question_on(runs: list[Run]) -> None:
    result = runner.invoke(cli.app, ["ask", "demo", "-p", "what is this?"])
    assert result.exit_code == 0
    assert [(use, prompt) for use, _, prompt in runs] == [("ask", "what is this?")]


@pytest.mark.usefixtures("demo")
def test_improve_needs_a_terminal() -> None:
    result = runner.invoke(cli.app, ["improve", "demo", "-p", "x"])
    assert result.exit_code == 2
    assert "somebody at the terminal" in " ".join(result.output.split())


@pytest.mark.parametrize("extra", [[], ["-p", "add tests"]])
@pytest.mark.parametrize("state", [None, "initialized: false\n"])
def test_improve_needs_an_initialized_project(
    state: str | None, extra: list[str], works: Path, runs: list[Run]
) -> None:
    (works / "demo").mkdir(parents=True)
    if state is not None:
        (works / "demo" / projects.STATE_FILE).write_text(state)
    result = runner.invoke(cli.app, ["improve", "demo", *extra], input="add tests\n")
    assert result.exit_code == 2
    assert "not initialized yet" in result.output
    assert "anvil initialize demo" in result.output
    assert not runs


def test_ask_does_not_need_an_initialized_project(runs: list[Run]) -> None:
    projects.create_project("demo")
    assert runner.invoke(cli.app, ["ask", "demo", "-p", "what?"]).exit_code == 0
    assert [use for use, _, _ in runs] == ["ask"]


@pytest.fixture
def initializing(monkeypatch: pytest.MonkeyPatch) -> list[InitializeArgs]:
    """Stands in for the use case, and records what it was asked to do."""
    recorded: list[InitializeArgs] = []
    path = projects.create_project("demo")

    class FakeUseCase:
        def __init__(self, ui: object) -> None: ...

        def execute(self, args: InitializeArgs) -> ChangeResult:
            recorded.append(args)
            if args.about == "stop":
                raise KeyboardInterrupt
            if args.about == "draft":
                return result(Status.INTERRUPTED, ChangeStatus.DRAFT)
            projects.mark_initialized(path)
            if args.about == "fail":
                return result(Status.OUT_OF_BUDGET, ChangeStatus.APPROVED)
            return result(Status.COMPLETED, ChangeStatus.DONE)

    def result(status: Status, change: ChangeStatus) -> ChangeResult:
        folder = path / "changes" / "0001.initial"
        return ChangeResult(Outcome(status), Change(folder, change, ""))

    monkeypatch.setattr(cli, "InitializeUseCase", FakeUseCase)
    return recorded


def test_initialize_passes_on_what_it_is_given(
    initializing: list[InitializeArgs],
) -> None:
    args = ["initialize", "demo", "--about", "A list", "--legal", ""]
    assert runner.invoke(cli.app, args).exit_code == 0
    assert initializing == [
        InitializeArgs("demo", 1.0, "claude-haiku-5-5", about="A list", legal="")
    ]


@pytest.mark.usefixtures("initializing")
@pytest.mark.parametrize(
    ("about", "code", "said"),
    [
        ("stop", 130, "Go on with: anvil initialize demo"),
        ("draft", 130, "Go on with: anvil initialize demo"),
        ("fail", 1, "Go on with: anvil improve demo"),
        ("fine", 0, "Made the change in changes/0001.initial"),
    ],
)
def test_initialize_says_what_is_left(about: str, code: int, said: str) -> None:
    result = runner.invoke(cli.app, ["initialize", "demo", "--about", about])
    assert result.exit_code == code
    assert said in result.output


def test_initialize_needs_a_terminal_and_a_project() -> None:
    projects.create_project("demo")
    result = runner.invoke(cli.app, ["initialize", "demo", "--about", "x"])
    assert result.exit_code == 2
    assert "somebody at the terminal" in " ".join(result.output.split())
    assert runner.invoke(cli.app, ["initialize", "nope"]).exit_code == 2
