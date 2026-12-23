import polars as pl
from wtf import duckdb, polars, spark

for day in ("20/07/69", "01/01/70"):
    print(day)
    duckdb(f"SELECT strptime('{day}', '%d/%m/%y')::DATE")
    spark(f"SELECT to_date('{day}', 'dd/MM/yy')")
    polars(lambda: pl.select(pl.lit(day).str.to_date("%d/%m/%y")))
