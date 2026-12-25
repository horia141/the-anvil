# Settings

| Setting | What it is | Default |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | The key the agent uses | Your Claude login, if there is one |
| `ANVIL_MAX_BUDGET_USD` | The most one command may spend | `1.0` |
| `ANVIL_MODEL` | The [Claude model](concepts/agent.md#models) the agent uses | `claude-haiku-5-5` |

They are environment variables. You can also put them in `secrets/Config.secrets`, at
the root of the repository, one on each line:

```bash
ANTHROPIC_API_KEY=...
ANVIL_MAX_BUDGET_USD=2.5
```

The environment wins over the file. For a single run, `--max-budget-usd` and
`--model` win over both.
