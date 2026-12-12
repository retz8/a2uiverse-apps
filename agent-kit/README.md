# a2ui-agent-kit

A Python kit for building A2A agents that answer with UI they generate in A2UI. It carries everything the apps in this repo share — the A2A server, the three run modes, sign-in, catalog loading and validation, prompt assembly and recording — so an app keeps only what is its own: its card, prompt prose, tools, fixtures and knowledge docs. An agent built on it speaks A2UI and A2A and nothing else. Unofficial: not part of the A2UI project.

## Install

Apps in this repo take it as an editable path dependency, so they always run on the kit as it is:

```toml
[tool.uv.sources]
a2ui-agent-kit = { path = "../../agent-kit", editable = true }
```

An app anywhere else pins it to a commit:

```toml
[tool.uv.sources]
a2ui-agent-kit = { git = "https://github.com/retz8/a2uiverse-apps", subdirectory = "agent-kit", rev = "<sha>" }
```

Either way it brings A2UI's Python packages and the Python A2A SDK at exact pins: `a2ui-agent-sdk` 0.14.1, `a2ui-core` 0.9.0, `a2ui-a2a` 0.5.0 and `a2a-sdk` 1.4.1. `a2ui-a2a` writes its A2UI parts and its card's A2UI entry; the kit reads a press itself, by the part's content, marked or not.

[`create-a2ui-agent`](../create-a2ui-agent/) scaffolds a whole app with the config below already filled in, `provider` and `documentation_url` aside.

## Quick start

An app hands the kit one `AgentAppConfig` and calls `run`:

```python
# app/__main__.py
from a2ui_agent_kit.cli import run

from app.config import CONFIG

run(CONFIG)
```

```python
# app/config.py, abridged
CONFIG = AgentAppConfig(
    name=APP_NAME,
    version="0.1.0",                         # the agent card's version
    skills=SKILLS,                            # the agent card's skills
    default_port=11005,                       # JSON-RPC and HTTP+JSON
    default_grpc_port=11105,                  # gRPC
    catalog_path=CATALOG_JSON,                # the app's A2UI catalog
    catalog_kind="basic",                     # or "custom"
    role_description=prose.ROLE_DESCRIPTION,  # who the agent is
    domain_knowledge_path=DOMAIN_DOC,         # what the model should know about the product
    build_response=build_response,            # deterministic mode: an action to canned A2UI
    build_text_response=build_text_response,  # deterministic mode: a question to canned A2UI
    stub_tools=STUB_TOOLS,                    # stub mode: tools over canned data
    live_toolset_factory=live_toolset,        # live mode: the MCP server
    provider=AgentProvider(organization="Linear", url="https://linear.app"),  # the vendor it fronts
    documentation_url=HELP_PAGE,              # the app's help page
    old_catalog_line=None,                    # an old catalog id kept beside this one (below)
    ...
)
```

Then every app runs the same way:

```bash
uv run python -m app --mode deterministic   # canned answers, no model
uv run python -m app --mode stub            # the model over canned data
uv run python -m app --mode live            # the model over the real MCP server
```

| Flag or variable          | What it does                                                                                                                                                                         |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `--mode`                  | `deterministic`, `stub` or `live`                                                                                                                                                    |
| `--port`, `--host`        | Where the agent listens for JSON-RPC and HTTP+JSON                                                                                                                                   |
| `--grpc-port`             | Where it listens for gRPC, on the same host; `default_grpc_port` by default                                                                                                          |
| `--base-url`              | The address the agent card advertises for JSON-RPC and HTTP+JSON; the signed card's key set, the sign-in metadata and the token endpoint stay here                                   |
| `--public-url`            | With sign-in on, the address the browser reaches the sign-in pages at — the sign-in page, the account chooser's form and the finish address; defaults to `--base-url`                |
| `--state-dir`             | Moves the sign-in store and the card's signing key, owner-only files in `<app>/.state/` by default, which git ignores                                                                |
| `--access-token-lifetime` | Shortens the tokens the agent issues, for exercising refresh in development                                                                                                          |
| `MODEL_NAME`              | The model; `gemini-3.8-flash` by default. A Gemini name as ADK takes it, with `GOOGLE_API_KEY`; a Claude model as `anthropic/<model>`, with `ANTHROPIC_API_KEY` and the limits below |
| `MODEL_EFFORT`            | The thinking tier: `low` the least thinking the provider offers (Gemini's `low` level, Claude's thinking disabled), `default` leaves the model's own; `low` by default               |

A Claude model runs with three limits on the kit: `low` turns its thinking off, which Sonnet, Opus and Fable refuse, so run them with `MODEL_EFFORT=default`; an answer stops at 8,192 output tokens, ADK's default for Claude; and nothing is cached, so every tool round pays for the whole prompt.

`version` is the agent card's version, the app's: when the card changes, it moves to one the app has never published, or the marketplace refuses the publish. `provider` and `documentation_url` go on the card too — where a person finishes on the app's own side, such as A2UIVerse's "Continue on" link and the help link on its key page. [`src/a2ui_agent_kit/config.py`](src/a2ui_agent_kit/config.py) lists every field.

## A2UI v1.0

The kit speaks A2UI v1.0 alone, and an app names no version. Every request is answered in v1.0, whatever A2A extensions it names.

1. The card has one A2UI entry, under `https://a2ui.org/a2a-extension/a2ui/v1.0`, its params holding `supportedCatalogIds` and nothing else.
2. Every A2UI message the agent sends is stamped `"1.0"`. A fixture that carries no version is stamped at send; one stamped anything else stops the turn with an error naming the stamp.
3. The agent takes an action stamped `"1.0"`. Any other stamp isn't an action.
4. The catalog ids the renderer draws are read from `a2uiRendererCapabilities` by `a2ui-agent-sdk`'s own reader. Capabilities it refuses are logged and read as none sent: the answer is painted in the app's current catalog.
5. The renderer's data model is read from `a2uiRendererDataModel`.
6. A catalog document declares `"protocolVersion": "1.0"`. One that declares another version, or none, stops the app at startup.
7. The model is shown `createSurface`, `updateComponents`, `updateDataModel` and `deleteSurface`, and an answer carrying any other message is sent back to it as a correction.

Why it works this way: [A2UI v1.0 alone](https://github.com/retz8/a2uiverse/blob/main/docs/design/agent-kit.md#a2ui-v10-alone) in the kit's design record.

## Six paths

An agent answers A2A 1.0 and A2A 0.3 over JSON-RPC, HTTP+JSON and gRPC: six paths, each a binding at an A2A version. JSON-RPC answers both versions at the base URL itself, HTTP+JSON both under `<base URL>/rest`, and gRPC both on the gRPC port, which the card lists as a bare `host:port`.

The card lists all six in the order `interfaces` on the config gives, A2A 1.0's three first by default:

```python
from a2ui_agent_kit.bindings import DEFAULT_INTERFACES

CONFIG = AgentAppConfig(
    ...,
    # gRPC at A2A 0.3 first, then the rest in the default order.
    interfaces=[("GRPC", "0.3"), *(i for i in DEFAULT_INTERFACES if i != ("GRPC", "0.3"))],
)
```

The list names all six, each once: one that repeats a path, names another or leaves one out stops the app at startup. A client takes the first path in the card's order that it speaks.

An A2UI part goes out as upstream's helper writes it, one message per part, marked `application/a2ui+json` in its metadata's `mimeType` and in its `media_type`. A press is read by what the part holds, one message or a list of them, whatever its mark.

## Signing the card

`sign_card=True` on the config signs the card. At its first run the kit makes a P-256 key and keeps it in `card-signing-key.json` in the state directory; it signs every card it serves with it under ES256 and serves the key set at `<base URL>/.well-known/jwks.json`, which each signature names as its `jku`. Off by default.

## An account's own card

`account_skills` on the config serves each signed-in account an extended card of its own: the public card with the skills the function returns for the account in place of the card's own.

```python
def account_skills(account: SignedInAccount) -> list[AgentSkill]:
    return [*SKILLS, *skills_only_this_account_has(account.account_id)]

CONFIG = AgentAppConfig(..., sign_in=SIGN_IN, account_skills=account_skills)
```

The card then says it serves an extended card, and A2A's Get Extended Agent Card brings the account's card on any of the six paths, with the account's credential. Signed when `sign_card` is on, with the same key. An app that sets `account_skills` and has no sign-in stops at startup. Off by default.

## Data the app writes itself

`fill_data` on the config takes each A2UI message the model writes, in `stub` and `live` mode, and returns it with data the app holds written in, in place of what the model wrote there: a long list the model would otherwise copy whole from a tool's answer, and may cut short.

```python
def fill_countries(message: dict) -> dict:
    # every country list_countries last returned, over the list the model wrote at /countries
    ...

CONFIG = AgentAppConfig(..., fill_data=fill_countries)
```

It runs on each message before it streams and on the whole answer before it is checked, so the client and the check see the same data. A message it has nothing to write in comes back as it was. Redletter's and Florin's `app/fill.py` are the two in use. Off by default.

## Sign-in

An app that needs its user signed in puts a `SignIn` on its config. The agent becomes its own sign-in front door — an OAuth authorization server the client signs in against, declared on its card. The agent keeps the vendor's token and hands the client a token of its own; the client never sees the vendor's.

```python
from a2ui_agent_kit.sign_in import FakeAccount, SignIn

SIGN_IN = SignIn(
    # Every scope the app has, in words its user reads when asked to sign in.
    scopes={
        "issues.read": "See your issues",
        "issues.write": "Comment on and close your issues",
    },
    first_sign_in_scopes=["issues.read"],          # what the first sign-in asks for
    action_scopes={"close_issue": ["issues.write"]},  # deterministic mode: action -> scopes
    tool_scopes={"update_issue": ["issues.write"]},   # stub and live mode: tool -> scopes
    fake_accounts=[FakeAccount("ada", {"email": "ada@example.com", "name": "Ada"})],
    upstream=VENDOR_SIGN_IN,                       # live mode: the vendor's sign-in
)

CONFIG = AgentAppConfig(..., sign_in=SIGN_IN)
```

With it on:

- **The card** declares one OAuth scheme, `signIn`, with the authorization-code flow, the `scopes` map and its metadata address; its `securityRequirements` are the first sign-in's scopes.
- **The agent serves its authorization server** next to A2A: metadata at `/.well-known/oauth-authorization-server`; sign-in at `/oauth/authorize`, S256 PKCE required; the token endpoint, with refresh tokens that rotate on every use; registration, by a client ID metadata document or dynamic registration; revocation; and an OpenID Connect ID token signed ES256, carrying a stable `sub` and the account's `email`, `preferred_username` and `name`. A `login_hint` naming an account the agent holds binds the sign-in to that account, asked again for what it already granted beside the new scopes.
- **Requests.** An A2A call on any of the six paths without a live token the agent issued is refused for sign-in: HTTP 401 on JSON-RPC and HTTP+JSON, `UNAUTHENTICATED` on gRPC, where the token rides in the `authorization` metadata entry. The card, the sign-in routes and the card's key set stay open. Inside a request, `current_account()` is the signed-in account; in deterministic mode the app's answer code reads it to answer from that account's data. An action or tool that needs a scope the token lacks ends the run in A2A's `TASK_STATE_AUTH_REQUIRED`, `auth-required` to a caller on A2A 0.3, naming the missing scopes as `securityRequirements` in A2A 1.0's requirement shape to a caller on either version, and the answer ends there — a cut-off LLM run kept out of the conversation history — and the client sends the request again once the user has signed in with more access. In live mode `live_toolset_factory` is called with the account, once per account, so each account's MCP connection carries its own vendor token.
- **Fake accounts.** Deterministic and stub mode sign in with the fake accounts on a chooser page; `fake_account=<id>` on the sign-in address skips the chooser, for recordings and tests, never in live mode. When fake accounts each have their own data, the app keeps a subdirectory per id in each fixtures directory — `fixtures/deterministic/<id>/`, `fixtures/stub/<id>/` — and `fixture_responder` and `stub_fixture_loader` read the signed-in account's; an app with one set keeps it flat. `testing.signed_in_as(sign_in, id)` binds a fake account for answer code called directly in a test.
- **The beat driver** signs in to an agent whose card asks sign-in, for every scope on the card: `--account <id>` as that fake account; without it, the agent's sign-in page opens in the browser and the return is caught on a `localhost` address (RFC 8252) — the vendor's sign-in in live mode, the chooser otherwise. An agent signing in with a key takes `--api-key`. `per_account=True` on `beats.main` records each account's beats apart, in `recordings/beats/<id>/`. A trial run takes `--fixture-dir <dir>`, the recordings left as they are, and `--attempts 1`, a failing beat sent once and kept flagged.

The store behind sign-in holds the issued tokens (by hash), the registered clients, the accounts and the signing key, in the owner-only file `--state-dir` places.

### With the vendor's OAuth

Live mode signs in through `upstream`, an `UpstreamSignIn` that sends the browser to the vendor's sign-in and hands back the account and the vendor's token, refreshes it before a request, and revokes it when the account's last sign-in ends. For a vendor that signs in with OAuth, `VendorOAuth` is the upstream:

```python
from a2ui_agent_kit.sign_in_vendor import ClientFromEnv, VendorOAuth

VENDOR_SIGN_IN = VendorOAuth(
    vendor="Acme",
    scopes={"issues.read": ["read"], "issues.write": ["write"]},  # your scope -> the vendor's
    identity_scopes=["openid", "email"],      # asked on every sign-in, for `identify`
    identify=identify,                         # async (token, http) -> (account id, claims)
    metadata_url="https://acme.example/.well-known/oauth-authorization-server",
)
```

- **The vendor client.** `client=ClientFromEnv("ACME_CLIENT_ID", "ACME_CLIENT_SECRET")` signs in with a client you registered at the vendor, read from `.env`; without it, the agent registers itself by dynamic registration on the first sign-in and keeps the registration in its store.
- **The return address** registered at the vendor is the agent's finish address, `<public URL>/sign-in/finish` — `--public-url`, otherwise `--base-url`. Register one for each address the agent runs at.
- **Scopes.** The vendor is asked for what the sign-in's scopes need, plus what the account already granted on a request for more access; a vendor granting less than asked doesn't sign in.
- **Who signed in.** `identify` gets the vendor's token response and returns the vendor's stable id for the account and its display claims; `id_token_claims` reads an ID token straight from the token endpoint.
- **The vendor's token** is refreshed before a request when it's within five minutes of expiring. When it can't be, or the vendor answers 401, the run fails and the account's sign-ins end, so A2UIVerse asks the person to sign in again. Revocation is RFC 7009 at the vendor's revocation endpoint, or `revoke=` for a vendor that revokes its own way.
- **Live toolsets** pass `header_provider=account_bearer` (from `a2ui_agent_kit.toolset`), so each MCP call carries the account's current token.

### With a key

An app that signs in with an API key puts an `ApiKeySignIn` on its config instead:

```python
from a2ui_agent_kit.sign_in import ApiKeySignIn, FakeAccount

SIGN_IN = ApiKeySignIn(
    header="X-Acme-Key",
    description="Your Acme key. You'll find it on your Acme account page.",
    keys={"demo-key": FakeAccount("demo", {"name": "Demo user"})},
)
```

The card declares one API key scheme in that header, with the description in your customer's words. A call without one of the keys is refused as above, and `current_account()` is the key's account. On gRPC the key rides in the metadata entry under the header's name in lowercase, so a header gRPC can't carry as one stops the app at startup: a name of `0-9`, `a-z`, `_`, `-` and `.` once lowercased, not starting `grpc-` or ending `-bin`. There are no sign-in routes and no request for more access.

## Shipping a breaking catalog change

A catalog id is the catalog's version: a change that removes a component or changes a type needs a new id. Keep the old line beside the new one, and the change ships as a suggested update — installs still on the old id keep getting answers in it until they update.

```python
from a2ui_agent_kit.config import CatalogLine

OLD_LINE = CatalogLine(
    catalog_path=OLD_CATALOG_JSON,               # a copy of the old catalog.json, as published
    catalog_kind="basic",
    examples_dir=OLD_EXAMPLES,
    brand_guidance_path=OLD_BRAND_DOC,
    question_policy=require_carries_action,
    build_response=old_build_response,           # deterministic mode, in the old catalog
    build_text_response=old_build_text_response,
)

CONFIG = AgentAppConfig(..., catalog_path=NEW_CATALOG_JSON, old_catalog_line=OLD_LINE)
```

1. Move everything that names the old catalog's components into `OLD_LINE`, as it was: its catalog, examples, brand doc, question policy and deterministic answers.
2. Point the config's own catalog fields at the new catalog. Prose, tools and sign-in stay shared.
3. Move `version` in `app/config.py`: the card changes, and the marketplace refuses a changed card at a version it has already published. Pack and publish the new catalog as usual; the marketplace already holds the old one.
4. To retire the old id, delete `old_catalog_line` and publish.

With an old line:

- The card names both ids, newest first. The kit won't start if both are the same id.
- A turn is painted in the newest id the renderer renders, or the newest when the renderer sends no capabilities.
- An action is answered in the id of the surface it came from. If the renderer no longer renders that id, the answer is a new surface in the newest one; in deterministic mode, the line's answers stand as written. The kit knows a surface's id only from the `createSurface` it sent since it last started: an action on an older surface takes the newest line.
- A renderer that renders neither id gets no UI, only "<App name> has changed and can't show this here."

## Previewing for the marketplace

The marketplace can't sign in to an app, so for an app whose card asks sign-in, Stellify's `preview` asks your running agent its first screen on your machine, with a token you give it in `STELLIFY_CREDENTIAL`. `preview_credential` gets that token: it signs in as one of the agent's fake accounts, for what the card asks at a first sign-in, and prints the token alone, every other line going to stderr.

```bash
cd linear/agent
uv run python -m app --mode deterministic   # in one terminal
export STELLIFY_CREDENTIAL=$(uv run python -m a2ui_agent_kit.preview_credential --url http://localhost:11005 --account me)
```

`--url` is the agent's address or its card's; `--account` one of the fake accounts the agent's README lists. The fake accounts sign in only in `deterministic` and `stub` mode: an agent running `live` is previewed from a `deterministic` or `stub` run of the same checkout, whose card is the same, so the preview is at the version the live card carries. It prints nothing on stdout and exits 1 when the agent runs `live` (preview from a `deterministic` or `stub` run), when the app signs in with a key (set `STELLIFY_CREDENTIAL` to the key), or when the app asks no sign-in (preview it without a credential).

## What's in it

| Module                                | What it does                                                                                                                                                                                             |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cli`, `server`, `modes`              | The entrypoint, the A2A server on the six paths with one agent card for every mode, and the executor per mode                                                                                            |
| `bindings`, `gates`                   | The six paths in the card's order, and the one credential check over every A2A call on them                                                                                                              |
| `wire`, `versions`                    | The A2A parts and messages the kit reads and writes, the A2UI part and its stamp, the press read by content, and the card's A2UI entry                                                                   |
| `card_signing`                        | Optional: the card's signing key, its signer and its key set                                                                                                                                             |
| `executor_llm`                        | Streams the model's A2UI as it's written, validates it against the catalog at the end, sends what the stream held back, and retries                                                                      |
| `executor_deterministic`, `responses` | Deterministic mode: canned A2UI per action or question, from the app's fixtures, titled as recorded                                                                                                      |
| `catalog`, `prompt`, `knowledge`      | Loads the app's catalog, validates surfaces against it, and assembles the system prompt                                                                                                                  |
| `catalog_lines`                       | Optional: an old catalog id beside the current one, and the id each turn is painted in                                                                                                                   |
| `toolset`, `tool_shaping`             | A hook on every MCP call, to change its arguments on the way out or its result on the way back, a result's `structuredContent` copied into its `content` first when the server left only a summary there |
| `recorder`, `corpus`, `beats`         | Recording: what the agent painted, what each model request cost in time and tokens, what the MCP server returned, and scripted conversations                                                             |
| `paint_meta`                          | Optional: a short title per painted surface, and a mark on a surface that asks something                                                                                                                 |
| `sign_in`, `sign_in_server`           | Optional: the app's sign-in and the OAuth authorization server it serves                                                                                                                                 |
| `sign_in_store`, `sign_in_fake`       | The owner-only store behind sign-in, and the chooser over the fake accounts                                                                                                                              |
| `sign_in_vendor`                      | Optional: live sign-in with a vendor's OAuth, as the upstream sign-in                                                                                                                                    |
| `local_time`                          | The person's time zone, read from the sentence A2UIVerse adds to a question, bound for each run and kept for its conversation, for an app's tool code to give its times in it                            |
| `testing`                             | Runs an executor in-process, or the agent on a port signed in as a vault would, for an app's tests                                                                                                       |
| `preview_credential`                  | A token from your running agent for Stellify's `preview`, signed in as one of its fake accounts                                                                                                          |

The system prompt puts three rules every app shares ahead of the app's own workflow: a failure reported in prose is worded for a person who may not work in tech, with no status code, tool name, URL or sign-in term; a write drafted for the person to confirm is a proposal, never declared a question, and one dismissed outright is repainted settled; and the person's time zone is passed to every tool that takes one, a time from a tool that takes none is shown with its zone named, and no time is converted by the model.

`paint_meta` is the part A2UIVerse's canvas reads: the paint titles and question marks ride beside the A2UI, and any other client ignores them. A2UIVerse's launcher starts an agent through this same entrypoint, passing `--host localhost` and the port from its roster, `--public-url` when `A2UIVERSE_PUBLIC_URL` is set, and `--state-dir` under its `--agent-state`; gRPC takes the config's `default_grpc_port`, and a gRPC port another process holds stops the agent, as a taken HTTP port does.

## Developing the kit

```bash
uv sync
uv run pytest
```

No model calls and no credentials needed. The scaffolder's own tests also run a freshly scaffolded app against this checkout of the kit, so a change here that breaks new apps fails there.

## Further reading

- [`docs/design/agent-kit.md`](https://github.com/retz8/a2uiverse/blob/main/docs/design/agent-kit.md) in the platform repo — the kit end to end.
- [`docs/design/authority.md`](https://github.com/retz8/a2uiverse/blob/main/docs/design/authority.md) — how A2UIVerse signs in to an agent built on it.
