# {{name}}

What this is, and who it is for, is in the [spec](spec/README.md).

## Getting started

[mise](https://mise.jdx.dev/) installs the tools and runs the tasks. It asks you to trust
its settings the first time:

```bash
mise trust
mise run install
mise run run:webui
```

The application is now on <http://localhost:5173>, and follows your changes until you press
Ctrl-C.

## Everyday tasks

| Task | What it does |
| --- | --- |
| `mise run install` | Install dependencies |
| `mise run run:webui` | Run the application, and reload it on changes |
| `mise run run:webui -- --port 8000` | Pass arguments on, such as another port |
| `mise run build:webui` | Build the application in `src/webui/build/client` |
| `mise check` | Run the linters and type checkers |
| `mise lint:fix` | Fix what can be fixed automatically |
| `mise test` | Run the tests |
| `mise test -- header` | Pass arguments on to vitest |

## Publishing

`mise run build:webui` makes plain files, which any web server or host for static sites can
serve. Set it up to answer with `index.html` for every address that has no file of its own.
Hosts often call that a rewrite, or a single page application. Without it, only the first
screen can be reloaded or linked to.
