# Stack

A static website. The pages are Markdown files, and a generator turns them into HTML. There
is no server of our own and no database: any web server or host for static sites can serve
the result.

[`components.yaml`](components.yaml) lists the components and what they use. Versions are in
`pyproject.toml`.

## From file to page

```text
src/docs/pages/*.md ── MkDocs ── .build-cache/docs ── any web server
```

While writing, MkDocs also serves the site itself, and reloads it on changes. That is not
meant for readers.

## Development

mise installs the tools and runs the tasks, and uv manages the Python packages. rumdl
checks the Markdown and yamllint the settings. MkDocs checks the links when it builds the
site.
