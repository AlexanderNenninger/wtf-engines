import ibis

t = ibis.memtable({"x": [1]})
expr = t.select(same=ibis.now() == ibis.now())
print("DuckDB ", ibis.duckdb.connect().to_pyarrow(expr).to_pylist())
print("Polars ", ibis.polars.connect().to_pyarrow(expr).to_pylist())
