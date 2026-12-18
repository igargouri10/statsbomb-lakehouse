import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_tableau_extracts as b  # noqa: E402

if not (b.RAW / "matches/43/106.json").exists():
    pytest.skip("run scripts/download_statsbomb.py first", allow_module_level=True)


@pytest.fixture(scope="module")
def data():
    m = b.load_matches()
    ev = b.load_events(m.match_id)
    return m, ev, b.build(m, ev)


def test_event_goals_match_official_scores(data):
    m, ev, _ = data
    assert b.goal_mismatches(m, ev).empty


def test_event_ids_unique(data):
    _, ev, _ = data
    assert ev.id.is_unique


def test_xg_in_range(data):
    shots = data[2]["shots"]
    assert shots.xg.between(0, 1).all()


def test_two_rows_per_match(data):
    m, _, out = data
    assert len(out["team_match"]) == 2 * len(m)


def test_known_top_scorers(data):
    p = data[2]["player_tournament"].set_index("player")
    assert p.loc["Kylian Mbappé Lottin", "goals"] == 8
    assert p.loc["Lionel Andrés Messi Cuccittini", "goals"] == 7
