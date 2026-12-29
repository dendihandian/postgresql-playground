"""What every generated table has in common."""

from psycopg import sql


class Table:
    """Subclass this for each table: set `name` and write `new_row`.

    The table needs an `id` column that only increases.
    """

    schema = "api"
    name = None
    # Check the row limit once per this many inserts.
    trim_every = 1

    def __init__(self, rows_per_minute, max_rows):
        if rows_per_minute < 0:
            raise ValueError(f"The rate for {self.name} must be 0 (none) or more")
        if max_rows < 0:
            raise ValueError(f"The row limit for {self.name} must be 0 (no limit) or more")
        self.rows_per_minute = rows_per_minute
        self.max_rows = max_rows
        self.rows_inserted = 0
        self.identifier = sql.Identifier(self.schema, self.name)

    def prepare(self, connection):
        """Load anything needed from the database. Runs after every connect."""

    def new_row(self):
        """Return the next row as a dict of column names and values."""
        raise NotImplementedError

    def insert(self, connection):
        row = self.new_row()
        statement = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING id").format(
            self.identifier,
            sql.SQL(", ").join(map(sql.Identifier, row)),
            sql.SQL(", ").join(map(sql.Placeholder, row)),
        )
        row_id = connection.execute(statement, row).fetchone()[0]
        if self.max_rows and self.rows_inserted % self.trim_every == 0:
            # Ids only increase, so this keeps the newest rows.
            connection.execute(
                sql.SQL("DELETE FROM {} WHERE id <= %s").format(self.identifier),
                (row_id - self.max_rows,),
            )
        self.rows_inserted += 1
        return row_id

    def status(self):
        return {
            "rows_per_minute": round(self.rows_per_minute, 2),
            "max_rows": self.max_rows,
            "rows_inserted_since_start": self.rows_inserted,
        }
