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
`anvil initialize` settles that, and has the first version built:

1. You say what you want: what it is, how it should look and feel, what it should be made
   with, and the legal aspects. Only the first needs an answer.
2. The agent writes that into `spec`, `design`, `stack` and `legal`. It cannot touch the code
   yet.
3. You approve each of the four, or say what to change and get to see it again. You can also
   edit the files yourself before you approve them.
4. The agent builds what you approved.

You can give the answers as options too, and it only asks for the ones that are missing:

```bash
mise exec -- anvil initialize todo --about "A todo list for one person" --legal "MIT, by me"
```

`initialized` in the project's `anvil.yaml` becomes `true` when you have approved all four, so
this works only once. If the agent stops before the code is done, go on with
`anvil improve`. If you stop before that, start `anvil initialize` again: it goes on from the
descriptions that are there.

Until a project is initialized, `anvil improve` refuses to work on it. `anvil ask` works
anyway.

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
