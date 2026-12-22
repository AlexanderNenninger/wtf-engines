import polars as pl
from wtf import duckdb, polars, spark

for x in (1e-100, 1e-200):
    duckdb(f"SELECT corr(x, x) FROM (VALUES ({x}), (-{x})) t(x)")
    spark(f"SELECT corr(x, x) FROM VALUES ({x}D), (-{x}D) t(x)")
    polars(lambda: pl.DataFrame({"x": [x, -x]}).select(pl.corr("x", "x")))
