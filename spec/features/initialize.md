# Initialize

Settles what a [project](../concepts/projects.md) should be, and has the agent build the first
version of it. That is its first [change](../concepts/changes.md), and comes before you can
[improve](improve.md) it.

- It asks what the application is, how it should look and feel, what it should be made with, and
  what the legal aspects are. Only the first needs an answer. What you leave open is up to the
  template and the agent, except for the license: that stays open.
- The documents of this change cover all of the spec, design, stack and legal.
- The project is initialized once you approved them, and that happens only once. If the agent
  does not get to finish the code, improve goes on from there.
- If you stop before that, the project is not initialized. Initializing again offers to go on
  with what is there, and does not ask again what you want.
- A project that has an application already keeps it. The agent describes what is there, and
  changes only what differs from what you approved.
