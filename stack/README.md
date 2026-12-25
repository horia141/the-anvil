# Stack

The Anvil is a command line program, and runs on the computer of the person who uses it.
There are no servers and no database: the projects are plain folders.

## Components

[`components.yaml`](components.yaml) lists them, with the type of each, what it is made
with, and what it is connected to. That includes what is outside of the Anvil, such as
the Claude API. Each component is a folder in `src`, except for the templates: they are
copied, and never run as a part of the Anvil.

## Inside the `anvil` command

```text
person ── anvil command ── use case ── agent session ── Claude Agent SDK ── Claude API
               │              │              │                 │
           terminal UI ───────┴──────────────┘          the-works/<project>
```

- The **agent session** is the core, and is meant to outlast what is around it. It has
  one method for each way of using the agent, and knows nothing of terminals.
- A **use case** is one thing that the Anvil can do, and each command goes through one. It can
  be as little as to list the templates, or take several steps, such as to have the agent
  work out a change, the user approve it, and the agent build it. It knows nothing of
  terminals either.
- What the Anvil has to remember is in the project itself: `anvil.yaml` for the project, and a
  folder in `changes` for each change. So a change can go on another day.
- The **terminal UI** shows what happens and passes on the user's answers. Another interface
  would take its place, without a change to the other two.
- The **Claude Agent SDK** brings its own copy of Claude Code, which runs as a process of
  its own in the folder of the project. That process does the work and calls the API.

## Settings and secrets

Settings are environment variables. They can also be in `secrets/Config.secrets`, which
is not in git. The [docs site](../src/docs/material/settings.md) lists them.

## Development

mise installs the tools and runs the tasks, uv manages the Python packages, and pnpm the
few tools that come from npm. Projects have tools and tasks of their own, which they get
from their template. The [guide](../docs/README.md) says how to use them.
