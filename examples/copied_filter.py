from wtf import duckdb, spark

t = "(VALUES (1L), (2L)) t(i)"
u = "(VALUES (1L), (9223372036854775807L)) u(k)"
spark(f"SELECT i FROM {t} JOIN {u} ON i = k")
spark(f"SELECT i FROM {t} JOIN {u} ON i = k WHERE i + i > 1")
duckdb(f"SELECT i FROM {t} JOIN {u} ON i = k WHERE i + i > 1".replace("L)", "::BIGINT)"))
