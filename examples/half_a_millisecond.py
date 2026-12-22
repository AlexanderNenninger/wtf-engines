import polars as pl
from wtf import duckdb, polars

df = pl.DataFrame({"ms": [1500], "us": [1_500_500]}).select(
    pl.col("ms").cast(pl.Datetime("ms")),  # 1.5 s after the epoch
    pl.col("us").cast(pl.Datetime("us")),  # 1.5005 s
)
polars(lambda: df.select(eq=pl.col("ms") == pl.col("us"), lt=pl.col("ms") < pl.col("us")))
duckdb("SELECT ms = us, ms < us FROM df", df=df)
