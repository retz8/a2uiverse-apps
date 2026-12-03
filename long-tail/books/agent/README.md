# Shelfmark agent

Shelfmark's A2A agent: books by title, author or subject from [Open Library](https://openlibrary.org/), in TypeScript on Genkit, running Claude, answering in A2UI v1.0. It runs on port **13002**.

It is built from upstream A2UI's [agent integration guide](https://github.com/a2ui-project/a2ui/blob/f30d0c1bf36cdb69e6ed3ed412c17737b7b8575f/docs/site/src/content/docs/guides/agent-integration.mdx) on released packages: [Genkit](https://genkit.dev/) and its Anthropic plugin, `@genkit-ai/anthropic`, for the model and the tools, `@a2ui/agent` for the A2UI, and `@a2a-js/sdk` for the wire. Nothing of the agent kit is used, and nothing of Genkit's own A2UI plugin.

## Quick start

Node 22 or newer, and the repository's packages installed with `pnpm install` at its root.

```bash
cp .env.example .env   # then set ANTHROPIC_API_KEY in it
pnpm start             # the card and JSON-RPC on http://localhost:13002/
```

With no key it stops at once, saying what to set.

## What it can do

1. A question that finds books by title, author or subject gets a list of up to eight books, each with its cover, its title, its authors and its first year of publication. A question that asks what to read is answered with a search Claude chooses.
2. Pressing a book opens it: a larger cover, its description and its subjects where Open Library holds them, and a link to its page on Open Library.
3. Every book on a screen comes from Open Library, never from the model's memory.
4. A question that names nothing to look for, a search that finds nothing, and Open Library out of reach are answered in words. Borrowing and reading online, a book's editions, ratings, reading lists, author pages and anything that needs an Open Library account are not something it does.

Claude answers every request. There is no mode that runs without a model.

## Options

| Option   | Default     | What it sets                                          |
| -------- | ----------- | ----------------------------------------------------- |
| `--host` | `localhost` | the host it listens on, and the address its card says |
| `--port` | `13002`     | the port of the card and JSON-RPC                     |

| Variable            | Default             | What it sets                                              |
| ------------------- | ------------------- | --------------------------------------------------------- |
| `ANTHROPIC_API_KEY` | none, required      | the key, from the environment or from `.env`              |
| `SHELFMARK_MODEL`   | `claude-sonnet-5-5` | the Claude model it runs                                  |
| `SHELFMARK_CONTACT` | none                | the email address it gives Open Library with each request |

Pass the options after `pnpm start`, as in `pnpm start --port 13099`.

## The card

The card at `/.well-known/agent-card.json` names the agent Shelfmark and one skill, "Find books", with three example questions, the first a whole request. It declares A2UI v1.0 in two catalogs, Shelfmark's own first and the public basic catalog second, streaming, and one interface: JSON-RPC at A2A 1.0, at the address it listens on. It asks no sign-in. Its version is `VERSION` in [`src/card.ts`](src/card.ts): move it to one the app has never published when the card changes.

## What it paints

A caller gets A2UI when it sends `a2uiRendererCapabilities` for v1.0 in its message's metadata, naming one of the two catalogs. Shelfmark paints in [its own catalog](../books-catalog/) whenever the caller names it, and in the public basic catalog when the caller names that alone. A caller that names the A2UI v1.0 extension in its `A2A-Extensions` header has it activated.

Claude writes the screens as text, in the format the SDK's prompt teaches, and the SDK's stream parser checks each message against the catalog as it streams. Each message goes out as one data part marked `application/a2ui+json`, in its metadata and its media type, in the message of a status update, never in an artifact.

A press reaches the agent as an A2UI `action` message and goes to Claude as the next turn of the conversation. The conversations are kept in memory by the A2A `contextId`, and a restart forgets them. Each book's button carries the book's own Open Library id in its action, so a press is answered with no conversation before it.

Any other caller gets the books in plain text, with the credit line after them.

## When something fails

Nothing is retried, and each failure is said in plain words.

1. A screen the parser rejects ends the answer as a failed task: "Sorry, the books couldn't be shown this time."
2. A model call that fails, or a model that stops before it finishes, ends it the same way: "Sorry, Shelfmark couldn't answer just now. Please try again."
3. A search that finds nothing, or Open Library out of reach, is answered in words by Claude.

Genkit's Anthropic plugin makes its own Anthropic client for each call, with the client's default of two retries on a failed request, and offers no setting for it.

## Open Library

Open Library needs no key. Its [developers page](https://openlibrary.org/developers/api) asks every client to identify itself with a `User-Agent` and an email address, allowing an identified client three requests a second and any other one, and asks whoever runs one to register its use there. Shelfmark names itself and its version in every request, and adds `SHELFMARK_CONTACT` when it is set. Set it to your own address, and register your use, before running Shelfmark for anyone but yourself. Its covers page asks for a courtesy link back to Open Library.

On a screen, the credit is a button, "Books and covers from Open Library", opening `https://openlibrary.org/`. Claude draws it because the prompt requires it on every screen and each tool's result carries its words and address. After each screen the agent checks what it sent for that address and writes a warning to its log when it is missing. So the credit on a screen depends on Claude following its prompt. In plain text the agent adds the line itself.

## Connecting to A2UIVerse

A2UIVerse's launcher starts Shelfmark with its long-tail tier. `pnpm dev:all --tier long-tail` in the [A2UIVerse](https://github.com/retz8/a2uiverse) repo runs `pnpm start` here on 13002, builds and packs [the catalog](../books-catalog/) with Stellify, and installs the app with it; under `--publish` it publishes it with the catalog. Shelfmark runs live whatever mode the launcher names, with the key from `.env` here.

To install it by hand instead, start it here, pack the catalog (`pnpm build && pnpm exec stellify pack` in `../books-catalog`), then, from the A2UIVerse repo:

```bash
pnpm --filter @a2uiverse/orchestrator registry install books http://localhost:13002/.well-known/agent-card.json ../a2uiverse-apps/long-tail/books/books-catalog/dist/artifact
```

Or publish it with [Stellify](https://github.com/retz8/a2uiverse/tree/main/packages/stellify) as `books`, from the catalog's folder, with a publisher name claimed once (`pnpm exec stellify claim <name> --marketplace http://localhost:10002`). With no sign-in the marketplace tries the agent itself:

```bash
cd ../books-catalog
pnpm exec stellify preview books http://localhost:13002/.well-known/agent-card.json dist/artifact --out ../preview.json
pnpm exec stellify publish books http://localhost:13002/.well-known/agent-card.json dist/artifact
```

A2UIVerse reaches the agent on `localhost`, so it needs no tunnel address.

## Test

```bash
pnpm test
pnpm typecheck
```

Lint and formatting run from the repository's root, with `pnpm lint` and `pnpm format:check`, and `pnpm verify` there runs all of them.

The tests drive the agent over A2A 1.0 on JSON-RPC through its own app, as a caller would. The model is Genkit's mock model, scripted, and Open Library is answered from the canned responses in `tests/open-library/`, so no test calls a model or reaches the network. They hold the card, a question answered in Shelfmark's catalog and one in the public basic catalog, a caller offering no A2UI, a press, a rejected screen and a failed model call, the answers in words, and a request on A2A 0.3 refused.

<details>
<summary><b>Layout</b></summary>

```
src/
  main.ts           the command: its options, the key, the server
  server.ts         the app: the card and JSON-RPC, the tools and the executor
  card.ts           the card
  catalogs.ts       the two catalogs: Shelfmark's document and the public basic catalog
  a2ui.ts           A2UI on A2A: the parts, a press read from a message, the catalog chosen
  executor.ts       one turn: the catalog, the press, the stream, the failures, the credit check
  prompts.ts        the two system prompts, for a caller drawing A2UI and for any other
  tools.ts          search_books and get_book
  open-library.ts   Open Library's search, a book by its id, its covers and the credit
  log.ts            where the agent writes what happens
tests/              the card, a question, plain text, a press, failures, words and the A2A version, over JSON-RPC
```

</details>
