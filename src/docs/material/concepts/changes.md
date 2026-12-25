# Changes

Everything that happens to a project is a change. `anvil initialize` makes the first one, and
each `anvil improve` another:

1. You say what you want.
2. The agent works it out, and writes it down in the project's `changes`. It cannot touch
   anything else yet.
3. You approve each document, or say what should be different and get to see it again.
4. The agent brings `spec`, `design`, `stack` and `legal` up to date, and builds it.

## What is in a change

```text
changes/
  0001.initial/
  0002.due-dates/
    brief.md      what you said
    prd.md        why, and what changes in spec and legal
    design.md     what changes in design
    adr.md        what changes in stack, and why
    change.yaml   whether it is a draft, approved or done
```

A change only has the documents it needs. For a small fix that is a short `prd.md`.

`spec`, `design`, `stack` and `legal` say what is true now. The changes say how it got there, so
nobody edits them once they are done.

## Stopping and going on

You can stop with Ctrl-C at any time. The next `anvil improve` lists what is not finished, and
asks whether to go on with that or to start something new. A draft goes on where you left it, and
you can edit its files yourself in the meantime. An approved change goes straight to the
building.

To drop a change, delete its folder.
