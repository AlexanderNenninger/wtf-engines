import ibis

t = ibis.memtable({"s": ["aXbXc", "héllo", None]})
expr = t.aggregate(
    replaced=t.s.replace("X", "-").min(),
    longest=t.s.length().max(),
    distinct=t.s.nunique(),
)
print("DuckDB ", ibis.duckdb.connect().to_pyarrow(expr).to_pylist())
print("Polars ", ibis.polars.connect().to_pyarrow(expr).to_pylist())
