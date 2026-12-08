# Florin

An A2A agent that answers questions about **TODO: what it covers, like "your mail"** with UI it generates in A2UI.

- **MCP server**: **TODO: Florin's MCP server, who runs it, and a link to its docs.** It isn't part of this repo.
- **Agent** ([`agent/`](agent/)): Agentic BFF that takes a question, calls the MCP server, and answers with UI instead of data. **TODO: what it reads and writes.**
- **Catalog** ([`rates-catalog/`](rates-catalog/)): A2UI components that UI is built from, in Florin's look. A2UI is a protocol for agents to generate UI.

## Quick start

```bash
cd agent
uv sync
uv run python -m app --mode deterministic   # canned answers, no key needed
```

The agent runs on port **11007**, gRPC on **11107**. Live mode needs a Gemini key and the credential for Florin's MCP server. See the [agent README](agent/README.md).

## Connecting to A2UIVerse

[A2UIVerse](https://github.com/retz8/a2uiverse) installs the app from its agent's card, with its catalog packed by Stellify, or from its marketplace by id once the app is published there. How the agent and the catalog connect is in their own READMEs: the [agent](agent/README.md#connecting-to-a2uiverse) and the [catalog](rates-catalog/README.md#connecting-to-a2uiverse).
