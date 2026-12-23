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

### 10 comes before 9

*You know that text sorts like text.*

<!-- examples/ten_and_nine.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT '10' < '9', '10' < 9")
spark("SELECT '10' < '9', '10' < 9")
ten = pl.LazyFrame({"x": ["10"]})
polars(lambda: ten.select(pl.col("x") < "9"))
polars(lambda: ten.select(pl.col("x") < 9))
```

```text
DuckDB  true | false
Spark   true | false
Polars  true
Polars  raises ComputeError: cannot compare string with numeric type (i32)
```

Compared as text, `'10'` comes before `'9'`, because 1 comes before 9. Compared
with a number, the text is turned into a number first, and the order of the
universe is restored.

DuckDB and Spark both do that without being asked. Polars refuses to compare the
two, which spoils the joke and saves the afternoon.

**Documented** as [implicit casts](https://duckdb.org/docs/2.0/sql/data_types/typecasting).
If your numbers arrive as text, cast them once, at the door.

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

It means "unknown". Are two unknowns equal? Unknown. Everybody agrees, even
Polars, which isn't a SQL database and didn't have to.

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

From here on, the engines give different answers to the same question. Nobody is
wrong.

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

### The Moon landing is still to come

*So the days of the week are a convention. The years have been numbered for a
while.*

<!-- examples/moon_landing.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

for day in ("20/07/69", "01/01/70"):
    print(day)
    duckdb(f"SELECT strptime('{day}', '%d/%m/%y')::DATE")
    spark(f"SELECT to_date('{day}', 'dd/MM/yy')")
    polars(lambda: pl.select(pl.lit(day).str.to_date("%d/%m/%y")))
```

```text
20/07/69
DuckDB  1969-07-20
Spark   2069-07-20
Polars  2069-07-20
01/01/70
DuckDB  1970-01-01
Spark   2070-01-01
Polars  1970-01-01
```

Three engines, three calendars. A year written with two digits needs a century,
and somebody has to guess it.

- DuckDB reads 69 to 99 as the 1900s, like C and Python.
- Polars draws the line one year later, at 70.
- Spark draws no line. All its two-digit years are in the 2000s, so the Unix
  epoch begins in 2070.

Neil Armstrong walks in the past on one engine out of three.

**Documented** in [DuckDB](https://duckdb.org/docs/2.0/sql/functions/dateformat)
and [Spark](https://spark.apache.org/docs/4.3.0/sql-ref-datetime-pattern.html).
For Polars, the line is
[in the source](https://github.com/pola-rs/polars/blob/py-2.2.0/crates/polars-core/src/chunked_array/temporal/string/strptime.rs#L167-L181).
Birthdays are where it hurts.

### Two to the power of three is one

*Calendars are history, and history is messy. Operators are mathematics.*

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

### A full stop is everything

*Operators are symbols, and symbols need a legend. Text in quotes means what it
says.*

<!-- examples/full_stop.py -->
```python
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
```

```text
DuckDB  ['4', '3', '0']
Spark   ['', '', '', '', '', '']
Polars  ['4', '3', '0']
Is ٣ a digit? Is 'yes', newline, just 'yes'?
DuckDB  false | false
Spark   false | true
Polars  true | false
```

Ask Spark for the parts of its own version number, and you get six empty
strings. The second argument of its `split` is a regular expression, as in Java,
and in a regular expression a full stop matches any character. So every
character is a separator, and what remains is the nothing between them.

Everybody agrees that the pattern in the second half is a regular expression.
They don't agree which kind:

- `\d` is one of the digits 0 to 9 in DuckDB and Spark. In Polars it is any
  digit in Unicode, such as the Arabic ٣, which is a 3.
- `$` is the end of the text in DuckDB and Polars. In Spark it also matches
  before a final line break, as in Java, Perl and Python.

**Documented**, in the manuals of the three regex libraries:
[RE2](https://github.com/google/re2/wiki/Syntax),
[Java](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/regex/Pattern.html)
and [Rust](https://docs.rs/regex/latest/regex/). In Spark, split on `'[.]'`, and
write `[0-9]` when you mean 0 to 9.

### Nobody agrees on how to round 2.675

*Text is hard, granted. Then take one function with one meaning, on numbers from
a price list.*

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

### NULL equals NULL if you put it in a box

*NaN is cursed. NULL is at least predictable: it equals nothing, not even
itself.*

<!-- examples/null_in_a_box.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT NULL = NULL, [NULL] = [NULL]")
spark("SELECT NULL = NULL, array(NULL) = array(NULL)")
df = pl.DataFrame({"x": [None], "box": [[None]]})
polars(lambda: df.select(pl.col("x") == pl.col("x"), pl.col("box") == pl.col("box")))

a = "(VALUES (1, NULL::INT)) a(x, y)"
b = "(VALUES (1, NULL::INT)) b(x, y)"
for run in (duckdb, spark):
    run(f"SELECT count(*) FROM {a} JOIN {b} ON a.x = b.x AND a.y = b.y")
    run(f"SELECT count(*) FROM {a} JOIN {b} ON (a.x, a.y) = (b.x, b.y)")
```

```text
DuckDB  NULL | true
Spark   NULL | true
Polars  NULL | true
DuckDB  0
DuckDB  1
Spark   0
Spark   1
```

On level 1, NULL = NULL was NULL. Put both of them into a list, and it is true,
in all three engines.

It is the NaN argument again. You can't sort or group a column of lists if two
of them may be neither equal nor different, so inside a list or a struct, NULL
is an ordinary value that equals itself.

The second half is where this gets into real queries. Both joins compare the
same two columns of the same two rows. With `AND`, the NULLs don't match. With
brackets around the columns, each side is a struct, and the row appears.

**Documented** in [DuckDB](https://duckdb.org/docs/2.0/sql/data_types/struct),
and a **design choice** that all three engines share. PostgreSQL makes the other
one: [there](https://www.postgresql.org/docs/18/functions-comparisons.html#ROW-WISE-COMPARISON),
the comparison of two such pairs is NULL.

### 2026-12-20 is not a date

*Brackets have rules of their own, then. A cast is simpler: either the text is a
date, or it isn't.*

<!-- examples/not_a_date.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

spark("SELECT CAST('2026-12-20 is not a date' AS DATE)")
spark("SELECT CAST('2026-12-20 25:61' AS DATE), CAST('2026' AS DATE)")
spark("SELECT CAST('2026-12-20 25:61' AS TIMESTAMP)")
duckdb("SELECT CAST('2026-12-20 is not a date' AS DATE)")
polars(lambda: pl.select(pl.lit("2026-12-20 is not a date").str.to_date("%Y-%m-%d")))
```

```text
Spark   2026-12-20
Spark   2026-12-20 | 2026-01-01
Spark   raises [CAST_INVALID_INPUT] The value '2026-12-20 25:61' of the type "STRING" cannot be cast to "TIMESTAMP" because it is malf…
DuckDB  raises Conversion Error: invalid date field format: "2026-12-20 is not a date", expected format is (YYYY-MM-DD)
Polars  raises InvalidOperationError: conversion from `str` to `date` failed in column 'literal' for 1 out of 1 values: ["2026-12-20 i…
```

In Spark, it is a date even when it says that it isn't.

Spark's cast to `DATE` reads up to the day. If a space or a `T` follows, it
stops there, because the rest is usually a time of day and a date has no use for
one. It doesn't look whether the rest *is* a time of day. That is why 25:61 is
fine as a `DATE` and an error as a `TIMESTAMP`. A year on its own is accepted
too, and becomes the first of January.

**Design choice**, and an old one. The allowed formats are listed
[in the source](https://github.com/apache/spark/blob/v4.3.0/sql/api/src/main/scala/org/apache/spark/sql/catalyst/util/SparkDateTimeUtils.scala#L570-L576).
`to_date(x, 'yyyy-MM-dd')` is stricter.

### Casting a timestamp takes you to next year

*Garbage in, date out. Let's start from a proper value, such as a timestamp.*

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

### Adding nothing turns the table upside down

*Enough about types. These are the integers 1, 2 and 3, and adding 0 to an
integer changes nothing.*

<!-- examples/plus_nothing.py -->
```python
from wtf import duckdb, spark

t = "(VALUES (1), (2), (3)) t(x)"
for run in (duckdb, spark):
    run(f"SELECT -x AS x FROM {t} ORDER BY x")
    run(f"SELECT -x AS x FROM {t} ORDER BY x + 0")

duckdb(f"SELECT x % 2 AS x, count(*) FROM {t} GROUP BY x ORDER BY x")
```

```text
DuckDB  -3, -2, -1
DuckDB  -1, -2, -3
Spark   -3, -2, -1
Spark   -3, -2, -1
DuckDB  0 | 1
        1 | 1
        1 | 1
```

There are two columns called `x`: the one in the table, and the one we compute
from it. `ORDER BY x` means the computed one. In DuckDB, `ORDER BY x + 0` means
the one in the table, and the two happen to run in opposite directions. Spark
uses the computed one both times.

`GROUP BY x` prefers the table again. The last query groups by 1, 2 and 3 and
then shows you `x % 2`, so there are two groups called 1.

DuckDB has this from PostgreSQL, whose
[manual](https://www.postgresql.org/docs/18/sql-select.html#SQL-ORDERBY) admits
that `ORDER BY` and `GROUP BY` make opposite choices, and blames the SQL
standard.

**Design choice.** Give a computed column a name of its own, and there is
nothing to choose.

### The median isn't in the middle

*No second name, then, and nothing to convert: two exact decimals and their
median.*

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

### The UPDATE that doesn't

*Very funny, but nobody has 200 million days. A month is enough for most of us.*

<!-- examples/no_update.py -->
```python
from wtf import duckdb

duckdb("SELECT INTERVAL 1 MONTH = INTERVAL 30 DAYS")
duckdb("SELECT DATE '2026-02-01' + INTERVAL 1 MONTH, DATE '2026-02-01' + INTERVAL 30 DAYS")

setup = "CREATE TABLE t AS SELECT INTERVAL 1 MONTH AS i;"
duckdb(setup + "UPDATE t SET i = INTERVAL 31 DAYS; SELECT i::VARCHAR FROM t")
duckdb(setup + "UPDATE t SET i = INTERVAL 30 DAYS; SELECT i::VARCHAR FROM t")
```

```text
DuckDB  true
DuckDB  2026-03-01 00:00:00 | 2026-03-03 00:00:00
DuckDB  '31 days'
DuckDB  '1 month'
```

Is a month equal to 30 days? DuckDB says yes. It has to put intervals in some
order, so for comparisons a month counts as 30 days. When you add one to a date,
a month is a month, and February makes the difference visible.

So the two are equal, but not the same. Now change one into the other. The
update to 31 days works. The update to 30 days runs without an error and leaves
the old value in the table. DuckDB skips a write if the new value equals the
stored one, which saves work, and it asks the wrong `=`.

**Documented**, as far as the
[comparison](https://duckdb.org/docs/2.0/sql/data_types/interval) goes. The lost
update is a **bug**, [duckdb#27457](https://github.com/duckdb/duckdb/issues/27457),
open. The same happens to `0.0` and `-0.0`.

### The row that disappears in a file

*Writing is hard. Reading is safe: a filter finds what is there.*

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

### Ada changes her name

*All six rows, please, and every value in its place. The place has a name on it,
after all.*

<!-- examples/ada_lovelace.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

ada = "named_struct('first', 'Ada', 'last', 'Lovelace')"
grace = "named_struct('last', 'Hopper', 'first', 'Grace')"
spark(f"SELECT CAST({ada} AS STRUCT<last: STRING, first: STRING>).first")
spark(f"SELECT p.first FROM (SELECT {ada} AS p UNION ALL SELECT {grace}) ORDER BY 1")

ada, grace = "{'first': 'Ada', 'last': 'Lovelace'}", "{'last': 'Hopper', 'first': 'Grace'}"
duckdb(f"SELECT CAST({ada} AS STRUCT(last VARCHAR, first VARCHAR)).first")
duckdb(f"SELECT p.first FROM (SELECT {ada} AS p UNION ALL SELECT {grace}) ORDER BY 1")

name = pl.DataFrame({"p": [{"first": "Ada", "last": "Lovelace"}]})
polars(lambda: name.select(pl.col("p").cast(pl.Struct({"last": pl.String, "first": pl.String}))))
```

```text
Spark   'Lovelace'
Spark   'Ada', 'Hopper'
DuckDB  'Ada'
DuckDB  'Ada', 'Grace'
Polars  raises InvalidOperationError: cast from `struct[2]` to `struct[2]` failed in column 'p': structs field name mismatch: first vs…
```

What is Ada Lovelace's first name? We cast a struct to one with the same two
fields in another order, and Spark answers Lovelace.

Spark matches the fields of two structs by position and takes the names from the
target. The same happens in a `UNION`, where Grace Hopper becomes Hopper Grace
because her fields were written in the other order. Both are text, so nothing
fails. DuckDB matches by name, and Polars refuses this cast.

**Design choice**, and consistent: a `UNION` matches *columns* by position in
DuckDB too, as the SQL standard says. But nobody looks inside a struct. We
didn't find it in Spark's [rules for
casts](https://spark.apache.org/docs/4.3.0/sql-ref-ansi-compliance.html).
Rebuild the struct with `named_struct` if the order may differ.

### The column that doesn't exist finds everything

*A name can be ignored, then. A name that doesn't exist is still an error.*

<!-- examples/no_such_column.py -->
```python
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
```

```text
DuckDB  raises Binder Error: Referenced column "id" not found in FROM clause!
DuckDB  1, 2, 3
DuckDB  0
Spark   1, 2, 3
```

`refunds` has no column `id`. Ask for it, and DuckDB says so. Put the same
`SELECT` into an `IN`, and every order has been refunded.

A subquery can see the tables around it. DuckDB doesn't find `id` in `refunds`,
looks one level up and finds it in `orders`. So the condition says "`id` is one
of `id`", which is true for every row. As a `SELECT` that is a strange report.
As a `DELETE` it is an empty table.

**Documented**, and the same in Spark, PostgreSQL and every other SQL database.
[Correlated subqueries](https://duckdb.org/docs/2.0/sql/expressions/subqueries)
are built on it. Write `refunds.id`, with the table in front, and you get your
error back.

### A join that contradicts itself

*That one was our own typo. If the condition is right, a join returns the rows
that meet it.*

<!-- examples/strasse.py -->
```python
from wtf import spark

t = "(SELECT s COLLATE de_AI AS s FROM VALUES ('Straße'), ('Strasse') t(s))"
spark(f"SELECT a.s, b.s, a.s = b.s FROM {t} a JOIN {t} b ON a.s = b.s ORDER BY ALL")
spark(f"SELECT count(DISTINCT s) FROM {t}")
```

```text
Spark   'Strasse' | 'Strasse' | true
        'Strasse' | 'Straße' | false
        'Straße' | 'Strasse' | false
        'Straße' | 'Straße' | true
Spark   2
```

Look at the third column. It is the join condition, evaluated on the rows that
the join returned. For two of the four rows, it is false. Ask the same table for
its distinct values, and there are two.

`de_AI` is a collation, a set of rules for comparing text: German, and
insensitive to accents. German writes ß as ss when it has to, and whether the
two are equal is a fair question. Spark has two ways of finding out. `=`
compares the two strings. A join computes a sort key for each string and
compares the keys. For almost every text the two agree, and for ß they don't.

It takes a collation, which you have to ask for, and an ß, which you don't.

**Bug**, [SPARK-61622](https://issues.apache.org/jira/browse/SPARK-61622), open.
The default collation compares bytes and isn't affected.

### 2 = 1.5

*Languages are full of exceptions. Two exact numbers are either equal or not.*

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

### It depends on which condition you write first

*One number, two spellings, very well. But "a and b" is the same as "b and a".*

<!-- examples/guard.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

t = "(VALUES ('a'), ('1')) t(x)"
for run in (spark, duckdb):
    run(f"SELECT x FROM {t} WHERE x <> 'a' AND CAST(x AS INT) = 1")
    run(f"SELECT x FROM {t} WHERE CAST(x AS INT) = 1 AND x <> 'a'")

df = pl.DataFrame({"x": ["a", "1"]})
both = (pl.col("x") != "a") & (pl.col("x").cast(pl.Int64) == 1)
polars(lambda: df.filter(both))
polars(lambda: df.lazy().filter(both))
```

```text
Spark   '1'
Spark   raises [CAST_INVALID_INPUT] The value 'a' of the type "STRING" cannot be cast to "INT" because it is malformed
DuckDB  '1'
DuckDB  '1'
Polars  raises InvalidOperationError: conversion from `str` to `i64` failed in column 'x' for 1 out of 2 values: ["a"]
Polars  '1'
```

Keep the rows that aren't `'a'`, and turn the rest into numbers. In Spark, that
works. Swap the two conditions, and it fails on `'a'`.

Spark evaluates `AND` from left to right and stops at the first false. So the
first condition protects the second, but not the other way round. DuckDB ran
both versions here.

Polars has the same two conditions in the good order. A `DataFrame` evaluates
both on all rows, and fails. A `LazyFrame` has an optimizer, which splits the
filter and moves the cast behind the check, and works. This is the rare
optimizer that saves you.

**Design choice.** SQL leaves the
[order of evaluation](https://www.postgresql.org/docs/18/sql-expressions.html#SYNTAX-EXPRESS-EVAL)
to the engine. `try_cast(x AS INT)`, or `strict=False` in Polars, works in any
order.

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

### It depends on how long the lists are

*A neighbour can spoil the last digit. It can't replace your numbers with its
own.*

<!-- examples/neighbours.py -->
```python
import polars as pl
from wtf import duckdb, polars

add_k = pl.field("l").list.eval(pl.element() + pl.field("k"))
query = pl.col("s").struct.with_fields(l=add_k).struct.field("l")

df = pl.DataFrame({"s": [{"l": [1, 2], "k": 10}, {"l": [], "k": 20}]})
polars(lambda: df.select(query))
duckdb("SELECT list_transform(s.l, lambda x: x + s.k) FROM df", df=df)

df3 = pl.DataFrame({"s": [{"l": [1, 2], "k": 10}, {"l": [3], "k": 20}]})
polars(lambda: df3.select(query))
polars(lambda: df3.lazy().select(query).collect(engine="streaming"))
```

```text
Polars  [11, 22], []
DuckDB  [11, 12], []
Polars  raises ShapeError: cannot evaluate two Series of different lengths (3 and 2)
Polars  [11, 12], [23]
```

Each row has a list `l` and a number `k`, and we add `k` to every element of the
list. The first row is [1, 2] and 10. That makes [11, 12]. Polars says
[11, 22]. The 2 got the 20 that belongs to the second row, whose own list is
empty.

Inside `list.eval`, Polars lays all the lists end to end, here 1 and 2. It
should repeat each `k` for the elements of its own list. Instead it takes the
column `k` as it is, 10 and 20, and adds the two side by side. If there are more
or fewer elements than rows, the lengths differ and you get an error. If the
numbers happen to be the same, you get an answer.

The streaming engine gets it right.

**Bug**, [polars#31644](https://github.com/pola-rs/polars/issues/31644), open.
`pl.col("s").struct.field("k")` in place of `pl.field("k")` is safe.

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

### It depends on how often Spark rolls the dice

*Computing something only once was the mistake. Then compute it each time you
need it.*

<!-- examples/dice.py -->
```python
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
```

```text
Spark   0 | 2 | 3000
Spark   3000 | 2085
DuckDB  3000 | 3000
```

A die with the sides 0, 1 and 2, and a map with a name for each of them. Every
roll is between 0 and 2, and there are 3000 of them. Spark can't find the name
for 915.

Spark rewrites the lookup as a `CASE`: if the roll is 0, then this, if the roll
is 1, then that, if the roll is 2, then the other. It writes out the roll each
time, and so it rolls again for each question. Is it 0? No, it's 1. Is it 1? No,
it's 2. Is it 2? No, it's 0. Then it isn't anything.

**Bug**, [SPARK-62685](https://issues.apache.org/jira/browse/SPARK-62685), open.
It takes a random key and a map built in the query from a column. Roll in a
subquery, give the result a name, and look that up.

### It depends on a row in another table

*No dice, no lists, no second column. A filter on this table looks at this
table.*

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

### It depends on the smallest number in another table

*That was an error, and errors are honest. `LIMIT 2` leaves no room for a wrong
answer.*

<!-- examples/lost_limit.py -->
```python
from wtf import duckdb

setup = """
    CREATE TABLE a AS FROM (VALUES (1), (2), (3), (4), (5)) t(id);
    CREATE TABLE b AS FROM (VALUES (1, 10), (2, 20)) t(id, price);
"""
query = "SELECT a.id FROM a LEFT JOIN b ON a.id = b.id AND b.price < 10 LIMIT 2"
duckdb(setup + query)
duckdb(setup + "INSERT INTO b VALUES (6, 9);" + query)
duckdb(setup + query + " OFFSET 0")
```

```text
DuckDB  1, 2, 3, 4, 5
DuckDB  1, 2
DuckDB  1, 2
```

`LIMIT 2` returns five rows. Add a row to `b` that matches nothing in `a`, and
it returns two.

DuckDB knows the smallest and largest value of each column. The cheapest price
in `b` is 10, so nothing costs less than 10, and DuckDB plans the join with an
empty table on the right. Then it estimates the size of the result: five rows
times no rows is no rows. A `LIMIT 2` on no rows is a waste of time, so out it
goes. But this is a `LEFT JOIN`, which keeps all five.

The new row costs 9. Now something might match, and the limit stays.

**Bug**, [duckdb#30364](https://github.com/duckdb/duckdb/issues/30364), new in
2.0 and already fixed on DuckDB's main branch, but not in 2.0.1. Until then,
`OFFSET 0` keeps the limit in place, which makes it the most useful nothing in
SQL.

### It depends on a row that doesn't exist

*So the rows in the other table can hurt you. Then a table without rows is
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

### It depends on the language your computer speaks

*So the query matters, and so does every table in it. At least those are the
only two things that do.*

<!-- examples/dotless.py -->
```python
from wtf import duckdb, session, spark

query = "SELECT lower('CITY'), lower('CITÉ'), lower('CITÉ') = 'cité'"
Locale = session()._jvm.java.util.Locale
before = Locale.getDefault()
for language in ("en", "tr"):
    Locale.setDefault(Locale.forLanguageTag(language))  # as java -Duser.language=... does
    spark(query, label=language)
Locale.setDefault(before)
duckdb(query)
```

```text
en      'city' | 'cité' | true
tr      'city' | 'cıté' | false
DuckDB  'city' | 'cité' | true
```

On a computer that is set to Turkish, `lower('CITÉ')` isn't `'cité'`.

Turkish has two letters i, one with a dot and one without, and the lower case of
`I` is the one without. That is correct, in Turkish. Spark asks the Java it runs
on for the lower case, and Java asks the computer what language it is in. On a
cluster, each machine answers for itself.

And `'CITY'`? That one is fine everywhere. Text in plain ASCII takes a faster
path, which knows no Turkish. So your tests pass, and then, on a Turkish
machine, one accent at the end of a word takes the dot off the i in the middle.

**Bug**, [SPARK-62544](https://issues.apache.org/jira/browse/SPARK-62544), open.
The [comment in the source](https://github.com/apache/spark/blob/v4.3.0/common/unsafe/src/main/java/org/apache/spark/sql/catalyst/util/CollationAwareUTF8String.java#L428-L443)
promises rules that don't depend on a language. Starting Java with
`-Duser.language=en` settles it.

### It depends on your computer

*Then the same query, on the same data, on the same version of the same engine,
in the same language.*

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

No strange values, no other table, no Turkish. There is nothing left to blame.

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

Nearly every example here needs an ingredient: a NaN, a NULL, text that stands
for something else, one name for two things, two types that almost match, a
number at the edge of its type, or an expression that can fail on a row you
thought was out of the way. Without one of them, joins join, sums
of integers add up, and the three engines give the same answer. That is why the
exceptions are worth collecting.

So look for the ingredients:

- **Compare like with like.** Give both sides the same type, unit and scale
  yourself, before the engine does it for you.
- **Deal with NaN, NULL and text at the door**, when the data comes in. Later,
  every function has its own opinion on what is missing and what is a date.
- **Give everything one name**, and put the table in front of it.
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

Six of the bugs on this page are already fixed for coming releases. That is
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

There are twelve more in the [outtakes](OUTTAKES.md): good ones that didn't fit
the story. To add your own, see [CONTRIBUTING.md](CONTRIBUTING.md).

The idea comes from [wtfjs](https://github.com/denysdovhan/wtfjs) and
[wtfpython](https://github.com/satwikkansal/wtfpython).

Everything here is in the public domain, under the [Unlicense](LICENSE).
