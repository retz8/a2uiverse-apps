# Redletter

A country's public holidays on the days you ask about, each with its date and its name, and the year's holidays behind them, from [Nager.Date](https://nagerholidays.com/), as an A2A agent that answers in A2UI.

Redletter asks no sign-in: Nager.Date's public holiday data is public and takes no key. Nager.Date's [terms](https://nagerholidays.com/legal/termsofservice) let its Web API be used for private or non-profit projects, and not to publish or run a holiday portal of your own; Redletter runs locally, for the person running it.

1. The [agent](agent/) is built on the agent kit, in its three modes. `live` asks Nager.Date's Community API version 4; `deterministic` and `stub` read a snapshot of its answers kept in the repository.
2. Its [catalog](holidays-catalog/) is made as custom elements in Svelte, each drawing in its own shadow root, built by Vite and packed by Stellify. The year's holidays open in the page; choosing a country asks the agent for its holidays on the same days.

## Quick start

```bash
pnpm install                # at the repository's root
cd holidays/agent
uv sync
uv run python -m app --mode deterministic   # answers from the snapshot, no key needed
```

The agent runs on port **11008**, and gRPC on **11108**. The model modes need only a Gemini key. See the [agent README](agent/README.md).

## Connecting to A2UIVerse

A2UIVerse's launcher starts Redletter with its travel tier, `pnpm dev:all --tier travel` in the A2UIVerse repo, builds and packs its catalog, and installs it with it, or publishes it under `--publish`. How the agent and the catalog connect by hand is in their own READMEs: the [agent](agent/README.md#connecting-to-a2uiverse) and the [catalog](holidays-catalog/README.md#connecting-to-a2uiverse).
