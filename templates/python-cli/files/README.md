# {{name}}

What this is, and who it is for, is in the [spec](spec/README.md).

## Getting started

[mise](https://mise.jdx.dev/) installs the tools and runs the tasks. It asks you to trust
its settings the first time:

```bash
mise trust
mise run install
mise exec -- {{name}} --help
```

## Everyday tasks

| Task | What it does |
| --- | --- |
| `mise run install` | Install dependencies |
| `mise check` | Run the linters and type checkers |
| `mise lint:fix` | Fix what can be fixed automatically |
| `mise test` | Run the tests |
| `mise test -- -k version` | Pass arguments on to pytest |
