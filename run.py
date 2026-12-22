"""Run every example and compare what it prints with the two pages.

    python run.py                 check everything
    python run.py median sunday   print some, and check them
    python run.py --write         put the code and the real output into the pages

Each example is a file in examples/. README.md or OUTTAKES.md shows it after a line
`<!-- examples/NAME.py -->`, as a python block and then a text block.
"""

import contextlib
import difflib
import importlib.metadata
import io
import pathlib
import re
import runpy
import sys

ROOT = pathlib.Path(__file__).parent
PAGES = [ROOT / "README.md", ROOT / "OUTTAKES.md"]
BLOCK = re.compile(
    r"<!-- examples/(?P<name>\w+)\.py -->\n"
    r"```python\n(?P<code>.*?)```\n\n```text\n(?P<output>.*?)```\n",
    re.DOTALL,
)
ENGINES = ["duckdb", "polars", "pyspark", "ibis-framework", "pyarrow"]


def check_versions():
    """The outputs hold for the pinned versions, so refuse any others."""
    pins = dict(re.findall(r"^([\w-]+)(?:\[.*?\])?==(\S+)", (ROOT / "requirements.txt").read_text(), re.M))
    wrong = []
    for package in ENGINES:
        found = importlib.metadata.version(package)
        print(f"{package} {found}")
        if found != pins[package]:
            wrong.append(f"{package} is {found}, requirements.txt pins {pins[package]}")
    if wrong:
        sys.exit("\n".join(wrong))


def run(name):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        runpy.run_path(str(ROOT / "examples" / f"{name}.py"), run_name="__main__")
    return "".join(line.rstrip() + "\n" for line in output.getvalue().splitlines())


def main():
    sys.path.insert(0, str(ROOT))
    write = "--write" in sys.argv
    chosen = [argument for argument in sys.argv[1:] if argument != "--write"]
    check_versions()

    pages = {path: path.read_text() for path in PAGES}
    everything = "\n".join(pages.values())
    shown = [match["name"] for match in BLOCK.finditer(everything)]
    files = {path.stem for path in (ROOT / "examples").glob("*.py")}
    failed = [f"{name}: on neither page" for name in sorted(files - set(shown))]
    failed += [f"{name}: shown {shown.count(name)} times" for name in files if shown.count(name) > 1]
    marked = re.findall(r"<!-- examples/(\w+)\.py -->", everything)
    failed += [f"{name}: no python and text block after its marker" for name in marked if name not in shown]
    failed += [f"{name}: no such example" for name in chosen if name not in shown]

    def visit(match):
        name = match["name"]
        if chosen and name not in chosen:
            return match[0]
        code, output = (ROOT / "examples" / f"{name}.py").read_text(), run(name)
        if write:
            print(f"wrote  {name}")
            return f"<!-- examples/{name}.py -->\n```python\n{code}```\n\n```text\n{output}```\n"
        same = (match["code"], match["output"]) == (code, output)
        if chosen:
            print(f"\n{output}")
        print(f"{'ok' if same else 'FAILED':<7}{name}")
        if not same:
            failed.append(f"{name}: the page differs from the example")
            before, after = (match["code"] + match["output"]).splitlines(), (code + output).splitlines()
            print("\n".join(difflib.unified_diff(before, after, "page", "real", lineterm="")))
        return match[0]

    for path, page in pages.items():
        updated = BLOCK.sub(visit, page)
        if write:
            path.write_text(updated)
    if failed:
        sys.exit("\n".join(["", *failed]))
    print("all good" if not write else "pages updated")


if __name__ == "__main__":
    main()
