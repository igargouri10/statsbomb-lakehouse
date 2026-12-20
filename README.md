# StatsBomb Lakehouse: FIFA World Cup 2022 on Databricks

A medallion (bronze / silver / gold) pipeline in PySpark on Databricks, built on StatsBomb open event data for the 2022 World Cup (64 matches, about 235,000 events). Gold tables feed a [Tableau Public dashboard](https://public.tableau.com/app/profile/ismail.gargouri/viz/WorldCup2022ShotsandxGStatsBombLakehouse/WorldCup2022xG).

**Status:** all four notebooks run on Databricks Free Edition (serverless compute), and all 5 data quality checks pass. The dashboard is live on [Tableau Public](https://public.tableau.com/app/profile/ismail.gargouri/viz/WorldCup2022ShotsandxGStatsBombLakehouse/WorldCup2022xG).

```mermaid
flowchart LR
    GH[StatsBomb open-data on GitHub] -->|01_bronze_ingest| VOL[(Unity Catalog volume: raw JSON)]
    VOL --> B[bronze_matches / bronze_events / bronze_lineups]
    B -->|02_silver| S[silver_matches / silver_events]
    S -->|03_gold| G[gold_shots / gold_team_match / gold_player_tournament]
    G -->|04_quality_checks| Q{PASS / FAIL}
    G --> T[Tableau Public dashboard]
```

## Screenshots

Tableau Public dashboard ([open it](https://public.tableau.com/app/profile/ismail.gargouri/viz/WorldCup2022ShotsandxGStatsBombLakehouse/WorldCup2022xG)): shot map sized by xG, player goals minus xG (top 15) and team xG vs goals. Clicking a team filters the other two charts.

![Tableau Public dashboard](docs/tableau_dashboard.jpg)

Databricks Job: the four notebooks run as chained tasks on serverless compute.

![Databricks job run graph](docs/databricks_job_run.jpg)

Unity Catalog schema `workspace.statsbomb` with the bronze, silver and gold Delta tables.

![Catalog tables](docs/databricks_catalog_tables.png)

Top players by xG from `gold_player_tournament`.

![Gold player table](docs/databricks_gold_top_xg.png)

All data quality checks pass.

![Quality checks](docs/databricks_quality_checks.png)

## What each notebook does

| Notebook | Output |
| --- | --- |
| `00_config` | Catalog, schema, volume and competition settings |
| `01_bronze_ingest` | Downloads raw JSON into a volume and loads it as Delta tables with source file and load time |
| `02_silver` | Flattens nested event structs into typed columns (location, xG, pass outcome, assists) |
| `03_gold` | Shot table, team-per-match table (xG for and against, pass %, pressures) and player tournament table |
| `04_quality_checks` | Unique event IDs, xG in [0, 1], coordinates on the 120 x 80 pitch, and event goals reconciled with every official score |

Penalty shootouts (period 5) are left out of the gold tables. A shootout win shows as a draw in `gold_team_match`.

## Run it on Databricks Free Edition

1. Sign up at https://www.databricks.com/learn/free-edition.
2. In the workspace, open **Workspace > Import**. Import the five files in `notebooks/` into one folder.
3. Open `01_bronze_ingest`, attach serverless compute and click **Run all**. Then run `02_silver`, `03_gold` and `04_quality_checks` in order.
4. Optional: create a Job (**Jobs & Pipelines > Create job**) with the four notebooks as tasks in sequence. This shows orchestration on Databricks.

If the download cell in `01_bronze_ingest` fails because outbound internet is blocked, run the local download script below. Then upload `data/raw/matches`, `data/raw/events` and `data/raw/lineups` into the `workspace.statsbomb.raw` volume, and run the notebook again.

## Run the local checks and build Tableau extracts

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
python3 scripts/download_statsbomb.py          # about 190 MB into data/raw
.venv/bin/python scripts/build_tableau_extracts.py
.venv/bin/python -m pytest -q
```

`build_tableau_extracts.py` repeats the silver and gold logic in pandas and writes `tableau/shots.csv`, `tableau/team_match.csv` and `tableau/player_tournament.csv`. The tests check the goal reconciliation and known totals (Mbappé 8 goals, Messi 7).

## Data and licence

Data: [StatsBomb Open Data](https://github.com/statsbomb/open-data), used under the StatsBomb Public Data User Agreement. Credit StatsBomb on anything you publish. Raw data and extracts are not committed to this repo.
