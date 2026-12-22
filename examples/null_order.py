import polars as pl
from wtf import duckdb, polars, spark

for order in ("ASC", "DESC"):
    print(order)
    duckdb(f"SELECT x FROM (VALUES (1), (NULL), (2)) t(x) ORDER BY x {order}")
    spark(f"SELECT x FROM (VALUES (1), (NULL), (2)) t(x) ORDER BY x {order}")
    polars(lambda: pl.DataFrame({"x": [1, None, 2]}).sort("x", descending=order == "DESC"))
