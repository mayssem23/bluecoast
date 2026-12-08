# RUN.md - Member 1 (pipeline): commands in order

Project folder = your Lab 4 folder content (`docker-compose.yml`, `hadoop.env`) + this repo.
`./data` is shared with the namenode as `/data` (as in Chapter 9). Define a shortcut:

    # Linux/macOS/Git-Bash (PowerShell: write the command in one line)
    C="docker compose -f docker-compose.yml -f docker-compose.dashboard.yml"

## 0. Pull images at home (once)
    docker pull quay.io/jupyter/pyspark-notebook
    docker pull python:3.11-slim

## 1. Start the cluster (Q4)
    $C up -d          # wait ~2 min
    $C ps             # namenode, datanode1, datanode2, resourcemanager, nodemanager, spark-master, spark-worker1, spark-worker2
    # http://localhost:9870 -> 2 live DataNodes      http://localhost:8080 -> 2 workers ALIVE
    # test names + ports from inside a container (Q4):
    docker exec spark-master bash -c "getent hosts namenode; curl -s -o /dev/null -w '%{http_code}\n' http://namenode:9870"
    docker ps --format "table {{.Names}}\t{{.Ports}}"     # only 9870, 8088, 8080 (and 8501 later) are published

## 2. Generate the data INSIDE a container (Q5)
    $C --profile jobs run --rm jobs python jobs/generate.py
    python3 scripts/local_check.py          # optional: independent expected counts (docs/expected_counts.json)
    ls -lh data/                            # file size for the report

Expected with seed 42: 1,000,000 rows, 5,052 dirty (docs/expected_counts.json), loaded 994,948.

## 3. Upload to HDFS with replication 2 (Q6)
    docker exec namenode bash -c "hdfs dfs -mkdir -p /bluecoast/raw /bluecoast/dim && \
      hdfs dfs -D dfs.replication=2 -put -f /data/bluecoast_samples.csv /bluecoast/raw/ && \
      hdfs dfs -D dfs.replication=2 -put -f /data/dim_sampling_point.csv /bluecoast/dim/"
    docker exec namenode hdfs fsck /bluecoast/raw/bluecoast_samples.csv -files -blocks
    docker exec namenode hdfs dfs -ls -R /bluecoast
Q6 calculation: file ~46 MB -> ceil(46/128) = 1 block; storage with replication 2 = 2 x 46 MB = ~92 MB; compare with fsck.

## 4. Spark jobs (Q8, Q9, Q10, Q19)
    S="$C --profile jobs run --rm jobs spark-submit --master spark://spark-master:7077 --conf spark.hadoop.dfs.replication=2"
    $S jobs/elt.py     # prints STAGED LOADED REJECTED: 1000000 994948 5052 (assert = reconciliation)
    $S jobs/gold.py    # curated + 8 gold tables + /bluecoast/mr/nc_input ; prints NON-COMPLIANT (Spark): 125418
    $S jobs/kpis.py    # KPIs DataFrame+SQL, hand check, explain, partitions, cache and CSV/Parquet timings, Q19
    docker exec namenode hdfs fsck /bluecoast/gold -files -blocks | grep -i "under-replicated"   # must be 0
    docker exec namenode hdfs dfs -du -h /bluecoast          # sizes of the lake zones (CSV vs Parquet, Q10)

## 5. MapReduce cross-check (Q11)
    docker exec namenode bash -c "hdfs dfs -rm -r -f /bluecoast/mr/nc_counts; \
      hadoop jar /opt/hadoop-3.2.1/share/hadoop/mapreduce/hadoop-mapreduce-examples-3.2.1.jar \
      wordcount /bluecoast/mr/nc_input /bluecoast/mr/nc_counts"
    docker exec namenode bash -c "hdfs dfs -cat /bluecoast/mr/nc_counts/part-r-00000" | awk -F'\t' '{s+=$2} END{print s}'
    # must equal 125418 (counter "Map input records" too). Fallback if YARN fails:
    docker exec namenode hdfs dfs -cat '/bluecoast/mr/nc_input/part-*' | python3 mapreduce/mapper.py | sort | python3 mapreduce/reducer.py

## 6. Hand-off 1 and 2 to Member 2: the gold tables
    docker exec namenode bash -c "rm -rf /data/lake/gold && mkdir -p /data/lake && hdfs dfs -get /bluecoast/gold /data/lake/gold"
    # -> ./data/lake/gold/<table>/part-*.parquet  : push to Git/Drive (small). A sample from my local run is already there.

## 7. Failure test (Q7)
    # before: http://localhost:9870 (2 live, 0 under-replicated)     docker exec namenode hdfs dfsadmin -report | grep -E "Live|Under"
    docker stop datanode2
    # during: wait ~1 min (heartbeat), reload NameNode page + dashboard (Member 2), then
    docker exec namenode hdfs fsck /bluecoast -files -blocks | grep -iE "under-replicated|Status"
    $S jobs/kpis.py     # Spark still reads: counts identical
    docker start datanode2   # wait, re-run dfsadmin -report: under-replicated returns to 0
    # persistence: row counts = run kpis.py / count rows before and after
    $C down      && $C up -d   # data kept (named volumes) -> counts identical
    $C down -v   && $C up -d   # volumes deleted -> HDFS is empty: redo steps 3-5 (this is why the README exists)

## Troubleshooting
- Job cannot write to HDFS: `docker exec namenode hdfs dfsadmin -safemode get`; always keep `dfs.replication=2`.
- FileAlreadyExistsException (MapReduce): `hdfs dfs -rm -r /bluecoast/mr/nc_counts`.
- Workers killed / slow (RAM): lower to one worker (remove spark-worker2) and say so in the report.
