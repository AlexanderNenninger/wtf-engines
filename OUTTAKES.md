# Outtakes

Twelve examples that didn't fit [the story](README.md), in no particular order.
The same rules apply: `run.py` checks every output on this page, too.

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

### The first element is the second

<!-- examples/first_element.py -->
```python
import polars as pl
from wtf import duckdb, polars, spark

duckdb("SELECT ['a', 'b', 'c'][1], ['a', 'b', 'c'][0], ['a', 'b', 'c'][-1]")
spark("SELECT array('a', 'b', 'c')[1], element_at(array('a', 'b', 'c'), 1)")
spark("SELECT array('a', 'b', 'c')[-1]")
abc = pl.DataFrame({"x": [["a", "b", "c"]]})
polars(lambda: abc.select(pl.col("x").list.get(1), last=pl.col("x").list.get(-1)))
```

```text
DuckDB  'a' | NULL | 'c'
Spark   'b' | 'a'
Spark   raises [INVALID_ARRAY_INDEX] The index -1 is out of bounds
Polars  'b' | 'c'
```

`[1]` is the first element in DuckDB and the second in Spark and Polars. DuckDB
counts from 1, like PostgreSQL, and the others from 0, like Java and Python.
Spark's `element_at` counts from 1 again.

From the other end, -1 is the last element in DuckDB and Polars and an error in
Spark's brackets. Element 0 doesn't exist in DuckDB, which gives you a NULL and
no hint.

**Documented** in all three.

### Equal to the same date, but not to each other

<!-- examples/three_dates.py -->
```python
from datetime import date

import polars as pl
from wtf import duckdb, polars, spark

query = """
    SELECT DATE '2026-12-01' = '2026-12-1',
           DATE '2026-12-01' = '2026-12-01',
           '2026-12-1' = '2026-12-01'
"""
duckdb(query)
spark(query)
polars(lambda: pl.LazyFrame({"d": [date(2026, 12, 1)]}).select(pl.col("d") == "2026-12-01"))
```

```text
DuckDB  true | true | false
Spark   true | true | false
Polars  raises InvalidOperationError: cannot compare 'date/datetime/time' to a string value (create native python { 'date', 'datetime'…
```

The first two columns say that both texts equal the same date. The third says
that they don't equal each other.

Next to a date, a text is read as a date, and `2026-12-1` is a fine way to write
one. Next to another text, it is only text. So `day > '2026-9-1'` works on a
column of dates and finds nothing in 2026 on a column of text, where `09`, `10`
and `12` all come before `9`. Polars doesn't compare dates with text.

**Documented** as implicit casts, in
[DuckDB](https://duckdb.org/docs/2.0/sql/data_types/typecasting) and
[Spark](https://spark.apache.org/docs/4.3.0/sql-ref-ansi-compliance.html).

### 'null' is not NULL

<!-- examples/json_null.py -->
```python
from wtf import duckdb, spark

spark("""
    SELECT get_json_object('{"a": null}', '$.a') IS NULL,
           get_json_object('[null]', '$[0]') IS NULL,
           get_json_object('[null]', '$[0]')
""")
duckdb("""SELECT ('{"a": null}'::JSON ->> '$.a') IS NULL, ('[null]'::JSON ->> '$[0]') IS NULL""")
```

```text
Spark   true | false | 'null'
DuckDB  true | true
```

A JSON null in a field is NULL in Spark. A JSON null in a list is a text of four
letters.

The code that looks up a field checks for null. The code that looks up a
position in a list doesn't, and copies the word.

**Bug**, [SPARK-60785](https://issues.apache.org/jira/browse/SPARK-60785), open.

## Ibis

[Ibis](https://ibis-project.org) lets you write a query once and run it on many
engines. Its job is to hide everything in the story, and it hides a lot. These
two got through, in Ibis 12.0.0.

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
