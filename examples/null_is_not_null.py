import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT NULL = NULL")
spark("SELECT NULL = NULL")
polars(lambda: pl.select(pl.lit(None) == pl.lit(None)))
