from datetime import datetime

import polars as pl
from wtf import duckdb, polars

party = "TIMESTAMP '2026-12-31 23:59:59.5'"
duckdb(f"SELECT {party}::TIMESTAMP_S")
duckdb(f"SELECT date_trunc('second', {party})")
duckdb(f"SELECT year({party}), year({party}::TIMESTAMP_S)")

df = pl.DataFrame({"t": [datetime(2026, 12, 31, 23, 59, 59, 999_500)]})
polars(lambda: df.select(pl.col("t").cast(pl.Datetime("ms"))))
