import os
import subprocess
import sys

query = """
import polars as pl
df = pl.LazyFrame({"x": [0.1] * 1000})
print(df.select(pl.corr("x", "x")).collect().item())
"""
for threads in ("1", "2", "3", "4"):
    env = os.environ | {"POLARS_MAX_THREADS": threads}
    result = subprocess.check_output([sys.executable, "-c", query], env=env, text=True)
    print(threads, "threads:", result.strip())
