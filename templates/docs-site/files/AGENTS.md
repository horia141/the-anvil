# {{name}}

A website made from Markdown files.

## Where things are

| Place | What it says |
| --- | --- |
| `src/docs/pages` | The pages of the site |
| `src/docs/mkdocs.yml` | The settings of the site |
| [`spec`](spec/README.md) | What the site covers and for whom, with a file for each feature in `spec/features` and each concept in `spec/concepts` |
| [`stack`](stack/README.md) | The components, how they are connected, and what they are made with |
| [`design`](design/README.md) | How the pages are written, and how they look |
| [`legal`](legal/README.md) | The license, the licenses of what it uses, and privacy |
| `changes` | What was decided for each change, in a folder of its own. The Anvil adds them |
| `mise.toml`, `root.mise.toml` and `tasks` | The tools, and the everyday tasks |

## Keeping them together

- `spec`, `stack`, `design` and `legal` say what should be true, and the site what is true.
  If they disagree, one of them has a bug.
- A change is done when they agree again. That goes for the first one too: once the site has
  pages, `spec` says what it covers. Replace "nothing here yet" with what the request and
  the pages tell you.
- Keep them short. `spec` says which topics the site covers and why, and the pages have
  the text itself. Don't repeat one in the other.
- In `legal`, keep the facts true, such as when a change adds a package, or has pages load
  something from another site. The license is up to the owner: don't choose or change it
  unless you are asked to.
- `changes` says how it got here, and the others what is true now. Each change is a record of
  what was approved, so leave it as it is.
- `README.md` says how to work on the site.

## The pages

- Each Markdown file in `src/docs/pages` is a page. Its title is the first heading, and
  folders become the sections of the menu.
- Link to another page by its file, such as `[Setup](guide/setup.md)`, so that the tests
  can check it.
- Don't make up facts. If you don't know something that a page needs, leave it out and say
  so at the end.

## Checking your work

`mise check` runs the linters, `mise lint:fix` fixes what it can, and `mise test` builds the
site and fails on broken links. `mise run install` has to come first. `mise run run:docs` is
for people: it runs until it is stopped.
