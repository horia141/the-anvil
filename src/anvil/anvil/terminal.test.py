"""Tests for how messages and answers are shown and read."""

import io
import sys
from pathlib import Path
from typing import Any

import pytest
from claude_agent_sdk import (
    AssistantMessage,
    ContentBlock,
    RateLimitEvent,
    RateLimitInfo,
    StreamEvent,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)
from rich.console import Console

from anvil.changes import start_change
from anvil.session import Outcome, SessionConfig, Status
from anvil.terminal import (
    TerminalChangeUI,
    TerminalUI,
    clip,
    format_duration,
    parse_answer,
    tool_headline,
)
from anvil.use_case.make_change import Question


@pytest.mark.parametrize(
    ("reply", "multiple", "answer"),
    [
        ("2", False, "Blue"),
        ("1, 2", True, ["Red", "Blue"]),
        ("1, 2", False, "1, 2"),
        ("Green, please", True, "Green, please"),
        ("", False, None),
        ("0", False, None),
        ("3", False, None),
        ("1,3", True, None),
    ],
)
def test_parse_answer(reply: str, multiple: bool, answer: Any) -> None:
    assert parse_answer(reply, ["Red", "Blue"], multiple) == answer


@pytest.fixture
def ui() -> TerminalUI:
    console = Console(file=io.StringIO(), width=100)
    return TerminalUI(console, SessionConfig(Path("/project"), 1.0, "a-model"))


def output(ui: TerminalUI) -> str:
    assert isinstance(ui._console.file, io.StringIO)
    return ui._console.file.getvalue()


def live(ui: TerminalUI) -> str:
    console = Console(file=io.StringIO(), width=100)
    console.print(ui._live_area())
    assert isinstance(console.file, io.StringIO)
    return console.file.getvalue()


def says(*blocks: ContentBlock) -> AssistantMessage:
    return AssistantMessage(content=list(blocks), model="m")


def test_a_tool_call_from_start_to_end(ui: TerminalUI) -> None:
    ui.show(says(ToolUseBlock("1", "Bash", {"command": "make [bold]test[/bold]"})))
    assert "make [bold]test[/bold]" in output(ui)
    assert "Running Bash" in live(ui)
    ui.show(UserMessage([ToolResultBlock("1", "\x1b[31mno such target", True)]))
    assert "✘ Bash" in output(ui)
    assert "no such target" in output(ui)
    assert "Running" not in live(ui)


@pytest.mark.parametrize("failed", [True, False])
def test_what_a_refusal_tells_the_model_is_not_shown(
    failed: bool, ui: TerminalUI
) -> None:
    ui.show(says(ToolUseBlock("1", "Grep", {"pattern": "x"})))
    text = "Permission to use Grep has been denied. IMPORTANT: Try another tool."
    ui.show(UserMessage([ToolResultBlock("1", text, failed)]))
    assert ("IMPORTANT" in output(ui)) is not failed


@pytest.mark.parametrize(
    ("path", "shown"),
    [
        ("/project", ""),
        ("/project/src", ""),
        ("src", ""),
        ("/other/src", "in /other/src"),
        ("../other", "in /other"),
        ("/project-2", "in /project-2"),
    ],
)
def test_a_search_outside_the_project_says_where(path: str, shown: str) -> None:
    call = {"pattern": "x", "path": path}
    headline = tool_headline("Grep", call, Path("/project")).plain
    assert headline == f"● Grep  x  {shown}".rstrip()


def test_text_streams_and_is_then_printed_once(ui: TerminalUI) -> None:
    delta = {"type": "text_delta", "text": "All done"}
    ui.show(StreamEvent("u", "s", {"type": "content_block_delta", "delta": delta}))
    assert "All done" in live(ui)
    ui.show(says(TextBlock("All done")))
    assert "All done" in live(ui)
    assert "All done" not in output(ui)
    ui.show(says(ToolUseBlock("1", "Bash", {"command": "make"})))
    assert "All done" not in live(ui)
    assert output(ui).count("All done") == 1
    assert output(ui).index("All done") < output(ui).index("make")


def test_the_last_message_gets_a_box(ui: TerminalUI) -> None:
    ui.show(says(TextBlock("Let me look")))
    ui.show(says(TextBlock("It is blue")))
    ui.show_outcome(Outcome(Status.COMPLETED))
    before, box = output(ui).split(" Result ")
    assert "Let me look" in before
    assert "│ It is blue" in box
    assert box.index("It is blue") < box.index("Completed")
    assert output(ui).count("It is blue") == 1


def test_the_last_message_has_no_box_if_the_agent_did_not_finish(
    ui: TerminalUI,
) -> None:
    ui.show(says(TextBlock("Let me look")))
    ui.show_outcome(Outcome(Status.INTERRUPTED))
    assert output(ui).count("Let me look") == 1
    assert "Result" not in output(ui)


def test_the_last_message_is_not_lost_in_a_crash(ui: TerminalUI) -> None:
    ui.show(says(TextBlock("Let me look")))
    with pytest.raises(RuntimeError), ui:
        raise RuntimeError
    assert "\nLet me look" in output(ui)


def test_todos_are_live_progress(ui: TerminalUI) -> None:
    def todos(status: str) -> AssistantMessage:
        items = [{"content": "Fix it", "status": status}]
        return says(ToolUseBlock("1", "TodoWrite", {"todos": items}))

    ui.show(todos("in_progress"))
    assert "▶ Fix it" in live(ui)
    ui.show(todos("completed"))
    ui.show(todos("completed"))
    assert output(ui).count("✔ Fix it") == 1


def test_unknown_messages_are_ignored(ui: TerminalUI) -> None:
    ui.show(SystemMessage("something_new", {}))
    ui.show(RateLimitEvent(RateLimitInfo("allowed"), "u", "s"))
    assert output(ui) == ""


def test_formatting() -> None:
    assert clip("a\nb\nc", 2) == "a\nb\n… 1 more line"
    assert [format_duration(s) for s in (0.41, 12.9, 185)] == ["0.4s", "12s", "3m 05s"]


@pytest.fixture
def change_ui() -> TerminalChangeUI:
    return TerminalChangeUI(Console(file=io.StringIO(), width=100))


def types(monkeypatch: pytest.MonkeyPatch, *lines: str) -> None:
    """Has the user type these lines, and then Ctrl-D."""
    monkeypatch.setattr(sys, "stdin", io.StringIO("".join(f"{x}\n" for x in lines)))


def test_an_answer_can_have_several_lines(
    change_ui: TerminalChangeUI, monkeypatch: pytest.MonkeyPatch
) -> None:
    types(monkeypatch, "A todo list.", "For me.", "", "Blue")
    assert change_ui.ask_text(Question("What?", "Hint")) == "A todo list.\nFor me."
    assert change_ui.ask_text(Question("Color?", "Hint")) == "Blue"
    with pytest.raises(EOFError):
        change_ui.ask_text(Question("More?", "Hint"))


def test_an_answer_can_be_required(
    change_ui: TerminalChangeUI, monkeypatch: pytest.MonkeyPatch
) -> None:
    types(monkeypatch, "", "", "Something", "")
    assert change_ui.ask_text(Question("What?", "Hint", required=True))
    types(monkeypatch, "")
    assert change_ui.ask_text(Question("What?", "Hint")) == ""


@pytest.mark.parametrize(
    ("lines", "wish"), [(["y"], None), (["", "n", "Shorter", ""], "Shorter")]
)
def test_a_review_shows_the_document_and_asks(
    lines: list[str],
    wish: str | None,
    change_ui: TerminalChangeUI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    types(monkeypatch, *lines)
    assert change_ui.review("PRD", "It is a *list*.") == wish
    assert "It is a list." in shown(change_ui)


def test_a_review_says_that_a_document_is_gone(
    change_ui: TerminalChangeUI, monkeypatch: pytest.MonkeyPatch
) -> None:
    types(monkeypatch, "y")
    assert change_ui.review("ADR", None) is None
    assert "does without the ADR" in shown(change_ui)


@pytest.mark.parametrize(("reply", "picked"), [("1", 0), ("2", 1), ("3", None)])
def test_an_unfinished_change_can_be_picked(
    reply: str,
    picked: int | None,
    change_ui: TerminalChangeUI,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unfinished = [start_change(tmp_path, "x", name) for name in ("one", "two")]
    # Anything else is asked again.
    types(monkeypatch, "", "7", reply)
    expected = None if picked is None else unfinished[picked]
    assert change_ui.choose_change(unfinished) == expected
    assert "changes/0002.two (draft)" in shown(change_ui)


def shown(change_ui: TerminalChangeUI) -> str:
    assert isinstance(change_ui._console.file, io.StringIO)
    return change_ui._console.file.getvalue()
