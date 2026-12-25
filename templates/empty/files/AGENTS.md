# {{name}}

## Where things are

| Place | What it says |
| --- | --- |
| [`spec`](spec/README.md) | What the application does and for whom, with a file for each feature in `spec/features` and each concept in `spec/concepts` |
| [`stack`](stack/README.md) | The components, how they are connected, and what they are made with |
| [`design`](design/README.md) | What everything that people see has in common |
| [`legal`](legal/README.md) | The license, privacy policy and the like |
| `src` | The code, with a folder for each component |
| `changes` | What was decided for each change, in a folder of its own. The Anvil adds them |
| `mise.toml` and `tasks` | The tools, and the everyday tasks |

## Keeping them together

- `spec`, `stack` and `design` say what should be true, and the code what is true. If they
  disagree, one of them has a bug.
- A change is done when they agree again. That goes for the first one too: once there is
  code, `spec` says what it does, and `stack` what it is made with. Replace "Nothing here
  yet" with what the request and the code tell you.
- `legal` is up to the owner. Leave it alone unless you are asked to work on it.
- Keep them short. They only have what should survive a rewrite of the code. What can be
  read from the code stays there.
- A concept is something that users have to understand. Not every entity in the code is
  one.
- `changes` says how it got here, and the others what is true now. Each change is a record of
  what was approved, so leave it as it is.
- `README.md` says how to run the application, and how to check it.

## Checking your work

`mise check` runs the linters and type checkers, and `mise test` the tests. They are in
`tasks`, and do nothing yet. When you choose a language, add its tools to `mise.toml`, and
have `install`, `check`, `lint:fix` and `test` do what their descriptions say. Give the
tools settings of their own as well: without them, some take those of a folder above.
