# WTF, engines?

> Surprising behaviour in DuckDB, Polars and Spark, with an explanation for each.

Ask three query engines the same question and you usually get the same answer.
This is a collection of the other times: small, runnable examples in the spirit
of [wtfjs](https://github.com/denysdovhan/wtfjs) and
[wtfpython](https://github.com/satwikkansal/wtfpython).

They came up while building a tool that runs one query plan on several engines
and expects one result. Some are bugs. Most are decisions, often good ones,
that only look odd next to somebody else's equally good decision. Each entry
says which it is:

- **Bug**: wrong by the engine's own standards. The link shows where it stands.
- **Documented**: the manual warned you.
- **Design choice**: somebody had to pick, and they had a reason.

All three engines are excellent, and most of these examples need an unusual
value to go wrong. Where that value is `1e308`, the entry says so.

## How to read the examples

Every output below was printed by the code above it, on the latest releases as
of December 2026: **DuckDB 2.0.1**, **Polars 2.2.0**, **Spark 4.3.0**,
**Ibis 12.0.0** and **PyArrow 27.0.0**. The engines run at their default
settings, apart from a few options that keep Spark small and everything in UTC.

`duckdb(sql)`, `spark(sql)` and `polars(function)` come from [wtf.py](wtf.py).
They run one query and print the answer behind the engine's name, with `|`
between columns and commas between the rows of a single column. Error messages
are cut to their first sentence, or to 120 characters. The SQL can be pasted into the engine's own
shell.

To run everything and compare it with this page, you need
[uv](https://docs.astral.sh/uv/) and Java 17 or 21:

```bash
uv run --python 3.13 --with-requirements requirements.txt run.py
```

Without uv, `pip install -r requirements.txt` and `python run.py` do the same.
`python run.py sunday` runs one example.

## Contents

- [Numbers](#numbers)
  - [Two to the power of three is one](#two-to-the-power-of-three-is-one)
  - [Dividing by zero, three ways](#dividing-by-zero-three-ways)
  - [Minus seven divided by two](#minus-seven-divided-by-two)
  - [127 + 1](#127--1)
  - [49 / 49 is almost 1](#49--49-is-almost-1)
  - [Nobody agrees on how to round 2.675](#nobody-agrees-on-how-to-round-2675)
  - [The variance of two equal numbers is not a number](#the-variance-of-two-equal-numbers-is-not-a-number)
  - [A column doesn't correlate with itself](#a-column-doesnt-correlate-with-itself)
- [NaN and signed zero](#nan-and-signed-zero)
  - [The maximum is not the largest value](#the-maximum-is-not-the-largest-value)
  - [NaN rounded down is zero](#nan-rounded-down-is-zero)
  - [A lonely NaN is perfectly constant](#a-lonely-nan-is-perfectly-constant)
  - [Minus zero is not minus zero](#minus-zero-is-not-minus-zero)
- [Decimals](#decimals)
  - [2 = 1.5](#2--15)
  - [-x is not 0 - x](#-x-is-not-0---x)
  - [The median isn't in the middle](#the-median-isnt-in-the-middle)
  - [The largest number is -1](#the-largest-number-is--1)
- [Dates and times](#dates-and-times)
  - [Add enough days and you travel back in time](#add-enough-days-and-you-travel-back-in-time)
  - [1.5 seconds equals 1.5005 seconds](#15-seconds-equals-15005-seconds)
  - [Casting a timestamp takes you to next year](#casting-a-timestamp-takes-you-to-next-year)
  - [Sunday is 0, 1, 6 or 7](#sunday-is-0-1-6-or-7)
- [NULL and nothing](#null-and-nothing)
  - [Where do NULLs go?](#where-do-nulls-go)
  - [The sum of nothing](#the-sum-of-nothing)
  - [NOT IN returns nothing](#not-in-returns-nothing)
- [Text](#text)
  - [Uppercase letters, and a family turned around](#uppercase-letters-and-a-family-turned-around)
- [The optimizer](#the-optimizer)
  - [A filter copied to the wrong table](#a-filter-copied-to-the-wrong-table)
  - [Joining an empty table divides by zero](#joining-an-empty-table-divides-by-zero)
  - [Two columns that work, but not together](#two-columns-that-work-but-not-together)
- [Reading files and tables](#reading-files-and-tables)
  - [The NaN that disappears in a file](#the-nan-that-disappears-in-a-file)
  - [Three rows go missing](#three-rows-go-missing)
- [Ibis](#ibis)
  - [One expression, two backends](#one-expression-two-backends)
  - [Now is not now](#now-is-not-now)

## Numbers

### Two to the power of three is one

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
XOR, as in Java, and in Polars it is XOR, as in Python. `2 ^ 3` is a fine
question in all of them, just not the same one.

The second column has a twist. DuckDB negates before it raises to a power,
again like PostgreSQL, so `-2 ^ 2` is `(-2)²`, which is 4. A mathematician
would say -4. So does Spark, by accident: that is what -2 XOR 2 happens to be.

**Documented** in [DuckDB](https://duckdb.org/docs/2.0/sql/functions/numeric)
and [Spark](https://spark.apache.org/docs/4.3.0/api/sql/index.html). Write
`power(2, 3)` or `.pow(3)` and everyone agrees.

### Dividing by zero, three ways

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

DuckDB's `/` always divides as doubles, and IEEE 754 says that 1 / 0 is
infinity. Its `//` divides integers, which have no infinity, so it raises.
Its `%` on doubles gives NaN, which IEEE 754 also asks for.

Spark raises everywhere, even for doubles, because its ANSI mode follows the
SQL standard, and the standard treats division by zero as an error. Polars
raises for neither: it gives infinity where the type has one and NULL where it
doesn't, and the other billion rows of the column survive.

**Documented**, and all defensible. DuckDB can be told to raise with
`ieee_floating_point_ops = false`, and Spark has `try_divide`.

### Minus seven divided by two

<!-- examples/minus_seven.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT -7 // 2, -7 % 2")
spark("SELECT -7 div 2, -7 % 2")
x = pl.DataFrame({"x": [-7]})
polars(lambda: x.select(pl.col("x") // 2, mod=pl.col("x") % 2))
duckdb("SELECT -7.5::DOUBLE % 2, fmod(-7.5, 2)")
```

```text
DuckDB  -3 | -1
Spark   -3 | -1
Polars  -4 | 1
DuckDB  -1.5 | 0.5
```

Integer division has to round, and there are two schools. DuckDB and Spark cut
towards zero, like C, Java and most SQL databases. Polars rounds down, like
Python. The remainder follows from the choice, since `a = (a // b) * b + a % b`
must hold, so its sign follows the left operand in SQL and the right one in
Polars.

The last line is DuckDB on its own. `%` on doubles truncates, and `fmod`, which
shares its name with the C function that truncates, rounds down.

**Design choice**, and
[documented](https://duckdb.org/docs/2.0/sql/functions/numeric) by DuckDB for
both `//` and `%`.

### 127 + 1

<!-- examples/overflow.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT 127::TINYINT + 1::TINYINT")
spark("SELECT 127Y + 1Y")
polars(lambda: pl.DataFrame({"x": [127]}, {"x": pl.Int8}).select(pl.col("x") + 1))

rows = "(VALUES (9223372036854775807), (1)) t(x)"
duckdb(f"SELECT sum(x) FROM {rows}")
spark(f"SELECT sum(x) FROM {rows}")
polars(lambda: pl.DataFrame({"x": [2**63 - 1, 1]}).sum())
```

```text
DuckDB  raises Out of Range Error: Overflow in addition of INT8 (127 + 1)!
Spark   raises [BINARY_ARITHMETIC_OVERFLOW] 127S + 1S caused overflow
Polars  -128
DuckDB  9223372036854775808
Spark   raises [ARITHMETIC_OVERFLOW] overflow
Polars  -9223372036854775808
```

An 8-bit integer ends at 127. DuckDB and Spark raise. Polars wraps around to
the other end, like NumPy, because a check on every addition costs speed in the
loop that everything else depends on.

For `sum`, the three make three choices. DuckDB adds up in 128 bits, so a sum
of 64-bit integers has room to spare. Spark stays at 64 bits and raises. Polars
widens the small integer types to 64 bits, and at 64 bits it wraps: two
positive numbers, and a total of minus nine quintillion.

**Design choice.** The Polars docs mention the widening but not what happens
at 64 bits. If your sums may get there, cast to `Int128` first.

### 49 / 49 is almost 1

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

Dividing is slow and multiplying is fast. So when Polars divides a whole column
by one number, it computes `1 / 49` once and multiplies by that. `1 / 49` isn't
exact in binary, and 49 times the rounded value is a hair below 1.

For `/`, the error is in the sixteenth digit and nobody minds. `//` then rounds
the hair down to 0, and `%` reports a remainder of 49 after dividing by 49.
With a single row there is nothing to speed up, Polars really divides, and the
answer is 1.

**Design choice.** Reported as
[polars#30594](https://github.com/pola-rs/polars/issues/30594) and closed as
intended: Polars promises no exact floating-point results. On integer
columns, `//` and `%` are exact.

### Nobody agrees on how to round 2.675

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

Three engines, three different rows, and each has an argument.

The double written as `2.675` is really 2.67499999999999982, and `1.005` is
really 1.00499999999999989. DuckDB and Python round those exact values, so both
go down. Spark rounds the decimal number you see, so both go up. Polars
multiplies by 100, rounds to an integer and divides again. The multiplication
rounds too: 2.675 lands exactly on 267.5, and 1.005 lands just below 100.5.

For 2.5 there is no rounding error to blame. DuckDB and Spark round halves away
from zero, as taught in school. Polars and Python round them to the even
neighbour, as taught in statistics, because always going up adds a bias.

And then DuckDB's casts: `2.5` is a `DECIMAL` literal, and casting a decimal
rounds halves away from zero. Casting a double rounds them to even. So `2.5`
becomes 3 or 2, depending on what kind of 2.5 it is.

**Design choice**, all of it. Polars documents its default and takes
`mode="half_away_from_zero"`. For money, use decimals.

### The variance of two equal numbers is not a number

<!-- examples/huge_variance.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT var_pop(x) FROM (VALUES (1e308), (1e308)) t(x)")
spark("SELECT var_pop(x) FROM VALUES (1e308D), (1e308D) t(x)")
polars(lambda: pl.DataFrame({"x": [1e308, 1e308]}).select(pl.col("x").var(ddof=0)))
```

```text
DuckDB  0.0
Spark   0.0
Polars  nan
```

Two equal numbers have a variance of 0. Polars first adds them up to find the
mean, and `1e308 + 1e308` is more than a double can hold. The mean becomes
infinity, and everything after that is NaN. DuckDB and Spark update a running
mean, value by value, and never form the big sum.

**Bug**, if a small one. You need numbers around `1e308`, and the observable
universe has only about `1e80` atoms. We found no report of it.

### A column doesn't correlate with itself

<!-- examples/tiny_correlation.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

for x in (1e-100, 1e-200):
    duckdb(f"SELECT corr(x, x) FROM (VALUES ({x}), (-{x})) t(x)")
    spark(f"SELECT corr(x, x) FROM VALUES ({x}D), (-{x}D) t(x)")
    polars(lambda: pl.DataFrame({"x": [x, -x]}).select(pl.corr("x", "x")))
```

```text
DuckDB  1.0
Spark   raises [DIVIDE_BY_ZERO] Division by zero
Polars  nan
DuckDB  nan
Spark   NULL
Polars  nan
```

The correlation of a column with itself is 1, unless the numbers are tiny.

A correlation divides by `sqrt(var(x) * var(y))`. At `1e-100` each variance is
about `1e-200`, which a double can hold. Their product is about `1e-400`, which
it can't, so it becomes 0. Spark then divides by zero and says so. Polars
divides 0 by 0 and gets NaN. DuckDB computes `sqrt(var(x)) * sqrt(var(y))`,
which costs one more square root and gives the right answer.

At `1e-200` the variances themselves become 0 and the column looks constant.
A constant has no correlation, which DuckDB and Polars write as NaN. Spark
returns NULL, a guard that is
[new in 4.3](https://issues.apache.org/jira/browse/SPARK-58213).

**Bug** at `1e-100` in Spark and Polars, though a rare one: the trouble starts
at values around `1e-81`, where both say 0.9. We found no report of it.

## NaN and signed zero

### The maximum is not the largest value

<!-- examples/maximum_of_nan.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT max(x), 'nan'::DOUBLE > 'inf'::DOUBLE FROM (VALUES (1::DOUBLE), ('nan')) t(x)")
spark("SELECT max(x), double('nan') > double('inf') FROM VALUES (1D), (double('nan')) t(x)")

x = pl.col("x")
df = pl.DataFrame({"x": [1.0, float("nan")]})
polars(lambda: df.select(x.max(), bigger=pl.lit(float("nan")) > float("inf")))
polars(lambda: df.select(x.sort().last()))
```

```text
DuckDB  nan | true
Spark   nan | true
Polars  1.0 | true
Polars  nan
```

IEEE 754 says that NaN isn't equal to anything, itself included, and isn't
greater or smaller than anything either. That makes it impossible to sort, so
all three engines quietly disagree with IEEE 754: NaN is equal to itself and
greater than infinity.

DuckDB and Spark apply that to `max` as well. Polars doesn't. Its `max` skips
NaN like a missing value, while `sort` puts NaN last, so the maximum and the
last value of the sorted column are different numbers.

**Documented** in [Polars](https://docs.pola.rs/api/python/stable/reference/expressions/api/polars.Expr.max.html),
which has `nan_max` for the other answer. One NaN in a billion measurements
usually isn't the maximum anybody was looking for.

### NaN rounded down is zero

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

The 0 comes from Java, where casting NaN to a `long` gives 0. A
[comment in the source](https://github.com/apache/spark/blob/v4.3.0/sql/api/src/main/scala/org/apache/spark/sql/catalyst/util/MathUtils.scala#L126-L136)
says that this is kept on purpose, to match earlier versions, from when
overflow checks were
[added to `floor`](https://issues.apache.org/jira/browse/SPARK-58052) in 4.3.

**Design choice**, for compatibility. Changing it would break somebody's
nightly job.

### A lonely NaN is perfectly constant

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
population variance is 0, whatever the value. If the value is NaN, that turns
"no idea" into "no variation at all". With a second row, DuckDB does the
calculation, and the NaN is back.

**Bug**, reported as [duckdb#28329](https://github.com/duckdb/duckdb/issues/28329)
and open. It matters for `GROUP BY`, where groups of one row are common.

### Minus zero is not minus zero

<!-- examples/minus_zero.py -->
```python
from wtf import duckdb, spark

duckdb("SELECT -0.0, -(0.0::DOUBLE)")
spark("SELECT -0.0, -0.0D")

duckdb("SELECT min(x), max(x) FROM (VALUES (0::DOUBLE), (-(0::DOUBLE))) t(x)")
duckdb("SELECT min(x), max(x) FROM (VALUES (-(0::DOUBLE)), (0::DOUBLE)) t(x)")
```

```text
DuckDB  0.0 | -0.0
Spark   0.0 | -0.0
DuckDB  -0.0 | -0.0
DuckDB  0.0 | 0.0
```

In SQL, `0.0` is a `DECIMAL`. Decimals have only one zero, so `-0.0` is `0.0`.
Doubles have two, and negating a double zero gives the other one. Spark's `D`
suffix makes the literal a double.

The two zeros compare as equal, so neither is the minimum. DuckDB's `min` and
`max` keep the last of several equal values. Hence a column of both zeros has a
minimum equal to its maximum, and row order decides which zero you see.

**Design choice**, and invisible until you compute `1 / x` or compare
bytes.

## Decimals

### 2 = 1.5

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

Our favourite. To compare two decimals, an engine first gives them the same
type. A `DECIMAL(38, 0)` and a `DECIMAL(38, 10)` would need 48 digits to keep
everything, and all three engines stop at 38. Spark keeps the digits before the
point and gives up those after it. So 1.5 is rounded to 2, and then 2 equals 2.

It isn't only `=`. The same happens to `<`, `IN` and join keys, so a join
can match 2 with 1.5. Nothing warns you.

DuckDB keeps the digits after the point, and raises an error if the number then
has no room. Polars compares the exact values.

You need decimals with nearly 38 digits. That sounds exotic, but it is what
people declare when they don't want to think about the size.

**Bug**, [SPARK-62676](https://issues.apache.org/jira/browse/SPARK-62676), fixed
for Spark 4.4.0, which isn't out yet.

### -x is not 0 - x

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

A Spark decimal holds up to 38 digits. Under it is a Scala `BigDecimal`, whose
arithmetic rounds to 34 digits unless told otherwise. Subtraction tells it
otherwise. Negation forgot, so the last four digits turn into zeros. `abs`
negates negative numbers, so it has the same problem.

**Bug**, [SPARK-45438](https://issues.apache.org/jira/browse/SPARK-45438), fixed
for Spark 4.4.0. Numbers of up to 34 digits were never affected.

### The median isn't in the middle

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

The median of an even number of values lies halfway between the middle two.
Halfway between 1.5 and 1.6 is 1.55, but in DuckDB the median of a
`DECIMAL(2, 1)` is a `DECIMAL(2, 1)`, with one digit after the point. The rest
is cut off.

The last line is stranger: that median is larger than the maximum. For decimals
of this size, DuckDB interpolates in doubles, which have about 16 digits. These
numbers have 18.

**Bug** or design choice, depending on whom you ask. The truncation is reported
as [duckdb#30602](https://github.com/duckdb/duckdb/issues/30602) and open. Cast
to `DOUBLE` first if you want 1.55.

### The largest number is -1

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

`UHUGEINT` is DuckDB's unsigned 128-bit integer, and this is its largest value.
Arrow has no 128-bit integers. The closest type is a `decimal128`, which has the
same 128 bits but uses the first one for the sign. DuckDB copies the bits, and
all ones means -1.

**Bug**, [duckdb-python#568](https://github.com/duckdb/duckdb-python/issues/568),
open. It takes values of 2¹²⁷ or more, which is about `1.7e38`.

## Dates and times

### Add enough days and you travel back in time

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
It takes about 292,000 years to get there. The year should be 549605.

DuckDB raises when it runs out of dates.

**Bug** twice, and fixed twice: in Spark for 4.5.0
([SPARK-59859](https://issues.apache.org/jira/browse/SPARK-59859)) and in
Polars after 2.2.0 ([polars#31129](https://github.com/pola-rs/polars/pull/31129)).
Neither release is out yet.

### 1.5 seconds equals 1.5005 seconds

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
future may not fit there, and that is why Polars does it the other way round:
a slightly wrong comparison, or an overflow.

**Design choice**, with an open discussion in
[polars#22435](https://github.com/pola-rs/polars/issues/22435). It is easy to
meet: pandas, Spark and Parquet files don't all use the same unit.

### Casting a timestamp takes you to next year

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

Half a second before midnight on New Year's Eve, cast to whole seconds.
DuckDB rounds to the nearest second, and the nearest second is next year.
`date_trunc` cuts the fraction off and stays at the party.

Rounding is the more accurate of the two, and PostgreSQL's `timestamp(0)` does
the same. It is surprising because a cast to `DATE` cuts off, and because
Polars cuts off when it converts to a coarser unit.

**Design choice.** Use `date_trunc` when the year matters more than the
half second.

### Sunday is 0, 1, 6 or 7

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

20 December 2026 was a Sunday, and there are four ways to say so.

- DuckDB's `dayofweek` counts from Sunday = 0, like PostgreSQL.
- Spark's `dayofweek` counts from Sunday = 1, like MySQL and ODBC.
- Spark's `weekday` counts from Monday = 0, like Python.
- DuckDB's `isodow` and Polars's `weekday` count from Monday = 1, like
  ISO 8601.

So `dayofweek(d) = 1` is Monday in DuckDB and Sunday in Spark, and the query
runs on both.

**Documented** everywhere. Every one of these conventions is older than the
engines.

## NULL and nothing

### Where do NULLs go?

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

The SQL standard requires NULLs to be sorted to one end, and leaves the choice
of the end to the implementation. Three engines found three answers:

- DuckDB puts them last, whatever the direction.
- Polars puts them first, whatever the direction.
- Spark treats NULL as the smallest value, so it moves with the direction.

Add a `LIMIT 10` to a column with NULLs, and the engine decides which rows you
get.

**Documented** in all three. `NULLS FIRST`, `NULLS LAST` and `nulls_last=True`
settle it.

### The sum of nothing

<!-- examples/sum_of_nothing.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

query = "SELECT sum(x), max(x), array_agg(x) FROM (VALUES (1)) t(x) WHERE x > 1"
duckdb(query)
spark(query)

x = pl.col("x")
nothing = pl.DataFrame({"x": [1]}).filter(x > 1)
polars(lambda: nothing.select(x.sum(), max=x.max(), list=x.implode()))
```

```text
DuckDB  NULL | NULL | NULL
Spark   NULL | NULL | []
Polars  0 | NULL | []
```

No rows match. In SQL, the sum of no rows is NULL, which has annoyed people for
decades. Polars says 0, as a mathematician would, and as `sum([])` does in
Python. All agree that nothing has no maximum.

DuckDB also gives NULL for the list of no values, following the rule for
aggregates in SQL. Spark gives an empty list, which is what the values really
add up to. So Spark is a SQL engine for `sum` and a mathematician for lists.

**Documented**, and the SQL standard is behind most of it.

### NOT IN returns nothing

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

2 is not in the list (1, NULL), or is it? In SQL, NULL means "unknown", so the
unknown value might be 2. The answer is "unknown" too, and `WHERE` keeps only
rows that are certain. One NULL in the list, and `NOT IN` never returns a row.

Polars checks whether 2 is one of the values, finds that it isn't, and keeps it.

**Documented** as part of SQL for DuckDB and Spark, and a **design choice** in
Polars. In SQL, `NOT EXISTS` is the safer way to write it.

## Text

### Uppercase letters, and a family turned around

<!-- examples/sharp_s.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

query = "SELECT upper('straße'), length(upper('straße')), reverse('👩‍👩‍👧')"
duckdb(query)
spark(query)
s = pl.lit("straße").str.to_uppercase()
polars(lambda: pl.select(s, n=s.str.len_chars(), r=pl.lit("👩‍👩‍👧").str.reverse()))
```

```text
DuckDB  'STRAẞE' | 6 | '👩‍👩‍👧'
Spark   'STRASSE' | 7 | '👧‍👩‍👩'
Polars  'STRASSE' | 7 | '👩‍👩‍👧'
```

The German `ß` had no capital form for most of its life, so the uppercase of
`straße` is `STRASSE`, one letter longer. Spark and Polars follow the full
Unicode rules and do that. DuckDB maps one character to one character, so it
uses `ẞ`, which has been official in German since 2017. Both spellings are
correct German. They aren't equal.

The family emoji is five code points: woman, joiner, woman, joiner, girl. Spark
reverses code points, and the child moves to the front. DuckDB and Polars
reverse what a reader sees as one character, so there is nothing to reverse.

**Design choice** for the emoji. DuckDB's case mapping is discussed in
[duckdb#30208](https://github.com/duckdb/duckdb/issues/30208).

## The optimizer

An optimizer may change how a query runs but not what it returns. Errors are
the grey area: if a row is going to be thrown away, may it still blow up first?

### A filter copied to the wrong table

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

The query runs. Then we add a filter on `i`, whose values are 1 and 2, and it
fails with an overflow. Neither 1 + 1 nor 2 + 2 is that large.

Spark reasons that `i = k`, so whatever holds for `i` must hold for `k`. It
copies the filter to the other table, to drop rows before the join: `k + k > 1`.
That is clever, and normally a win. But `k` also contains the largest 64-bit
integer, on a row that the join would have dropped. Doubling that overflows.

**Bug**, [SPARK-60985](https://issues.apache.org/jira/browse/SPARK-60985), fixed
for Spark 4.4.0, which doesn't copy filters that can fail. Until then,
`spark.sql.constraintPropagation.enabled = false` turns the copying off.

### Joining an empty table divides by zero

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
query fails anyway. Add a row to `b` and it works.

DuckDB moves the filter below the join, into the scan of `a`, where it meets the
row with `x = 0`. When `b` has rows, DuckDB notices which keys it contains and
skips the other rows of `a` early, so the zero is gone before the division. When
`b` is empty, that step doesn't happen.

**Bug**, reported as [duckdb#29616](https://github.com/duckdb/duckdb/issues/29616)
and open. `nullif(x, 0)` makes the division safe wherever it runs.

### Two columns that work, but not together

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

Each column casts only the rows that hold a digit. Each works alone. Ask for
both in one query, and the cast fails on `'a'`, the row that both of them skip.

Polars notices that both columns contain the same cast and computes it only
once, before the `when`. Out there, nothing protects it from `'a'`.

**Bug**, [polars#30746](https://github.com/pola-rs/polars/issues/30746), open.
`cast(pl.Int64, strict=False)` gives NULL instead of an error and works in
both places.

## Reading files and tables

### The NaN that disappears in a file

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

The file has two values, 0.5 and NaN. All three engines count NaN as larger than
100, so one row matches. DuckDB and Spark find none, until DuckDB has copied the
file into a table.

A Parquet file stores the smallest and largest value of each column chunk, so
that readers can skip chunks. The format tells writers to leave NaN out of it.
This file therefore says "at most 0.5", and a reader looking for `x > 100`
skips the whole chunk, NaN included. The
[format](https://github.com/apache/parquet-format/blob/master/src/main/thrift/parquet.thrift)
also says that a reader looking for NaN should ignore these numbers.

`max(x)` on the file has the same problem in DuckDB: it answers 0.5.

**Documented** in [DuckDB](https://duckdb.org/docs/2.0/data/parquet/overview),
which has the option `can_have_nan`, off by default because skipping chunks is
what makes Parquet fast. Reported as
[duckdb#25521](https://github.com/duckdb/duckdb/issues/25521), open. Files
written by DuckDB itself are safe: it stores no minimum and maximum when there
is a NaN. For Spark we found no report. There,
`spark.sql.parquet.filterPushdown = false` finds the row.

### Three rows go missing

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

An Arrow table is a list of batches, and a batch may be empty. Filters produce
empty batches all the time. Spark reads the batches in turn and takes the first
empty one for the end of the table. Everything after it is gone, without an
error.

**Bug**, [SPARK-62956](https://issues.apache.org/jira/browse/SPARK-62956), open.
Until it is fixed, call `combine_chunks()` before you hand a table to Spark.

## Ibis

[Ibis](https://ibis-project.org) lets you write a query once and run it on many
engines. Its job is to hide everything above, and it hides a lot. These two got
through.

### One expression, two backends

<!-- examples/two_backends.py -->
```python
import ibis

t = ibis.memtable({"s": ["aXbXc", "héllo", None]})
expr = t.aggregate(
    replaced=t.s.replace("X", "-").min(),
    longest=t.s.length().max(),
    distinct=t.s.nunique(),
)
print("DuckDB ", ibis.duckdb.connect().to_pyarrow(expr).to_pylist())
print("Polars ", ibis.polars.connect().to_pyarrow(expr).to_pylist())
```

```text
DuckDB  [{'replaced': 'a-b-c', 'longest': 5, 'distinct': 2}]
Polars  [{'replaced': 'a-bXc', 'longest': 6, 'distinct': 3}]
```

The same expression, three differences:

- `replace` replaces every `X` on DuckDB and only the first on Polars. In
  Polars, `str.replace` means the first match, and the name for all of them is
  `str.replace_all`. SQL has only the one function, and it replaces them all.
- `length` of `héllo` is 5 characters on DuckDB and 6 bytes on Polars.
- `nunique` skips NULL on DuckDB, as SQL does, and counts it on Polars, as
  Polars does.

**Bug**, three times. `nunique` has an open fix in
[ibis#12038](https://github.com/ibis-project/ibis/pull/12038), and `length` is
discussed in [ibis#10029](https://github.com/ibis-project/ibis/issues/10029). We
found no report for `replace`.

### Now is not now

<!-- examples/now_and_now.py -->
```python
import ibis

t = ibis.memtable({"x": [1]})
expr = t.select(same=ibis.now() == ibis.now())
print("DuckDB ", ibis.duckdb.connect().to_pyarrow(expr).to_pylist())
print("Polars ", ibis.polars.connect().to_pyarrow(expr).to_pylist())
```

```text
DuckDB  [{'same': True}]
Polars  [{'same': False}]
```

In SQL, `CURRENT_TIMESTAMP` is fixed for the whole statement, so now is now.
Ibis's Polars backend asks Python for the time whenever it meets `now()` in the
expression, and between the two calls some microseconds pass.

**Bug**, philosophically the soundest one here. We found no report of it.
Compute `now()` once and pass it in.

## Contributing

Found another one? [CONTRIBUTING.md](CONTRIBUTING.md) says how to add it.
