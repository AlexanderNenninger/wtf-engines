from wtf import duckdb, spark

setup = """
    CREATE TABLE orders AS FROM (VALUES (1), (2), (3)) t(id);
    CREATE TABLE refunds AS SELECT 2 AS order_id;
"""
duckdb(setup + "SELECT id FROM refunds")
duckdb(setup + "SELECT id FROM orders WHERE id IN (SELECT id FROM refunds)")
duckdb(setup + "DELETE FROM orders WHERE id IN (SELECT id FROM refunds); SELECT count(*) FROM orders")

orders, refunds = "VALUES (1), (2), (3) orders(id)", "VALUES (2) refunds(order_id)"
spark(f"SELECT id FROM {orders} WHERE id IN (SELECT id FROM {refunds})")
