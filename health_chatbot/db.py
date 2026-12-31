"""Tiny database layer: MySQL for production, SQLite for quick demos/tests."""
import sqlite3
import config


def get_conn():
    if config.DB_TYPE == "sqlite":
        conn = sqlite3.connect(config.SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    import mysql.connector
    return mysql.connector.connect(**config.MYSQL)


def query(sql, params=(), commit=False):
    """Run a query. SELECT -> list of dicts. commit=True -> returns lastrowid."""
    sqlite = config.DB_TYPE == "sqlite"
    if sqlite:
        sql = sql.replace("%s", "?")
    conn = get_conn()
    try:
        cur = conn.cursor() if sqlite else conn.cursor(dictionary=True, buffered=True)
        cur.execute(sql, tuple(params))
        if commit:
            conn.commit()
            return cur.lastrowid
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()
