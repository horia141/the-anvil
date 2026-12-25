# {{name}}

What this is, and who it is for, is in the [spec](spec/README.md).

## Getting started

[mise](https://mise.jdx.dev/) installs the tools and runs the tasks. It asks you to trust
its settings the first time:

```bash
mise trust
mise run install
mise run run:site
```

The site is now on <http://localhost:5173>, and follows your changes until you press
Ctrl-C.

## Everyday tasks

| Task | What it does |
| --- | --- |
| `mise run install` | Install dependencies |
| `mise run run:site` | Run the site, and reload it on changes |
| `mise run run:site -- --port 8000` | Pass arguments on, such as another port |
| `mise run build:site` | Build the site in `src/site/build/client` |
| `mise check` | Run the linters and type checkers |
| `mise lint:fix` | Fix what can be fixed automatically |
| `mise test` | Run the tests |
| `mise test -- hero` | Pass arguments on to vitest |

## Publishing

`mise run build:site` makes plain files, which any web server or host for static sites can
serve. There is a file for each page. `__spa-fallback.html` is not needed.
