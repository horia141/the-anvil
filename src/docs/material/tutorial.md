# Tutorial

This takes a project from nothing to a working program. Run the commands from the
root of the repository. First install what the Anvil needs, and put your API key in
the [settings](settings.md):

```bash
mise run install
```

## Create a project

```bash
mise exec -- anvil create todo --template python-cli
```

There is now a folder `the-works/todo`. It comes from a
[template](concepts/templates.md) for command line programs in Python, so it has a small
program that runs, and the places for a description of what it does.

## Say what it should be

```bash
mise exec -- anvil initialize todo
```

It asks four questions: what the application is, how it should look and feel, what it should
be made with, and what the legal aspects are. For the first one, "A small todo list, where I
can add todos and tick them off" is enough. You can leave the others empty. An empty line
ends an answer.

The agent then writes down [what it is going to make](concepts/changes.md), in up to three
documents: a PRD, a design and an ADR. Approve each with `y`. With `n` you can say what should be
different.

Once you have approved everything, the agent builds it. Its work shows as it happens: what it
says, the tools it uses, and its list of steps. It may ask you a question. Answer with the
number of an option, or type an answer of your own.

At the end you see how it went, and what it cost.

## Improve it

```bash
mise exec -- anvil improve todo --prompt "Add due dates"
```

It goes the same way: the agent works it out, you approve it, and the agent builds it. Without
`--prompt`, it asks what should change. Do that for as long as there is something to improve.

To stop early, press Ctrl-C. What is there until then stays, and the next `anvil improve` offers
to go on with it.

## Try it

```bash
cd the-works/todo
mise trust
mise run install
mise exec -- todo --help
cd ../..
```

mise needs the `trust` only once. The other [tasks](concepts/projects.md#everyday-tasks)
check and test the program.

## Ask about it

```bash
mise exec -- anvil ask todo --prompt "Where are the todos stored?"
```

The agent reads the project and answers. It cannot change anything.

## Remove it

```bash
mise exec -- anvil remove todo
```

!!! warning

    This cannot be undone. The projects are not in git, unless you put them there.
