# The agent

`anvil improve` starts a Claude agent in the folder of an
[initialized](projects.md#initializing) project. It works alone until it is done, and
doesn't ask before it changes files or runs commands.

It does ask when your request could mean quite different things. The more your
prompt settles, the less it has to ask.

!!! warning "The agent is not isolated"

    The agent is told to stay in the project's folder, but nothing enforces that. It
    can do anything on your computer that you can, and it can read what is in
    `secrets/Config.secrets`.

Python packages are kept apart, though. Each project gets a `.venv` of its own, so
what the agent installs for one doesn't end up in the Anvil or in another project.

## Asking instead of improving

`anvil ask` starts an agent that can only search and read the files of the project. It
has no tools to change files or run commands, and cannot read outside the project's
folder. That is enforced, unlike the limits of `improve`.

## Describing before building

The first part of [`anvil initialize`](projects.md#initializing) is in between. The agent can
only read the project, and write in its `spec`, `design`, `stack` and `legal`. That is
enforced too. Once you approve what it wrote, it works like `improve`.

## How a run ends

| Exit code | Meaning |
| --- | --- |
| 0 | The agent finished |
| 1 | It stopped early, for example because it ran out of budget |
| 2 | The command was wrong, for example there is no such project |
| 130 | You stopped it |

## What it costs

Each command has a budget, of 1 USD unless you [change it](../settings.md). The agent
stops once it has spent it. It can go slightly over, because the cost of a step is
known only after it. `initialize` puts the agent to work several times, and the budget is for
all of them together.

## Models

The agent can use one of these. The more capable ones are for harder work, and cost more:

| Model | When to use it |
| --- | --- |
| `claude-haiku-5-5` | The default. Small and cheap, and enough for most changes |
| `claude-sonnet-5-6` | For harder work. A token costs some 20 times as much |
| `claude-opus-5-6` | For the hardest work. A token costs some 40 times as much |

```bash
mise exec -- anvil improve todo --model claude-sonnet-5-6
```

To change it for all runs, use the [settings](../settings.md).
