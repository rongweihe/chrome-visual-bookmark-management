import sqlite3
from pathlib import Path

from app.config import DATA_DIR, DATABASE_PATH


def get_connection(database_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database(database_path: Path = DATABASE_PATH) -> None:
    with get_connection(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS bookmark_nodes (
                id TEXT PRIMARY KEY,
                parent_id TEXT REFERENCES bookmark_nodes(id) ON DELETE CASCADE,
                type TEXT NOT NULL CHECK(type IN ('folder', 'bookmark')),
                title TEXT NOT NULL,
                url TEXT,
                icon TEXT,
                add_date TEXT,
                last_modified TEXT,
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_bookmark_nodes_parent "
            "ON bookmark_nodes(parent_id, sort_order)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_bookmark_nodes_type "
            "ON bookmark_nodes(type)"
        )

