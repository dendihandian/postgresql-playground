---
name: cli-tables
description: How Python command line apps in this repository print tables, using the tabulate package with an outer border and no lines between rows. Use when writing or changing a Python CLI command or script that prints rows, lists with several fields, or other table-like output.
---

# Tables in Python command line apps

Print table-like output with [tabulate](https://github.com/astanin/python-tabulate),
always with `tablefmt="simple_outline"`. It draws a border around the table, between
columns and under the header, but not between rows:

```text
┌──────────────┬─────────┬────────────┐
│ Table        │ State   │   Rows/min │
├──────────────┼─────────┼────────────┤
│ product      │ active  │          6 │
│ user_traffic │ paused  │         60 │
└──────────────┴─────────┴────────────┘
```

Do not use formats that draw lines between rows (`grid`, `simple_grid`,
`rounded_grid`, `fancy_grid`) or that have no outer border (`simple`, `plain`,
`github`). Do not align columns by hand or use another table library, such as
`rich.table`.

## Usage

```python
import typer
from tabulate import tabulate


def print_table(rows, headers):
    typer.echo(tabulate(rows, headers=headers, tablefmt="simple_outline"))
```

Use `print` instead of `typer.echo` in apps without Typer. If an app prints more
than one table, share one helper like this, so the format is set in one place.

- Always give headers, in sentence case.
- If there are no rows, print a short message instead of an empty table.
- Pass `disable_numparse=True`, or a list of column indexes, for text that looks
  like a number, such as migration ids and barcodes. Otherwise tabulate aligns it
  as a number and may reformat it.
- Pass `missingval="-"` when values can be `None`.
- Pass `maxcolwidths` for columns with long text, so rows wrap.

## When not to use a table

Print plain text for single values, confirmations and errors. Send errors to stderr.
If a command has a machine-readable option, such as `--json`, print only that data.

## Dependency

Add `tabulate` to the app's own dependencies. For services that use uv, follow the
`python-slim-uv` skill, then rebuild the image.
