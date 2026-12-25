# Projects

A project is a piece of software that the Anvil works on. It is a folder in
`the-works`, and the name of the folder is the name of the project.

- It starts from a [template](templates.md), which knows the type of application.
  [Initializing](../features/initialize.md) it settles what this one should be. The agent
  takes it from there.
- The Anvil keeps what it knows about a project in its `anvil.yaml`: where it came from, and
  whether it is initialized. A project without that is not initialized.
- What it is changes in steps, its [changes](changes.md). They are kept in its `changes`.
- Until it is initialized, you can ask about a project, but not improve it.
- Any folder there is a project, whether or not the Anvil created it. A link to a
  folder somewhere else is not.
- A name has letters, digits, dots, dashes and underscores, and starts with a letter or
  a digit.
- Projects stand alone. They share no code or dependencies with each other or with the
  Anvil, and are not part of its git repository.
