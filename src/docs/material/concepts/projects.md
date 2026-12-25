# Projects

A project is a folder in `the-works`. The name of the folder is the name of the
project, and there is nothing else to it: any folder you put there is a project. One
that you create with the Anvil starts from a [template](templates.md).

Names have letters, digits, dots, dashes and underscores, and start with a letter or
a digit.

Each project stands alone. It has its own dependencies and tools, and the repository
of the Anvil leaves `the-works` out of git.

## Initializing

A new project has what is true for its type of application, but knows nothing about yours.
`anvil initialize` settles that with a first [change](changes.md), and has it built. It asks what
the application is, how it should look and feel, what it should be made with, and what the legal
aspects are. Only the first needs an answer.

You can give the answers as options too, and it only asks for the ones that are missing:

```bash
mise exec -- anvil initialize todo --about "A todo list for one person" --legal "MIT, by me"
```

`initialized` in the project's `anvil.yaml` becomes `true` when you have approved the change, so
this works only once. Until then, `anvil improve` refuses to work on the project. `anvil ask`
works anyway.

That goes for projects that have code already, too. The agent then describes what is there,
together with what you want to be different, and keeps the rest. If the project has a
description that you are happy with, you can also put `initialized: true` in its `anvil.yaml`
yourself.

## Everyday tasks

Every project that comes from a template has the same tasks. Run them in its folder, after
a `mise trust` the first time:

| Task | What it does |
| --- | --- |
| `mise run install` | Install what the project needs |
| `mise check` | Run the linters and type checkers |
| `mise lint:fix` | Fix what can be fixed automatically |
| `mise test` | Run the tests. For a docs site, they are that it builds and has no broken links |

In a project from the `empty` template they do nothing, until the agent or you choose what
it is made with.
