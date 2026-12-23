import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT string_split('4.3.0', '.')")
spark("SELECT split('4.3.0', '.')")
polars(lambda: pl.select(pl.lit("4.3.0").str.split(".")))

print("Is ٣ a digit? Is 'yes', newline, just 'yes'?")
duckdb(r"SELECT regexp_matches('٣', '^\d$'), regexp_matches(E'yes\n', '^yes$')")
spark(r"SELECT '٣' RLIKE r'^\d$', 'yes\n' RLIKE '^yes$'")
s = pl.DataFrame({"digit": ["٣"], "yes": ["yes\n"]})
polars(lambda: s.select(pl.col("digit").str.contains(r"^\d$"), pl.col("yes").str.contains("^yes$")))
