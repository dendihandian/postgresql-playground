"""Command line tool for the database migrations. Run `python cli.py --help`."""

from typing import Annotated

import typer
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, pool, text
from sqlalchemy.exc import OperationalError

from generator import ALEMBIC_INI, APPLICATION_NAME

app = typer.Typer(
    help="Manage the data generator's database migrations.",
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
            revision = MigrationContext.configure(connection).get_current_revision()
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


def describe(migration):
    return f"{migration.revision}  {migration.doc}"


@app.command()
def status():
    """List all migrations and whether they are applied."""
    revision, _ = read_database()
    done = {migration.revision for migration in applied(revision)}
    for migration in reversed(list(scripts.walk_revisions())):
        state = "applied" if migration.revision in done else "pending"
        typer.echo(f"{state}  {describe(migration)}")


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


if __name__ == "__main__":
    app()
