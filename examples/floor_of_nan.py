import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT floor('nan'::DOUBLE)")
polars(lambda: pl.select(pl.lit(float("nan")).floor()))
spark("SELECT floor(double('nan')), ceil(double('nan'))")
spark("SELECT cast(double('nan') AS BIGINT)")
spark("SELECT floor(double('inf'))")
