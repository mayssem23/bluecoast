# HANDOFF (Member 1 -> Member 2)
Lake: `hdfs://namenode:9000/bluecoast` ; dashboard reads `LAKE=http://namenode:9870/webhdfs/v1/bluecoast` (WebHDFS)
or local `LAKE=./data/lake` (folder `gold/<table>/part-*.parquet`, same layout as the course: `pd.read_parquet(f"{LAKE}/gold/{name}")`).
Zones: raw, dim, clean (by governorate), curated (by year), rejects, gold, mr.
Seed 42: 1,000,000 rows, 5,052 dirty, loaded 994,948, non-compliant 125,418.

KPI contract: tables hold SUMS AND COUNTS (n, n_nc); divide in the dashboard AFTER the filters.
P90 columns are NOT additive: show them per beach (or per beach x season) only, never sum/average them across beaches.
Every table has `governorate` (row rule of the health office). Public view = `classes` where class != 'not classified'.

| table | columns | use |
|---|---|---|
| fortnight_gov | fortnight, governorate, n, n_nc, n_nc_ecoli, n_nc_entero | curve, KPI cards |
| hist | governorate, parameter, bin_low, bin_high, n | histogram (ecoli bins 100, entero bins 50) |
| classes | beach, municipality, governorate, n, n_nc, p90_ecoli, p95_ecoli, p90_entero, p95_entero, class | pie of classes, P90 bars, public view |
| beach_season | beach, municipality, governorate, season, year, n, n_nc, share_nc, p90_ecoli, p90_entero | bars by hierarchy, Q19 |
| heat | beach, governorate, year, month, n, n_nc | heat map beach x month |
| closures | beach, governorate, year, closed_days | KPI beach closed-days (rule: sample > 2 x threshold) |
| reject_reasons | reason, n | governance bars |
| quality | staged, loaded, rejected, last_run | governance KPIs + reconciliation |
MapReduce: `/bluecoast/mr/nc_counts/part-r-00000` (beach_key<TAB>count); compare its total with sum(fortnight_gov.n_nc).
Status: [x] sample gold in data/lake/gold (from a full local run, same schema)  [ ] real gold from the cluster  [ ] MR result
