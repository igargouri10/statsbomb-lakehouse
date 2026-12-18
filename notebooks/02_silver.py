# Databricks notebook source
# MAGIC %md
# MAGIC # 02 Silver: flat, typed tables
# MAGIC - `silver_matches`: one row per match.
# MAGIC - `silver_events`: one row per event, nested structs flattened into columns.
# MAGIC
# MAGIC StatsBomb pitch is 120 x 80. Every team's events are recorded attacking toward x = 120.

# COMMAND ----------

# MAGIC %run ./00_config

# COMMAND ----------

from pyspark.sql import functions as F

matches = spark.table(table("bronze_matches")).select(
    "match_id",
    F.to_date("match_date").alias("match_date"),
    F.col("competition_stage.name").alias("stage"),
    F.col("home_team.home_team_name").alias("home_team"),
    F.col("away_team.away_team_name").alias("away_team"),
    F.col("home_score").cast("int").alias("home_score"),
    F.col("away_score").cast("int").alias("away_score"),
    F.col("stadium.name").alias("stadium"),
)
matches.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(table("silver_matches"))

# COMMAND ----------

events = (
    spark.table(table("bronze_events"))
    .withColumn("match_id", F.regexp_extract("_source_file", r"(\d+)\.json$", 1).cast("long"))
    .select(
        "id", "match_id", "index", "period", "minute", "second",
        F.col("type.name").alias("event_type"),
        "possession",
        F.col("possession_team.name").alias("possession_team"),
        F.col("play_pattern.name").alias("play_pattern"),
        F.col("team.name").alias("team"),
        F.col("player.id").alias("player_id"),
        F.col("player.name").alias("player"),
        F.col("position.name").alias("position"),
        F.col("location")[0].alias("x"),
        F.col("location")[1].alias("y"),
        F.coalesce("under_pressure", F.lit(False)).alias("under_pressure"),
        # shot
        F.col("shot.statsbomb_xg").alias("shot_xg"),
        F.col("shot.outcome.name").alias("shot_outcome"),
        F.col("shot.type.name").alias("shot_type"),
        F.col("shot.body_part.name").alias("shot_body_part"),
        # pass: StatsBomb leaves outcome empty when the pass is complete
        F.col("pass.outcome.name").alias("pass_outcome"),
        F.col("pass.recipient.name").alias("pass_recipient"),
        F.col("pass.end_location")[0].alias("pass_end_x"),
        F.col("pass.end_location")[1].alias("pass_end_y"),
        F.coalesce("pass.shot_assist", F.lit(False)).alias("is_key_pass"),
        F.coalesce("pass.goal_assist", F.lit(False)).alias("is_assist"),
    )
)
events.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(table("silver_events"))
print(f"silver_events: {spark.table(table('silver_events')).count():,} rows")
