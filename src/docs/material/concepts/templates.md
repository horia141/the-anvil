# Templates

A template is what a new [project](projects.md) starts from: the files and folders for
one type of application. See which ones there are with:

```bash
mise exec -- anvil templates
```

Pick one when you create a project:

```bash
mise exec -- anvil create todo --template python-cli
```

| Template | When to use it |
| --- | --- |
| `empty` | When no other fits, and what you get if you don't pick one. It makes no choice of language or technology: that is up to you and the agent |
| `python-cli` | For a command line program in Python, made with typer and rich |
| `docs-site` | For a website made from Markdown files, such as documentation or a guide, made with MkDocs and Material |
| `presentation-site` | For a website that presents a product, a company or an event, made with React |
| `single-page-app` | For an application that people work with in the browser, made with React and Material UI |

## What every template has

| Place | What goes there |
| --- | --- |
| `spec` | What the application does and for whom, with its features and concepts |
| `stack` | The components, and what they are made with |
| `design` | What everything people see has in common |
| `legal` | The license, privacy policy and the like. The agent leaves it to you, unless you ask |
| `src` | The code |
| `mise.toml` and `tasks` | The tools, and the [everyday tasks](projects.md#everyday-tasks) |
| `changes` | What was decided for each [change](changes.md). It comes with the first one |
| `README.md` | How to run the application |
| `AGENTS.md` | What the agent has to know, such as to keep all of these up to date |
| `anvil.yaml` | The template and version that the project came from, and whether it is [initialized](projects.md#initializing) |

[Initializing](projects.md#initializing) the project fills in the first four.

In `empty`, all of these are blank. `python-cli` has what is true for any good command line
program, such as how it reports errors, and a small one that runs and has a test.
The others have the same for their type of application, with a first page or screen. You
still have to choose a license.

## A presentation site or a single page app?

They are made with nearly the same tools, so choose by what people come for:

| | `presentation-site` | `single-page-app` |
| --- | --- | --- |
| People come to | Find something out | Get something done |
| Examples | A product page, a portfolio, an event | A todo list, an editor, a calculator |
| Pages are made | Once, when the site is built | In the browser, while it is used |
| Search engines see | Everything | An empty page |
| What people enter | Nothing | Is kept in their browser |

If you need both, such as a product and the page that sells it, make two projects. Neither
has a server, so data that people share needs a service somewhere else.

## Run a web project

In the folder of a project from one of the two:

```bash
mise trust
mise run install
mise run run:site
```

For a single page app, the last one is `mise run run:webui`. It is then on
<http://localhost:5173>. `mise run build:site` or `build:webui` makes the files to put on a
web server.

## Read a docs site

In the folder of a project from `docs-site`:

```bash
mise trust
mise run install
mise run run:docs
```

The site is on <http://localhost:8000>. Each Markdown file in `src/docs/pages` is a page,
and the site follows your changes to them. `mise run build:docs` makes the files to put on
a web server.

## Versions

Every change to a template gives it a new version. A project is a copy, so it stays as
it is when its template changes.
