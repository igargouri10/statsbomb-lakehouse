# Databricks notebook source
# MAGIC %md
# MAGIC # 01 Bronze: land raw StatsBomb JSON
# MAGIC 1. Create the schema and a Unity Catalog volume.
# MAGIC 2. Download matches, events and lineups for one competition into the volume.
# MAGIC 3. Load the raw JSON into Delta tables, with the source file and load time on every row.
# MAGIC
# MAGIC If the download step fails (outbound internet blocked), run `scripts/download_statsbomb.py`
# MAGIC on your laptop and upload the `data/raw` folders into the volume with **Catalog > Volumes > Upload**.
# MAGIC Keep the same folder layout: `matches/43/106.json`, `events/<match_id>.json`, `lineups/<match_id>.json`.

# COMMAND ----------

# MAGIC %run ./00_config

# COMMAND ----------

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{SCHEMA}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {CATALOG}.{SCHEMA}.{VOLUME}")

# COMMAND ----------

import json
import os
import urllib.request


def land(rel: str) -> bytes:
    """Copy one file from the StatsBomb repo into the volume. Skips files already there."""
    dest = f"{RAW_PATH}/{rel}"
    if os.path.exists(dest):
        with open(dest, "rb") as f:
            return f.read()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(f"{SOURCE_URL}/{rel}", timeout=60) as r:
        body = r.read()
    with open(dest, "wb") as f:
        f.write(body)
    return body


matches = json.loads(land(f"matches/{COMPETITION_ID}/{SEASON_ID}.json"))
for m in matches:
    land(f"events/{m['match_id']}.json")
    land(f"lineups/{m['match_id']}.json")
print(f"Landed {len(matches)} matches in {RAW_PATH}")

# COMMAND ----------

from pyspark.sql import functions as F


def load_bronze(path: str, name: str) -> None:
    df = (
        spark.read.option("multiLine", True).json(path)
        .withColumn("_source_file", F.col("_metadata.file_path"))
        .withColumn("_loaded_at", F.current_timestamp())
    )
    df.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(table(name))
    print(f"{table(name)}: {spark.table(table(name)).count():,} rows")


load_bronze(f"{RAW_PATH}/matches/{COMPETITION_ID}/{SEASON_ID}.json", "bronze_matches")
load_bronze(f"{RAW_PATH}/events/*.json", "bronze_events")
load_bronze(f"{RAW_PATH}/lineups/*.json", "bronze_lineups")
