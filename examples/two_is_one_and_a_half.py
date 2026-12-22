import polars as pl
from wtf import duckdb, polars, spark

two, less = "CAST(2 AS DECIMAL(38, 0))", "CAST(1.5 AS DECIMAL(38, 10))"
spark(f"SELECT {two} = {less}, {two} > {less}")
duckdb(f"SELECT {two} = {less}, {two} > {less}")

df = pl.select(two=pl.lit(2).cast(pl.Decimal(38, 0)), less=pl.lit("1.5").cast(pl.Decimal(38, 10)))
polars(lambda: df.select(eq=pl.col("two") == pl.col("less"), gt=pl.col("two") > pl.col("less")))
