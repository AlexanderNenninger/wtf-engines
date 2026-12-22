import polars as pl
from wtf import duckdb, polars, spark

query = "SELECT sum(x), max(x), array_agg(x) FROM (VALUES (1)) t(x) WHERE x > 1"
duckdb(query)
spark(query)

x = pl.col("x")
nothing = pl.DataFrame({"x": [1]}).filter(x > 1)
polars(lambda: nothing.select(x.sum(), max=x.max(), list=x.implode()))
