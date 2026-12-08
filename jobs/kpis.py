"""Q9 (KPIs, DataFrame + SQL, hand check), Q10 (plan, cache, partitions, CSV vs Parquet), Q19."""
import os, time
from pyspark.sql import SparkSession, functions as F
LAKE = os.environ.get("LAKE", "hdfs://namenode:9000/bluecoast")
spark = (SparkSession.builder.appName("bluecoast-kpis").config("spark.sql.shuffle.partitions", "8")
         .config("spark.hadoop.dfs.replication", "2").getOrCreate())
cur = spark.read.parquet(f"{LAKE}/curated/samples")                      # transformation (lazy)
cur.createOrReplaceTempView("samples")

# ---- Q9: KPIs from sums and counts
df_kpi = (cur.groupBy("governorate")                                     # transformation
          .agg(F.count("*").alias("n"), F.sum("nc").alias("n_nc"),
               (F.sum("nc") / F.count("*")).alias("share_nc"),
               F.percentile_approx("ecoli", 0.9).alias("p90_ecoli")).orderBy("governorate"))
sql_kpi = spark.sql("""SELECT governorate, COUNT(*) n, SUM(nc) n_nc, SUM(nc)/COUNT(*) share_nc,
                       percentile_approx(ecoli, 0.9) p90_ecoli FROM samples GROUP BY governorate ORDER BY governorate""")
df_kpi.show(20, False)                                                   # ACTION
sql_kpi.show(20, False)
print("DataFrame == SQL:", df_kpi.collect() == sql_kpi.collect())

# hand check on 10 rows of one beach
b = cur.select("beach").orderBy("beach").first()[0]
ten = cur.filter(F.col("beach") == b).orderBy("sample_id").limit(10)
rows = ten.select("sample_id", "ecoli", "entero", "nc").collect()
for r in rows: print(r)
ec = sorted(r["ecoli"] for r in rows)
print(f"HAND: beach={b} n=10 n_nc={sum(r['nc'] for r in rows)} share={sum(r['nc'] for r in rows)/10:.2f} "
      f"sorted_ecoli={ec} (P90 ~ 9th value = {ec[8]})")
ten.agg(F.count("*"), F.sum("nc"), F.percentile_approx("ecoli", 0.9)).show()

# ---- Q10: plan, stages, partitions, cache
print("== explain =="); df_kpi.explain()                                 # look for Exchange hashpartitioning
print("input partitions:", cur.rdd.getNumPartitions(),
      "| shuffle partitions:", spark.conf.get("spark.sql.shuffle.partitions"))
def timed(label, fn):
    t = time.time(); fn(); print(f"{label}: {time.time()-t:.2f}s")
q = lambda: cur.groupBy("beach").agg(F.percentile_approx("ecoli", 0.9), F.sum("nc")).count()
timed("no cache run 1", q); timed("no cache run 2", q)
cur.cache(); cur.count()
timed("cache    run 1", q); timed("cache    run 2", q)
raw = spark.read.csv(f"{LAKE}/raw/bluecoast_samples.csv", header=True)
timed("count CSV    ", lambda: raw.count()); timed("count Parquet", lambda: cur.count())
timed("sum 2 cols CSV    ", lambda: raw.agg(F.sum(F.col("ecoli").cast("double"))).collect())
timed("sum 2 cols Parquet", lambda: cur.agg(F.sum("ecoli")).collect())

# ---- Q19
spark.sql("""SELECT beach, season, COUNT(*) n, SUM(nc)/COUNT(*) share_nc,
             percentile_approx(ecoli,0.9) p90_ecoli, percentile_approx(entero,0.9) p90_entero
             FROM samples GROUP BY beach, season ORDER BY beach, season""").show(24, False)
spark.stop()
