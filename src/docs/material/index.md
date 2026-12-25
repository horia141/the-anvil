# The Anvil

The Anvil creates small projects and has a Claude agent improve them. You say what
you want, and the agent does the work: it writes the code, runs it, and tells you
what it changed.

It is a command line program with six commands:

| Command | What it does |
| --- | --- |
| `anvil templates` | List the templates that a project can start from |
| `anvil create` | Create a new project from a template |
| `anvil initialize` | Say what a project should be, approve it, and have it built |
| `anvil ask` | Have the agent answer a question about a project, without changing it |
| `anvil improve` | Say what should change in a project, approve it, and have it built |
| `anvil remove` | Remove a project, after asking |

Start with the [tutorial](tutorial.md).
