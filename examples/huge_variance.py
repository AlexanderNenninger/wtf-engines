import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT var_pop(x) FROM (VALUES (1e308), (1e308)) t(x)")
spark("SELECT var_pop(x) FROM VALUES (1e308D), (1e308D) t(x)")
polars(lambda: pl.DataFrame({"x": [1e308, 1e308]}).select(pl.col("x").var(ddof=0)))
