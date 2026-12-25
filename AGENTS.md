# The Anvil

The Anvil creates small software projects and improves them with an AI agent.

## Where things are

| Place | What it says |
| --- | --- |
| [`spec`](spec/README.md) | What the product does and for whom: its features and concepts |
| [`stack`](stack/README.md) | The components, how they fit together, and what they are made with |
| [`design`](design/README.md) | How it looks: principles, colors, marks |
| `src` | The code |
| `templates` | What new projects start from ([ADR 0008](docs/adrs/0008.templates.md)) |
| [`docs`](docs/README.md) | How to develop it, and the decisions so far (`docs/adrs`) |

`the-works` has the projects that the Anvil works on. They are not part of it.

## Keeping them together

- `spec`, `stack` and `design` say what should be true, and the code what is true. If
  they disagree, one of them has a bug. Find out which before changing either.
- A change is done when they agree again.
- They only have what should survive a rewrite of the code. What can be read from the
  code stays there.
- They describe the present. Why it got that way is in the ADRs, and plans go in neither.
- A change to a template needs a new version in its `template.yaml`.

## Checking your work

`mise check` runs the linters and type checkers, and `mise test` the tests.
