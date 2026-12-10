"""Takes the snapshot `deterministic` and `stub` read: Nager.Date's answers, as served.

    uv run python -m scripts.take_snapshot

Writes `app/snapshot/countries.json`, Nager.Date's list of countries cut to the snapshot's three,
and `app/snapshot/holidays.json`, each of the three countries' holidays in the snapshot's year,
every type kept.
"""

from __future__ import annotations

import json

from app.nager import API, SNAPSHOT_COUNTRIES, SNAPSHOT_DIR, SNAPSHOT_YEAR, _get


def main() -> None:
    countries = [
        entry
        for entry in _get("/Countries/Available")  # type: ignore[union-attr]
        if entry["countryCode"] in SNAPSHOT_COUNTRIES
    ]
    holidays = {
        code: _get(f"/Holidays/{code}/{SNAPSHOT_YEAR}", country=code) for code in SNAPSHOT_COUNTRIES
    }
    SNAPSHOT_DIR.mkdir(exist_ok=True)
    for name, answer in (("countries", countries), ("holidays", holidays)):
        path = SNAPSHOT_DIR / f"{name}.json"
        path.write_text(json.dumps(answer, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{path.relative_to(SNAPSHOT_DIR.parents[1])}: {len(answer)} entries from {API}")


if __name__ == "__main__":
    main()
