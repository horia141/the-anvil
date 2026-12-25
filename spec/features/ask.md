# Ask

Answers a question about a [project](../concepts/projects.md), without changing it. For
example: "What is the default difficulty of a todo?"

- It cannot change anything. This is enforced, and does not depend on what the agent is
  told, or on what the files of the project say.
- It can read the files of the project, and nothing outside it. This is enforced too.
- The answer comes first, followed by the file and line it is based on.
- If the project does not settle the question, it says so.
- It cannot run anything, so it cannot tell whether the tests pass, for example.
- Asked to change something, it says that it can't.

It is a [run](../concepts/runs.md), with the limits and the ending of one.
