from wtf import duckdb, spark

names = "0, 'zero of ' || id, 1, 'one of ' || id, 2, 'two of ' || id"
roll = "CAST(floor(rand(42) * 3) AS INT)"  # 0, 1 or 2
t = "range(0, 3000, 1, 1)"  # one partition, so that the seed gives the same numbers
spark(f"SELECT min(roll), max(roll), count(roll) FROM (SELECT {roll} AS roll FROM {t})")
spark(f"SELECT count(*), count(side) FROM (SELECT map({names})[{roll}] AS side FROM {t})")
duckdb("""
    SELECT count(*), count(side) FROM (
        SELECT MAP {0: 'zero of ' || id, 1: 'one of ' || id, 2: 'two of ' || id}
            [floor(random() * 3)::INT] AS side
        FROM range(3000) t(id))
""")
