# Design

This is what all pages have in common.

## Principles

- **One message for each section**, and the most important first. Somebody who only reads the
  headings should get the point.
- **One thing to do.** A page has one main button, and says the same thing wherever it is.
- **Space instead of lines and boxes.** What belongs together is close together.
- **Show the thing itself**, such as a picture of it at work, rather than decoration.
- **Calm.** Nothing moves by itself, or less if the device asks for that.

## Writing

Plain words and short sentences, about what the visitor gets out of it. No claims that cannot
be shown to be true.

## Colors

They are variables in `site.css`, each with a value for light and one for dark. Text has to
be easy to read on the ground in both.

| Variable | Meaning |
| --- | --- |
| `--ground` | Behind everything |
| `--line` | Between things |
| `--text` | What is there to read |
| `--text-muted` | What matters less |
| `--accent` | What can be clicked |

There is no brand yet. When there is one, its color becomes the accent.

## Type and layout

- The fonts are those of the device, so nothing has to load.
- Text lines are at most some 55 characters long.
- Sizes and spaces grow with the screen. The narrowest screen comes first.

## Pictures

Each has a text that says what is in it, for those who cannot see it, or an empty one if it is
only decoration.
