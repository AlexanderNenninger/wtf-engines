import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT 0.1::DOUBLE + 0.2::DOUBLE = 0.3::DOUBLE, 0.1 + 0.2 = 0.3")
spark("SELECT 0.1D + 0.2D = 0.3D, 0.1 + 0.2 = 0.3")
polars(lambda: pl.select(pl.lit(0.1) + 0.2 == 0.3))
