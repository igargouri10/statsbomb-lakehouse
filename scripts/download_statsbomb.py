"""Download one StatsBomb open-data competition (matches, events, lineups) to data/raw.

Usage: python scripts/download_statsbomb.py [competition_id] [season_id]
Default: FIFA World Cup 2022 (43, 106). Standard library only.
Data licence: StatsBomb Public Data User Agreement (https://github.com/statsbomb/open-data).
"""
import json
import sys
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
OUT = Path(__file__).resolve().parent.parent / "data" / "raw"


def fetch(rel: str) -> bytes:
    with urllib.request.urlopen(f"{BASE}/{rel}", timeout=60) as r:
        return r.read()


def save(rel: str) -> bytes:
    dest = OUT / rel
    if dest.exists():
        return dest.read_bytes()
    dest.parent.mkdir(parents=True, exist_ok=True)
    body = fetch(rel)
    dest.write_bytes(body)
    return body


def main(comp: int = 43, season: int = 106) -> None:
    save("competitions.json")
    matches = json.loads(save(f"matches/{comp}/{season}.json"))
    for i, m in enumerate(matches, 1):
        mid = m["match_id"]
        save(f"events/{mid}.json")
        save(f"lineups/{mid}.json")
        print(f"[{i}/{len(matches)}] {mid} {m['home_team']['home_team_name']} v {m['away_team']['away_team_name']}")


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[1:3]]
    main(*args)
