import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT median(x) FROM (VALUES (1.5), (1.6)) t(x)")
spark("SELECT median(x) FROM VALUES (1.5), (1.6) t(x)")
polars(lambda: pl.DataFrame({"x": ["1.5", "1.6"]}).select(pl.col("x").cast(pl.Decimal(2, 1)).median()))

big = "(VALUES (900719925474099301::DECIMAL(18, 0)), (900719925474099303::DECIMAL(18, 0))) t(x)"
duckdb(f"SELECT min(x), median(x), max(x) FROM {big}")
