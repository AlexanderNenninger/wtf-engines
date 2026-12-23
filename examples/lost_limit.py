from wtf import duckdb

setup = """
    CREATE TABLE a AS FROM (VALUES (1), (2), (3), (4), (5)) t(id);
    CREATE TABLE b AS FROM (VALUES (1, 10), (2, 20)) t(id, price);
"""
query = "SELECT a.id FROM a LEFT JOIN b ON a.id = b.id AND b.price < 10 LIMIT 2"
duckdb(setup + query)
duckdb(setup + "INSERT INTO b VALUES (6, 9);" + query)
duckdb(setup + query + " OFFSET 0")
