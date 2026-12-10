"""Takes the snapshot `deterministic` and `stub` read: Wikipedia's answers, as served.

    uv run python -m scripts.take_snapshot

Writes `app/snapshot/cities.json`: Kyoto, Lisbon and Seoul, each its page as Wikipedia gives it
and its first sixteen places, each place its page's address and its photo's address, author and
licence, never the file. The requests go one after another.
"""

from __future__ import annotations

import json
from dataclasses import asdict

from app.wikipedia import API, PAGE, SNAPSHOT_CITIES, SNAPSHOT_DIR, SNAPSHOT_PLACES, Live


def main() -> None:
    wikipedia = Live()
    entries = []
    for name in SNAPSHOT_CITIES:
        city = wikipedia.city(name)
        places = []
        offset: int | None = 0
        while offset is not None and len(places) < SNAPSHOT_PLACES:
            answer = wikipedia.places(city.category, city.latitude, city.longitude, offset)
            places += answer.places
            offset = answer.next
        entries.append({**asdict(city), "places": [asdict(place) for place in places[:SNAPSHOT_PLACES]]})
        print(f"{city.title}: {len(places[:SNAPSHOT_PLACES])} places in {city.category}, {PAGE} a page")
    SNAPSHOT_DIR.mkdir(exist_ok=True)
    path = SNAPSHOT_DIR / "cities.json"
    path.write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{path.relative_to(SNAPSHOT_DIR.parents[1])}: {len(entries)} cities from {API}")


if __name__ == "__main__":
    main()
