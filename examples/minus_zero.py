from wtf import duckdb, spark

duckdb("SELECT -0.0, -(0.0::DOUBLE)")
spark("SELECT -0.0, -0.0D")

duckdb("SELECT min(x), max(x) FROM (VALUES (0::DOUBLE), (-(0::DOUBLE))) t(x)")
duckdb("SELECT min(x), max(x) FROM (VALUES (-(0::DOUBLE)), (0::DOUBLE)) t(x)")
