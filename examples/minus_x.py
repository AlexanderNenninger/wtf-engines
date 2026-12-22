from wtf import duckdb, spark

x = "CAST('12345678901234567890123456789012345678' AS DECIMAL(38, 0))"
spark(f"SELECT -{x}")
spark(f"SELECT 0 - {x}")
duckdb(f"SELECT -{x}")
