# Improve

Has the agent change a [project](../concepts/projects.md) as you ask, from a small fix to
a whole new part.

- The project has to be [initialized](initialize.md). If it is not, improve says how to do
  that, and changes nothing.
- The agent carries the work through to the end. It decides the details itself, and does
  not ask before it changes files or runs commands.
- It asks you a question only if your request could mean quite different things. You can
  pick one of its options, or answer in your own words.
- A command that looks destructive may still need your approval.
- With nobody at the terminal, it makes its best guess and says what it assumed. A command
  that needs approval is refused.
- It checks its work by running it.
- It ends with what changed, and what is left undone.
- It follows the instructions to agents that a project has, in `AGENTS.md` or `CLAUDE.md`,
  but not those of the Anvil or your own. What they ask of every change, such as keeping
  the spec up to date, is a part of the work.
- What it installs for a project stays with that project.
- It is told to stay in the project's folder, but nothing enforces that.

It is a [run](../concepts/runs.md), with the limits and the ending of one.
