import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT ['a', 'b', 'c'][1], ['a', 'b', 'c'][0], ['a', 'b', 'c'][-1]")
spark("SELECT array('a', 'b', 'c')[1], element_at(array('a', 'b', 'c'), 1)")
spark("SELECT array('a', 'b', 'c')[-1]")
abc = pl.DataFrame({"x": [["a", "b", "c"]]})
polars(lambda: abc.select(pl.col("x").list.get(1), last=pl.col("x").list.get(-1)))
