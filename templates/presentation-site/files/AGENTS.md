# {{name}}

A website that presents something, made of pages that are ready before anybody asks for them.

## Where things are

| Place | What it says |
| --- | --- |
| [`spec`](spec/README.md) | What the site says and to whom, with a file for each feature in `spec/features` and each concept in `spec/concepts` |
| [`stack`](stack/README.md) | The components, how they are connected, and what they are made with |
| [`design`](design/README.md) | How the site looks and how it talks: colors, type, layout and writing |
| [`legal`](legal/README.md) | The license, the licenses of what it uses, and privacy |
| `src` | The code, with a folder for each component |
| `changes` | What was decided for each change, in a folder of its own. The Anvil adds them |
| `mise.toml`, `root.mise.toml` and `tasks` | The tools, and the everyday tasks |

## Keeping them together

- `spec`, `stack`, `design` and `legal` say what should be true, and the code what is true.
  If they disagree, one of them has a bug.
- A change is done when they agree again. That goes for the first one too: once the site
  says something, `spec` says what. Replace "nothing here yet" with what the request and
  the code tell you.
- Keep them short. They only have what should survive a rewrite of the code. What can be
  read from the code stays there.
- A concept is something that visitors have to understand. Not every entity in the code is
  one.
- In `legal`, keep the facts true, such as when a change adds a package, sends data
  somewhere, or loads something from another site. The license is up to the owner: don't
  choose or change it unless you are asked to.
- `changes` says how it got here, and the others what is true now. Each change is a record of
  what was approved, so leave it as it is.
- `README.md` says how to run the site, and how to check it.

## The code

- `src/site/app/routes.ts` lists the pages, and each is a file in `routes`. A page is put
  together from sections, which are in `components`. Keep them small, one for each section.
- Every page is made when the site is built. So a page cannot depend on who looks at it, and
  must say everything without scripts. Use scripts only for extras, such as tabs.
- Each page has a `meta` with its own title and description.
- `site.css` is the only stylesheet. Colors are its variables, never values of their own.
- `foo.tsx` is tested by `foo.test.tsx`, next to it.
- Don't make up facts about what the site presents, such as prices, numbers, customers or
  what they said. If you don't know something, leave it out and say so at the end.
- Add packages with `pnpm add`, and tools for development with `pnpm add --save-dev`.

## Checking your work

`mise check` runs the linters and type checkers, `mise lint:fix` fixes what it can, and
`mise test` runs the tests. `mise run build:site` shows whether it builds. `mise run install`
has to come first. `mise run run:site` is for people: it runs until it is stopped.
