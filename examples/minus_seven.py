import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT -7 // 2, -7 % 2")
spark("SELECT -7 div 2, -7 % 2")
x = pl.DataFrame({"x": [-7]})
polars(lambda: x.select(pl.col("x") // 2, mod=pl.col("x") % 2))
duckdb("SELECT -7.5::DOUBLE % 2, fmod(-7.5, 2)")
