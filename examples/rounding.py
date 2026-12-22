import polars as pl
from wtf import answer, duckdb, polars, spark

x = pl.lit
duckdb("SELECT round(2.675::DOUBLE, 2), round(1.005::DOUBLE, 2), round(2.5::DOUBLE)")
spark("SELECT round(2.675D, 2), round(1.005D, 2), round(2.5D)")
polars(lambda: pl.select(a=x(2.675).round(2), b=x(1.005).round(2), c=x(2.5).round()))
answer("Python", lambda: [(round(2.675, 2), round(1.005, 2), round(2.5))])

duckdb("SELECT 2.5::INT, 2.5::DOUBLE::INT")
