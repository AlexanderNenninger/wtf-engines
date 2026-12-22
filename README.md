# WTF, engines?

> Three query engines, simple questions, and answers that get stranger as you
> read on.

You know databases. You have been bitten by floating-point numbers, you respect
NULL, and you don't trust time zones. Good. This page starts with things you
know and takes them away one at a time.

The engines are DuckDB, Polars and Spark. All three are excellent, and nearly
everything here has a reason, often a good one. The examples come from building
a tool that runs one query on all three and expects one answer, which is an
efficient way of losing an argument with each of them.

Read it from the top. It has five levels:

1. [Fine, everyone knows that](#level-1-fine-everyone-knows-that)
2. [Hm](#level-2-hm)
3. [Wait, what?](#level-3-wait-what)
4. [That can't be right](#level-4-that-cant-be-right)
5. [Completely bonkers](#level-5-completely-bonkers)

And then [what you can still rely on](#what-you-can-still-rely-on).

**How to read the examples.** Each output was printed by the code above it, on
the latest releases as of December 2026: DuckDB 2.0.1, Polars 2.2.0 and Spark
4.3.0, with PyArrow 27.0.0. The engines run at their default settings, apart
from a few options that keep Spark small and everything in UTC. `duckdb(sql)`,
`spark(sql)` and `polars(function)` come from [wtf.py](wtf.py): they run one
query and print the answer behind the engine's name, with `|` between columns
and commas between the rows of a single column. Long error messages are cut.

Each entry ends with a verdict. A **bug** is wrong by the engine's own
standards, and the link shows where it stands. **Documented** means that the
manual warned you. A **design choice** means that somebody had to pick.

You can [run it all yourself](#run-it-yourself).

## Level 1: Fine, everyone knows that

### 0.1 + 0.2 is not 0.3

*You know that computers can't count in tenths.*

<!-- examples/tenths.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT 0.1::DOUBLE + 0.2::DOUBLE = 0.3::DOUBLE, 0.1 + 0.2 = 0.3")
spark("SELECT 0.1D + 0.2D = 0.3D, 0.1 + 0.2 = 0.3")
polars(lambda: pl.select(pl.lit(0.1) + 0.2 == 0.3))
```

```text
DuckDB  false | true
Spark   false | true
Polars  false
```

Doubles are binary, 0.1 has no exact binary form, and the errors show.

You may also know the second column. In SQL, a plain `0.1` is a `DECIMAL`, which
does count in tenths, so the most famous bug in computing doesn't happen. All
three engines agree on everything here. Enjoy it.

**Documented**, in every programming language since the 1980s.

### NULL is not NULL

*You know that NULL isn't a value.*

<!-- examples/null_is_not_null.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT NULL = NULL")
spark("SELECT NULL = NULL")
polars(lambda: pl.select(pl.lit(None) == pl.lit(None)))
```

```text
DuckDB  NULL
Spark   NULL
Polars  NULL
```

It means "unknown". Are two unknowns equal? Unknown. Everybody agrees again,
even Polars, which isn't a SQL database and didn't have to.

**Documented**, and the reason for `IS NULL`.

### NaN is not NaN

*You know that NaN isn't equal to itself.*

<!-- examples/nan_is_nan.py -->
```python
import polars as pl
from wtf import answer, duckdb, polars, spark

nan = float("nan")
answer("Python", lambda: [(nan == nan, nan > 1)])
duckdb("SELECT 'nan'::DOUBLE = 'nan'::DOUBLE, 'nan'::DOUBLE > 1")
spark("SELECT double('nan') = double('nan'), double('nan') > 1")
polars(lambda: pl.select(eq=pl.lit(nan) == nan, gt=pl.lit(nan) > 1))
```

```text
Python  false | false
DuckDB  true | true
Spark   true | true
Polars  true | true
```

You are right about Python, and about IEEE 754, the standard for floating-point
numbers. You are wrong about all three engines.

A database has to sort and group. If NaN is neither equal to nor larger than
anything, you can't sort a column that contains one, and every NaN gets a group
of its own. So all three engines decided, like PostgreSQL before them, that NaN
equals NaN and is larger than every other number.

Sensible. But that was one of the things everyone knows, and we are still on
level 1.

**Design choice**, the same one three times. Remember it. It comes back.

## Level 2: Hm

From here on, the engines disagree with each other. Nobody is wrong.

### 1 / 0

*Whatever else happens, surely an error is an error.*

<!-- examples/divide_by_zero.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT 1 / 0")
duckdb("SELECT 1 // 0")
duckdb("SELECT 1::DOUBLE % 0")
spark("SELECT 1 / 0")
spark("SELECT 1D / 0D")
one = pl.DataFrame({"x": [1]})
polars(lambda: one.select(pl.col("x") / 0, floor=pl.col("x") // 0))
```

```text
DuckDB  inf
DuckDB  raises Invalid Input Error: Division by zero in expression (1 // 0)
DuckDB  nan
Spark   raises [DIVIDE_BY_ZERO] Division by zero
Spark   raises [DIVIDE_BY_ZERO] Division by zero
Polars  inf | NULL
```

It is infinity, NULL, NaN or an error, depending on whom you ask and how.

DuckDB's `/` always divides as doubles, and IEEE 754 says that 1 / 0 is
infinity. Its `//` divides integers, which have no infinity, so it raises.
Spark follows the SQL standard, in which dividing by zero is an error, even for
doubles. Polars gives infinity where the type has one and NULL where it
doesn't, and the other billion rows of the column survive.

**Documented.** DuckDB can be told to raise with
`ieee_floating_point_ops = false`, and Spark has `try_divide`.

### 2 is not in the list, but we can't be sure

*Dividing by zero was asking for trouble. Looking something up in a list isn't.*

<!-- examples/not_in_null.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

query = "SELECT x FROM (VALUES (1), (2)) t(x) WHERE x NOT IN (1, NULL)"
duckdb(query)
spark(query)
polars(lambda: pl.DataFrame({"x": [1, 2]}).filter(~pl.col("x").is_in([1, None])))
```

```text
DuckDB  (no rows)
Spark   (no rows)
Polars  2
```

Is 2 in the list (1, NULL)?

NULL means "unknown", so to SQL, the unknown value might be 2. The answer is
"unknown" too, and `WHERE` keeps only rows that are certain. One NULL in the
list, and `NOT IN` never returns a row. Polars checks whether 2 is one of the
values, finds that it isn't, and keeps it.

**Documented** as part of SQL, and a **design choice** in Polars. In SQL,
`NOT EXISTS` is the safer way to write it.

### Where do NULLs go?

*So a NULL can decide which rows you get. At least it can't affect their order.*

<!-- examples/null_order.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

for order in ("ASC", "DESC"):
    print(order)
    duckdb(f"SELECT x FROM (VALUES (1), (NULL), (2)) t(x) ORDER BY x {order}")
    spark(f"SELECT x FROM (VALUES (1), (NULL), (2)) t(x) ORDER BY x {order}")
    polars(lambda: pl.DataFrame({"x": [1, None, 2]}).sort("x", descending=order == "DESC"))
```

```text
ASC
DuckDB  1, 2, NULL
Spark   NULL, 1, 2
Polars  NULL, 1, 2
DESC
DuckDB  2, 1, NULL
Spark   2, 1, NULL
Polars  NULL, 2, 1
```

It affects nothing else as much.

The SQL standard says that NULLs belong at one end, and lets the implementation
pick the end. DuckDB puts them last in both directions. Polars puts them first
in both directions. Spark treats NULL as the smallest value, so it moves with
the direction. Add a `LIMIT 10` to a column with NULLs, and the engine decides
which rows you get after all.

**Documented** in all three. `NULLS FIRST`, `NULLS LAST` and `nulls_last=True`
settle it.

### Sunday is 0, 1, 6 or 7

*Enough about missing values. Everybody can count to seven.*

<!-- examples/sunday.py -->
```python
from datetime import date

import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT dayofweek(DATE '2026-12-20'), isodow(DATE '2026-12-20')")
spark("SELECT dayofweek(DATE '2026-12-20'), weekday(DATE '2026-12-20')")
polars(lambda: pl.select(pl.lit(date(2026, 12, 20)).dt.weekday()))
```

```text
DuckDB  0 | 7
Spark   1 | 6
Polars  7
```

But from where? 20 December 2026 was a Sunday, and there are four ways to say
so:

- DuckDB's `dayofweek` counts from Sunday = 0, like PostgreSQL.
- Spark's `dayofweek` counts from Sunday = 1, like MySQL and ODBC.
- Spark's `weekday` counts from Monday = 0, like Python.
- DuckDB's `isodow` and Polars's `weekday` count from Monday = 1, like
  ISO 8601.

So `dayofweek(d) = 1` runs on DuckDB and on Spark, and finds Mondays on one and
Sundays on the other.

**Documented** everywhere. Every one of these conventions is older than the
engines.

### Two to the power of three is one

*Functions can have the same name and mean different things. Operators are
mathematics.*

<!-- examples/caret.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT 2 ^ 3, -2 ^ 2")
spark("SELECT 2 ^ 3, -2 ^ 2")
polars(lambda: pl.select(pl.lit(2) ^ pl.lit(3), minus=pl.lit(-2) ^ pl.lit(2)))
```

```text
DuckDB  8.0 | 4.0
Spark   1 | -4
Polars  1 | -4
```

In DuckDB, `^` is the power operator, as in PostgreSQL. In Spark it is bitwise
XOR, as in Java, and in Polars it is XOR, as in Python.

The second column has a twist. DuckDB negates before it raises to a power,
again like PostgreSQL, so `-2 ^ 2` is `(-2)²`, which is 4. A mathematician
would say -4. So does Spark, by accident: that is what -2 XOR 2 happens to be.

**Documented** in [DuckDB](https://duckdb.org/docs/2.0/sql/functions/numeric)
and [Spark](https://spark.apache.org/docs/4.3.0/api/sql/index.html). Write
`power(2, 3)` or `.pow(3)` and everyone agrees.

### Nobody agrees on how to round 2.675

*Then take one function with one name and one meaning, on numbers from a price
list.*

<!-- examples/rounding.py -->
```python
import polars as pl
from wtf import answer, duckdb, polars, spark

x = pl.lit
duckdb("SELECT round(2.675::DOUBLE, 2), round(1.005::DOUBLE, 2), round(2.5::DOUBLE)")
spark("SELECT round(2.675D, 2), round(1.005D, 2), round(2.5D)")
polars(lambda: pl.select(a=x(2.675).round(2), b=x(1.005).round(2), c=x(2.5).round()))
answer("Python", lambda: [(round(2.675, 2), round(1.005, 2), round(2.5))])

duckdb("SELECT 2.5::INT, 2.5::DOUBLE::INT")
```

```text
DuckDB  2.67 | 1.0 | 3.0
Spark   2.68 | 1.01 | 3.0
Polars  2.68 | 1.0 | 2.0
Python  2.67 | 1.0 | 2
DuckDB  3 | 2
```

Three engines, three different rows.

The double written as `2.675` is really 2.67499999999999982, and `1.005` is
really 1.00499999999999989. DuckDB and Python round those exact values, so both
go down. Spark rounds the decimal number you see, so both go up. Polars
multiplies by 100, rounds to an integer and divides again. The multiplication
rounds too: 2.675 lands exactly on 267.5, and 1.005 lands just below 100.5.

For 2.5 there is no rounding error to blame. DuckDB and Spark round halves away
from zero, as taught in school. Polars and Python round them to the even
neighbour, as taught in statistics, because always going up adds a bias.

DuckDB does both, in its casts. `2.5` is a `DECIMAL`, whose halves are rounded
away from zero, and a double's halves go to the even neighbour. So `2.5` becomes
3 or 2, depending on what kind of 2.5 it is.

**Design choice**, all of it. For money, use decimals.

## Level 3: Wait, what?

So the engines disagree with each other. At least each of them agrees with
itself.

### The maximum is not the largest value

*The largest value is the one that sorts last.*

<!-- examples/maximum_of_nan.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT max(x) FROM (VALUES (1::DOUBLE), ('nan')) t(x)")
spark("SELECT max(x) FROM VALUES (1D), (double('nan')) t(x)")

x = pl.col("x")
df = pl.DataFrame({"x": [1.0, float("nan")]})
polars(lambda: df.select(x.max(), last=x.sort().last()))
```

```text
DuckDB  nan
Spark   nan
Polars  1.0 | nan
```

You remember from level 1 that NaN is larger than every other number. DuckDB and
Spark apply that to `max`. Polars doesn't: `max` skips NaN like a missing value,
while `sort` puts it last. The maximum of the column and the last value of the
sorted column are different numbers.

**Documented** in [Polars](https://docs.pola.rs/api/python/stable/reference/expressions/api/polars.Expr.max.html),
which has `nan_max` for the other answer. One NaN in a billion measurements
usually isn't the maximum anybody was looking for.

### NaN rounded down is zero

*Skipped or not, a NaN stays a NaN. That is its one job.*

<!-- examples/floor_of_nan.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT floor('nan'::DOUBLE)")
polars(lambda: pl.select(pl.lit(float("nan")).floor()))
spark("SELECT floor(double('nan')), ceil(double('nan'))")
spark("SELECT cast(double('nan') AS BIGINT)")
spark("SELECT floor(double('inf'))")
```

```text
DuckDB  nan
Polars  nan
Spark   0 | 0
Spark   raises [CAST_OVERFLOW] The value NaN of the type "DOUBLE" cannot be cast to "BIGINT" due to an overflow
Spark   raises [ARITHMETIC_OVERFLOW] overflow
```

Spark's `floor` returns a `BIGINT`, not a double, and integers have no NaN.
Something has to give. For infinity, Spark raises. For a cast of NaN, Spark
raises. For `floor` of NaN, you get 0, a perfectly plausible number.

The 0 comes from Java, where casting NaN to a `long` gives 0. When overflow
checks were [added to `floor`](https://issues.apache.org/jira/browse/SPARK-58052)
in 4.3, NaN was left alone on purpose, as a
[comment in the source](https://github.com/apache/spark/blob/v4.3.0/sql/api/src/main/scala/org/apache/spark/sql/catalyst/util/MathUtils.scala#L126-L136)
explains, to match earlier versions.

**Design choice**, for compatibility. Changing it would break somebody's
nightly job.

### A lonely NaN is perfectly constant

*That was a conversion. If you stay with doubles, NaN can't get lost.*

<!-- examples/lonely_nan.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT var_pop(x) FROM (VALUES ('nan'::DOUBLE)) t(x)")
duckdb("SELECT var_pop(x) FROM (VALUES ('nan'::DOUBLE), (1)) t(x)")
spark("SELECT var_pop(x) FROM VALUES (double('nan')) t(x)")
polars(lambda: pl.DataFrame({"x": [float("nan")]}).select(pl.col("x").var(ddof=0)))
```

```text
DuckDB  0.0
DuckDB  nan
Spark   nan
Polars  nan
```

A single value doesn't vary, so DuckDB has a shortcut: with one row, the
population variance is 0, whatever the value. If the value is NaN, "no idea"
becomes "no variation at all". With a second row, DuckDB does the calculation,
and the NaN is back.

**Bug**, reported as [duckdb#28329](https://github.com/duckdb/duckdb/issues/28329)
and open. It matters for `GROUP BY`, where groups of one row are common.

### Casting a timestamp takes you to next year

*Fine, NaN is cursed. Let's use ordinary values, such as a timestamp.*

<!-- examples/new_year.py -->
```python
from datetime import datetime

import polars as pl
from wtf import duckdb, polars

party = "TIMESTAMP '2026-12-31 23:59:59.5'"
duckdb(f"SELECT {party}::TIMESTAMP_S")
duckdb(f"SELECT date_trunc('second', {party})")
duckdb(f"SELECT year({party}), year({party}::TIMESTAMP_S)")

df = pl.DataFrame({"t": [datetime(2026, 12, 31, 23, 59, 59, 999_500)]})
polars(lambda: df.select(pl.col("t").cast(pl.Datetime("ms"))))
```

```text
DuckDB  2027-01-01 00:00:00
DuckDB  2026-12-31 23:59:59
DuckDB  2026 | 2027
Polars  2026-12-31 23:59:59.999000
```

Half a second before midnight on New Year's Eve, cast to whole seconds. DuckDB
rounds to the nearest second, and the nearest second is next year. `date_trunc`
cuts the fraction off and stays at the party.

Rounding is the more accurate of the two, and PostgreSQL's `timestamp(0)` does
the same. It is surprising because a cast to `DATE` cuts off, and because
Polars cuts off when it converts to a coarser unit.

**Design choice.** Use `date_trunc` when the year matters more than the
half second.

### 1.5 seconds equals 1.5005 seconds

*A conversion may lose something. But nobody converts anything here, we only
compare.*

<!-- examples/half_a_millisecond.py -->
```python
import polars as pl
from wtf import duckdb, polars

df = pl.DataFrame({"ms": [1500], "us": [1_500_500]}).select(
    pl.col("ms").cast(pl.Datetime("ms")),  # 1.5 s after the epoch
    pl.col("us").cast(pl.Datetime("us")),  # 1.5005 s
)
polars(lambda: df.select(eq=pl.col("ms") == pl.col("us"), lt=pl.col("ms") < pl.col("us")))
duckdb("SELECT ms = us, ms < us FROM df", df=df)
```

```text
Polars  true | false
DuckDB  false | true
```

Polars stores timestamps in milliseconds, microseconds or nanoseconds. To
compare two units, it converts to one of them, and it picks the coarser. The
extra half millisecond is cut off, and the two are equal.

DuckDB converts to the finer unit. The price is that a timestamp far in the
future may not fit there. That is the choice: a slightly wrong comparison, or
an overflow.

**Design choice**, with an open discussion in
[polars#22435](https://github.com/pola-rs/polars/issues/22435). It is easy to
meet, because not every tool that writes your files uses the same unit.

### The median isn't in the middle

*Use exact decimals, then, all of one type, and nothing to convert.*

<!-- examples/median.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT median(x) FROM (VALUES (1.5), (1.6)) t(x)")
spark("SELECT median(x) FROM VALUES (1.5), (1.6) t(x)")
polars(lambda: pl.DataFrame({"x": ["1.5", "1.6"]}).select(pl.col("x").cast(pl.Decimal(2, 1)).median()))

big = "(VALUES (900719925474099301::DECIMAL(18, 0)), (900719925474099303::DECIMAL(18, 0))) t(x)"
duckdb(f"SELECT min(x), median(x), max(x) FROM {big}")
```

```text
DuckDB  1.5
Spark   1.55
Polars  1.55
DuckDB  900719925474099301 | 900719925474099328 | 900719925474099303
```

Halfway between 1.5 and 1.6 is 1.55. But in DuckDB the median of a `DECIMAL(2,
1)` is a `DECIMAL(2, 1)`, with one digit after the point, and the rest is cut
off.

The last line has no digits after the point to lose, and it is stranger: the
median is larger than the maximum. For decimals of this size, DuckDB
interpolates in doubles, which have about 16 digits. These numbers have 18.

**Bug** or design choice, depending on whom you ask. The truncation is reported
as [duckdb#30602](https://github.com/duckdb/duckdb/issues/30602) and open. Cast
to `DOUBLE` first if you want 1.55.

## Level 4: That can't be right

A median that is off by a little is a rounding problem. The answers on this
level aren't off by a little, and none of them comes with a warning.

### The largest number is -1

*Rounding may cost you the last digit. It won't cost you the first.*

<!-- examples/hugeint_in_arrow.py -->
```python
import duckdb

table = duckdb.sql("SELECT 340282366920938463463374607431768211455::UHUGEINT AS x").to_arrow_table()
print(table.schema.field("x").type)
print(table["x"][0])
```

```text
decimal128(38, 0)
-1
```

`UHUGEINT` is DuckDB's unsigned 128-bit integer, and this is its largest value,
handed to Arrow. Arrow has no 128-bit integers. The closest type is a
`decimal128`, which has the same 128 bits but uses the first one for the sign.
DuckDB copies the bits, and all ones means -1.

**Bug**, [duckdb-python#568](https://github.com/duckdb/duckdb-python/issues/568),
open. It takes values of 2¹²⁷ or more, which is about `1.7e38`.

### Add enough days and you travel back in time

*That was a number leaving the building. Inside one engine, adding makes things
larger.*

<!-- examples/date_add.py -->
```python
from datetime import date

import polars as pl
from wtf import duckdb, polars, spark

spark("SELECT CAST(date_add(DATE '2024-01-01', 2147483647) AS STRING)")
duckdb("SELECT DATE '2024-01-01' + 2147483647")

df = pl.DataFrame({"d": [date(2024, 1, 1)]})
polars(lambda: df.select((pl.col("d") + pl.duration(days=200_000_000)).dt.year()))
duckdb("SELECT year(DATE '2024-01-01' + 200_000_000)")
```

```text
Spark   '-5877587-06-21'
DuckDB  raises Out of Range Error: Date out of range
Polars  -34949
DuckDB  549605
```

A date in Spark is a 32-bit count of days, and `date_add` adds without a check.
Go past the end, and you come out at the beginning, in 5,877,588 BC.

Polars has its own time machine. The date would fit, but the `duration` is
counted in microseconds, and 200 million days of those don't fit into 64 bits.
The year should be 549605. DuckDB raises when it runs out of dates.

**Bug** twice, and fixed twice: in Spark for 4.5.0
([SPARK-59859](https://issues.apache.org/jira/browse/SPARK-59859)) and in
Polars after 2.2.0 ([polars#31129](https://github.com/pola-rs/polars/pull/31129)).
Neither release is out yet.

### The row that disappears in a file

*Very funny, but nobody has 200 million days. With small numbers, a filter finds
what is there.*

<!-- examples/parquet_nan.py -->
```python
import tempfile

import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
from wtf import duckdb, polars, spark

file = tempfile.mkdtemp() + "/x.parquet"
pq.write_table(pa.table({"x": [0.5, float("nan")]}), file)

duckdb(f"SELECT count(*) FROM '{file}' WHERE x > 100")
spark(f"SELECT count(*) FROM parquet.`{file}` WHERE x > 100")
polars(lambda: pl.scan_parquet(file).filter(pl.col("x") > 100).select(pl.len()))
duckdb(f"CREATE TABLE t AS FROM '{file}'; SELECT count(*) FROM t WHERE x > 100")
duckdb(f"SELECT count(*) FROM read_parquet('{file}', can_have_nan = true) WHERE x > 100")
```

```text
DuckDB  0
Spark   0
Polars  1
DuckDB  1
DuckDB  1
```

The file has two rows, 0.5 and NaN. NaN is larger than every other number,
still, so one row matches. DuckDB and Spark find none, until DuckDB has copied
the file into a table.

A Parquet file stores the smallest and largest value of each column chunk, so
that readers can skip chunks. The format tells writers to leave NaN out of it.
This file therefore says "at most 0.5", and a reader looking for `x > 100`
skips the whole chunk, NaN included. The
[format](https://github.com/apache/parquet-format/blob/master/src/main/thrift/parquet.thrift)
also says that a reader looking for NaN should ignore these numbers.

**Documented** in [DuckDB](https://duckdb.org/docs/2.0/data/parquet/overview),
which has the option `can_have_nan`, off by default because skipping chunks is
what makes Parquet fast. Reported as
[duckdb#25521](https://github.com/duckdb/duckdb/issues/25521), open. Files
written by DuckDB itself are safe: it stores no minimum and maximum when there
is a NaN. For Spark we found no report. There,
`spark.sql.parquet.filterPushdown = false` finds the row.

### Three rows go missing

*NaN again. Without it, and without a filter, a table has as many rows as it
has.*

<!-- examples/empty_batch.py -->
```python
import pyarrow as pa
from wtf import duckdb, spark

three = pa.table({"x": [1, 2, 3]})
table = pa.concat_tables([three, three.slice(0, 0), three])
print("Arrow  ", table.num_rows)
duckdb("SELECT count(*) FROM t", t=table)
spark("SELECT count(*) FROM t", t=table)
spark("SELECT count(*) FROM t", t=table.combine_chunks())
```

```text
Arrow   6
DuckDB  6
Spark   3
Spark   6
```

These are the integers 1, 2, 3 and 1, 2, 3. An Arrow table is a list of batches,
and a batch may be empty. Filters produce empty batches all the time. Spark
reads the batches in turn and takes the first empty one for the end of the
table. Everything after it is gone.

**Bug**, [SPARK-62956](https://issues.apache.org/jira/browse/SPARK-62956), open.
Until it is fixed, call `combine_chunks()` before you hand a table to Spark.

### 2 = 1.5

*Files, batches, exports: the trouble is at the border. Two exact numbers inside
one engine are either equal or not.*

<!-- examples/two_is_one_and_a_half.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

two, less = "CAST(2 AS DECIMAL(38, 0))", "CAST(1.5 AS DECIMAL(38, 10))"
spark(f"SELECT {two} = {less}, {two} > {less}")
duckdb(f"SELECT {two} = {less}, {two} > {less}")

df = pl.select(two=pl.lit(2).cast(pl.Decimal(38, 0)), less=pl.lit("1.5").cast(pl.Decimal(38, 10)))
polars(lambda: df.select(eq=pl.col("two") == pl.col("less"), gt=pl.col("two") > pl.col("less")))
```

```text
Spark   true | false
DuckDB  false | true
Polars  false | true
```

To compare two decimals, an engine first gives them the same type. A
`DECIMAL(38, 0)` and a `DECIMAL(38, 10)` would need 48 digits to keep
everything, and all three engines stop at 38. Spark keeps the digits before the
point and gives up those after it. So 1.5 is rounded to 2, and then 2 equals 2.
The same happens to `<`, `IN` and join keys, so a join can match 2 with 1.5.

DuckDB keeps the digits after the point, and raises an error if the number then
has no room. Polars compares the exact values.

You need decimals declared with nearly 38 digits. That sounds exotic, but it is
what people declare when they don't want to think about the size.

**Bug**, [SPARK-62676](https://issues.apache.org/jira/browse/SPARK-62676), fixed
for Spark 4.4.0, which isn't out yet.

## Level 5: Completely bonkers

So a query can be wrong. At least it is wrong in the same way each time: the
answer depends on the question and the data. On this level, it depends on
something else, and with every example that something is further away.

### It depends on how you write minus

*`-x` and `0 - x` are the same thing.*

<!-- examples/minus_x.py -->
```python
from wtf import duckdb, spark

x = "CAST('12345678901234567890123456789012345678' AS DECIMAL(38, 0))"
spark(f"SELECT -{x}")
spark(f"SELECT 0 - {x}")
duckdb(f"SELECT -{x}")
```

```text
Spark   -12345678901234567890123456789012350000
Spark   -12345678901234567890123456789012345678
DuckDB  -12345678901234567890123456789012345678
```

In Spark, one extra character gives you your last four digits back.

A Spark decimal holds up to 38 digits. Under it is a Scala `BigDecimal`, whose
arithmetic rounds to 34 digits unless told otherwise. Subtraction tells it
otherwise. Negation didn't, so the digits after the 34th are rounded away.

**Bug**, [SPARK-45438](https://issues.apache.org/jira/browse/SPARK-45438), fixed
for Spark 4.4.0. Numbers of up to 34 digits were never affected.

### It depends on whether there is a second row

*Then write it one way and stick to it. What 49 / 49 is can't depend on the rows
around it.*

<!-- examples/forty_nine.py -->
```python
import polars as pl
from wtf import polars

x = pl.col("x")
df = pl.DataFrame({"x": [49.0, 98.0]})
polars(lambda: df.select(x / 49, floor=x // 49, mod=x % 49))
polars(lambda: df.head(1).select(x / 49, floor=x // 49, mod=x % 49))
```

```text
Polars  0.9999999999999999 | 0.0 | 49.0
        1.9999999999999998 | 1.0 | 49.0
Polars  1.0 | 1.0 | 0.0
```

With two rows, 49 / 49 is almost 1, 49 // 49 is 0, and the remainder of 49
divided by 49 is 49. Take the second row away, and arithmetic is restored.

Dividing is slow and multiplying is fast. So when Polars divides a whole column
by one number, it computes `1 / 49` once and multiplies by that. `1 / 49` isn't
exact in binary, and 49 times the rounded value is a hair below 1. For `/`,
nobody minds an error in the sixteenth digit. `//` rounds the hair down to 0.
With a single row there is nothing to speed up, so Polars really divides.

**Design choice.** Reported as
[polars#30594](https://github.com/pola-rs/polars/issues/30594) and closed as
intended: Polars promises no exact floating-point results. On integer
columns, `//` and `%` are exact.

### It depends on what else you select

*Other rows share a column, so perhaps they share a fate. Other columns are
independent.*

<!-- examples/shared_cast.py -->
```python
import polars as pl
from wtf import polars

def digits_plus(n):
    x = pl.col("x")
    return pl.when(x == "1").then(x.cast(pl.Int64) + n)

df = pl.LazyFrame({"x": ["1", "a"]})
polars(lambda: df.select(a=digits_plus(1)))
polars(lambda: df.select(b=digits_plus(2)))
polars(lambda: df.select(a=digits_plus(1), b=digits_plus(2)))
```

```text
Polars  2, NULL
Polars  3, NULL
Polars  raises InvalidOperationError: conversion from `str` to `i64` failed in column 'x' for 1 out of 1 values: ["a"]
```

Each of these two casts only the rows that hold a digit, and each works alone.
Ask for both in one query, and the cast fails on `'a'`, the row that both of
them skip.

Polars notices that both columns contain the same cast and computes it only
once, before the `when`. Out there, nothing protects it from `'a'`.

**Bug**, [polars#30746](https://github.com/pola-rs/polars/issues/30746), open.
`cast(pl.Int64, strict=False)` gives NULL instead of an error and works in
both places.

### It depends on a row in another table

*At least a filter on this table looks at this table.*

<!-- examples/copied_filter.py -->
```python
from wtf import duckdb, spark

t = "(VALUES (1L), (2L)) t(i)"
u = "(VALUES (1L), (9223372036854775807L)) u(k)"
spark(f"SELECT i FROM {t} JOIN {u} ON i = k")
spark(f"SELECT i FROM {t} JOIN {u} ON i = k WHERE i + i > 1")
duckdb(f"SELECT i FROM {t} JOIN {u} ON i = k WHERE i + i > 1".replace("L)", "::BIGINT)"))
```

```text
Spark   1
Spark   raises [ARITHMETIC_OVERFLOW] overflow
DuckDB  1
```

`i` is 1 or 2. We keep the rows where `i + i > 1`, and Spark fails with an
overflow. Neither 1 + 1 nor 2 + 2 is that large.

Spark reasons that `i = k`, so whatever holds for `i` must hold for `k`. It
copies the filter to the other table, to drop rows before the join: `k + k > 1`.
That is clever, and normally a win. But `k` also contains the largest 64-bit
integer, on a row that the join would have dropped. The query fails on a sum
nobody wrote, over a row nobody asked for.

**Bug**, [SPARK-60985](https://issues.apache.org/jira/browse/SPARK-60985), fixed
for Spark 4.4.0, which doesn't copy filters that can fail. Until then,
`spark.sql.constraintPropagation.enabled = false` turns the copying off.

### It depends on a row that doesn't exist

*So a row in the other table can hurt you. Then a table without rows is
harmless.*

<!-- examples/empty_join.py -->
```python
from wtf import duckdb

setup = """
    CREATE TABLE a AS FROM (VALUES (1, 0), (2, 5)) t(k, x);
    CREATE TABLE b (k INTEGER);
"""
query = "SELECT count(*) FROM a JOIN b USING (k) WHERE 10 // x > 1"
duckdb(setup + query)
duckdb(setup + "INSERT INTO b VALUES (2);" + query)
```

```text
DuckDB  raises Invalid Input Error: Division by zero in expression (10 // x)
DuckDB  1
```

Table `b` is empty, so the join is empty, and there is nothing to filter. The
query divides by zero. Add a row to `b`, and it works.

DuckDB moves the filter below the join, into the scan of `a`, where it meets the
row with `x = 0`. When `b` has rows, DuckDB notices which keys it contains and
skips the other rows of `a` early, so the zero is gone before the division. When
`b` is empty, that step doesn't happen. The query breaks because there is
nothing to do.

**Bug**, reported as [duckdb#29616](https://github.com/duckdb/duckdb/issues/29616)
and open. `nullif(x, 0)` makes the division safe wherever it runs.

### It depends on your computer

*The same query on the same data, on the same version of the same engine.*

<!-- examples/threads.py -->
```python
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
```

```text
1 threads: nan
2 threads: 1.0
3 threads: 1.0
4 threads: nan
```

No strange values, no other table, no second column. There is nothing left to
blame.

This is the number 0.1, a thousand times, and the question is how the column
correlates with itself. With one thread, that is undefined. With two or three,
it is perfect. With four, it is undefined again. By default, Polars uses one
thread per core, so the answer depends on which laptop you bought. "Works on my
machine" has never been so precise.

Remember 0.1 + 0.2? This is where it leads. A constant column has a variance of
0, its correlation is 0 / 0, and NaN is the right answer. But each thread
averages its own share of the rows, and the average of many 0.1s is only almost
0.1. How far off it is depends on how many there are, so on how the rows were
divided. Sometimes nothing is left of the errors and the variance is 0.
Sometimes a tiny speck remains, and then the column does vary, by nothing but
noise. Its correlation with itself is the noise divided by the noise: exactly 1.

**Bug**, of the most understandable kind.
[One cause](https://github.com/pola-rs/polars/pull/29319) was fixed in September
2026. We found no report of this one. Which thread counts give which answer may
differ on another processor.

## What you can still rely on

More than it looks like after five levels.

Nearly every example here needs an ingredient: a NaN, a NULL, two types that
almost match, a number at the edge of its type, or an expression that can fail
on a row you thought was out of the way. Without one of them, joins join, sums
of integers add up, and the three engines give the same answer. That is why the
exceptions are worth collecting.

So look for the ingredients:

- **Compare like with like.** Give both sides the same type, unit and scale
  yourself, before the engine does it for you.
- **Deal with NaN and NULL at the door**, when the data comes in. Later, every
  function has its own opinion.
- **Say what you mean.** `NULLS LAST`, `power(2, 3)`, `date_trunc`, `isodow`.
  Every default is somebody's convention.
- **Make an expression safe by itself**, with `nullif`, `try_divide` or
  `strict=False`. A filter next to it is no protection, because the optimizer
  may move either of them.
- **Never compare doubles for equality**, and never ask whether a computed one
  is exactly 0.

And the engines aren't this way out of carelessness. They inherited standards
that contradict each other: SQL, IEEE 754, PostgreSQL, Java and Python can't
all be right about NaN, or about `^`. They are fast because they skip, share,
reorder and split work, and each of those shortcuts is correct until it meets a
value that nobody expected. And they have users, whose nightly jobs depend on
yesterday's answer, including the wrong ones.

Five of the bugs on this page are already fixed for coming releases. That is
the other thing you can rely on: these projects read their bug reports. If you
find something, [tell them first](CONTRIBUTING.md), and then us.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/) and Java 17 or 21. This runs every
example and compares the output with this page:

```bash
uv run --python 3.13 --with-requirements requirements.txt run.py
```

Without uv, `pip install -r requirements.txt` and `python run.py` do the same.
`python run.py sunday` runs one example.

There are nine more in the [outtakes](OUTTAKES.md): good ones that didn't fit
the story. To add your own, see [CONTRIBUTING.md](CONTRIBUTING.md).

The idea comes from [wtfjs](https://github.com/denysdovhan/wtfjs) and
[wtfpython](https://github.com/satwikkansal/wtfpython).

Everything here is in the public domain, under the [Unlicense](LICENSE).
