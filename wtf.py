"""Ask DuckDB, Polars, Spark or Ibis one question and print one labelled answer.

    duckdb("SELECT 1 / 0")            DuckDB  inf
    spark("SELECT 1 / 0")             Spark   raises [DIVIDE_BY_ZERO] Division by zero
    polars(lambda: df.select(...))    Polars  ...

Every engine runs with its default settings, apart from the few Spark options
in `session()` that keep it small, quiet and in UTC.
"""

import atexit
import datetime
import decimal
import functools
import logging
import os
import pathlib
import re
import sys
import time
import warnings

WIDTH = 8  # of the label column
LIMIT = 120  # characters of an error message


def text(value):
    """A value as SQL people write it: NULL, true, [1, NULL]."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(map(text, value)) + "]"
    if isinstance(value, (decimal.Decimal, datetime.date, datetime.time)):
        return str(value)
    if isinstance(value, str):
        return f"'{value}'"
    return repr(value)


def message(error):
    """The first sentence of an error message."""
    line = str(error).strip().splitlines()[0]
    # Spark's Java exceptions arrive wrapped; the innermost cause is the point.
    causes = re.findall(r"(java\.lang\.\w+: .*)", str(error))
    if causes and not line.startswith("["):
        line = causes[0]
    # DuckDB names the kind of error itself, "Conversion Error: ...".
    if not re.match(r"\[|java\.|[\w ]+Error: ", line):
        line = f"{type(error).__name__}: {line}"
    line = re.split(r"\. (?=[A-Z])", line)[0].rstrip(". ")
    return line if len(line) <= LIMIT else line[: LIMIT - 1] + "…"


def answer(label, ask):
    """Run `ask`, which returns rows, and print them behind `label`.

    Columns are separated by |. The rows of a single column share a line.
    """
    sys.stdout.flush()
    try:
        rows = ask()
    except BaseException as error:  # Polars panics are not Exceptions
        if isinstance(error, (KeyboardInterrupt, SystemExit)):
            raise
        rows = None
        lines = ["raises " + message(error)]
    if rows is not None:
        lines = [" | ".join(map(text, row)) for row in rows] or ["(no rows)"]
        if rows and len(rows[0]) == 1:
            lines = [", ".join(lines)]
    for line in lines:
        print(f"{label:<{WIDTH}}{line}")
        label = ""


def duckdb(sql, label="DuckDB", **tables):
    """Run SQL on a fresh in-memory DuckDB; `tables` are Arrow or Polars tables."""
    import duckdb as module

    def ask():
        with module.connect() as connection:
            connection.execute("SET TimeZone = 'UTC'")
            for name, table in tables.items():
                connection.register(name, table)
            return connection.execute(sql).fetchall()

    answer(label, ask)


def polars(query, label="Polars"):
    """Print a Polars frame, or a value; `query` is a function so that it may raise."""
    import polars as module

    def ask():
        result = query()
        if isinstance(result, module.LazyFrame):
            result = result.collect()
        return result.rows() if isinstance(result, module.DataFrame) else [(result,)]

    answer(label, ask)


@functools.cache
def session():
    """One small local Spark, shared by every example in the process."""
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    os.environ["TZ"] = "UTC"  # collect() converts timestamps to the local zone
    time.tzset()
    warnings.filterwarnings("ignore", "PySpark does not yet fully support pandas")
    logging.getLogger("SQLQueryContextLogger").disabled = True
    from pyspark.sql import SparkSession

    log4j = pathlib.Path(__file__).with_name("log4j2.properties").as_uri()
    spark = (
        SparkSession.builder.master("local[1]")
        .appName("wtf-engines")
        .config("spark.driver.memory", "1g")
        .config("spark.driver.extraJavaOptions", f"-Dlog4j2.configurationFile={log4j}")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.shuffle.partitions", "1")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.warehouse.dir", "/tmp/wtf-engines-warehouse")
        .getOrCreate()
    )
    atexit.register(spark.stop)
    return spark


def spark(sql, label="Spark", **tables):
    """Run SQL on Spark; `tables` are Arrow tables or Spark frames."""

    def ask():
        for name, table in tables.items():
            if not hasattr(table, "createOrReplaceTempView"):
                table = session().createDataFrame(table)
            table.createOrReplaceTempView(name)
        return [tuple(row) for row in session().sql(sql).collect()]

    answer(label, ask)
