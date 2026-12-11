# Florin agent

An A2A agent for Florin. It answers a question about money in another currency by painting a converter and the pair's rate over the last seven days with [`rates-catalog`](../rates-catalog/). It answers JSON-RPC and HTTP+JSON on port **11007** and gRPC on **11107**, at A2A 1.0 and 0.3, and is built on [`a2ui-agent-kit`](../../agent-kit/).

## What it can do

A question opens a converter on one card: the amount, a select for the currency to convert from and one for the currency to convert to, a Swap button between them, the result, and the rate with its date. Below it, the pair's rate on each of the last seven days.

1. Typing an amount recomputes the result in the page, through the catalog's `convertAmount`, with no call to the agent.
2. Choosing a currency, or Swap, is a press the agent answers on the same surface with the new pair's rate and days. Until the answer lands, the result shows the earlier pair whole.
3. It offers the 161 currencies Frankfurter lists, and none of its cryptocurrencies or metals.

It reads no account and writes nothing.

## Run

```bash
uv sync
cp .env.example .env
uv run python -m app --mode deterministic
```

| Mode            | What runs                                    | Needs            |
| --------------- | -------------------------------------------- | ---------------- |
| `deterministic` | answers built from the snapshot, no model    | nothing          |
| `stub`          | the model over the snapshot                  | `GOOGLE_API_KEY` |
| `live`          | the model over Frankfurter's v2 API          | `GOOGLE_API_KEY` |

`deterministic` opens on 100 US dollars to euros whatever is asked, and answers a press from the snapshot. In `stub` and `deterministic` the snapshot's last day is today.

Other flags: `--port`, `--grpc-port`, `--host`, and `--base-url`, the address the agent card advertises for JSON-RPC and HTTP+JSON.

## The snapshot

`app/snapshot/` holds Frankfurter's answers as served on the day it was taken: its list of currencies, and its euro rates for every currency over seven days. A pair off the euro is the ratio of its two euro rates, rounded as Frankfurter rounds, so it can differ from Frankfurter's own in the last figure. To take it again:

```bash
uv run python scripts/take_snapshot.py
```

## Tools

`live` and `stub` hold the same three, in `app/tools.py`: `list_currencies`, `latest_rate` for a pair, and `rates_over_range` for a pair over a range of days. `live` calls Frankfurter through `app/frankfurter.py`, with no key. The selects' currencies are not left to the model: `app/fill.py`, the kit's `fill_data`, writes every currency `list_currencies` last returned over whatever list the model wrote.

## Test

```bash
uv run pytest
```

No model calls and no network. The first run writes `tests/golden/llm_system_prompt.skeleton.txt`: commit it, and refresh it when you change the prompt.

## Connecting to A2UIVerse

A2UIVerse's launcher starts the agent on port 11007 with its travel tier, `pnpm dev:agents --tier travel` in the [A2UIVerse](https://github.com/retz8/a2uiverse) repo, packs the catalog with Stellify, and installs the app from the agent's card; `pnpm dev:all --tier travel` starts A2UIVerse and the agent together. Under `--publish` the launcher publishes the app to A2UIVerse's marketplace and installs it from there by id instead; when the card changes, the `version` in `app/config.py` moves to one the app has never published, or the marketplace refuses the publish.
