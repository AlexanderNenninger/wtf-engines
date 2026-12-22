from datetime import date

import polars as pl
from wtf import duckdb, polars, spark

spark("SELECT CAST(date_add(DATE '2024-01-01', 2147483647) AS STRING)")
duckdb("SELECT DATE '2024-01-01' + 2147483647")

df = pl.DataFrame({"d": [date(2024, 1, 1)]})
polars(lambda: df.select((pl.col("d") + pl.duration(days=200_000_000)).dt.year()))
duckdb("SELECT year(DATE '2024-01-01' + 200_000_000)")
