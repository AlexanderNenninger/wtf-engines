import duckdb

table = duckdb.sql("SELECT 340282366920938463463374607431768211455::UHUGEINT AS x").to_arrow_table()
print(table.schema.field("x").type)
print(table["x"][0])
