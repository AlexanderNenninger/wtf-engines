import polars as pl
from wtf import answer, duckdb, polars, spark

nan = float("nan")
answer("Python", lambda: [(nan == nan, nan > 1)])
duckdb("SELECT 'nan'::DOUBLE = 'nan'::DOUBLE, 'nan'::DOUBLE > 1")
spark("SELECT double('nan') = double('nan'), double('nan') > 1")
polars(lambda: pl.select(eq=pl.lit(nan) == nan, gt=pl.lit(nan) > 1))
