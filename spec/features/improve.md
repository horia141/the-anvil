# Improve

Makes a [change](../concepts/changes.md) to a [project](../concepts/projects.md), from a small
fix to a whole new part.

- The project has to be [initialized](initialize.md). If it is not, improve says how to do
  that, and changes nothing.
- It asks what should change, unless you said so already.
- If there are changes that are not finished, it asks whether to go on with one of them.
- A small change needs no more than a short PRD.

Once you approved the change, the agent builds it:

- It carries the work through to the end. It decides the details itself, and does not ask
  before it changes files or runs commands.
- It asks you a question only if something could mean quite different things. You can pick one
  of its options, or answer in your own words.
- A command that looks destructive may still need your approval.
- It checks its work by running it.
- It ends with what changed, and what is left undone.
- It follows the instructions to agents that a project has, in `AGENTS.md` or `CLAUDE.md`,
  but not those of the Anvil or your own.
- What it installs for a project stays with that project.
- It is told to stay in the project's folder, but nothing enforces that.
