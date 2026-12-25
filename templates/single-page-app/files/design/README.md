# Design

This is what all screens have in common.

## Principles

- **The work comes first.** What users came for takes the space, and settings stay out of the
  way.
- **Every action has an answer.** Something visible changes at once, near where it was done.
- **Undo is better than a question.** Ask first only for what cannot be undone.
- **The same thing always looks and works the same**, and is called the same.

## States

Each screen and list is designed for all of these, not only for the first:

| State | What the user sees |
| --- | --- |
| Filled | The work itself |
| Empty | What will be here, and how to add the first |
| Loading | Something in the place of what is coming, if it takes more than a moment |
| Failed | What went wrong, and what to do now. What they entered is still there |

## Look

- It is that of [Material UI](https://mui.com/material-ui/), with its own fonts, sizes and
  spaces. The fonts are those of the device if it has no Roboto.
- There is one main button on a screen, and it is filled. The others are plain.
- Icons have a text next to them, or at least a name for a screen reader.

## Colors

They are those of the theme, which has a set for light and one for dark. There is no brand
yet. When there is one, its color becomes `primary`.

| Color | Meaning |
| --- | --- |
| `primary` | The main action, and what is selected |
| `error` | Failed, or destroys something |
| `warning` | Needs attention |
| `success` | Done |
| `text.secondary` | Details |

Color is never the only signal. There is always a word or an icon as well.
