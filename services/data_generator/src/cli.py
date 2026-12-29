"""Command line tool for the data generator. Run `python cli.py --help`."""

from typing import Annotated, Literal

import psycopg
import typer
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, pool, text
from sqlalchemy.exc import OperationalError
from tabulate import tabulate

import version_table
from generator import ALEMBIC_INI, APPLICATION_NAME, connect
from table_config import paused_tables, set_paused
from tables import TABLE_NAMES

app = typer.Typer(
    help="Manage the data generator: its tables and database migrations.",
    no_args_is_help=True,
    add_completion=False,
)
config = Config(ALEMBIC_INI)
scripts = ScriptDirectory.from_config(config)


def read_database():
    """Return the current revision, and whether the generator is connected."""
    # Connection settings come from the PG* environment variables.
    engine = create_engine(
        "postgresql+psycopg://", poolclass=pool.NullPool, connect_args={"connect_timeout": 5}
    )
    try:
        with engine.connect() as connection:
            version_table.prepare(connection, [m.revision for m in scripts.walk_revisions()])
            revision = MigrationContext.configure(
                connection, opts={"version_table_schema": version_table.SCHEMA}
            ).get_current_revision()
            generator_connected = connection.scalar(
                text(
                    "SELECT EXISTS (SELECT FROM pg_stat_activity"
                    " WHERE application_name = :name AND datname = current_database())"
                ),
                {"name": APPLICATION_NAME},
            )
    except OperationalError as error:
        typer.echo(f"Could not connect to the database: {error.orig}", err=True)
        raise typer.Exit(1)
    return revision, generator_connected


def applied(revision):
    """Return the applied migrations, newest first."""
    return list(scripts.iterate_revisions(revision, "base")) if revision else []


def print_table(rows, headers):
    # disable_numparse keeps the zeros at the start of revisions like 0001.
    typer.echo(tabulate(rows, headers, tablefmt="simple_outline", disable_numparse=True))


def describe(migration):
    return f"{migration.revision}  {migration.doc}"


@app.command()
def status():
    """List all migrations and whether they are applied."""
    revision, _ = read_database()
    done = {migration.revision for migration in applied(revision)}
    rows = [
        (m.revision, m.doc, "applied" if m.revision in done else "pending")
        for m in reversed(list(scripts.walk_revisions()))
    ]
    print_table(rows, headers=["Revision", "Description", "State"])


@app.command()
def migrate():
    """Apply all pending migrations."""
    revision, _ = read_database()
    done = {migration.revision for migration in applied(revision)}
    pending = [m for m in reversed(list(scripts.walk_revisions())) if m.revision not in done]
    if not pending:
        typer.echo("Nothing to apply. The database is up to date.")
        return
    command.upgrade(config, "head")
    for migration in pending:
        typer.echo(f"Applied  {describe(migration)}")


@app.command()
def rollback(
    steps: Annotated[int, typer.Option(min=1, help="How many migrations to undo.")] = 1,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Do not ask to confirm.")] = False,
):
    """Undo the latest migrations. This can delete tables and their data."""
    revision, generator_connected = read_database()
    if generator_connected:
        typer.echo(
            "The generator is running and would apply the migrations again. Stop it first:\n"
            "  docker compose stop data_generator",
            err=True,
        )
        raise typer.Exit(1)

    migrations = applied(revision)
    if not migrations:
        typer.echo("Nothing to undo. No migrations are applied.")
        return
    if steps > len(migrations):
        typer.echo(f"Only {len(migrations)} migration(s) are applied.", err=True)
        raise typer.Exit(1)

    undo = migrations[:steps]
    typer.echo("This will undo:")
    for migration in undo:
        typer.echo(f"  {describe(migration)}")
    if not yes:
        typer.confirm("Tables or columns they added are deleted with their data. Continue?", abort=True)

    target = migrations[steps].revision if steps < len(migrations) else "base"
    command.downgrade(config, target)
    for migration in undo:
        typer.echo(f"Undone  {describe(migration)}")


def update_config(tables, is_paused=None):
    """Pause or resume tables, then list them all. Changes nothing without is_paused."""
    try:
        with connect() as connection:
            if is_paused is not None:
                set_paused(connection, tables or TABLE_NAMES, is_paused)
            paused = paused_tables(connection)
    except psycopg.errors.UndefinedTable:
        typer.echo("The settings table does not exist yet. Run `migrate` first.", err=True)
        raise typer.Exit(1)
    except psycopg.OperationalError as error:
        typer.echo(f"Could not connect to the database: {error}", err=True)
        raise typer.Exit(1)
    rows = [(name, "paused" if name in paused else "active") for name in TABLE_NAMES]
    print_table(rows, headers=["Table", "State"])


Tables = Annotated[
    list[Literal[*TABLE_NAMES]] | None,
    typer.Argument(help="Tables to change. All of them if none is given."),
]


@app.command()
def tables():
    """List the tables and whether they are paused."""
    update_config(None)


@app.command()
def pause(tables: Tables = None):
    """Stop adding rows to tables until they are resumed."""
    update_config(tables, True)


@app.command()
def resume(tables: Tables = None):
    """Start adding rows to paused tables again."""
    update_config(tables, False)


if __name__ == "__main__":
    app()
