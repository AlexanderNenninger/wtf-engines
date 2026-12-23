import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT '10' < '9', '10' < 9")
spark("SELECT '10' < '9', '10' < 9")
ten = pl.LazyFrame({"x": ["10"]})
polars(lambda: ten.select(pl.col("x") < "9"))
polars(lambda: ten.select(pl.col("x") < 9))
