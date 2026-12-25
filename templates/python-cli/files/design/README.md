# Design

The program has no graphical interface, only a terminal. This is what everything it prints
has in common.

## Principles

- **The result goes to the standard output, and everything else to the standard error.**
  That way the result can go to a file or to another program.
- **Say what happened, and no more.** One line is enough for something that worked.
- **An error says what is wrong and what to do about it**, in words meant for the user.
  They never see a traceback for a mistake of their own.
- **Color is never the only signal.** There is always a word or a mark as well, as there
  are no colors in a file, or for those who turn them off.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | It worked |
| 1 | It failed |
| 2 | It was called in the wrong way |

## Colors

The names are those of the terminal's own palette, so they follow the user's theme.

| Color | Meaning |
| --- | --- |
| Green | Done |
| Yellow | Needs attention |
| Red | Failed |
| Dim | Details |

## Marks

| Mark | Meaning |
| --- | --- |
| `✔` and `✘` | It worked, or it failed |
