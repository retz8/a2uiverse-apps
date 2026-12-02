# Weathervane

The weather for any place you name, now and for the week ahead, from [Open-Meteo](https://open-meteo.com/), as an A2A agent that answers in A2UI.

Weathervane is a long-tail app: small, over a public source, asking no sign-in. It is built without the agent kit, from upstream A2UI's [agent integration guide](https://github.com/a2ui-project/a2ui/blob/7a776e7a476b61215ec68c6511f3b8f1921d6e24/docs/site/src/content/docs/guides/agent-integration.mdx) alone.

1. The [agent](agent/) is in Python on [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview), running Claude. Upstream's `a2ui-agent-sdk` writes its A2UI, and `a2ui-a2a` on the A2A SDK speaks A2A 1.0 over JSON-RPC.
2. It has no catalog package. It paints in the basic catalog of A2UI v1.0, which A2UIVerse holds for every app, so nothing is packed and nothing written for A2UIVerse alone is sent.
3. Open-Meteo's free service is for non-commercial use only, and asks for a link to it beside its data. On screen that link is drawn by the model, as its prompt requires, so it depends on the model following the prompt.

## Quick start

```bash
cd agent
cp .env.example .env   # then set ANTHROPIC_API_KEY in it
uv run weathervane     # port 13001; Python 3.11 or newer, through uv
```

## Connecting to A2UIVerse

A2UIVerse's launcher starts Weathervane with its long-tail tier, `pnpm dev:all --tier long-tail` in the A2UIVerse repo, and installs it from its card URL alone, or publishes it under `--publish`. To start and install it by hand instead, see the [agent's README](agent/README.md#connecting-to-a2uiverse).
