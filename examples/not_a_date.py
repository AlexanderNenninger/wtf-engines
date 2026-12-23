import polars as pl
from wtf import duckdb, polars, spark

spark("SELECT CAST('2026-12-20 is not a date' AS DATE)")
spark("SELECT CAST('2026-12-20 25:61' AS DATE), CAST('2026' AS DATE)")
spark("SELECT CAST('2026-12-20 25:61' AS TIMESTAMP)")
duckdb("SELECT CAST('2026-12-20 is not a date' AS DATE)")
polars(lambda: pl.select(pl.lit("2026-12-20 is not a date").str.to_date("%Y-%m-%d")))
