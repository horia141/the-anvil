# {{name}}

What this is, and who it is for, is in the [spec](spec/README.md). The pages are in
[`src/docs/pages`](src/docs/pages/index.md).

## Getting started

[mise](https://mise.jdx.dev/) installs the tools and runs the tasks. It asks you to trust
its settings the first time:

```bash
mise trust
mise run install
mise run run:docs
```

The site is now on <http://localhost:8000>, and follows your changes until you press Ctrl-C.
To add a page, put a Markdown file in `src/docs/pages`.

## Everyday tasks

| Task | What it does |
| --- | --- |
| `mise run install` | Install dependencies |
| `mise run run:docs` | Serve the site, and reload it on changes |
| `mise run run:docs -- -a localhost:8001` | Pass arguments on, such as another port |
| `mise run build:docs` | Build the site in `.build-cache/docs` |
| `mise check` | Run the linters |
| `mise lint:fix` | Fix what can be fixed automatically |
| `mise test` | Check that the site builds, and that no link in it is broken |

## Publishing

`mise run build:docs` makes plain files, which any web server or host for static sites can
serve. Set `site_url` in `src/docs/mkdocs.yml` to the address that the site will have.
