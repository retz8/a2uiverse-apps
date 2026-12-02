# Weathervane agent

Weathervane's A2A agent: the weather for any place you name, from [Open-Meteo](https://open-meteo.com/), in Python on LangGraph, running Claude, answering in A2UI v1.0. It runs on port **13001**.

It is built from upstream A2UI's [agent integration guide](https://github.com/a2ui-project/a2ui/blob/7a776e7a476b61215ec68c6511f3b8f1921d6e24/docs/site/src/content/docs/guides/agent-integration.mdx) on released packages: LangChain's `create_agent` for the model and the tools, `a2ui-agent-sdk` for the A2UI, and `a2ui-a2a` 0.5.0 on `a2a-sdk` 1.4.0 for the wire. Nothing of the agent kit is used.

## Quick start

Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env   # then set ANTHROPIC_API_KEY in it
uv run weathervane     # the card and JSON-RPC on http://localhost:13001/
```

With no key it stops at once, saying what to set.

## What it can do

1. A question about one place's weather gets one screen: the place in full with its region and country, the conditions now, and a row for each of the next seven days with its condition, its high and low and its chance of rain.
2. Pressing a day opens that day's hours, every third hour from midnight.
3. Units are metric unless the question asks for Fahrenheit or miles.
4. A question that names no place, a place Open-Meteo cannot find, and Open-Meteo out of reach are answered in words. Past weather, weather alerts, maps, air quality and comparing places are not something it does.

Claude answers every request. There is no mode that runs without a model.

## Options

| Option   | Default     | What it sets                                          |
| -------- | ----------- | ----------------------------------------------------- |
| `--host` | `localhost` | the host it listens on, and the address its card says |
| `--port` | `13001`     | the port of the card and JSON-RPC                     |

| Variable            | Default             | What it sets                                 |
| ------------------- | ------------------- | -------------------------------------------- |
| `ANTHROPIC_API_KEY` | none, required      | the key, from the environment or from `.env` |
| `WEATHERVANE_MODEL` | `claude-sonnet-5-5` | the Claude model it runs                     |

## The card

The card at `/.well-known/agent-card.json` names the agent Weathervane and one skill, "Weather forecast", with three example questions, the first naming a place. It declares A2UI v1.0 in the basic catalog, streaming, and one interface: JSON-RPC at A2A 1.0, at the address it listens on. It asks no sign-in. Its version is `VERSION` in [`src/weathervane/card.py`](src/weathervane/card.py): move it to one the app has never published when the card changes.

## What it paints

A caller gets A2UI when it names the A2UI v1.0 extension in its `A2A-Extensions` header and sends `a2uiRendererCapabilities` for v1.0, naming the basic catalog, in its message's metadata. Claude writes the screens as text, in the format the SDK's prompt teaches, and the SDK's stream parser checks each message against the basic catalog as it streams. Each message goes out as one data part marked `application/a2ui+json`, in the message of a status update, never in an artifact.

A press reaches the agent as an A2UI `action` message and goes to Claude as the next turn of the conversation. The conversations are kept in memory by the A2A `contextId`, and a restart forgets them. Each day's button carries its place and date in its own action, so a press is answered with no conversation before it.

Any other caller gets the forecast in plain text, with the credit line after it.

## When something fails

Nothing is retried, and each failure is said in plain words.

1. A screen the parser rejects ends the answer as a failed task: "Sorry, the weather couldn't be shown this time."
2. A model call that fails ends it the same way: "Sorry, Weathervane couldn't answer just now. Please try again."
3. A place not found, or Open-Meteo out of reach, is answered in words by Claude.

## Open-Meteo

Open-Meteo's free service needs no key, and is for non-commercial use only. Its data is under CC BY 4.0, and its terms ask for a link to it next to any place its data is shown ([terms](https://open-meteo.com/en/terms), [licence](https://open-meteo.com/en/licence)).

On a screen, the credit is a button, "Weather data by Open-Meteo.com", opening `https://open-meteo.com/`. Claude draws it because the prompt requires it on every screen and the forecast carries its words and address. After each screen the agent checks what it sent for Open-Meteo's address and writes a warning to its log when it is missing. So the credit on a screen depends on Claude following its prompt. In plain text the agent adds the line itself.

## Connecting to A2UIVerse

A2UIVerse's launcher starts Weathervane with its long-tail tier. `pnpm dev:all --tier long-tail` in the [A2UIVerse](https://github.com/retz8/a2uiverse) repo runs `uv run weathervane` here on 13001 and installs it from its card URL alone; under `--publish` it publishes it with nothing packed. Weathervane runs live whatever mode the launcher names, with the key from `.env` here.

To install it by hand instead, start it here, then, from the A2UIVerse repo:

```bash
pnpm --filter @a2uiverse/orchestrator registry install weather http://localhost:13001/.well-known/agent-card.json
```

Or publish it with [Stellify](https://github.com/retz8/a2uiverse/tree/main/packages/stellify) as `weather`. Every catalog package in this repo holds Stellify, so run it from Shop B's, with a publisher name claimed once (`pnpm exec stellify claim <name> --marketplace http://localhost:10002`). Nothing is packed and no folder is handed, and with no sign-in the marketplace tries the agent itself:

```bash
cd ../../../mocks/shop-b/shop-b-catalog
pnpm exec stellify preview weather http://localhost:13001/.well-known/agent-card.json --out ../../../long-tail/weather/preview.json
pnpm exec stellify publish weather http://localhost:13001/.well-known/agent-card.json
```

A2UIVerse reaches the agent on `localhost`, so it needs no tunnel address.

## Test

```bash
uv run pytest
uv run ruff format --check . && uv run ruff check .
```

The tests drive the agent over A2A 1.0 on JSON-RPC through its own app, as a caller would. The model is a scripted one and Open-Meteo is answered from the canned responses in `tests/open_meteo/`, so no test calls a model or reaches the network. They hold the card, a question answered in A2UI that checks against the basic catalog, a press, a caller offering no A2UI, a rejected screen and a failed model call, the answers in words, and a request on A2A 0.3 refused.

<details>
<summary><b>Layout</b></summary>

```
src/weathervane/
  __main__.py     the command: its options, the key, the server
  server.py       the app: the card and JSON-RPC, the graph and the executor
  card.py         the card
  graph.py        Claude, and LangChain's create_agent over the two tools
  tools.py        find_place and get_forecast
  open_meteo.py   Open-Meteo's place search and forecast, its condition words and the credit
  prompts.py      the two system prompts, for a caller drawing A2UI and for any other
  executor.py     one turn: the negotiation, the press, the stream, the failures, the credit check
tests/            the card, a question, a press, plain text, failures, words and the A2A version, over JSON-RPC
```

</details>
