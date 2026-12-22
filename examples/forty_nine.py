import polars as pl
from wtf import polars

x = pl.col("x")
df = pl.DataFrame({"x": [49.0, 98.0]})
polars(lambda: df.select(x / 49, floor=x // 49, mod=x % 49))
polars(lambda: df.head(1).select(x / 49, floor=x // 49, mod=x % 49))
