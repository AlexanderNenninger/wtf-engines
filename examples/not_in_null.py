import polars as pl
from wtf import duckdb, polars, spark

query = "SELECT x FROM (VALUES (1), (2)) t(x) WHERE x NOT IN (1, NULL)"
duckdb(query)
spark(query)
polars(lambda: pl.DataFrame({"x": [1, 2]}).filter(~pl.col("x").is_in([1, None])))
