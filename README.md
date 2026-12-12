# a2uiverse-apps

The apps for [A2UIVerse](https://github.com/retz8/a2uiverse): A2UI agents for GitHub, Gmail, Google Calendar, CircleCI, Linear and eight more, each answering your questions with UI in its own look, plus the kit they're built on and a scaffolder for new ones.

<p align="center">
  <a href="#apps">Apps</a> · <a href="#run-an-app">Run an app</a> · <a href="#building-a-new-app">Build one</a> · <a href="#publishing-an-app">Publish one</a> · <a href="#connecting-to-a2uiverse">Connecting to A2UIVerse</a> · <a href="#working-in-this-repo">Working in this repo</a>
</p>

## What an app is

An app is three parts:

1. **An MCP server**, run by the vendor, where your data lives.
2. **An agent**, an [A2A](https://github.com/a2aproject/A2A) agent that takes your question, calls the MCP server and answers with UI it writes in [A2UI](https://a2ui.org).
3. **A catalog**, the A2UI components that UI is built from, in the product's look: a schema the agent writes against, and React components or custom elements that draw it.

The agent describes itself in its **agent card**, a JSON file at `/.well-known/agent-card.json`: its name, its skills, its address and how to sign in to it. A2UIVerse reads the card to find, install and sign in to the app. Nothing here depends on the `a2uiverse` repo.

## Apps

| App                               | Answers about                                                             | Its catalog                                       |
| --------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------- |
| [GitHub](github/)                 | repositories, issues, pull requests and notifications                     | Primer, GitHub's own design system                |
| [Gmail](gmail/)                   | your mail                                                                 | Gmail's own components in its Material 3 look     |
| [Google Calendar](calendar/)      | your calendar                                                             | Calendar's own components in its Material 3 look  |
| [CircleCI](circleci/)             | your pipelines                                                            | CircleCI's own components in its look             |
| [Linear](linear/)                 | your issues                                                               | Linear's own components in its look               |
| [Florin](rates/)                  | an amount in another currency, and the rate over a week, from Frankfurter | its own custom elements, in Angular on Spartan UI |
| [Redletter](holidays/)            | a country's public holidays on the days you name, from Nager.Date         | its own custom elements, in Svelte                |
| [Gazetteer](places/)              | the places to see in a city, from Wikipedia                               | its own custom elements, in Vue                   |
| [Shop A](mocks/shop-a/)           | a mock camera store, Aperture & Co                                        | A2UI's basic catalog, themed                      |
| [Shop B](mocks/shop-b/)           | a mock camera store, Northlight                                           | A2UI's basic catalog, themed                      |
| [Shop C](mocks/shop-c/)           | a mock members' warehouse, Halide Supply                                  | A2UI's basic catalog                              |
| [Weathervane](long-tail/weather/) | the weather for any place, now and for the week ahead, from Open-Meteo    | A2UI's basic catalog                              |
| [Shelfmark](long-tail/books/)     | books by title, author or subject, from Open Library                      | A2UI's basic catalog, themed                      |

They come in four groups:

1. **The five vendor apps**, each on its vendor's official MCP server.
2. **The three travel apps**, each over a public source with no sign-in, their catalogs custom elements in a framework other than React.
3. **The three mock stores**, for testing A2UIVerse. They read one shared dataset, [`mocks/dataset/products.json`](mocks/dataset/products.json), each with its own prices and stock, so a merge across them can be checked. Shop C is written by hand in Go, with no kit and no A2UI library.
4. **The two long-tail apps**, Weathervane and Shelfmark, built without the kit from upstream A2UI's agent integration guide, on LangGraph and on Genkit.

Each app's README says what it covers, and its agent's README what it can and can't do.

<details>
<summary><b>What each agent is built with</b></summary>

<br>

Every app speaks A2UI v1.0 alone.

| App                               | Built on                 | A2A SDK             | A2A it answers                               | First path           | Sign-in                | Data behind it               |
| --------------------------------- | ------------------------ | ------------------- | -------------------------------------------- | -------------------- | ---------------------- | ---------------------------- |
| [GitHub](github/)                 | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | gRPC at A2A 1.0      | OAuth by redirect      | GitHub's MCP server          |
| [Gmail](gmail/)                   | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | HTTP+JSON at A2A 1.0 | OAuth by redirect      | Google's Gmail MCP server    |
| [Google Calendar](calendar/)      | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | JSON-RPC at A2A 0.3  | OAuth by redirect      | Google's Calendar MCP server |
| [CircleCI](circleci/)             | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | JSON-RPC at A2A 1.0  | OAuth by redirect      | CircleCI's MCP server        |
| [Linear](linear/)                 | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | HTTP+JSON at A2A 0.3 | OAuth by redirect      | Linear's MCP server          |
| [Florin](rates/)                  | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | JSON-RPC at A2A 1.0  | none                   | Frankfurter's API            |
| [Redletter](holidays/)            | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | JSON-RPC at A2A 1.0  | none                   | Nager.Date's API             |
| [Gazetteer](places/)              | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | JSON-RPC at A2A 1.0  | none                   | English Wikipedia's API      |
| [Shop A](mocks/shop-a/)           | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | JSON-RPC at A2A 1.0  | none                   | the mock stores' dataset     |
| [Shop B](mocks/shop-b/)           | the agent kit, in Python | `a2a-sdk` 1.x       | 1.0 and 0.3, on JSON-RPC, HTTP+JSON and gRPC | gRPC at A2A 0.3      | an API key in a header | the mock stores' dataset     |
| [Shop C](mocks/shop-c/)           | by hand, in Go           | `a2a-go` v2.8.0     | 1.0 alone, on gRPC, HTTP+JSON and JSON-RPC   | gRPC at A2A 1.0      | OAuth by device code   | the mock stores' dataset     |
| [Weathervane](long-tail/weather/) | LangGraph, in Python     | `a2a-sdk` 1.4.1     | 1.0 alone, on JSON-RPC                       | JSON-RPC at A2A 1.0  | none                   | Open-Meteo                   |
| [Shelfmark](long-tail/books/)     | Genkit, in TypeScript    | `@a2a-js/sdk` 1.3.0 | 1.0 alone, on JSON-RPC                       | JSON-RPC at A2A 1.0  | none                   | Open Library                 |

The first path is the way of connecting, and the A2A version, that an agent's card lists first; a client takes the first one it speaks.

The agent kit is [`a2ui-agent-kit`](agent-kit/) 0.3.1, on Python 3.14 or newer: `a2a-sdk` 1.4.1 for A2A; `a2ui-agent-sdk` 0.14.1, `a2ui-core` 0.9.0 and `a2ui-a2a` 0.5.0 for A2UI; Google ADK 2.x for the model, `gemini-3.8-flash` by default; and Authlib for each agent's own sign-in server. Weathervane and Shelfmark each run Claude, `claude-sonnet-5-5` by default, with upstream's agent SDK for A2UI: Weathervane on LangGraph 1.2.24 with `a2ui-agent-sdk` 0.14.0, Shelfmark on Genkit 1.44.0 with `@a2ui/agent` 0.3.0.

</details>

## Run an app

**Works with** Node 22.22.3 or newer, with pnpm through Corepack, and [uv](https://docs.astral.sh/uv/) for the agents.

### 1. Start an agent

```bash
cd linear/agent
uv sync
cp .env.example .env                        # the Gemini key the model modes need
uv run python -m app --mode deterministic   # canned answers, no model, port 11005
```

### 2. Pick a mode

Every agent built on the kit runs in three modes:

| Mode            | What answers                            | Needs                                                                      |
| --------------- | --------------------------------------- | -------------------------------------------------------------------------- |
| `deterministic` | canned answers, no model                | nothing                                                                    |
| `stub`          | the model, over canned data             | a Gemini key                                                               |
| `live`          | the model, over the vendor's MCP server | a Gemini key; for GitHub, Gmail and Calendar, an OAuth client you register |

The canned data is recorded from live runs, not written by hand. Shop C has no modes, and Weathervane and Shelfmark have one: the model over their source.

> [!TIP]
> **All of them at once?** From the `a2uiverse` repo, `pnpm dev:all` runs the vendor apps and A2UIVerse together, with the apps installed. Its `--tier` flag picks other groups (`mocks`, `long-tail`, `travel`), and its [README](https://github.com/retz8/a2uiverse/blob/main/scripts/README.md) has the rest.

<details>
<summary><b>Ports and flags</b></summary>

<br>

| App             | Port    | gRPC port |
| --------------- | ------- | --------- |
| GitHub          | `11001` | `11101`   |
| Gmail           | `11002` | `11102`   |
| Google Calendar | `11003` | `11103`   |
| CircleCI        | `11004` | `11104`   |
| Linear          | `11005` | `11105`   |
| Florin          | `11007` | `11107`   |
| Redletter       | `11008` | `11108`   |
| Gazetteer       | `11009` | `11109`   |
| Shop A          | `12001` | `12101`   |
| Shop B          | `12002` | `12102`   |
| Shop C          | `12003` | `12103`   |
| Weathervane     | `13001` | none      |
| Shelfmark       | `13002` | none      |

A kit agent answers JSON-RPC and HTTP+JSON on its port and gRPC on its gRPC port, each at A2A 1.0 and 0.3. Its flags:

1. `--port` and `--grpc-port`, and `--host`.
2. `--base-url`, the address the agent card gives for JSON-RPC and HTTP+JSON.
3. `--public-url`, the address the browser reaches the sign-in pages at.
4. `--state-dir`, where the sign-in store lives, in place of the agent's `.state/`.

</details>

### Signing in

1. **In `deterministic` and `stub` mode**, the sign-in page offers made-up accounts. Gmail has two, each with its own mail; the other apps one.
2. **In `live` mode**, the sign-in sends you to the vendor. GitHub needs an OAuth App you register, and Gmail and Calendar share an OAuth client in a Google Cloud project. Linear and CircleCI register themselves on the first sign-in. Each agent's README has the steps.

The mock stores differ: Shop A has no sign-in, Shop B takes a key pasted on A2UIVerse's own page, and Shop C signs in by device code, as one of two made-up members. Weathervane, Shelfmark and the travel apps have no sign-in.

> [!NOTE]
> **Browser on another machine?** Run the agent with `--public-url` set to the address the browser reaches it at, such as a tunnel's, and register that return address at the vendor beside the `localhost` one. CircleCI takes only a `localhost` return address, so it runs `live` without `--public-url`.

## Building a new app

### 1. Scaffold it

[`create-a2ui-agent`](create-a2ui-agent/) makes a whole app, agent, catalog and README, that runs before you edit anything:

```bash
pnpm install
pnpm --filter create-a2ui-agent build
pnpm exec create-a2ui-agent                 # asks for anything a flag didn't give
```

### 2. Make it your own

The app is built on [`a2ui-agent-kit`](agent-kit/), which carries what every app shares: the A2A server, the three modes, sign-in, loading the catalog and checking the agent's UI against it, the prompt, and recording. You keep only what is the app's own: its agent card, its prompt, its tools, its canned data, and what the model should know about the product.

## Publishing an app

**Works with** [Stellify](https://github.com/retz8/a2uiverse/tree/main/packages/stellify), the catalog package's dev dependency, and A2UIVerse's marketplace running. Publishing puts the app in A2UIVerse's Store, where anyone can install it.

From the app's catalog folder, with its agent running in `deterministic` mode in another terminal:

### 1. Claim a publisher name, once

```bash
cd linear/linear-catalog
pnpm exec stellify claim <name> --marketplace http://localhost:10002   # the token stays in your home directory
```

### 2. Pack the catalog

```bash
pnpm build && pnpm exec stellify pack                                  # writes dist/artifact/
```

### 3. Take its preview, if the app asks for sign-in

The preview is the app's first screen on its Store page. For an app with sign-in, you take it with a made-up account:

```bash
export STELLIFY_CREDENTIAL=$(cd ../agent && uv run python -m a2ui_agent_kit.preview_credential --url http://localhost:11005 --account me)
pnpm exec stellify preview linear http://localhost:11005/.well-known/agent-card.json dist/artifact
```

For an app with no sign-in, skip this step: the marketplace takes the preview itself.

### 4. Publish

```bash
pnpm exec stellify publish linear http://localhost:11005/.well-known/agent-card.json dist/artifact --preview preview.json
```

> [!IMPORTANT]
> **Changed the agent card?** Move `version` in the agent's `app/config.py` to one the app has never published, or the marketplace refuses the publish.

> [!TIP]
> **Rather click than type?** A2UIVerse's own Publish page, under Apps, does the same: claim a name, then give it the app id, the card's URL, the `dist/artifact` folder and the `preview.json`. Packing and the preview stay on the terminal.

<details>
<summary><b>Each app's id, port, catalog folder and preview account</b></summary>

<br>

| App id     | Port    | Catalog folder                | Preview credential                                     |
| ---------- | ------- | ----------------------------- | ------------------------------------------------------ |
| `github`   | `11001` | `github/github-catalog`       | `preview_credential --account retz8`                   |
| `gmail`    | `11002` | `gmail/gmail-catalog`         | `preview_credential --account you`, or `personal`      |
| `calendar` | `11003` | `calendar/calendar-catalog`   | `preview_credential --account you`                     |
| `circleci` | `11004` | `circleci/circleci-catalog`   | `preview_credential --account retz8`                   |
| `linear`   | `11005` | `linear/linear-catalog`       | `preview_credential --account me`                      |
| `rates`    | `11007` | `rates/rates-catalog`         | none: no sign-in                                       |
| `holidays` | `11008` | `holidays/holidays-catalog`   | none: no sign-in                                       |
| `places`   | `11009` | `places/places-catalog`       | none: no sign-in                                       |
| `shop-a`   | `12001` | `mocks/shop-a/shop-a-catalog` | none: no sign-in                                       |
| `shop-b`   | `12002` | `mocks/shop-b/shop-b-catalog` | its demo key, `northlight-demo-key-4f7c2a`             |
| `shop-c`   | `12003` | none: nothing is packed       | `go run . token --member mara` in `mocks/shop-c/agent` |

An agent running `live` is previewed from a `deterministic` run of the same checkout and published with the live agent's card URL: the card is the same in every mode. A2UIVerse's launcher does all of this for every app with `pnpm dev:all --publish`.

</details>

## Connecting to A2UIVerse

1. **Installed from its card.** A2UIVerse's launcher starts each agent, packs its catalog with Stellify, and installs the app from its agent card, or publishes it and installs it from the marketplace under `--publish`. An app with no catalog, such as Shop C or Weathervane, is installed from its card alone.
2. **Signed in by the shell.** A2UIVerse signs in to an agent by the scheme on its card, as any OAuth client would, and draws the sign-in itself. No app draws a password, code or card field. The agent holds the vendor's token, and A2UIVerse only the agent's.
3. **Found in the Store from a question.** When a question needs something no installed app can do, A2UIVerse's Planner reads published cards: their name, publisher, description and skills with their examples. The slot that needs one offers the app, with Install.
4. **Drawn with its own catalog.** A2UIVerse compiles no catalog in. Each is installed with its app, as the bundle Stellify packs, and loaded by the browser at runtime.
5. **Titles for its back and forward arrows.** With each surface it paints, a kit agent can send a short title, and a mark when the surface asks you something, like "Send this reply?". They travel beside the A2UI as a `paintMeta` part, which any other client ignores. Without them the app still works. `create-a2ui-agent --ecosystem` sets up a new app to send them.

## Working in this repo

```bash
pnpm install          # the catalogs, create-a2ui-agent and Shelfmark's agent, one workspace
pnpm verify           # build, typecheck, test, lint and format check over all of them
pnpm test:agents      # the kit agents' and Shop C's own tests: no model calls, no credentials
cd linear/agent && uv run pytest              # one agent's tests
cd mocks/shop-c/agent && go test ./...        # Shop C's tests, in Go
cd long-tail/weather/agent && uv run pytest   # Weathervane's tests, run by hand
```

<details>
<summary><b>Layout</b></summary>

```
<app>/
  README.md             what the app covers: its MCP server, agent and catalog
  agent/                the A2A agent (Python), its own uv project
  <app>-catalog/        the A2UI catalog: schema, and React components with a Provider, or custom elements
agent-kit/              a2ui-agent-kit, the Python kit most agents are built on
create-a2ui-agent/      the scaffolder for a new app
mocks/                  the three mock stores and their shared dataset; Shop C's agent in Go
long-tail/              Weathervane, its agent in Python, and Shelfmark, its agent in TypeScript
rates/                  Florin, its catalog in Angular
holidays/               Redletter, its catalog in Svelte
places/                 Gazetteer, its catalog in Vue
```

</details>

## Feedback

These apps are part of A2UIVerse, which is in active development. Ideas and questions are welcome in the platform repo's [Discussions](https://github.com/retz8/a2uiverse/discussions), and bugs in an app in this repo's [issues](https://github.com/retz8/a2uiverse-apps/issues). [CONTRIBUTING](CONTRIBUTING.md) says more.

## License

MIT. See [LICENSE](LICENSE).

A2UIVerse is an independent project, not affiliated with or endorsed by GitHub, Google, Linear or CircleCI. Their product names identify the services the apps connect to and are trademarks of their owners.
