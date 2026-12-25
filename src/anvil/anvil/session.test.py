"""Tests for the session loop, with a scripted agent in place of the real one."""

import asyncio
import json
import os
import signal
import sys
from collections.abc import AsyncIterator, Callable, Coroutine
from pathlib import Path
from typing import Any

import pytest
from claude_agent_sdk import (
    ClaudeAgentOptions,
    Message,
    PermissionResultAllow,
    PermissionResultDeny,
    ProcessError,
    ResultMessage,
    ToolPermissionContext,
)

from anvil import session
from anvil.session import AgentSession, SessionConfig, Status, outcome_of


def result(**fields: Any) -> ResultMessage:
    defaults: dict[str, Any] = {
        "subtype": "success",
        "duration_ms": 1500,
        "duration_api_ms": 1000,
        "is_error": False,
        "num_turns": 2,
        "session_id": "s",
        "total_cost_usd": 0.1,
    }
    return ResultMessage(**(defaults | fields))


class FakeUI:
    def __init__(self, interactive: bool = True) -> None:
        self.interactive = interactive
        self.shown: list[Message] = []
        self.stops = False
        self.approves = False

    def show(self, message: Message) -> None:
        self.shown.append(message)

    def ask(self, question: dict[str, Any]) -> str | list[str]:
        if self.stops:
            raise KeyboardInterrupt
        return "Blue"

    def approve(self, tool: str, tool_input: dict[str, Any], reason: str) -> bool:
        return self.approves


Script = Callable[["FakeClient"], AsyncIterator[Message]]


class FakeClient:
    script: Script

    def __init__(self, options: ClaudeAgentOptions) -> None:
        self.options = options
        self.interrupted = asyncio.Event()

    async def connect(self) -> None: ...

    async def disconnect(self) -> None: ...

    async def query(self, prompt: str) -> None: ...

    async def interrupt(self) -> None:
        self.interrupted.set()

    def receive_response(self) -> AsyncIterator[Message]:
        return type(self).script(self)


def run(script: Script, ui: FakeUI, monkeypatch: pytest.MonkeyPatch) -> session.Outcome:
    monkeypatch.setattr(FakeClient, "script", staticmethod(script), raising=False)
    monkeypatch.setattr(session, "ClaudeSDKClient", FakeClient)
    config = SessionConfig(Path("/project"), 1.0, "a-model")
    return asyncio.run(AgentSession(config, ui).improve("go"))


def options_of(
    use: Callable[[AgentSession, str], Coroutine[Any, Any, session.Outcome]],
    monkeypatch: pytest.MonkeyPatch,
) -> ClaudeAgentOptions:
    """What the agent is started with."""
    seen: list[ClaudeAgentOptions] = []

    async def script(client: FakeClient) -> AsyncIterator[Message]:
        seen.append(client.options)
        yield result()

    monkeypatch.setattr(FakeClient, "script", staticmethod(script), raising=False)
    monkeypatch.setattr(session, "ClaudeSDKClient", FakeClient)
    config = SessionConfig(Path("/the-works/demo"), 0.5, "a-model")
    asyncio.run(use(AgentSession(config, FakeUI()), "go"))
    return seen[0]


@pytest.mark.parametrize(
    ("fields", "status"),
    [
        ({}, Status.COMPLETED),
        ({"subtype": "error_max_budget_usd", "is_error": True}, Status.OUT_OF_BUDGET),
        ({"subtype": "error_max_turns", "is_error": True}, Status.OUT_OF_TURNS),
        ({"subtype": "error_during_execution", "is_error": True}, Status.FAILED),
        ({"subtype": "something_new"}, Status.FAILED),
        ({"is_error": True, "result": "Not logged in"}, Status.FAILED),
        ({"stop_reason": "refusal"}, Status.REFUSED),
        ({"stop_reason": "max_tokens"}, Status.TRUNCATED),
        ({"terminal_reason": "aborted_tools"}, Status.INTERRUPTED),
    ],
)
def test_outcome_status(fields: dict[str, Any], status: Status) -> None:
    assert outcome_of(result(**fields)).status is status


def test_the_last_of_several_results_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    async def script(client: FakeClient) -> AsyncIterator[Message]:
        yield result(total_cost_usd=0.1)
        yield result(total_cost_usd=0.3)

    ui = FakeUI()
    assert run(script, ui, monkeypatch).cost_usd == 0.3
    assert len(ui.shown) == 2


def test_a_crash_is_a_failed_outcome(monkeypatch: pytest.MonkeyPatch) -> None:
    async def script(client: FakeClient) -> AsyncIterator[Message]:
        raise ProcessError("boom", exit_code=1)
        yield  # type: ignore[unreachable]  # Makes this a generator.

    outcome = run(script, FakeUI(), monkeypatch)
    assert outcome.status is Status.FAILED
    assert "boom" in outcome.detail


def test_ctrl_c_interrupts_the_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    async def script(client: FakeClient) -> AsyncIterator[Message]:
        os.kill(os.getpid(), signal.SIGINT)
        await asyncio.wait_for(client.interrupted.wait(), timeout=5)
        yield result(subtype="error_during_execution", is_error=True)

    outcome = run(script, FakeUI(), monkeypatch)
    assert outcome.status is Status.INTERRUPTED
    assert outcome.cost_usd == 0.1


def test_a_second_ctrl_c_kills_the_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    async def script(client: FakeClient) -> AsyncIterator[Message]:
        os.kill(os.getpid(), signal.SIGINT)
        await asyncio.wait_for(client.interrupted.wait(), timeout=5)
        os.kill(os.getpid(), signal.SIGINT)
        await asyncio.sleep(5)
        yield result()

    assert run(script, FakeUI(), monkeypatch).status is Status.INTERRUPTED


def decide(ui: FakeUI, tool: str, monkeypatch: pytest.MonkeyPatch) -> Any:
    """What the session answers when the agent asks for permission."""
    decisions = []

    async def script(client: FakeClient) -> AsyncIterator[Message]:
        assert client.options.can_use_tool
        tool_input = {"questions": [{"question": "Which?", "options": []}]}
        decisions.append(
            await client.options.can_use_tool(tool, tool_input, ToolPermissionContext())
        )
        yield result()

    outcome = run(script, ui, monkeypatch)
    return decisions[0], outcome.status


def test_questions_go_to_the_user(monkeypatch: pytest.MonkeyPatch) -> None:
    decision, _ = decide(FakeUI(), "AskUserQuestion", monkeypatch)
    assert isinstance(decision, PermissionResultAllow)
    assert decision.updated_input
    assert decision.updated_input["answers"] == {"Which?": "Blue"}


@pytest.mark.parametrize("tool", ["AskUserQuestion", "Bash"])
def test_nobody_to_ask_means_no(tool: str, monkeypatch: pytest.MonkeyPatch) -> None:
    decision, status = decide(FakeUI(interactive=False), tool, monkeypatch)
    assert isinstance(decision, PermissionResultDeny)
    assert not decision.interrupt
    assert status is Status.COMPLETED


@pytest.mark.parametrize("approves", [True, False])
def test_other_calls_need_approval(
    approves: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    ui = FakeUI()
    ui.approves = approves
    decision, _ = decide(ui, "Bash", monkeypatch)
    assert isinstance(decision, PermissionResultAllow) is approves


def test_ctrl_c_at_a_question_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    ui = FakeUI()
    ui.stops = True
    decision, status = decide(ui, "AskUserQuestion", monkeypatch)
    assert isinstance(decision, PermissionResultDeny)
    assert decision.interrupt
    assert status is Status.INTERRUPTED


def draft(agent: AgentSession, prompt: str) -> Coroutine[Any, Any, session.Outcome]:
    return agent.draft(prompt, ["changes/0001.x/prd.md", "changes/0001.x/adr.md"])


@pytest.mark.parametrize("use", [AgentSession.improve, draft, AgentSession.ask])
def test_the_config_reaches_the_agent(
    use: Callable[[AgentSession, str], Coroutine[Any, Any, session.Outcome]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    options = options_of(use, monkeypatch)
    assert options.cwd == Path("/the-works/demo")
    assert options.max_budget_usd == 0.5
    assert options.model == "a-model"
    assert options.env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"


def test_asking_leaves_no_way_to_change_anything(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    options = options_of(AgentSession.ask, monkeypatch)
    assert options.tools == ["Read", "Glob", "Grep"]
    assert options.permission_mode == "dontAsk"
    assert options.disallowed_tools == ["Read(~/.claude/**)"]
    assert options.setting_sources == []


def test_drafting_can_only_write_the_files_it_is_for(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    options = options_of(draft, monkeypatch)
    assert options.tools == ["Read", "Glob", "Grep", "Edit", "Write"]
    assert options.permission_mode == "dontAsk"
    assert options.allowed_tools == [
        "Edit(/changes/0001.x/prd.md)",
        "Edit(/changes/0001.x/adr.md)",
    ]
    assert options.disallowed_tools == ["Read(~/.claude/**)"]
    assert options.setting_sources == []


def test_asking_leaves_out_the_git_status_of_our_own_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    options = options_of(AgentSession.ask, monkeypatch)
    assert options.env["CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS"] == "1"


def test_improving_is_autonomous(monkeypatch: pytest.MonkeyPatch) -> None:
    options = options_of(AgentSession.improve, monkeypatch)
    assert options.tools == {"type": "preset", "preset": "claude_code"}
    assert options.permission_mode == "bypassPermissions"
    assert options.can_use_tool is not None


def test_the_agent_does_not_get_the_instructions_above_the_project(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    options = options_of(AgentSession.improve, monkeypatch)
    assert options.settings is not None
    excluded = json.loads(options.settings)["claudeMdExcludes"]
    assert "/the-works/*.md" in excluded
    assert "/*.md" in excluded
    assert not any(pattern.startswith("/the-works/demo") for pattern in excluded)


def test_the_agent_does_not_get_our_python_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "prefix", "/anvil/venv")
    monkeypatch.setenv("PATH", "/tools/bin:/anvil/venv/bin:/usr/bin")
    monkeypatch.setenv("VIRTUAL_ENV", "/anvil/venv")
    monkeypatch.setenv("UV_PROJECT_ENVIRONMENT", "/anvil/venv")
    env = options_of(AgentSession.improve, monkeypatch).env
    assert env["PATH"] == "/tools/bin:/usr/bin"
    assert env["VIRTUAL_ENV"] == env["UV_PROJECT_ENVIRONMENT"] == ""
    assert env["MISE_CEILING_PATHS"] == "/the-works"
    assert env["MISE_TRUSTED_CONFIG_PATHS"] == "/the-works/demo"


def test_a_python_outside_a_virtual_environment_stays_on_the_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "prefix", "/usr")
    monkeypatch.setattr(sys, "base_prefix", "/usr")
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    assert session.python_env(Path("/the-works/demo"))["PATH"] == "/usr/bin:/bin"
