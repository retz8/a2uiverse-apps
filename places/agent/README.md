# Gazetteer agent

An A2A agent for Gazetteer. It answers a question about what to see in a city by painting the city's places with [`places-catalog`](../places-catalog/). It answers JSON-RPC and HTTP+JSON on port **11009** and gRPC on **11109**, at A2A 1.0 and 0.3, and is built on [`a2ui-agent-kit`](../../agent-kit/).

## What it can do

A question names a city, a town, a region or a neighbourhood, as the person writes it: "Lisboa" is Lisbon. Gazetteer shows the city's name as Wikipedia titles it and Wikipedia's one-line description of it, then one row for each place: a small square photo, the place's name, Wikipedia's one-line description of it, word for word, and the photo's credit, its author and its licence.

1. The places are English Wikipedia's pages within 10 km of the city and inside its tourist-attractions category, a category whose name starts "Tourist attractions in", in the order Wikipedia's search gives them. Gazetteer filters nothing more: a university or a stadium in the category is listed.
2. Pressing a place's name opens its Wikipedia article in a new tab, with no call to the agent. Pressing a credit opens the photo's page on Wikimedia Commons.
3. Eight places show at first. "More places" is a press the agent answers on the same surface with the next eight, added under the ones shown.
4. A name Wikipedia holds as several places, a question naming no city, a name Wikipedia has no page for and a city with no tourist-attractions category are each answered in one sentence, with no screen. Days a question names change nothing.

It reads no account and writes nothing.

## Run

```bash
uv sync
cp .env.example .env
uv run python -m app --mode deterministic
```

| Mode            | What runs                                 | Needs            |
| --------------- | ----------------------------------------- | ---------------- |
| `deterministic` | answers built from the snapshot, no model | nothing          |
| `stub`          | the model over the snapshot               | `GOOGLE_API_KEY` |
| `live`          | the model over English Wikipedia          | `GOOGLE_API_KEY` |

`deterministic` opens on the snapshot's city a question names, and on Kyoto when it names none of them. It answers "More places" from the snapshot.

Other flags: `--port`, `--grpc-port`, `--host`, and `--base-url`, the address the agent card advertises for JSON-RPC and HTTP+JSON.

## The snapshot

`app/snapshot/cities.json` holds Wikipedia's answers as served on the day it was taken: Kyoto, Lisbon and Seoul, each with its first sixteen places. A place keeps its article's address, and its photo's address on Wikimedia's servers, author and licence; no photo file is kept in the repository. The snapshot's text is English Wikipedia's, under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), and each entry's `page` is the article it comes from. To take it again:

```bash
uv run python -m scripts.take_snapshot
```

## Tools

`live` and `stub` hold the same two, in `app/tools.py`: `find_city`, which finds a place by its name and its tourist-attractions category, and `places_to_see`, which lists eight places from an offset, each written as a row of the surface. `live` calls English Wikipedia through `app/wikipedia.py`, one request after another, with no key; every request carries the User-Agent `Gazetteer/<version> (https://github.com/retz8/a2uiverse-apps) httpx/<version>`, as Wikimedia's [User-Agent policy](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy) asks.

## Test

```bash
uv run pytest
```

No model calls and no network. The first run writes `tests/golden/llm_system_prompt.skeleton.txt`: commit it, and refresh it when you change the prompt.

## Connecting to A2UIVerse

A2UIVerse's launcher starts the agent on port 11009 with its travel tier, `pnpm dev:agents --tier travel` in the [A2UIVerse](https://github.com/retz8/a2uiverse) repo, packs the catalog with Stellify, and installs the app from the agent's card; `pnpm dev:all --tier travel` starts A2UIVerse and the agent together. Under `--publish` the launcher publishes the app to A2UIVerse's marketplace and installs it from there by id instead; when the card changes, the `VERSION` in `app/card.py` moves to one the app has never published, or the marketplace refuses the publish.
