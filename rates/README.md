# Florin

An amount converted between two currencies at the latest exchange rate, and the pair's rate on each of the last seven days, from [Frankfurter](https://frankfurter.dev/), as an A2A agent that answers in A2UI.

Florin asks no sign-in: Frankfurter's rates are public and take no key.

1. The [agent](agent/) is built on the agent kit, in its three modes. `live` asks Frankfurter's v2 API; `deterministic` and `stub` read a snapshot of its answers kept in the repository.
2. Its [catalog](rates-catalog/) is made as custom elements in Angular, on Spartan UI, packed by Stellify. The converter's result is computed in the page as an amount is typed; choosing a currency asks the agent for the new pair.

## Quick start

```bash
pnpm install                # at the repository's root; Node 22.22.3 or newer
cd rates/agent
uv sync
uv run python -m app --mode deterministic   # answers from the snapshot, no key needed
```

The agent runs on port **11007**, and gRPC on **11107**. The model modes need only a Gemini key. See the [agent README](agent/README.md).

## Connecting to A2UIVerse

A2UIVerse's launcher starts Florin with its travel tier, `pnpm dev:all --tier travel` in the A2UIVerse repo, builds and packs its catalog, and installs it with it, or publishes it under `--publish`. How the agent and the catalog connect by hand is in their own READMEs: the [agent](agent/README.md#connecting-to-a2uiverse) and the [catalog](rates-catalog/README.md#connecting-to-a2uiverse).
