import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT 1 / 0")
duckdb("SELECT 1 // 0")
duckdb("SELECT 1::DOUBLE % 0")
spark("SELECT 1 / 0")
spark("SELECT 1D / 0D")
one = pl.DataFrame({"x": [1]})
polars(lambda: one.select(pl.col("x") / 0, floor=pl.col("x") // 0))
