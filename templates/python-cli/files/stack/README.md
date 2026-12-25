# Stack

A command line program that runs on the computer of the person who uses it. There is no
server and no database.

[`components.yaml`](components.yaml) lists the components and what they use. Versions are
in `pyproject.toml`.

## Inside the command

The commands only deal with the person: they read the arguments and show the result. What
does the work knows nothing of the terminal, so it can be tested, and used in other ways,
without one.

## Development

mise installs the tools and runs the tasks, and uv manages the Python packages. ruff lints
and formats the code, mypy checks the types, and pytest runs the tests. Their settings are
in `pyproject.toml`.
