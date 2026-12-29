"""Small ClickHouse helpers shared by the collectors."""


def insert_row(client, table: str, row: dict) -> None:
    """
    Insert one record given as a dict.

    clickhouse_connect's insert() wants rows as sequences plus the column names;
    it does not accept dicts, so we split the dict here in one place.
    """
    columns = list(row)
    client.insert(table, [[row[c] for c in columns]], column_names=columns)
