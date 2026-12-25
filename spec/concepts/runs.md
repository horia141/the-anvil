# Runs

A run is the agent working on one request, in one project. [Ask](../features/ask.md) and
[improve](../features/improve.md) each start one, and
[initialize](../features/initialize.md) several. What follows is true of all of them.

## Limits

- A run has a budget, of 1 USD unless you set another. It stops once it has spent it,
  and can go slightly over, because the cost of a step is known only after it.
- A run uses one Claude model, of a few that go from cheap to capable. The default is the
  cheapest. Any other model is refused before the run starts.
- Both can be set for good, or for a single command. If that has several runs, the budget is
  for all of them together.

## While it works

- It shows what the agent says, which tools it uses, and how long it has been going.
- Ctrl-C stops the agent cleanly. A second one stops it at once. What it had already
  changed stays.

## How it ends

- The agent's last message stands out from the rest, if it finished its work.
- It always says how the run ended, and what it cost if that is known.
- A script can tell from the exit code whether the agent finished (0), stopped early (1),
  was never started because the command was wrong (2), or was stopped by you (130).
- Each run starts fresh. The agent remembers nothing of earlier ones.
