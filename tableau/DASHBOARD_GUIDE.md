# Tableau Public dashboard: World Cup 2022 shooting and chance quality

Build time: about 2 hours. Use the free **Tableau Public** desktop app (https://public.tableau.com/app/discover). Sign-in is needed only to save.

## 1. Connect the data

1. Run `scripts/build_tableau_extracts.py` so the three CSVs exist in this folder.
2. In Tableau Public: **Connect > Text file > shots.csv**.
3. Add `team_match.csv` and `player_tournament.csv` as separate data sources (**Data > New Data Source**). Do not join them.

## 2. Sheets to build

### Sheet A: Shot map (shots.csv)
- Columns: `X` (dimension off, continuous). Rows: `Y`. Set the X axis range to 60 to 120 and the Y axis to 0 to 80, then reverse the Y axis (StatsBomb y = 0 is the top touchline).
- Marks: Circle. Size: `Xg`. Color: `Is Goal` (goal in a strong color, miss in grey).
- Filters: `Team`, `Player`, `Is Penalty` (show as a toggle), `Stage`.
- Optional: add a pitch image as background (**Map > Background Images**), x 0 to 120, y 0 to 80. Draw your own; do not use branded images.

### Sheet B: Goals minus xG (player_tournament.csv)
- Filter: `Shots` at least 8.
- Rows: `Player` sorted by `Goals Minus Xg`. Columns: `Goals Minus Xg`. Diverging color at 0.
- Tooltip: goals, xG, npxG, shots, assists.

### Sheet C: Team xG for vs against (team_match.csv)
- Columns: AVG(`Xg`). Rows: AVG(`Xg Against`). Detail: `Team`. Label: `Team`.
- Add reference lines at the averages to make four quadrants (good attack/good defence, and so on).

### Sheet D: KPI row
- Calculated fields on shots.csv: `Total goals = SUM([Is Goal])`, `Total xG = SUM([Xg])`, `Conversion = SUM([Is Goal]) / COUNT([Id])`.
- One text sheet per number, or one sheet with Measure Names / Measure Values.

## 3. Dashboard

- Size: Fixed, 1200 x 900 (also add a Phone layout in **Device Preview**).
- Layout: KPI row on top; shot map left (large); team quadrant right; goals minus xG below.
- Make the `Team` filter apply to all sheets using the shots source (**Apply to Worksheets > All Using This Data Source**). Add a dashboard action: click a team in Sheet C to filter the shot map (**Dashboard > Actions > Filter**, field mapping Team = Team).
- Title: "World Cup 2022: who finished above their chances?" Footer: "Data: StatsBomb Open Data. Penalty shootouts excluded."

## 4. Publish

**File > Save to Tableau Public**. Then copy the link into the portfolio site and résumé.
