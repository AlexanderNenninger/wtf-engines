from wtf import duckdb

setup = """
    CREATE TABLE a AS FROM (VALUES (1, 0), (2, 5)) t(k, x);
    CREATE TABLE b (k INTEGER);
"""
query = "SELECT count(*) FROM a JOIN b USING (k) WHERE 10 // x > 1"
duckdb(setup + query)
duckdb(setup + "INSERT INTO b VALUES (2);" + query)
