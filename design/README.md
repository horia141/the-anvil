# Design

The Anvil has no graphical interface, only a terminal. So this is short: there are no
icons, pictures or mocks yet.

## Principles

- **Finished output scrolls by, and what is happening now stays at the bottom.** Nothing
  that was printed changes later.
- **Boxes are for what matters most**: the start, a question, the result and the ending.
  Everything else is plain text. More boxes would make each one worth less.
- **Lists are plain columns**, with the name first and in bold, as that is what you type
  next. They get no box and no lines.
- **Color is never the only signal.** There is always a word or a mark as well.

## Colors

The names are those of the terminal's own palette, so they follow the user's theme.

| Color | Meaning | Boxes |
| --- | --- | --- |
| Cyan | The agent at work | Agent session |
| Blue | What the agent has to say in the end | Result |
| Green | Done | Completed |
| Yellow | Stopped, or needs attention | A call to approve, and a run that stopped early |
| Red | Failed or refused | A run that failed |
| Magenta | Your turn to answer | A question |
| Dim | Details | |

## Marks

| Mark | Meaning |
| --- | --- |
| `●` | A tool call |
| `✔` and `✘` | It worked, or it failed |
| `•` | A note from the Anvil itself |
| `▶` and `○` | A step in progress, or still to do |
| `⧉` | Work in the background |
