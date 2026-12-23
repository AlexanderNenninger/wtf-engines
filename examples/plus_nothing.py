from wtf import duckdb, spark

t = "(VALUES (1), (2), (3)) t(x)"
for run in (duckdb, spark):
    run(f"SELECT -x AS x FROM {t} ORDER BY x")
    run(f"SELECT -x AS x FROM {t} ORDER BY x + 0")

duckdb(f"SELECT x % 2 AS x, count(*) FROM {t} GROUP BY x ORDER BY x")
