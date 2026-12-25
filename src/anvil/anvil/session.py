"""The agent session: one autonomous Claude agent working in one folder.

This is the core of the Anvil, and it is agnostic of the UI. It owns the
agent's configuration, the message loop, permissions, interrupts and working out
how a run ended. Everything the user sees or answers goes through `SessionUI`.
"""

import asyncio
import json
import os
import signal
import sys
import warnings
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path
from types import TracebackType
from typing import Any, Protocol, Self

from claude_agent_sdk import (
    CanUseToolShadowedWarning,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ClaudeSDKError,
    Message,
    PermissionResult,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    ToolPermissionContext,
)

IMPROVE_INSTRUCTIONS = """\
You are improving a single project, which lives in your working directory.

- Work autonomously. Make reasonable decisions yourself and carry the work through
  to the end, instead of stopping to ask for confirmation or to offer next steps.
- Use AskUserQuestion only when the request has readings that lead to materially
  different results, and nothing in the project settles which one is meant.
- Only create, change or delete files inside your working directory.
- What the project's AGENTS.md asks of every change is part of the request, such as
  keeping its spec and stack up to date. Do it, however small the change is, instead of
  offering it at the end.
- Check your work by running it: tests, linters, or the program itself.
- Finish with a short summary of what changed, and of anything left undone.
"""

ASK_INSTRUCTIONS = """\
You are answering a question about a single project, which lives in your working
directory.

- You can search and read inside your working directory, and nothing else. The folders
  above it are off limits, and you cannot change files or run commands. If the request
  needs that, say so instead of trying.
- Find the answer in the project's own files, not in installed packages such as those
  in .venv or node_modules, unless the question is about them.
- Answer first, in a sentence or two if that is enough. Then say which file and line it
  comes from. If the project does not settle it, say that.
"""

DRAFT_INSTRUCTIONS = """\
You are working out a change to an application, before anybody makes it. Your working
directory is its project. What you write is shown to the user, who approves it or asks for
something else. Then another agent makes the change from it.

- You are told the folder of the change. Use the Write tool to put prd.md, design.md and
  adr.md in there. The user sees and approves only those files, so what you put in your
  answer instead is lost. You can change no other file, and cannot run commands: that is for
  the next agent.
- Start with AGENTS.md, if there is one. It says what goes where. Then read spec, design,
  stack and legal, which say what is true now, and enough of the code to know what is there.
- prd.md is always needed. Its first line is a short name for the change as a heading, such
  as "# Due dates". Say in a sentence or two why it is wanted. Then say what it adds,
  changes or takes out in spec, and in legal if anything does there. In spec, each feature is
  a file in spec/features, and each concept that users have to understand one in
  spec/concepts.
- design.md is what it adds, changes or takes out in design, which is what everything that
  people see has in common. Write it only if there is something.
- adr.md is what it adds, changes or takes out in stack, such as components, what they are
  made with, or where data is kept. Write it only if there is something. It has the headings
  Context, Decision and Consequences, and says why.
- Give each file that changes a heading with its path, such as "## spec/features/due-dates.md",
  and below it the text to put there, in the present tense. If the file is there already, only
  say what is different.
- What the user says decides. Where they are silent, make the simplest choice that fits.
  Don't add features they did not ask for, or facts that you cannot know.
- The license and who owns the application are up to the user. If they don't say, leave
  them as they are.
- Be brief: this gets read and approved in a terminal. A small change needs a few lines.
- You cannot delete files. Make a document empty instead if the change does without it.
- Finish with a short list of what you decided that the user did not say. Don't repeat the
  rest.
"""

# Nothing in here can change a file or start a program, so not even a project with
# hostile instructions in its files can have the agent do it.
ASK_TOOLS = ["Read", "Glob", "Grep"]


class SessionUI(Protocol):
    """What a session needs from whoever is watching it."""

    @property
    def interactive(self) -> bool:
        """Whether there is somebody who can answer questions."""

    def show(self, message: Message) -> None:
        """Show a message from the agent. Called for every message, in order."""

    def ask(self, question: dict[str, Any]) -> str | list[str]:
        """Have the user answer one question: a label, labels, or free text."""

    def approve(self, tool: str, tool_input: dict[str, Any], reason: str) -> bool:
        """Have the user allow or refuse a tool call."""


class Status(Enum):
    """How a session ended."""

    COMPLETED = "completed"
    OUT_OF_BUDGET = "out of budget"
    OUT_OF_TURNS = "out of turns"
    TRUNCATED = "cut off at the output limit"
    REFUSED = "refused"
    INTERRUPTED = "interrupted"
    FAILED = "failed"


@dataclass(frozen=True)
class Outcome:
    """How a session ended, and what it took. Unknown figures are `None`."""

    status: Status
    detail: str = ""
    cost_usd: float | None = None
    turns: int | None = None
    duration_seconds: float | None = None
    session_id: str | None = None


@dataclass(frozen=True)
class SessionConfig:
    """What the agent works on, how much it may spend, and which model it uses."""

    cwd: Path
    max_budget_usd: float
    model: str


class SessionView(SessionUI, Protocol):
    """Shows one run of the agent, from start to end."""

    def __enter__(self) -> Self:
        """Start showing it."""

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Stop showing it."""

    def show_outcome(self, outcome: Outcome) -> None:
        """Show how it ended. Called once it is over."""


class AgentSession:
    """An agent working on a project, reporting to a `SessionUI` as it goes.

    There are three ways to use it: `improve` changes the project, `draft` only writes down
    what to change, and `ask` only reads it.
    """

    def __init__(self, config: SessionConfig, ui: SessionUI) -> None:
        """Set up a session. The agent starts once you use it."""
        self._config = config
        self._ui = ui
        self._interrupted = False
        self._killed = False
        self._interrupting: asyncio.Task[None] | None = None
        self._on_sigint: Callable[[], None] = lambda: None

    async def improve(self, prompt: str) -> Outcome:
        """Have the agent change the project. It can do whatever its user can."""
        options = replace(
            self._shared_options(
                IMPROVE_INSTRUCTIONS,
                {
                    # Have the agent keep a todo list, which is how it reports progress.
                    # ENABLE_TASKS=0 picks TodoWrite, which always sends the whole list.
                    "CLAUDE_CODE_ENABLE_TODO_TOOLS": "1",
                    "CLAUDE_CODE_ENABLE_TASKS": "0",
                    **python_env(self._config.cwd),
                },
            ),
            tools={"type": "preset", "preset": "claude_code"},
            # Fully autonomous. There is no isolation yet.
            permission_mode="bypassPermissions",
            can_use_tool=self._can_use_tool,
            # Leave out the user's own hooks, plugins and connected accounts: an
            # agent nobody supervises should not be able to reach their email.
            setting_sources=["project"],
            settings=json.dumps(
                {"claudeMdExcludes": instructions_above(self._config.cwd)}
            ),
            wait_for_background_agents=True,
        )
        return await self._run(prompt, options)

    async def draft(self, prompt: str, files: list[str]) -> Outcome:
        """Have the agent write these files of the project, and change nothing else."""
        options = replace(
            self._confined_options(DRAFT_INSTRUCTIONS),
            tools=[*ASK_TOOLS, "Edit", "Write"],
            # From the root of the project. Rules for Edit are for Write too.
            allowed_tools=[f"Edit(/{file})" for file in files],
        )
        return await self._run(prompt, options)

    async def ask(self, question: str) -> Outcome:
        """Have the agent answer from the project's files, which it cannot change."""
        return await self._run(question, self._confined_options(ASK_INSTRUCTIONS))

    def _confined_options(self, instructions: str) -> ClaudeAgentOptions:
        """For an agent that can only read, and only in the project."""
        return replace(
            self._shared_options(
                instructions,
                # Leave out the git status. A project is a folder in our own repository,
                # so it would list our files, and the agent would go looking for them.
                {"CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1"},
            ),
            tools=ASK_TOOLS,
            # Refuses what is not allowed by default, such as reading outside the
            # project.
            permission_mode="dontAsk",
            # It would allow parts of Claude Code's own folder, such as what it remembers
            # of the user's sessions. This covers searching too.
            disallowed_tools=["Read(~/.claude/**)"],
            # Not even the project's settings: they can have hooks, which run commands.
            setting_sources=[],
        )

    def _shared_options(
        self, instructions: str, env: dict[str, str]
    ) -> ClaudeAgentOptions:
        """What is the same however the agent is used."""
        return ClaudeAgentOptions(
            cwd=self._config.cwd,
            max_budget_usd=self._config.max_budget_usd,
            model=self._config.model,
            system_prompt={
                "type": "preset",
                "preset": "claude_code",
                "append": instructions,
            },
            strict_mcp_config=True,
            include_partial_messages=True,
            # Claude Code keeps one memory for a whole repository. For a project that is
            # what it remembers of the user's own sessions on the Anvil.
            env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", **env},
        )

    async def _run(self, prompt: str, options: ClaudeAgentOptions) -> Outcome:
        """Run a prompt to its end. Agent failures are returned, never raised."""
        self._interrupted = self._killed = False
        result: ResultMessage | None = None
        try:
            with warnings.catch_warnings():
                # We do want `can_use_tool` only for what bypassPermissions leaves over.
                warnings.simplefilter("ignore", CanUseToolShadowedWarning)
                client = ClaudeSDKClient(options=options)
                await client.connect()
            try:
                with self._interrupt_on_sigint(client):
                    await client.query(prompt)
                    # Background subagents get turns of their own, so there can be
                    # several results. The last one carries the running totals.
                    async for message in client.receive_response():
                        self._ui.show(message)
                        if isinstance(message, ResultMessage):
                            result = message
            finally:
                await client.disconnect()
        except ClaudeSDKError as error:
            # Ctrl-C in a terminal also reaches the agent's own process, which can
            # exit before it reports a result.
            if not self._interrupted:
                return outcome_of(result, error=str(error))
        except asyncio.CancelledError:
            if not self._killed:
                raise  # Cancelled by our caller, not by a second Ctrl-C.
        return outcome_of(result, interrupted=self._interrupted)

    async def _can_use_tool(
        self, tool: str, tool_input: dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResult:
        """Decide the few calls that still need a person in bypassPermissions mode.

        Those are the agent's questions, and commands that look destructive.
        """
        is_question = tool == "AskUserQuestion"
        if not self._ui.interactive:
            return PermissionResultDeny(
                message=(
                    "Nobody is available to answer. Use your best judgement, and "
                    "mention the assumption in your summary."
                    if is_question
                    else "Nobody is available to approve this. Find another way."
                )
            )
        try:
            with self._plain_sigint():
                if is_question:
                    questions = tool_input.get("questions", [])
                    answers = {q["question"]: self._ui.ask(q) for q in questions}
                    return PermissionResultAllow(
                        updated_input={"questions": questions, "answers": answers}
                    )
                reason = context.decision_reason or context.title or ""
                if self._ui.approve(tool, tool_input, reason):
                    return PermissionResultAllow(updated_input=tool_input)
                return PermissionResultDeny(message="The user refused this call.")
        except (KeyboardInterrupt, EOFError):
            self._interrupted = True
            return PermissionResultDeny(message="The user stopped it.", interrupt=True)

    @contextmanager
    def _interrupt_on_sigint(self, client: ClaudeSDKClient) -> Iterator[None]:
        """Have the first Ctrl-C stop the agent cleanly, and the second one kill it."""
        loop = asyncio.get_running_loop()
        running = asyncio.current_task()

        async def interrupt() -> None:
            try:
                await client.interrupt()
            except ClaudeSDKError:
                pass  # The agent is already gone, so there is nothing to stop.

        def on_sigint() -> None:
            if self._interrupted and running is not None:
                self._killed = True
                running.cancel()
                return
            self._interrupted = True
            self._interrupting = loop.create_task(interrupt())

        self._on_sigint = on_sigint
        loop.add_signal_handler(signal.SIGINT, on_sigint)
        try:
            yield
        finally:
            loop.remove_signal_handler(signal.SIGINT)

    @contextmanager
    def _plain_sigint(self) -> Iterator[None]:
        """Have Ctrl-C raise `KeyboardInterrupt`, as reading from a terminal needs."""
        loop = asyncio.get_running_loop()
        loop.remove_signal_handler(signal.SIGINT)
        try:
            yield
        finally:
            loop.add_signal_handler(signal.SIGINT, self._on_sigint)


def instructions_above(project: Path) -> list[str]:
    """Patterns for the instructions to agents in the folders above a project.

    Those are about the Anvil itself, and would be loaded next to the project's own.
    """
    return [
        str(folder / files)
        for folder in project.parents
        for files in ("*.md", ".claude/**")
    ]


def python_env(project: Path) -> dict[str, str]:
    """What has the agent use a project's tools and Python packages, and not our own.

    The agent inherits our environment, where uv and `PATH` lead to our virtual
    environment. Without that, uv gives the project a `.venv` of its own.
    """
    path = os.environ.get("PATH", "").split(os.pathsep)
    if sys.prefix != sys.base_prefix:  # We are in a virtual environment.
        path = [entry for entry in path if entry != str(Path(sys.prefix, "bin"))]
    return {
        # They cannot be removed, only replaced. To uv, empty is the same as not set.
        "UV_PROJECT_ENVIRONMENT": "",
        "VIRTUAL_ENV": "",
        "PATH": os.pathsep.join(path),
        # A shell that activates mise would find our mise.toml in a folder above the
        # project, and set all of the above again. This has it stop looking there.
        "MISE_CEILING_PATHS": str(project.parent),
        # mise refuses settings that nobody said to trust, and with them the project's
        # tasks. The agent can run anything in there anyway.
        "MISE_TRUSTED_CONFIG_PATHS": str(project),
    }


def outcome_of(
    result: ResultMessage | None, *, interrupted: bool = False, error: str = ""
) -> Outcome:
    """Work out how a session ended from its last result."""
    if result is None:
        if interrupted:
            return Outcome(Status.INTERRUPTED)
        return Outcome(Status.FAILED, error or "The agent stopped without a result.")

    detail = "; ".join(result.errors or [])
    if interrupted or result.terminal_reason in ("aborted_streaming", "aborted_tools"):
        status, detail = Status.INTERRUPTED, ""
    elif result.subtype == "error_max_budget_usd":
        status = Status.OUT_OF_BUDGET
    elif result.subtype == "error_max_turns":
        status = Status.OUT_OF_TURNS
    elif result.stop_reason == "refusal":
        status, detail = Status.REFUSED, detail or result.result or ""
    elif result.is_error or result.subtype != "success" or error:
        # A failed API call, such as a bad login, is a "success" with is_error set.
        status = Status.FAILED
        detail = detail or error or result.result or result.subtype
        if result.api_error_status:
            detail = f"{detail} (HTTP {result.api_error_status})"
    elif result.stop_reason == "max_tokens":
        status = Status.TRUNCATED
    else:
        status = Status.COMPLETED
    return Outcome(
        status=status,
        detail=detail,
        cost_usd=result.total_cost_usd,
        turns=result.num_turns,
        duration_seconds=result.duration_ms / 1000,
        session_id=result.session_id,
    )
