import polars as pl
from wtf import duckdb, polars, spark

query = "SELECT upper('straße'), length(upper('straße')), reverse('👩‍👩‍👧')"
duckdb(query)
spark(query)
s = pl.lit("straße").str.to_uppercase()
polars(lambda: pl.select(s, n=s.str.len_chars(), r=pl.lit("👩‍👩‍👧").str.reverse()))
