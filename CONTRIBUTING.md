# Adding an example

An example belongs here if it is short, surprising and explainable. If two
engines give different answers to the same question, even better.

1. Write `examples/your_example.py`. Keep it to a few lines, and use `duckdb`,
   `spark` and `polars` from [wtf.py](wtf.py) where they fit:

   ```python
   import polars as pl
   from wtf import duckdb, polars, spark

   duckdb("SELECT 1 / 0")
   spark("SELECT 1 / 0")
   polars(lambda: pl.select(pl.lit(1) / 0))
   ```

   The output has to be the same on every run and every machine: no times, no
   paths, no row order that an engine doesn't promise.

2. Add an entry to `README.md` under the theme it fits. Leave the two blocks
   empty:

   ````markdown
   ### A title that makes people look twice

   <!-- examples/your_example.py -->
   ```python
   ```

   ```text
   ```
   ````

3. Let the example fill them in. Never type an output by hand.

   ```bash
   uv run --python 3.13 --with-requirements requirements.txt run.py --write your_example
   ```

4. Explain it below the blocks: what happens, why, and what to do instead. End
   with a verdict:

   - **Bug**: wrong by the engine's own standards. Link the report. If you
     found none, say so.
   - **Documented**: link the page.
   - **Design choice**: give the reason. There nearly always is one, and it is
     often performance or an older standard.

5. Add the title to the contents, and run everything:

   ```bash
   uv run --python 3.13 --with-requirements requirements.txt run.py
   ```

## House rules

- Joke about the behaviour, never about the people who built it.
- Don't exaggerate. If it takes a value of `1e308`, say so.
- Check the engine's documentation, source and issue tracker before you write
  "bug".
- Use default settings. If a setting changes the answer, mention it in the text.

## Moving to a new release

Change the versions in `requirements.in`, then compile them and see what broke:

```bash
uv pip compile --python-version 3.11 --no-header --no-annotate requirements.in -o requirements.txt
```

```bash
uv run --python 3.13 --with-requirements requirements.txt run.py
```

If an example was fixed, celebrate, and say "fixed in version X" in its entry or
remove it. Then update the versions and the date in the README, and run with
`--write`.
