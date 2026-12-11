# Redletter agent

An A2A agent for Redletter. It answers a question about a country's public holidays by painting them with [`holidays-catalog`](../holidays-catalog/). It answers JSON-RPC and HTTP+JSON on port **11008** and gRPC on **11108**, at A2A 1.0 and 0.3, and is built on [`a2ui-agent-kit`](../../agent-kit/).

## What it can do

A question names a country, or a city in it, and the days of a trip. Redletter shows a heading with a select of countries and the days in words, then one row for each public holiday in those days: its weekday and date, its English name as Nager.Date gives it, and, for a holiday that holds only in some regions, a quiet line naming the regions by their ISO 3166-2 codes. Below the rows, a line counts the public holidays of the year.

1. Pressing the line opens the year's rows in the page, with no call to the agent.
2. Choosing another country is a press the agent answers on the same surface with that country's rows for the same days.
3. Days with no public holiday say so and name the next one. A question naming no days shows the next five public holidays.
4. Only Nager.Date's public holidays are rows: its bank, school, authorities, optional and observance days are left out.

A country Nager.Date lists with no holidays, and a year it does not answer, are said in one sentence, with no screen. It reads no account and writes nothing.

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
| `live`          | the model over Nager.Date's v4            | `GOOGLE_API_KEY` |

`deterministic` opens on Japan from 29 April to 5 May 2027 whatever is asked, and answers a country chosen from the snapshot. In `stub` and `deterministic`, 1 January 2027 is today.

Other flags: `--port`, `--grpc-port`, `--host`, and `--base-url`, the address the agent card advertises for JSON-RPC and HTTP+JSON.

## The snapshot

`app/snapshot/` holds Nager.Date's answers as served on the day it was taken: the holidays of Japan, Germany and the United States in 2027, every type kept, and its list of countries cut to those three. To take it again:

```bash
uv run python -m scripts.take_snapshot
```

## Tools

`live` and `stub` hold the same three, in `app/tools.py`: `list_countries`, `holidays_in_year` for a country and a year, and `next_holidays` for a country. Each returns the public holidays alone. `live` calls Nager.Date through `app/nager.py`, with no key. The select's countries are not left to the model: `app/fill.py`, the kit's `fill_data`, writes every country `list_countries` last returned over whatever list the model wrote.

## Test

```bash
uv run pytest
```

No model calls and no network. The first run writes `tests/golden/llm_system_prompt.skeleton.txt`: commit it, and refresh it when you change the prompt.

## Connecting to A2UIVerse

A2UIVerse's launcher starts the agent on port 11008 with its travel tier, `pnpm dev:agents --tier travel` in the [A2UIVerse](https://github.com/retz8/a2uiverse) repo, packs the catalog with Stellify, and installs the app from the agent's card; `pnpm dev:all --tier travel` starts A2UIVerse and the agent together. Under `--publish` the launcher publishes the app to A2UIVerse's marketplace and installs it from there by id instead; when the card changes, the `version` in `app/config.py` moves to one the app has never published, or the marketplace refuses the publish.
