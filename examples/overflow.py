import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT 127::TINYINT + 1::TINYINT")
spark("SELECT 127Y + 1Y")
polars(lambda: pl.DataFrame({"x": [127]}, {"x": pl.Int8}).select(pl.col("x") + 1))

rows = "(VALUES (9223372036854775807), (1)) t(x)"
duckdb(f"SELECT sum(x) FROM {rows}")
spark(f"SELECT sum(x) FROM {rows}")
polars(lambda: pl.DataFrame({"x": [2**63 - 1, 1]}).sum())
