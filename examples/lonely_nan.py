import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT var_pop(x) FROM (VALUES ('nan'::DOUBLE)) t(x)")
duckdb("SELECT var_pop(x) FROM (VALUES ('nan'::DOUBLE), (1)) t(x)")
spark("SELECT var_pop(x) FROM VALUES (double('nan')) t(x)")
polars(lambda: pl.DataFrame({"x": [float("nan")]}).select(pl.col("x").var(ddof=0)))
