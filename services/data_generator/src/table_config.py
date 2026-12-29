"""Reads and changes data_generator.table_config, which says which tables are paused."""


def paused_tables(connection):
    rows = connection.execute(
        "SELECT table_name FROM data_generator.table_config WHERE is_paused"
    )
    return {row[0] for row in rows}


def set_paused(connection, table_names, is_paused):
    with connection.transaction():
        for name in table_names:
            connection.execute(
                """
                INSERT INTO data_generator.table_config (table_name, is_paused)
                VALUES (%s, %s)
                ON CONFLICT (table_name) DO UPDATE
                SET is_paused = excluded.is_paused, updated_at = now()
                """,
                (name, is_paused),
            )
