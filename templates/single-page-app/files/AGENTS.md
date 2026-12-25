# {{name}}

An application that runs in the browser, and has no server of its own.

## Where things are

| Place | What it says |
| --- | --- |
| [`spec`](spec/README.md) | What the application does and for whom, with a file for each feature in `spec/features` and each concept in `spec/concepts` |
| [`stack`](stack/README.md) | The components, how they are connected, and what they are made with |
| [`design`](design/README.md) | How the application looks and responds: colors, screens and states |
| [`legal`](legal/README.md) | The license, the licenses of what it uses, and privacy |
| `src` | The code, with a folder for each component |
| `changes` | What was decided for each change, in a folder of its own. The Anvil adds them |
| `mise.toml`, `root.mise.toml` and `tasks` | The tools, and the everyday tasks |

## Keeping them together

- `spec`, `stack`, `design` and `legal` say what should be true, and the code what is true.
  If they disagree, one of them has a bug.
- A change is done when they agree again. That goes for the first one too: once the application
  does something, `spec` says what. Replace "nothing here yet" with what the request and
  the code tell you.
- Keep them short. They only have what should survive a rewrite of the code. What can be
  read from the code stays there.
- A concept is something that users have to understand. Not every entity in the code is
  one.
- In `legal`, keep the facts true, such as when a change adds a package, keeps something
  new in the browser, or sends data somewhere. The license is up to the owner: don't choose
  or change it unless you are asked to.
- `changes` says how it got here, and the others what is true now. Each change is a record of
  what was approved, so leave it as it is.
- `README.md` says how to run the application, and how to check it.

## The code

- `src/webui/app/routes.ts` lists the screens, and each is a file in `routes`. What they are
  made of is in `components`, and what works without a screen in files next to `root.tsx`.
- There is no server, so use `clientLoader` to get the data of a screen, and `clientAction`
  to change it. `loader` and `action` do not work here.
- What has to survive a reload is kept in the browser. Read it with care: it can be missing,
  or from an older version.
- What somebody could want to share or go back to, such as a search, belongs in the address.
- Use the components of Material UI, and the colors of the theme (`theme.ts`), never values
  of their own. Import each component by its path, such as `@mui/material/Button`.
- `foo.tsx` is tested by `foo.test.tsx`, next to it. Tests do what a user does: find things
  by their role and name, and click or type with `userEvent`.
- Add packages with `pnpm add`, and tools for development with `pnpm add --save-dev`.

## Checking your work

`mise check` runs the linters and type checkers, `mise lint:fix` fixes what it can, and
`mise test` runs the tests. `mise run build:webui` shows whether it builds. `mise run install`
has to come first. `mise run run:webui` is for people: it runs until it is stopped.
