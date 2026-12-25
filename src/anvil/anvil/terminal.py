"""Shows the work of the agent in a terminal, and has the user answer, with rich."""

import difflib
import json
import os
import select
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from importlib import import_module
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from claude_agent_sdk import (
    AssistantMessage,
    ConversationResetMessage,
    Message,
    RateLimitEvent,
    ResultMessage,
    ServerToolResultBlock,
    ServerToolUseBlock,
    StreamEvent,
    SystemMessage,
    TaskNotificationMessage,
    TaskProgressMessage,
    TaskStartedMessage,
    TaskUpdatedMessage,
    TextBlock,
    ThinkingBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)
from claude_agent_sdk.types import TERMINAL_TASK_STATUSES
from rich.console import Console, Group, RenderableType
from rich.live import Live
from rich.markdown import Markdown
from rich.padding import Padding
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.spinner import Spinner
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from anvil.changes import Change
from anvil.session import Outcome, SessionConfig, Status
from anvil.use_case.make_change import Question

RESULT_LINES = 6
DIFF_LINES = 30
LIVE_LINES = 12

# The input that best says what a call is about, by order of preference.
HEADLINE_INPUTS = (
    "command",
    "file_path",
    "notebook_path",
    "pattern",
    "url",
    "query",
    "description",
    "skill",
    "path",
)
# Tools whose results only repeat what is already on screen, or in a file.
QUIET_TOOLS = ("Read", "Edit", "Write", "NotebookEdit", "AskUserQuestion")
# How the result of a stopped or refused call starts. The rest are instructions for the
# model.
STOPPED_RESULTS = (
    "The user doesn't want to proceed with this tool use.",
    "Permission to use ",
)
TODO_MARKS = {
    "completed": ("✔", "green"),
    "in_progress": ("▶", "bold cyan"),
    "pending": ("○", "dim"),
}
STATUS_STYLES = {
    Status.COMPLETED: "green",
    Status.OUT_OF_BUDGET: "yellow",
    Status.OUT_OF_TURNS: "yellow",
    Status.TRUNCATED: "yellow",
    Status.INTERRUPTED: "yellow",
    Status.REFUSED: "red",
    Status.FAILED: "red",
}


class TerminalUI:
    """A `SessionUI` for a person at a terminal. Use as a context manager.

    Finished output scrolls by as normal. Below it is a live area, with the text
    being written, the agent's todo list and what is running right now.
    """

    def __init__(self, console: Console, config: SessionConfig) -> None:
        """Set up for one session. Nothing shows until the context is entered."""
        self._console = console
        self._config = config
        self._spinner = Spinner("dots", style="cyan")
        self._started_at = time.monotonic()
        self._greeted = False
        self._activity = "Starting"
        self._streaming = ""
        self._streaming_style = ""
        # What the agent said last. It is held back until it is clear whether more
        # follows, because the very last message gets a box of its own.
        self._last_text = ""
        self._todos: list[dict[str, Any]] = []
        self._tools: dict[str, tuple[ToolUseBlock, float]] = {}
        self._tool_count = 0
        self._tasks: dict[str, str] = {}
        # Last, because it draws the live area right away.
        self._live = Live(
            console=console,
            get_renderable=self._live_area,
            refresh_per_second=10,
            transient=True,
        )

    def __enter__(self) -> Self:
        """Start the live area."""
        self._live.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Take the live area away."""
        self._live.stop()
        if exc_type:  # There will be no outcome to show it with.
            self._print_last_text()

    # What the session calls.

    @property
    def interactive(self) -> bool:
        """Whether both the input and the output are a terminal."""
        return is_interactive(self._console)

    def show(self, message: Message) -> None:
        """Print a message, or update the live area with it."""
        nested = bool(getattr(message, "parent_tool_use_id", None))
        match message:
            case StreamEvent():
                if not nested:
                    self._show_stream_event(message.event)
            case AssistantMessage():
                self._show_assistant(message, nested)
            case UserMessage():
                if isinstance(message.content, list):
                    for block in message.content:
                        if isinstance(block, ToolResultBlock):
                            self._show_tool_result(block, nested)
            case SystemMessage():
                self._show_system(message)
            case RateLimitEvent():
                self._show_rate_limit(message)
            case ConversationResetMessage():
                self._note("The conversation was reset.")
            case ResultMessage():
                # The outcome is shown at the end. This only finishes a turn.
                self._streaming = ""
                self._activity = "Waiting for background work"
                self._show_denials(message)

    def ask(self, question: dict[str, Any]) -> str | list[str]:
        """Show a question with its options, until there is a valid answer."""
        options = question.get("options", [])
        multiple = bool(question.get("multiSelect"))
        table = Table(box=None, show_header=False, padding=(0, 1))
        table.add_column(style="bold cyan", justify="right")
        table.add_column()
        for number, option in enumerate(options, 1):
            text = Text(option["label"], style="bold")
            if option.get("description"):
                text.append(f"\n{option['description']}", style="not bold dim")
            table.add_row(str(number), text)

        hint = "Numbers separated by commas" if multiple else "A number"
        with self._paused():
            self._console.print(
                Panel(
                    Group(Text(question["question"]), Text(), table),
                    title=Text(question.get("header") or "Question"),
                    subtitle=f"{hint}, or your own answer",
                    border_style="magenta",
                )
            )
            while True:
                reply = Prompt.ask("[magenta]Answer[/]", console=self._console).strip()
                answer = parse_answer(reply, [o["label"] for o in options], multiple)
                if answer:
                    return answer
                self._console.print("[red]That is not one of the options.[/]")

    def approve(self, tool: str, tool_input: dict[str, Any], reason: str) -> bool:
        """Show a tool call and ask whether to allow it. The default is no."""
        with self._paused():
            self._console.print(
                Panel(
                    Group(
                        Text(reason or "This call needs your approval.", style="dim"),
                        Text(),
                        Text(json.dumps(tool_input, indent=2, ensure_ascii=False)),
                    ),
                    title=Text(f"Allow {tool}?"),
                    border_style="yellow",
                )
            )
            return Confirm.ask("Allow it?", console=self._console, default=False)

    def show_outcome(self, outcome: Outcome) -> None:
        """Show the last message, and how the session ended. Call it once it is over."""
        if self._last_text and outcome.status is Status.COMPLETED:
            self._console.print()
            self._console.print(
                Panel(Markdown(self._last_text), title="Result", border_style="blue")
            )
            self._last_text = ""
        self._print_last_text()
        style = STATUS_STYLES[outcome.status]
        facts = []
        if outcome.cost_usd is not None:
            budget = self._config.max_budget_usd
            facts.append(f"${outcome.cost_usd:.4f} of ${budget:.2f}")
        if outcome.turns is not None:
            facts.append(count(outcome.turns, "turn"))
        facts.append(count(self._tool_count, "tool call"))
        if outcome.duration_seconds is not None:
            facts.append(format_duration(outcome.duration_seconds))

        body = Text(" · ".join(facts))
        if outcome.detail:
            body = Text(f"{outcome.detail}\n\n").append_text(body)
        if outcome.session_id:
            body.append(f"\nsession {outcome.session_id}", style="dim")
        title = Text(outcome.status.value.capitalize(), style=f"bold {style}")
        self._console.print(Panel(body, title=title, border_style=style))

    # Messages.

    def _show_stream_event(self, event: dict[str, Any]) -> None:
        match event.get("type"):
            case "message_start":
                self._print_last_text()
                self._streaming = ""
                self._activity = "Thinking"
            case "content_block_start":
                self._print_last_text()
                block = event.get("content_block", {})
                self._streaming = ""
                match block.get("type"):
                    case "text":
                        self._activity, self._streaming_style = "Writing", ""
                    case "thinking" | "redacted_thinking":
                        self._activity = "Thinking"
                        self._streaming_style = "dim italic"
                    case "tool_use" | "server_tool_use":
                        self._activity = f"Preparing {tool_label(block['name'])}"
            case "content_block_delta":
                delta = event.get("delta", {})
                self._streaming += delta.get("text") or delta.get("thinking") or ""

    def _show_assistant(self, message: AssistantMessage, nested: bool) -> None:
        if not nested:
            self._streaming = ""
        for block in message.content:
            match block:
                case TextBlock(text) if text.strip():
                    if nested:
                        self._print(Markdown(text), nested)
                    else:
                        self._print_last_text()
                        self._last_text = text
                case ThinkingBlock(thinking) if thinking.strip():
                    thought = Text(thinking.strip(), style="dim italic")
                    self._print(thought, nested, gap=True)
                case ToolUseBlock():
                    self._show_tool_use(block, nested)
                case ServerToolUseBlock(name=name, input=tool_input):
                    self._tool_count += 1
                    headline = tool_headline(name, tool_input, self._config.cwd)
                    self._print(headline, nested, gap=True)
                case ServerToolResultBlock(content=content):
                    if "error" in str(content.get("type", "")):
                        self._print(Text("  ✘ failed", style="red"), nested)
        if message.error:
            reason = message.error.replace("_", " ")
            self._print(Text(f"✘ API error: {reason}", style="red"), nested)

    def _show_tool_use(self, block: ToolUseBlock, nested: bool) -> None:
        self._tools[block.id] = (block, time.monotonic())
        self._tool_count += 1
        if block.name == "TodoWrite":
            # Shown in the live area, and its result says nothing of interest.
            if not nested:
                self._show_todos(block.input.get("todos"))
            return
        if block.name == "AskUserQuestion":
            return  # Shown when it is asked.
        headline = tool_headline(block.name, block.input, self._config.cwd)
        self._print(headline, nested, gap=True)
        if preview := edit_preview(block.name, block.input):
            self._print(Padding(preview, (0, 0, 0, 2)), nested)

    def _show_todos(self, todos: Any) -> None:
        """Take over a new todo list, and print the steps that it finishes."""
        if not isinstance(todos, list):
            return
        done = {t.get("content") for t in self._todos if t.get("status") == "completed"}
        self._todos = [t for t in todos if isinstance(t, dict)]
        for todo in self._todos:
            if todo.get("status") == "completed" and todo.get("content") not in done:
                done_step = Text(f"✔ {todo.get('content')}", style="green")
                self._print(done_step, nested=False, gap=True)

    def _show_tool_result(self, block: ToolResultBlock, nested: bool) -> None:
        call, started_at = self._tools.pop(block.tool_use_id, (None, time.monotonic()))
        self._activity = "Thinking"
        name = call.name if call else "Tool"
        if name == "TodoWrite" and not block.is_error:
            return
        failed = bool(block.is_error)
        took = format_duration(time.monotonic() - started_at)
        style = "red" if failed else "green"
        headline = Text(f"  {'✘' if failed else '✔'} ", style=style)
        headline.append(f"{tool_label(name)} {took}", style="dim")
        self._print(headline, nested)
        output = result_text(block.content)
        if failed and output.startswith(STOPPED_RESULTS):
            return
        # What was read or edited is not worth repeating, unless it went wrong.
        if output and (failed or name not in QUIET_TOOLS):
            text = Text.from_ansi(
                clip(output, RESULT_LINES), style="red" if failed else "dim"
            )
            self._print(Padding(text, (0, 0, 0, 4)), nested)

    def _show_system(self, message: SystemMessage) -> None:
        data = message.data
        match message:
            case TaskStartedMessage(task_id=task_id, description=description):
                self._tasks[task_id] = description
            case TaskProgressMessage(task_id=task_id, description=description):
                self._tasks[task_id] = description
            case TaskNotificationMessage(task_id=task_id, status=status):
                self._tasks.pop(task_id, None)
                if status != "completed":
                    self._note(f"Background task {status}: {message.summary}", "yellow")
            case TaskUpdatedMessage(task_id=task_id, status=status):
                if status in TERMINAL_TASK_STATUSES:
                    self._tasks.pop(task_id, None)
            case SystemMessage(subtype="init"):
                self._greet(data)
            case SystemMessage(subtype="status"):
                if data.get("status") == "compacting":
                    self._activity = "Compacting the conversation"
                if data.get("compact_error"):
                    self._note(f"Compacting failed: {data['compact_error']}", "yellow")
            case SystemMessage(subtype="compact_boundary"):
                self._note("Summarised the conversation so far, to free up context.")
            case SystemMessage(subtype="informational"):
                warning = data.get("level") == "warning"
                self._note(str(data.get("content", "")), "yellow" if warning else "dim")
            case SystemMessage(subtype="api_retry"):
                self._note("The API call failed, trying again.", "yellow")
            case SystemMessage(subtype="permission_denied"):
                self._note(f"Blocked {data.get('tool_name')}", "yellow")

    def _greet(self, data: dict[str, Any]) -> None:
        if self._greeted:
            return  # Every turn starts with one of these.
        self._greeted = True
        self._activity = "Thinking"
        table = Table.grid(padding=(0, 2))
        table.add_column(style="dim")
        table.add_row("folder", Text(str(self._config.cwd)))
        table.add_row("model", Text(str(data.get("model", "unknown"))))
        table.add_row("budget", f"${self._config.max_budget_usd:.2f}")
        self._console.print(Panel(table, title="Agent session", border_style="cyan"))

    def _show_rate_limit(self, message: RateLimitEvent) -> None:
        info = message.rate_limit_info
        if info.status == "allowed":
            return
        window = (info.rate_limit_type or "usage").replace("_", " ")
        text = f"The {window} rate limit is "
        text += "reached" if info.status == "rejected" else "close"
        if info.utilization is not None:
            text += f", at {info.utilization:.0%}"
        if info.resets_at:
            resets_at = datetime.fromtimestamp(info.resets_at, UTC).astimezone()
            text += f". It resets at {resets_at:%H:%M}"
        self._note(text, "red" if info.status == "rejected" else "yellow")

    def _show_denials(self, message: ResultMessage) -> None:
        names = [
            tool_label(str(denial.get("tool_name", "unknown")))
            for denial in message.permission_denials or []
            if isinstance(denial, dict) and denial.get("tool_name") != "AskUserQuestion"
        ]
        if names:
            # Not a `_note`, which would print the last message before its time.
            text = f"• Not allowed to run: {', '.join(names)}"
            self._console.print(Text(text, style="yellow"))

    # Output.

    def _print(
        self, renderable: RenderableType, nested: bool, gap: bool = False
    ) -> None:
        """Print above the live area. What a subagent does is indented."""
        self._print_last_text()
        if gap and not nested:
            self._console.print()
        self._console.print(Padding(renderable, (0, 0, 0, 4)) if nested else renderable)

    def _print_last_text(self) -> None:
        """Print what the agent said last like any other text, as more follows it."""
        if self._last_text:
            self._console.print()
            self._console.print(Markdown(self._last_text))
            self._last_text = ""

    def _note(self, text: str, style: str = "dim") -> None:
        self._print_last_text()
        self._console.print(Text(f"• {text}", style=style))

    @contextmanager
    def _paused(self) -> Iterator[None]:
        """Take the live area away, so that the user can type."""
        self._print_last_text()
        self._live.stop()
        try:
            yield
        except (KeyboardInterrupt, EOFError):
            self._console.print()  # The cursor is still on the line of the prompt.
            raise
        finally:
            self._live.start()

    def _live_area(self) -> RenderableType:
        parts: list[RenderableType] = [Text()]
        if writing := self._streaming.strip() or self._last_text.strip():
            # Keep to the end of long text: the live area cannot scroll.
            text = Text(writing, style=self._streaming_style)
            lines = text.wrap(self._console, self._console.width)[-LIVE_LINES:]
            parts += [Text("\n").join(lines), Text()]
        for todo in self._todos:
            mark, style = TODO_MARKS.get(str(todo.get("status")), TODO_MARKS["pending"])
            parts.append(Text(f"{mark} {todo.get('content')}", style=style))
        for description in self._tasks.values():
            parts.append(Text(f"⧉ {description}", style="blue", no_wrap=True))

        activity = self._activity
        if self._tools:
            names = [tool_label(call.name) for call, _ in self._tools.values()]
            activity = f"Running {', '.join(names)}"
        elapsed = format_duration(time.monotonic() - self._started_at)
        status = Text(activity, style="cyan")
        status.append(
            f"  {elapsed} · {count(self._tool_count, 'tool call')} · Ctrl-C to stop",
            style="dim",
        )
        self._spinner.update(text=status)
        parts.append(self._spinner)
        return Group(*parts)


class TerminalChangeUI:
    """A `ChangeUI` for a person at a terminal."""

    def __init__(self, console: Console) -> None:
        """Set up for this console."""
        self._console = console

    @property
    def interactive(self) -> bool:
        """Whether both the input and the output are a terminal."""
        return is_interactive(self._console)

    def show_step(self, title: str) -> None:
        """Print a line across the screen, with the title in it."""
        self._console.print()
        self._console.rule(Text(title, style="bold cyan"), style="cyan")

    def ask_text(self, question: Question) -> str:
        """Have the user type or paste some lines, which end with an empty one."""
        self._console.print()
        self._console.print(Text(question.title, style="bold magenta"))
        self._console.print(Text(question.hint, style="dim"))
        self._console.print(Text("An empty line ends it.", style="dim"))
        while not (text := read_lines()) and question.required:
            self._console.print("[red]This one is needed.[/]")
        return text

    def choose_change(self, unfinished: list[Change]) -> Change | None:
        """List the changes, and have the user pick one by its number, or a new one."""
        self._console.print()
        self._console.print(
            Text("Not everything is finished yet.", style="bold magenta")
        )
        new = len(unfinished) + 1
        for number, change in enumerate(unfinished, start=1):
            self._console.print(
                Text(f"  {number}. Go on with {change.path} ({change.status})")
            )
        self._console.print(Text(f"  {new}. Start a new one"))
        numbers = [str(number) for number in range(1, new + 1)]
        reply = Prompt.ask("Which one?", console=self._console, choices=numbers)
        return None if reply == str(new) else unfinished[int(reply) - 1]

    def review(self, title: str, text: str | None) -> str | None:
        """Print the document, and ask for a yes, or for what has to change."""
        self._console.print()
        if text is None:
            self._console.print(
                Text(f"The change now does without the {title}.", style="yellow")
            )
        else:
            self._console.print(Panel(Markdown(text), title=title, border_style="dim"))
        self._console.print()
        # No default, so that a stray Enter approves nothing.
        if Confirm.ask(f"Approve the {title}?", console=self._console):
            return None
        return self.ask_text(
            Question("What should be different?", f"In the {title}.", required=True)
        )

    def open_session(self, config: SessionConfig) -> TerminalUI:
        """What shows a run of the agent."""
        return TerminalUI(self._console, config)


def is_interactive(console: Console) -> bool:
    """Whether there is somebody to read what we print, and to type an answer."""
    return console.is_terminal and sys.stdin.isatty()


def read_lines() -> str:
    """What the user types or pastes, up to an empty line or Ctrl-D."""
    # Has `input` take lines of any length. Without it, a terminal cuts them off, on macOS
    # at 1024 characters.
    import_module("readline")

    lines: list[str] = []
    while True:
        try:
            line = input("> ")
        except EOFError:
            if not lines:
                raise
            break
        # An empty line in the middle of pasted text does not end it.
        if not line.strip() and not input_is_waiting():
            break
        lines.append(line)
    return "\n".join(lines).strip()


def input_is_waiting() -> bool:
    """Whether there is more to read already, as when text was pasted."""
    if not sys.stdin.isatty():
        return False
    ready, _, _ = select.select([sys.stdin], [], [], 0.05)
    return bool(ready)


def parse_answer(
    reply: str, labels: list[str], multiple: bool
) -> str | list[str] | None:
    """Turn what the user typed into labels, or keep it as an answer of their own.

    Returns `None` for an empty reply, and for numbers that are not options.
    """
    parts = [part.strip() for part in reply.split(",")] if multiple else [reply]
    if not reply or not all(part.isdecimal() for part in parts):
        return reply or None
    numbers = [int(part) for part in parts]
    if not all(1 <= number <= len(labels) for number in numbers):
        return None
    chosen = [labels[number - 1] for number in numbers]
    return chosen if multiple else chosen[0]


def tool_label(name: str) -> str:
    """Make `mcp__server__tool` readable."""
    return name.removeprefix("mcp__").replace("__", ": ")


def tool_headline(name: str, tool_input: dict[str, Any], cwd: Path) -> Text:
    """One line on what a tool call does, and where if that is outside `cwd`."""
    headline = Text("● ", style="cyan").append(tool_label(name), style="bold")
    for key in HEADLINE_INPUTS:
        if value := tool_input.get(key):
            headline.append(f"  {clip(str(value), 4)}", style="yellow")
            break
    if "pattern" in tool_input and (folder := tool_input.get("path")):
        # Without following links, but with any ".." worked out.
        searched = Path(os.path.normpath(cwd / str(folder)))
        if not searched.is_relative_to(cwd):
            headline.append(f"  in {searched}", style="dim")
    return headline


def edit_preview(name: str, tool_input: dict[str, Any]) -> RenderableType | None:
    """What an edit changes, or `None` if the call is not an edit."""
    path = str(tool_input.get("file_path", ""))
    if name == "Write":
        content = clip(str(tool_input.get("content", "")), DIFF_LINES)
        return Syntax(content, Path(path).suffix.lstrip(".") or "text", word_wrap=True)
    if name == "Edit":
        diff = difflib.unified_diff(
            str(tool_input.get("old_string", "")).splitlines(),
            str(tool_input.get("new_string", "")).splitlines(),
            lineterm="",
        )
        # The first two lines are the file names, which the headline has.
        text = "\n".join(list(diff)[2:])
        return Syntax(clip(text, DIFF_LINES), "diff", word_wrap=True)
    return None


def result_text(content: str | list[dict[str, Any]] | None) -> str:
    """The text of a tool's result."""
    if content is None or isinstance(content, str):
        return content or ""
    return "\n".join(
        str(item["text"]) if item.get("type") == "text" else f"[{item.get('type')}]"
        for item in content
    )


def clip(text: str, limit: int) -> str:
    """Keep to a number of lines, and say how many are left out."""
    lines = text.strip("\n").splitlines()
    if len(lines) <= limit:
        return "\n".join(lines)
    return "\n".join([*lines[:limit], f"… {count(len(lines) - limit, 'more line')}"])


def count(number: int, noun: str) -> str:
    """Such as `1 turn` or `2 turns`."""
    return f"{number} {noun}{'' if number == 1 else 's'}"


def format_duration(seconds: float) -> str:
    """Such as `0.4s`, `12s` or `3m 05s`."""
    if seconds < 10:
        return f"{seconds:.1f}s"
    minutes, rest = divmod(int(seconds), 60)
    return f"{minutes}m {rest:02}s" if minutes else f"{rest}s"
