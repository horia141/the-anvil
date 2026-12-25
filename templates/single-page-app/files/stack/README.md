# Stack

An application that runs in the browser. There is no server of our own and no database: any
web server or host for static sites can serve the files.

[`components.yaml`](components.yaml) lists the components and what they use. Versions are in
`package.json` and `mise.toml`.

## In the browser

```text
the browser ── one page ── React Router ── a screen ── its data, in the browser's storage
```

- The server only has one page, which is empty until the scripts have loaded. From there,
  React Router shows the screen that belongs to the address.
- A screen gets its data before it is shown, and gets it again after a change. So nothing on
  it is out of date.
- Material UI has the components, so that they look and behave alike, also for those who use
  a keyboard or a screen reader.

If the application needs data that people share, it needs a service to keep it. That is a
component of its own, or an external one.

## Development

mise installs the tools and runs the tasks, and pnpm manages the packages. Vite builds the
application. TypeScript checks the types, oxlint and markdownlint the code and the text,
prettier formats, and vitest runs the tests in a stand-in for a browser.
