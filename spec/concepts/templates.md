# Templates

A template is a recipe for one type of application. It has the files and folders that a
new [project](projects.md) of that type starts with, for the agent to build on.

- A template has a name, a description that says when to use it, and a version.
- The version goes up whenever the template changes. A project keeps a note of the
  template and version it started from.
- A project gets a copy. Changing a template later does not change the projects made from
  it.
- Every template has the same everyday tasks, whatever it is made with: install, check,
  fix and test. So each project is worked on in the same way, by people and by the agent.
- What a template says about the application is only what is true for all of its type. The
  rest is left open.
- Templates come with the Anvil. Users pick one, but do not add their own.

## The templates there are

- **empty** - for when no other template fits, and what you get if you don't pick one. It
  has the places for the description of the application (spec, stack, design and legal)
  and for its code, with nothing in them yet. It makes no choice of language or technology,
  so its tasks do nothing yet.
- **python-cli** - for a command line program in Python. It has a command that runs, with
  a test, and nothing to do yet but show its help and version. Its description says what
  is expected of any good command line program, and what it is made with. It leaves the
  license to the owner.
- **docs-site** - for a site made of pages to read, such as documentation or a guide. You
  write the pages in Markdown, and any Markdown file you put there becomes a page. It can be
  read on your own computer while you write, and built into plain files that any web server
  can serve. It has a first page, a menu and search. Its tests are that the site builds and
  that no link in it is broken.
- **presentation-site** - for a site that presents something to visitors, such as a product, a
  company or an event. They read it and follow its links, and little on it moves. Every page
  is made when the site is built, so it is there at once, also for search engines and without
  scripts. It has one page, with a header and a footer.
- **single-page-app** - for an application that people work with in the browser. Its screens
  react to what they do, and keep what they enter. It is made in the browser, so there is
  nothing to see without scripts. It has a first screen, light and dark to choose from, and
  says so when a page does not exist or something goes wrong.

The last two are made with nearly the same tools. What sets them apart is what people come
for: to find something out, or to get something done.
