from datetime import date

import polars as pl
from wtf import duckdb, polars, spark

query = """
    SELECT DATE '2026-12-01' = '2026-12-1',
           DATE '2026-12-01' = '2026-12-01',
           '2026-12-1' = '2026-12-01'
"""
duckdb(query)
spark(query)
polars(lambda: pl.LazyFrame({"d": [date(2026, 12, 1)]}).select(pl.col("d") == "2026-12-01"))
