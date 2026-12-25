# Spec

The Anvil creates small software projects and improves them with an AI agent. You say
what you want, and the agent does the work.

## Who it is for

One developer, working on their own computer, who is at home in a terminal and brings
their own Claude API key.

## Concepts

- [Projects](concepts/projects.md) - what the Anvil works on.
- [Templates](concepts/templates.md) - what a new project starts from.
- [Changes](concepts/changes.md) - how a project gets from one state to the next.
- [Runs](concepts/runs.md) - what happens each time the agent is put to work.

## Features

- [List the templates](features/templates.md) - see what a project can start from.
- [Create](features/create.md) - start a new project from a template.
- [Initialize](features/initialize.md) - say what a project should be, approve it, and have
  it built.
- [Ask](features/ask.md) - get an answer about a project, without changing it.
- [Improve](features/improve.md) - say what should change, approve it, and have it built.
- [Remove](features/remove.md) - delete a project.

## What holds everywhere

- The agent works on its own. It is not a chat, and it does not wait for approval of
  each step. What an application should be is the exception: that is up to the user, who
  approves it before anything gets built.
- You can see what the agent does while it does it.
- Nothing can spend without a limit.
- Deleting a project always asks for confirmation first.

## What it does not do

- It does not isolate the agent from the rest of the computer.
- It does not keep earlier versions of a project, or undo a change. That is up to git.
- It does not deploy or host projects.
