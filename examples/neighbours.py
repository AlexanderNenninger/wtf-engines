import polars as pl
from wtf import duckdb, polars

add_k = pl.field("l").list.eval(pl.element() + pl.field("k"))
query = pl.col("s").struct.with_fields(l=add_k).struct.field("l")

df = pl.DataFrame({"s": [{"l": [1, 2], "k": 10}, {"l": [], "k": 20}]})
polars(lambda: df.select(query))
duckdb("SELECT list_transform(s.l, lambda x: x + s.k) FROM df", df=df)

df3 = pl.DataFrame({"s": [{"l": [1, 2], "k": 10}, {"l": [3], "k": 20}]})
polars(lambda: df3.select(query))
polars(lambda: df3.lazy().select(query).collect(engine="streaming"))
