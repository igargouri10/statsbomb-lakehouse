"""Build Tableau-ready CSVs from data/raw with pandas.

Same logic as notebooks/02_silver.py and 03_gold.py, so the dashboard can be built
without a Databricks workspace. Output: tableau/shots.csv, team_match.csv, player_tournament.csv.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "tableau"


def g(d, *keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def load_matches(comp=43, season=106) -> pd.DataFrame:
    rows = json.loads((RAW / f"matches/{comp}/{season}.json").read_text())
    return pd.DataFrame([{
        "match_id": r["match_id"],
        "match_date": r["match_date"],
        "stage": r["competition_stage"]["name"],
        "home_team": r["home_team"]["home_team_name"],
        "away_team": r["away_team"]["away_team_name"],
        "home_score": r["home_score"],
        "away_score": r["away_score"],
    } for r in rows])


def load_events(match_ids) -> pd.DataFrame:
    rows = []
    for mid in match_ids:
        for e in json.loads((RAW / f"events/{mid}.json").read_text()):
            loc = e.get("location") or [None, None]
            rows.append({
                "id": e["id"], "match_id": mid, "period": e["period"], "minute": e["minute"],
                "event_type": e["type"]["name"], "play_pattern": g(e, "play_pattern", "name"),
                "team": g(e, "team", "name"), "player_id": g(e, "player", "id"),
                "player": g(e, "player", "name"), "position": g(e, "position", "name"),
                "x": loc[0], "y": loc[1],
                "shot_xg": g(e, "shot", "statsbomb_xg"), "shot_outcome": g(e, "shot", "outcome", "name"),
                "shot_type": g(e, "shot", "type", "name"), "shot_body_part": g(e, "shot", "body_part", "name"),
                "pass_outcome": g(e, "pass", "outcome", "name"),
                "is_key_pass": bool(g(e, "pass", "shot_assist")), "is_assist": bool(g(e, "pass", "goal_assist")),
            })
    return pd.DataFrame(rows)


def build(m: pd.DataFrame, ev: pd.DataFrame) -> dict:
    ev = ev[ev.period < 5].copy()
    is_pass = ev.event_type == "Pass"
    ev["pass"] = is_pass.astype(int)
    ev["pass_ok"] = (is_pass & ev.pass_outcome.isna()).astype(int)
    ev["shot"] = (ev.event_type == "Shot").astype(int)
    ev["goal"] = (ev.shot_outcome == "Goal").astype(int)
    ev["pressure"] = (ev.event_type == "Pressure").astype(int)
    ev["npxg"] = ev.shot_xg.where(ev.shot_type != "Penalty")

    shots = ev[ev.event_type == "Shot"].merge(m, on="match_id")
    shots["opponent"] = shots.away_team.where(shots.team == shots.home_team, shots.home_team)
    shots = shots.rename(columns={"shot_xg": "xg", "goal": "is_goal"})
    shots["is_penalty"] = shots.shot_type == "Penalty"
    shots = shots[["id", "match_id", "match_date", "stage", "team", "opponent", "player", "position",
                   "period", "minute", "x", "y", "xg", "shot_outcome", "shot_type", "shot_body_part",
                   "play_pattern", "is_goal", "is_penalty"]]

    per_team = ev.groupby(["match_id", "team"]).agg(
        shots=("shot", "sum"), xg=("shot_xg", "sum"), npxg=("npxg", "sum"),
        passes=("pass", "sum"), passes_completed=("pass_ok", "sum"), pressures=("pressure", "sum"),
    ).reset_index()
    home = m.assign(team=m.home_team, opponent=m.away_team, goals=m.home_score, goals_against=m.away_score, venue="home")
    away = m.assign(team=m.away_team, opponent=m.home_team, goals=m.away_score, goals_against=m.home_score, venue="away")
    tm = pd.concat([home, away])[["match_id", "match_date", "stage", "team", "opponent", "goals", "goals_against", "venue"]]
    tm = tm.merge(per_team, on=["match_id", "team"], how="left")
    tm = tm.merge(per_team[["match_id", "team", "xg"]].rename(columns={"team": "opponent", "xg": "xg_against"}),
                  on=["match_id", "opponent"], how="left")
    tm["pass_pct"] = (tm.passes_completed / tm.passes).round(3)
    tm["result"] = ["W" if a > b else "L" if a < b else "D" for a, b in zip(tm.goals, tm.goals_against)]

    pe = ev[ev.player.notna()]
    pl = pe.groupby(["player_id", "player"]).agg(
        team=("team", "first"), matches=("match_id", "nunique"), shots=("shot", "sum"), goals=("goal", "sum"),
        xg=("shot_xg", "sum"), npxg=("npxg", "sum"), assists=("is_assist", "sum"),
        key_passes=("is_key_pass", "sum"), passes=("pass", "sum"), passes_completed=("pass_ok", "sum"),
        pressures=("pressure", "sum"),
    ).reset_index()
    pl["goals_minus_xg"] = pl.goals - pl.xg
    for df in (tm, pl):
        for c in ("xg", "npxg", "xg_against", "goals_minus_xg"):
            if c in df:
                df[c] = df[c].round(3)
    return {"shots": shots, "team_match": tm, "player_tournament": pl}


def goal_mismatches(m: pd.DataFrame, ev: pd.DataFrame) -> pd.DataFrame:
    """Matches where event goals (shots + own goals, no shootout) differ from the official score."""
    e = ev[(ev.period < 5) & ((ev.shot_outcome == "Goal") | (ev.event_type == "Own Goal For"))]
    counts = e.groupby("match_id").size().rename("event_goals")
    out = m.set_index("match_id").join(counts).fillna({"event_goals": 0})
    out["official_goals"] = out.home_score + out.away_score
    return out[out.official_goals != out.event_goals]


def main():
    m = load_matches()
    ev = load_events(m.match_id)
    bad = goal_mismatches(m, ev)
    if len(bad):
        raise SystemExit(f"Goal reconciliation failed:\n{bad}")
    OUT.mkdir(exist_ok=True)
    for name, df in build(m, ev).items():
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"tableau/{name}.csv: {len(df):,} rows")


if __name__ == "__main__":
    main()
