import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT max(x) FROM (VALUES (1::DOUBLE), ('nan')) t(x)")
spark("SELECT max(x) FROM VALUES (1D), (double('nan')) t(x)")

x = pl.col("x")
df = pl.DataFrame({"x": [1.0, float("nan")]})
polars(lambda: df.select(x.max(), last=x.sort().last()))
