"""Takes the snapshot `deterministic` and `stub` read: Frankfurter's answers, as served.

    uv run python scripts/take_snapshot.py

Writes `app/snapshot/currencies.json`, Frankfurter's list of currencies, and
`app/snapshot/rates.json`, its euro rates for every currency over the seven days ending today.
"""

from __future__ import annotations

import json
from datetime import date

from app.frankfurter import API, CURRENCY_TYPE, SNAPSHOT_BASE, SNAPSHOT_DIR, _get, week_ending


def main() -> None:
    currencies = _get("/currencies")
    codes = sorted(
        entry["iso_code"]
        for entry in currencies  # type: ignore[union-attr]
        if entry.get("type") == CURRENCY_TYPE and entry["iso_code"] != SNAPSHOT_BASE
    )
    start, end = week_ending(date.today().isoformat())
    rates = _get("/rates", {"base": SNAPSHOT_BASE, "quotes": ",".join(codes), "from": start, "to": end})
    SNAPSHOT_DIR.mkdir(exist_ok=True)
    for name, answer in (("currencies", currencies), ("rates", rates)):
        path = SNAPSHOT_DIR / f"{name}.json"
        path.write_text(json.dumps(answer, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{path.relative_to(SNAPSHOT_DIR.parents[1])}: {len(answer)} entries from {API}")  # type: ignore[arg-type]


if __name__ == "__main__":
    main()
