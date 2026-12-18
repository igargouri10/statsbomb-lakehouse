# Databricks notebook source
# MAGIC %md
# MAGIC # 04 Data quality checks
# MAGIC Each check prints PASS or FAIL. The notebook raises an error if any check fails,
# MAGIC so a Databricks Job running it stops there.

# COMMAND ----------

# MAGIC %run ./00_config

# COMMAND ----------

from pyspark.sql import functions as F

ev = spark.table(table("silver_events"))
m = spark.table(table("silver_matches"))
shots = spark.table(table("gold_shots"))

checks = {}

checks["event ids are unique"] = ev.count() == ev.select("id").distinct().count()
checks["every match has events"] = m.join(ev.select("match_id").distinct(), "match_id", "left_anti").count() == 0
checks["xG is between 0 and 1"] = shots.where("xg is null or xg < 0 or xg > 1").count() == 0
checks["locations are on the 120x80 pitch"] = ev.where("x < 0 or x > 120 or y < 0 or y > 80").count() == 0

# Goals from events (shots + own goals, no shootout) must equal the official score.
event_goals = (
    ev.where("period < 5")
    .where("shot_outcome = 'Goal' or event_type = 'Own Goal For'")
    .groupBy("match_id").count().withColumnRenamed("count", "event_goals")
)
recon = (
    m.withColumn("official_goals", F.col("home_score") + F.col("away_score"))
    .join(event_goals, "match_id", "left")
    .fillna(0, ["event_goals"])
    .where("official_goals != event_goals")
)
checks["event goals match the official score"] = recon.count() == 0

for name, ok in checks.items():
    print(("PASS" if ok else "FAIL"), name)

if not all(checks.values()):
    display(recon)
    raise AssertionError("Data quality checks failed")
