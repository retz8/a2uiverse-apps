# Shelfmark

Books by title, author or subject, with their covers and the details of any book you pick, from [Open Library](https://openlibrary.org/), as an A2A agent that answers in A2UI.

Shelfmark is a long-tail app: small, over a public source, asking no sign-in. It is built without the agent kit, from upstream A2UI's [agent integration guide](https://github.com/a2ui-project/a2ui/blob/f30d0c1bf36cdb69e6ed3ed412c17737b7b8575f/docs/site/src/content/docs/guides/agent-integration.mdx) alone.

1. The [agent](agent/) is in TypeScript on [Genkit](https://genkit.dev/), running Claude through Genkit's Anthropic plugin. Upstream's `@a2ui/agent` writes its A2UI, and the A2A project's `@a2a-js/sdk` speaks A2A 1.0 over JSON-RPC.
2. Its [catalog](books-catalog/) is the A2UI basic catalog under a printed-page theme of its own, packed by Stellify. To a caller that offers only the public basic catalog, Shelfmark paints in that one.
3. Open Library asks each client to give an email address with its requests, and asks whoever runs one to register its use. Its covers page asks for a link back to Open Library. On screen that link is drawn by the model, as its prompt requires, so it depends on the model following the prompt.

## Quick start

```bash
pnpm install                # at the repository's root; Node 22 or newer
cd long-tail/books/agent
cp .env.example .env        # then set ANTHROPIC_API_KEY, and SHELFMARK_CONTACT, in it
pnpm start                  # port 13002
```

## Connecting to A2UIVerse

A2UIVerse's launcher starts Shelfmark with its long-tail tier, `pnpm dev:all --tier long-tail` in the A2UIVerse repo, builds and packs its catalog, and installs it with it, or publishes it under `--publish`. To start and install it by hand instead, see the [agent's README](agent/README.md#connecting-to-a2uiverse).
