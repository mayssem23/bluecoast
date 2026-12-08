# BlueCoast: bathing water quality (Lab 9, subject 4)

Hadoop (HDFS + YARN) + Spark cluster + Streamlit dashboard with two roles, all containers on one Docker network.

## Prerequisites
Docker with Compose v2, 8 GB free RAM (16 GB recommended), 25 GB disk, ports 9870, 8088, 8080, 8501 free.
Images pulled once at home: `docker pull quay.io/jupyter/pyspark-notebook` and `docker pull python:3.11-slim`.
Put your Lab 4 `hadoop.env` next to `docker-compose.yml` (already in this repo).

## Rebuild from a clean clone (Q16)
All commands are one line each (bash or PowerShell), run from the project folder.

1. Passwords (never commit `.env`): `cp .env.example .env`, then edit the 4 passwords.
2. Start the cluster, Spark and the dashboard (one command; the first run builds the image and needs internet):

       docker compose -f docker-compose.yml -f docker-compose.dashboard.yml up -d --build

   With 8 GB of RAM add `--scale spark-worker2=0` (one worker). Wait about 2 minutes. Keep the historyserver running.
3. Generate the data:

       docker compose -f docker-compose.yml -f docker-compose.dashboard.yml --profile jobs run --rm jobs python jobs/generate.py

4. Upload to HDFS: `docker exec namenode bash /scripts/upload.sh`
5. Spark jobs, in this order:

       docker compose -f docker-compose.yml -f docker-compose.dashboard.yml --profile jobs run --rm jobs spark-submit --master spark://spark-master:7077 --conf spark.hadoop.dfs.replication=2 jobs/elt.py
       docker compose -f docker-compose.yml -f docker-compose.dashboard.yml --profile jobs run --rm jobs spark-submit --master spark://spark-master:7077 --conf spark.hadoop.dfs.replication=2 jobs/gold.py
       docker compose -f docker-compose.yml -f docker-compose.dashboard.yml --profile jobs run --rm jobs spark-submit --master spark://spark-master:7077 --conf spark.hadoop.dfs.replication=2 jobs/kpis.py

6. MapReduce cross-check: `docker exec namenode bash /scripts/mapreduce.sh`
7. Reload http://localhost:8501.

To prove the rebuild: `docker compose -f docker-compose.yml -f docker-compose.dashboard.yml down -v`, then steps 2 to 6 (seed 42 gives the same data).

## URLs
| what | URL |
|---|---|
| Dashboard | http://localhost:8501 |
| NameNode | http://localhost:9870 (2 live DataNodes) |
| YARN | http://localhost:8088 |
| Spark master | http://localhost:8080 (2 workers ALIVE, 1 with the 8 GB option) |

## Test logins (passwords are in your .env)
| user | role | sees |
|---|---|---|
| analyst | analytics | all governorates, all beaches |
| tunis | analytics | only the beaches of the governorate of Tunis (health office rule) |
| public | analytics | classified beaches only; time curve and histogram withheld |
| manager | governance | analytics page + governance page (quality, cluster, cost, access log) |

The analytics page is organised by a side menu: Dashboard, Beach map, Beach explorer, Trends, P90 analysis, Data and lineage.
The manager also gets Governance. The beach map needs internet for its background tiles.

## Expected counts
Staged 1,000,000 = loaded 994,948 + rejected 5,052. Rejects: missing_value 1669, invalid_date 797,
non_numeric 890, negative_value 816, unknown_key 880. Non-compliant samples: 125,418 (Spark = MapReduce).
Dashboard as `analyst`: samples 994,948, non-compliant 12.6 %, closed-days 26,110, 9 poor of 47 classified beaches.
As `tunis`: 129,912 samples, 7.1 %. As `public`: 994,937 samples (the unclassified beach has 11).

## Run the dashboard without the cluster (development)
    pip install -r dashboard/requirements.txt
    cp .env.example .env
    LAKE=./data/lake streamlit run dashboard/app.py      # reads data/lake/gold/<table>/part-*.parquet
The governance page then shows "not reachable" for NameNode, Spark and MapReduce: that is expected without the cluster.

## Layout
`data/` generator output and lake export, `jobs/` Spark jobs, `mapreduce/` mapper and reducer,
`dashboard/` Dockerfile + Streamlit app (`lib/data.py` enforces the access rule), `docs/` report material.
