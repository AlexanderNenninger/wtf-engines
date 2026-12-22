import pyarrow as pa
from wtf import duckdb, spark

three = pa.table({"x": [1, 2, 3]})
table = pa.concat_tables([three, three.slice(0, 0), three])
print("Arrow  ", table.num_rows)
duckdb("SELECT count(*) FROM t", t=table)
spark("SELECT count(*) FROM t", t=table)
spark("SELECT count(*) FROM t", t=table.combine_chunks())
