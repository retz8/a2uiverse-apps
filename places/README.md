# Gazetteer

The places to see in a city, each with its photo, its name and a line about it, from [Wikipedia](https://en.wikipedia.org/), as an A2A agent that answers in A2UI.

Gazetteer asks no sign-in: English Wikipedia's Action API is public and takes no key. Its names and its lines about each place are English Wikipedia's text, used under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), each name linking to its article; each photo is a free file on [Wikimedia Commons](https://commons.wikimedia.org/), credited to its author with its licence and loaded from Wikimedia's servers.

1. The [agent](agent/) is built on the agent kit, in its three modes. `live` asks English Wikipedia, every request naming Gazetteer and this repository in its User-Agent; `deterministic` and `stub` read a snapshot of its answers kept in the repository.
2. Its [catalog](places-catalog/) is made as custom elements in Vue, each drawing in its own shadow root, built by Vite and packed by Stellify. A place's name opens its Wikipedia article in a new tab; "More places" asks the agent for the next ones.

## Quick start

```bash
pnpm install                # at the repository's root
cd places/agent
uv sync
uv run python -m app --mode deterministic   # answers from the snapshot, no key needed
```

The agent runs on port **11009**, and gRPC on **11109**. The model modes need only a Gemini key. See the [agent README](agent/README.md).

## Connecting to A2UIVerse

A2UIVerse's launcher starts Gazetteer with its travel tier, `pnpm dev:all --tier travel` in the A2UIVerse repo, builds and packs its catalog, and installs it with it, or publishes it under `--publish`. How the agent and the catalog connect by hand is in their own READMEs: the [agent](agent/README.md#connecting-to-a2uiverse) and the [catalog](places-catalog/README.md#connecting-to-a2uiverse).
