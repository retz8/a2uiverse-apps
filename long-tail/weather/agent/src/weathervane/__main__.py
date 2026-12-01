"""Starts Weathervane: `uv run weathervane [--host localhost] [--port 13001]`."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

from .graph import DEFAULT_MODEL, build_model
from .open_meteo import OpenMeteo
from .server import build_app

AGENT_DIR = Path(__file__).resolve().parents[2]
"""The agent's folder, holding `pyproject.toml`, `.env.example` and the untracked `.env`."""

NO_KEY = (
    "Weathervane needs an Anthropic API key: set ANTHROPIC_API_KEY in the environment, "
    "or in .env beside .env.example."
)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="weathervane", description="Weathervane, a weather agent on A2A."
    )
    parser.add_argument("--host", default="localhost", help="the host to listen on")
    parser.add_argument("--port", type=int, default=13001, help="the port to listen on")
    args = parser.parse_args(argv)

    load_dotenv(AGENT_DIR / ".env")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY, file=sys.stderr)
        sys.exit(1)
    model_id = os.environ.get("WEATHERVANE_MODEL") or DEFAULT_MODEL

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    url = f"http://{args.host}:{args.port}/"
    app = build_app(url, build_model(model_id), OpenMeteo())
    logging.getLogger("weathervane").info("Weathervane on %s, running %s", url, model_id)
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
