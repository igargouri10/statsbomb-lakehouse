# Databricks notebook source
# MAGIC %md
# MAGIC # 03 Gold: analysis tables
# MAGIC - `gold_shots`: every shot except penalty shootouts, for shot maps.
# MAGIC - `gold_team_match`: one row per team per match (goals, xG, shots, passing, pressures).
# MAGIC - `gold_player_tournament`: one row per player for the whole tournament.
# MAGIC
# MAGIC Period 5 is the penalty shootout. It is left out of every gold table.

# COMMAND ----------

# MAGIC %run ./00_config

# COMMAND ----------

from pyspark.sql import Window
from pyspark.sql import functions as F

ev = spark.table(table("silver_events")).where("period < 5")
m = spark.table(table("silver_matches"))

# COMMAND ----------

shots = (
    ev.where("event_type = 'Shot'")
    .join(m.select("match_id", "match_date", "stage", "home_team", "away_team"), "match_id")
    .select(
        "id", "match_id", "match_date", "stage", "team",
        F.when(F.col("team") == F.col("home_team"), F.col("away_team")).otherwise(F.col("home_team")).alias("opponent"),
        "player", "position", "period", "minute", "x", "y",
        F.col("shot_xg").alias("xg"),
        "shot_outcome", "shot_type", "shot_body_part", "play_pattern",
        (F.col("shot_outcome") == "Goal").cast("int").alias("is_goal"),
        (F.col("shot_type") == "Penalty").alias("is_penalty"),
    )
)
shots.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(table("gold_shots"))

# COMMAND ----------

per_team = ev.groupBy("match_id", "team").agg(
    F.sum(F.when(F.col("event_type") == "Shot", 1).otherwise(0)).alias("shots"),
    F.round(F.sum("shot_xg"), 3).alias("xg"),
    F.round(F.sum(F.when(F.col("shot_type") != "Penalty", F.col("shot_xg"))), 3).alias("npxg"),
    F.sum(F.when(F.col("event_type") == "Pass", 1).otherwise(0)).alias("passes"),
    F.sum(F.when((F.col("event_type") == "Pass") & F.col("pass_outcome").isNull(), 1).otherwise(0)).alias("passes_completed"),
    F.sum(F.when(F.col("event_type") == "Pressure", 1).otherwise(0)).alias("pressures"),
)

sides = m.select(
    "match_id", "match_date", "stage",
    F.explode(F.array(
        F.struct(F.col("home_team").alias("team"), F.col("away_team").alias("opponent"),
                 F.col("home_score").alias("goals"), F.col("away_score").alias("goals_against"), F.lit("home").alias("venue")),
        F.struct(F.col("away_team").alias("team"), F.col("home_team").alias("opponent"),
                 F.col("away_score").alias("goals"), F.col("home_score").alias("goals_against"), F.lit("away").alias("venue")),
    )).alias("s"),
).select("match_id", "match_date", "stage", "s.*")

opp = per_team.select("match_id", F.col("team").alias("opponent"), F.col("xg").alias("xg_against"))

team_match = (
    sides.join(per_team, ["match_id", "team"], "left")
    .join(opp, ["match_id", "opponent"], "left")
    .withColumn("pass_pct", F.round(F.col("passes_completed") / F.col("passes"), 3))
    .withColumn("result", F.when(F.col("goals") > F.col("goals_against"), "W")
                .when(F.col("goals") < F.col("goals_against"), "L").otherwise("D"))
)
team_match.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(table("gold_team_match"))

# COMMAND ----------

player = (
    ev.where("player is not null")
    .groupBy("player_id", "player")
    .agg(
        F.first("team").alias("team"),
        F.countDistinct("match_id").alias("matches"),
        F.sum(F.when(F.col("event_type") == "Shot", 1).otherwise(0)).alias("shots"),
        F.sum(F.when(F.col("shot_outcome") == "Goal", 1).otherwise(0)).alias("goals"),
        F.round(F.coalesce(F.sum("shot_xg"), F.lit(0.0)), 3).alias("xg"),
        F.round(F.coalesce(F.sum(F.when(F.col("shot_type") != "Penalty", F.col("shot_xg"))), F.lit(0.0)), 3).alias("npxg"),
        F.sum(F.col("is_assist").cast("int")).alias("assists"),
        F.sum(F.col("is_key_pass").cast("int")).alias("key_passes"),
        F.sum(F.when(F.col("event_type") == "Pass", 1).otherwise(0)).alias("passes"),
        F.sum(F.when((F.col("event_type") == "Pass") & F.col("pass_outcome").isNull(), 1).otherwise(0)).alias("passes_completed"),
        F.sum(F.when(F.col("event_type") == "Pressure", 1).otherwise(0)).alias("pressures"),
    )
    .withColumn("goals_minus_xg", F.round(F.col("goals") - F.col("xg"), 3))
)
player.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(table("gold_player_tournament"))

# COMMAND ----------

display(spark.table(table("gold_player_tournament")).orderBy(F.desc("xg")).limit(15))
