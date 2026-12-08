"""Curated zone + gold tables + input file for the MapReduce cross-check.
Gold tables store sums and counts (additive); ratios are divided in the dashboard.
P90 is NOT additive: it is only valid at the grain it was computed (beach), never summed or averaged."""
import os
from pyspark.sql import SparkSession, functions as F

LAKE = os.environ.get("LAKE", "hdfs://namenode:9000/bluecoast")
ECOLI_T, ENTERO_T = 500.0, 185.0          # EU Bathing Water Directive, coastal, "sufficient" (P90) - verify in Annex I
spark = (SparkSession.builder.appName("bluecoast-gold")
         .config("spark.sql.shuffle.partitions", "8")
         .config("spark.hadoop.dfs.replication", "2").getOrCreate())

clean = spark.read.parquet(f"{LAKE}/clean/samples")
cur = (clean.withColumn("year", F.year("sample_date")).withColumn("month", F.month("sample_date"))
       .withColumn("fortnight", F.concat(F.col("year").cast("string"), F.lit("-F"),
                   F.lpad(F.ceil(F.dayofyear("sample_date") / 14).cast("string"), 2, "0")))
       .withColumn("season", F.when(F.col("month").isin(12, 1, 2), "winter")
                   .when(F.col("month").isin(3, 4, 5), "spring")
                   .when(F.col("month").isin(6, 7, 8), "summer").otherwise("autumn"))
       .withColumn("nc_ecoli", (F.col("ecoli") > ECOLI_T).cast("int"))
       .withColumn("nc_entero", (F.col("entero") > ENTERO_T).cast("int"))
       .withColumn("nc", ((F.col("ecoli") > ECOLI_T) | (F.col("entero") > ENTERO_T)).cast("int"))
       # project assumption: a beach is closed that day if a sample exceeds twice a threshold
       .withColumn("closed", ((F.col("ecoli") > 2 * ECOLI_T) | (F.col("entero") > 2 * ENTERO_T)).cast("int")))
cur.write.mode("overwrite").partitionBy("year").parquet(f"{LAKE}/curated/samples")   # by year: time filters
cur = spark.read.parquet(f"{LAKE}/curated/samples").cache()

def gold(df, name):
    df.coalesce(1).write.mode("overwrite").parquet(f"{LAKE}/gold/{name}")

S = [F.count("*").alias("n"), F.sum("nc").alias("n_nc")]

gold(cur.groupBy("fortnight", "governorate").agg(*S, F.sum("nc_ecoli").alias("n_nc_ecoli"),
                                                 F.sum("nc_entero").alias("n_nc_entero")), "fortnight_gov")

long = cur.select("governorate", F.expr("stack(2,'ecoli',ecoli,'entero',entero) as (parameter,value)"))
w = F.when(F.col("parameter") == "ecoli", 100).otherwise(50)
cap = F.when(F.col("parameter") == "ecoli", 2000).otherwise(1000)
gold(long.withColumn("bin_low", F.least(F.floor(F.col("value") / w) * w, cap).cast("int"))
         .withColumn("bin_high", (F.col("bin_low") + w).cast("int"))
         .groupBy("governorate", "parameter", "bin_low", "bin_high").agg(F.count("*").alias("n")), "hist")

# beach classes (simplified EU rules; < 16 samples = not classified -> hidden in the public view)
cl = cur.groupBy("beach", "municipality", "governorate").agg(*S,
        F.percentile_approx("ecoli", 0.9).alias("p90_ecoli"), F.percentile_approx("ecoli", 0.95).alias("p95_ecoli"),
        F.percentile_approx("entero", 0.9).alias("p90_entero"), F.percentile_approx("entero", 0.95).alias("p95_entero"))
cl = cl.withColumn("class",
        F.when(F.col("n") < 16, "not classified")
         .when((F.col("p95_ecoli") <= 250) & (F.col("p95_entero") <= 100), "excellent")
         .when((F.col("p95_ecoli") <= 500) & (F.col("p95_entero") <= 200), "good")
         .when((F.col("p90_ecoli") <= 500) & (F.col("p90_entero") <= 185), "sufficient").otherwise("poor"))
gold(cl, "classes")

# Q19: per beach and season
gold(cur.groupBy("beach", "municipality", "governorate", "season", "year").agg(*S,
        (F.sum("nc") / F.count("*")).alias("share_nc"),
        F.percentile_approx("ecoli", 0.9).alias("p90_ecoli"),
        F.percentile_approx("entero", 0.9).alias("p90_entero")), "beach_season")

gold(cur.groupBy("beach", "governorate", "year", "month").agg(*S), "heat")
gold(cur.filter("closed = 1").groupBy("beach", "governorate", "year")
        .agg(F.countDistinct("sample_date").alias("closed_days")), "closures")

# input of the MapReduce wordcount: one key per non-compliant sample (no spaces: wordcount splits on spaces)
(cur.filter("nc = 1").select(F.regexp_replace("beach", " ", "_").alias("beach_key"))
    .write.mode("overwrite").text(f"{LAKE}/mr/nc_input"))
print("NON-COMPLIANT (Spark):", cur.agg(F.sum("nc")).first()[0])
spark.stop()
