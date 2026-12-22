import polars as pl
from wtf import polars

def digits_plus(n):
    x = pl.col("x")
    return pl.when(x == "1").then(x.cast(pl.Int64) + n)

df = pl.LazyFrame({"x": ["1", "a"]})
polars(lambda: df.select(a=digits_plus(1)))
polars(lambda: df.select(b=digits_plus(2)))
polars(lambda: df.select(a=digits_plus(1), b=digits_plus(2)))
