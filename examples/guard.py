import polars as pl
from wtf import duckdb, polars, spark

t = "(VALUES ('a'), ('1')) t(x)"
for run in (spark, duckdb):
    run(f"SELECT x FROM {t} WHERE x <> 'a' AND CAST(x AS INT) = 1")
    run(f"SELECT x FROM {t} WHERE CAST(x AS INT) = 1 AND x <> 'a'")

df = pl.DataFrame({"x": ["a", "1"]})
both = (pl.col("x") != "a") & (pl.col("x").cast(pl.Int64) == 1)
polars(lambda: df.filter(both))
polars(lambda: df.lazy().filter(both))
