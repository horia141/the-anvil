# Stack

A static website. The pages are written as React components, and turned into HTML when the
site is built. There is no server of our own and no database: any web server or host for
static sites can serve the result.

[`components.yaml`](components.yaml) lists the components and what they use. Versions are in
`package.json` and `mise.toml`.

## From code to page

```text
src/site/app ── React Router ── a file for each page ── any web server ── the browser
```

In the browser React takes over the page, for what needs scripts. The pages are complete
without that.

There is no library of components, as a site like this is mostly text and pictures: plain
HTML and one stylesheet are lighter, and can look like nothing else.

## Development

mise installs the tools and runs the tasks, and pnpm manages the packages. Vite builds the
site. TypeScript checks the types, oxlint and markdownlint the code and the text, prettier
formats, and vitest runs the tests in a stand-in for a browser.
