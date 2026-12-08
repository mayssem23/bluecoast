from pyspark.sql import SparkSession
spark = SparkSession.builder.appName("check").getOrCreate()
L = "hdfs://namenode:9000/bluecoast"
spark.read.parquet(L + "/gold/quality").show(truncate=False)
spark.read.parquet(L + "/gold/reject_reasons").show()
spark.read.parquet(L + "/gold/classes").groupBy("class").count().show()
spark.stop()
