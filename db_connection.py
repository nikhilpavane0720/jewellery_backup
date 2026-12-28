
import os
import sys
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path
from datetime import datetime


def get_app_data_dir():
    app_data = Path(
        os.environ.get("LOCALAPPDATA", str(Path.home()))
    ) / "JewelleryShop"
    app_data.mkdir(parents=True, exist_ok=True)
    return app_data


def get_database_path():
    app_data = get_app_data_dir()
    db_path = app_data / "jewellery.db"

    if not db_path.exists():
        if getattr(sys, "frozen", False):
            resource_dir = Path(sys._MEIPASS)
        else:
            resource_dir = Path(__file__).resolve().parent

        bundled_db = resource_dir / "database" / "jewellery.db"
        if bundled_db.is_file():
            # Build a complete SQLite snapshot before publishing it. A second
            # process that initialized the database first keeps its own copy.
            with tempfile.TemporaryDirectory(dir=app_data) as stage:
                snapshot = Path(stage) / db_path.name
                with closing(sqlite3.connect(bundled_db.as_uri() + "?mode=ro", uri=True)) as source:
                    with closing(sqlite3.connect(snapshot)) as target:
                        source.backup(target)
                try:
                    os.link(snapshot, db_path)
                except FileExistsError:
                    pass

    return str(db_path)


def connect_database(path):
    conn = sqlite3.connect(path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
    except sqlite3.Error:
        conn.close()
        raise
    return conn


@contextmanager
def schema_transaction(conn):
    with closing(conn), conn:
        conn.execute("BEGIN IMMEDIATE")
        yield conn


class Database:

    def __init__(self):
        self.db_name = get_database_path()
        self.create_tables()

    def connect(self):
        # Connect to the permanent database path.
        return connect_database(self.db_name)

    def create_tables(self):
        with schema_transaction(self.connect()) as conn:
            cursor = conn.cursor()
            new_users_table = cursor.execute("""
                SELECT 1 FROM sqlite_master
                WHERE type = 'table' AND name = 'users' COLLATE NOCASE
            """).fetchone() is None

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    full_name TEXT,
                    role TEXT,
                    created_date TEXT,
                    status INTEGER DEFAULT 1
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action TEXT,
                    module TEXT,
                    timestamp TEXT
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS Billing_info (
                    ID INTEGER PRIMARY KEY AUTOINCREMENT,
                    "Shop Name" TEXT NOT NULL,
                    "Shop Address" TEXT,
                    "Contact No" TEXT,
                    "GST No" TEXT
                )
            """)

            if new_users_table:
                cursor.execute("""
                    INSERT INTO users (username, password, full_name, role, created_date)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    "admin", "admin123", "Administrator", "Admin",
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ))

    def validate_login(self, username, password):
        conn = self.connect()

        try:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT *
                FROM users
                WHERE username = ?
                  AND password = ?
                  AND status = 1
            """, (username, password))

            user = cursor.fetchone()

            return user

        finally:
            conn.close()
