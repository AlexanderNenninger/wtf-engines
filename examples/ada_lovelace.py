import polars as pl
from wtf import duckdb, polars, spark

ada = "named_struct('first', 'Ada', 'last', 'Lovelace')"
grace = "named_struct('last', 'Hopper', 'first', 'Grace')"
spark(f"SELECT CAST({ada} AS STRUCT<last: STRING, first: STRING>).first")
spark(f"SELECT p.first FROM (SELECT {ada} AS p UNION ALL SELECT {grace}) ORDER BY 1")

ada, grace = "{'first': 'Ada', 'last': 'Lovelace'}", "{'last': 'Hopper', 'first': 'Grace'}"
duckdb(f"SELECT CAST({ada} AS STRUCT(last VARCHAR, first VARCHAR)).first")
duckdb(f"SELECT p.first FROM (SELECT {ada} AS p UNION ALL SELECT {grace}) ORDER BY 1")

name = pl.DataFrame({"p": [{"first": "Ada", "last": "Lovelace"}]})
polars(lambda: name.select(pl.col("p").cast(pl.Struct({"last": pl.String, "first": pl.String}))))
