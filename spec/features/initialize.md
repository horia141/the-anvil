# Initialize

Settles what a [project](../concepts/projects.md) should be, and has the agent build
the first version of it. It comes before [improve](improve.md).

1. **Say what you want.** It asks what the application is, how it should look and feel,
   what it should be made with, and what the legal aspects are. Only the first needs an
   answer. What you leave open is up to the template and the agent, except for the license:
   that stays open.
2. **The agent describes it.** It works what you said into the spec, design, stack and legal
   of the project. It cannot change anything else yet, or run anything. This is enforced.
3. **You approve it.** It shows all of the description, one part after the other. You
   approve each part, or say what to change. Then the agent describes it again, and you see
   what is different, for as long as it takes.
4. **The agent builds it**, as in improve, from what you approved.

- What you approved is what gets built. If a part changes after you approved it, you have to
  approve it again.
- The project is initialized once you approved everything, and that happens only once. If the
  agent does not get to finish the code, improve goes on from there.
- If you stop before that, the project is not initialized. What is described so far stays,
  and initializing again starts from there.
- A project that has an application already keeps it. The agent describes what is there, and
  changes only what differs from what you approved.
- It needs somebody at the terminal. Nothing gets built that nobody approved.
- Each time the agent is put to work is a [run](../concepts/runs.md). All of them together
  share one budget.
