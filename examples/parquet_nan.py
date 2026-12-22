import tempfile

import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
from wtf import duckdb, polars, spark

file = tempfile.mkdtemp() + "/x.parquet"
pq.write_table(pa.table({"x": [0.5, float("nan")]}), file)

duckdb(f"SELECT count(*) FROM '{file}' WHERE x > 100")
spark(f"SELECT count(*) FROM parquet.`{file}` WHERE x > 100")
polars(lambda: pl.scan_parquet(file).filter(pl.col("x") > 100).select(pl.len()))
duckdb(f"CREATE TABLE t AS FROM '{file}'; SELECT count(*) FROM t WHERE x > 100")
duckdb(f"SELECT count(*) FROM read_parquet('{file}', can_have_nan = true) WHERE x > 100")
