from datetime import date

import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT dayofweek(DATE '2026-12-20'), isodow(DATE '2026-12-20')")
spark("SELECT dayofweek(DATE '2026-12-20'), weekday(DATE '2026-12-20')")
polars(lambda: pl.select(pl.lit(date(2026, 12, 20)).dt.weekday()))
