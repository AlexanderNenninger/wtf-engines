import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT NULL = NULL, [NULL] = [NULL]")
spark("SELECT NULL = NULL, array(NULL) = array(NULL)")
df = pl.DataFrame({"x": [None], "box": [[None]]})
polars(lambda: df.select(pl.col("x") == pl.col("x"), pl.col("box") == pl.col("box")))

a = "(VALUES (1, NULL::INT)) a(x, y)"
b = "(VALUES (1, NULL::INT)) b(x, y)"
for run in (duckdb, spark):
    run(f"SELECT count(*) FROM {a} JOIN {b} ON a.x = b.x AND a.y = b.y")
    run(f"SELECT count(*) FROM {a} JOIN {b} ON (a.x, a.y) = (b.x, b.y)")
