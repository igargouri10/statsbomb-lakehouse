# Databricks notebook source
# MAGIC %md
# MAGIC # Config
# MAGIC Shared settings. The other notebooks load this one with `%run ./00_config`.
# MAGIC
# MAGIC Databricks Free Edition gives every workspace a catalog named `workspace`.
# MAGIC Change `CATALOG` if yours has another name.

# COMMAND ----------

CATALOG = "workspace"
SCHEMA = "statsbomb"
VOLUME = "raw"

COMPETITION_ID = 43   # FIFA World Cup
SEASON_ID = 106       # 2022

RAW_PATH = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}"
SOURCE_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"


def table(name: str) -> str:
    """Fully qualified Unity Catalog table name."""
    return f"{CATALOG}.{SCHEMA}.{name}"
