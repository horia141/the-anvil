# Documentation

This is a guide to developing the Anvil. The docs for the people who use it are a
site of their own, in [`src/docs`](../src/docs/README.md).

What the Anvil is meant to be is described in [`spec`](../spec/README.md),
[`stack`](../stack/README.md) and [`design`](../design/README.md)
([ADR 0007](adrs/0007.description-next-to-code.md)).

## Prepare for development

We use [mise](https://mise.jdx.dev/) for the tools and the tasks. With it in place,
run this from the root of the repository:

```bash
mise run install
```

To let the agent work, put an API key in `secrets/Config.secrets`, which is not in
git:

```bash
ANTHROPIC_API_KEY=...
```

## Everyday tasks

| Task | What it does |
| --- | --- |
| `mise check` | Run the linters and type checkers |
| `mise lint:fix` | Fix what can be fixed automatically |
| `mise test` | Run the unit tests, with coverage |
| `mise test -- -k budget` | Pass arguments on to pytest |
| `mise run test:templates` | Make a project from each template, and run its tasks |
| `mise run run:docs` | Serve the docs site, and reload it on changes |
| `mise run build:docs` | Build the docs site in `.build-cache/docs` |

`mise tasks` lists them all. The command itself runs with `mise exec -- anvil`.

## Components

Each folder in `src` is a component ([ADR 0003](adrs/0003.components.md)). The
[stack](../stack/components.yaml) says what each one is.

The tasks above cover all of them. To run one component's, use
`mise run package:src:anvil:lint`, and likewise `fix` and `test`.

### Adding a component

For a Python component in `src/core`:

1. Put the code in `src/core/anvil/core`, without any `__init__.py`.
2. Give it a `pyproject.toml` and a `package.mise.toml`, starting from those of
   `src/anvil`.
3. List it in `members` and `mypy_path` in the root `pyproject.toml`, and in
   `includes` in `mise.toml`.
4. Add it to the [stack](../stack/components.yaml).
5. Run `mise run install`.

## Templates

Each folder in `templates` is a [template](../spec/concepts/templates.md)
([ADR 0008](adrs/0008.templates.md)). To add one:

1. Make `templates/<name>/template.yaml`, with the `name` (that of the folder), a
   `description` that says when to use it, and a `version` such as `0.1.0`.
2. Put what a project gets in `templates/<name>/files`, starting from those of `empty`.
   Write `{{name}}` where the name of the project goes, and `{{package}}` where it has to
   be one that Python can import. Both work in the names of files and folders too. Git
   leaves out empty folders, so give them a `.gitkeep`. In JSX, write `{{ name }}` for a variable of your own, with
   spaces, so that it is not taken for the placeholder.
3. Give it a `mise.toml`, the tasks `install`, `check`, `lint:fix` and `test`, and the
   settings of its tools ([ADR 0009](adrs/0009.templates-bring-their-tools.md)). Without
   them a project uses those of the Anvil, which it finds in the folders above.
4. Add it to the [spec](../spec/concepts/templates.md).

After a change to a template, raise its version, and run `mise run test:templates`. It
makes a project from each and runs its tasks. `mise test` only checks that the templates
are complete.

## Unit tests

`foo.py` is tested by `foo.test.py`, next to it
([ADR 0004](adrs/0004.unit-tests.md)). They use a scripted agent, so they need no
API key and cost nothing.

## Architecture decisions

The decisions that shape the project are in [`adrs`](adrs), one numbered file each,
with the status, context, decision and consequences. Add one when a choice would
make somebody ask "why is it like this?". When a decision changes, write a new ADR
and note in the status of the old one what replaced it.
