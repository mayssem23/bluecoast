"""Q8 - ELT: raw CSV + dimension -> clean/ and rejects/ (first matching rule wins), reconcile.
Spark 4 runs in ANSI mode: a plain cast() raises an error on 'N/A', so we use try_cast / try_to_timestamp."""
import os, datetime
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StructType, StructField, StringType

LAKE = os.environ.get("LAKE", "hdfs://namenode:9000/bluecoast")
spark = (SparkSession.builder.appName("bluecoast-elt")
         .config("spark.sql.shuffle.partitions", "8")        # small data: 8 instead of 200
         .config("spark.hadoop.dfs.replication", "2")        # 2 DataNodes (Lab 5)
         .getOrCreate())

# explicit schema: every fact column is text, so that dirty values reach the validation rules
RAW = StructType([StructField(c, StringType()) for c in
                  ["sample_id", "sample_date", "sampling_point", "laboratory", "ecoli", "entero"]])
DIM = StructType([StructField(c, StringType()) for c in
                  ["sampling_point", "beach", "municipality", "governorate"]])

raw = spark.read.csv(f"{LAKE}/raw/bluecoast_samples.csv", header=True, schema=RAW)       # transformation
dim = spark.read.csv(f"{LAKE}/dim/dim_sampling_point.csv", header=True, schema=DIM)

chk = (raw.join(F.broadcast(dim), "sampling_point", "left")                              # unknown key -> null beach
          .withColumn("d", F.expr("cast(try_to_timestamp(sample_date, 'yyyy-MM-dd') as date)"))
          .withColumn("ec", F.expr("try_cast(ecoli as double)"))
          .withColumn("en", F.expr("try_cast(entero as double)"))
          .withColumn("reason",
              F.when(F.col("ecoli").isNull() | F.col("entero").isNull(), "missing_value")
               .when(F.col("d").isNull(), "invalid_date")
               .when(F.col("ec").isNull() | F.col("en").isNull(), "non_numeric")
               .when((F.col("ec") < 0) | (F.col("en") < 0), "negative_value")
               .when(F.col("beach").isNull(), "unknown_key")))
chk.cache()

clean = (chk.filter("reason IS NULL")
            .select("sample_id", F.col("d").alias("sample_date"), "sampling_point", "laboratory",
                    "beach", "municipality", "governorate",
                    F.col("ec").alias("ecoli"), F.col("en").alias("entero")))
rejects = chk.filter("reason IS NOT NULL").select(*RAW.fieldNames(), "reason")

n_raw = raw.count()                                                                      # action
n_ok, n_rej = clean.count(), rejects.count()
assert n_raw == n_ok + n_rej, f"the counts do not reconcile: {n_raw} != {n_ok} + {n_rej}"

# clean is partitioned by governorate: the security rule (one health office = one governorate) reads one folder
clean.write.mode("overwrite").partitionBy("governorate").parquet(f"{LAKE}/clean/samples")
rejects.write.mode("overwrite").parquet(f"{LAKE}/rejects/samples")

# gold tables of the governance page
(rejects.groupBy("reason").agg(F.count("*").alias("n")).coalesce(1)
        .write.mode("overwrite").parquet(f"{LAKE}/gold/reject_reasons"))
(spark.createDataFrame([(n_raw, n_ok, n_rej, datetime.datetime.now().isoformat(timespec="seconds"))],
                       ["staged", "loaded", "rejected", "last_run"]).coalesce(1)
      .write.mode("overwrite").parquet(f"{LAKE}/gold/quality"))
print("STAGED LOADED REJECTED:", n_raw, n_ok, n_rej)
spark.stop()
