"""Small shared reads. Table and key names are owned by application code."""
from psycopg import sql


def one(connection, table, key, value):
    statement = sql.SQL("SELECT * FROM {} WHERE {}=%s").format(sql.Identifier(table), sql.Identifier(key))
    return connection.execute(statement, (value,)).fetchone()


def by_ids(connection, table, key, values):
    identifiers = list(set(values))
    if not identifiers:
        return {}
    statement = sql.SQL("SELECT * FROM {} WHERE {}=ANY(%s)").format(sql.Identifier(table), sql.Identifier(key))
    return {row[key]: row for row in connection.execute(statement, (identifiers,))}
