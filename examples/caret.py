import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT 2 ^ 3, -2 ^ 2")
spark("SELECT 2 ^ 3, -2 ^ 2")
polars(lambda: pl.select(pl.lit(2) ^ pl.lit(3), minus=pl.lit(-2) ^ pl.lit(2)))
