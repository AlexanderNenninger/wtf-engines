import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT max(x), 'nan'::DOUBLE > 'inf'::DOUBLE FROM (VALUES (1::DOUBLE), ('nan')) t(x)")
spark("SELECT max(x), double('nan') > double('inf') FROM VALUES (1D), (double('nan')) t(x)")

x = pl.col("x")
df = pl.DataFrame({"x": [1.0, float("nan")]})
polars(lambda: df.select(x.max(), bigger=pl.lit(float("nan")) > float("inf")))
polars(lambda: df.select(x.sort().last()))
