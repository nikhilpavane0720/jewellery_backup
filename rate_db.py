import sqlite3
from datetime import datetime

from db_connection import connect_database, get_database_path, schema_transaction


class RateDB:

    def __init__(self):
        self.db_name = get_database_path()
        self.create_tables()

    def connect(self):
        return connect_database(self.db_name)

    def create_tables(self):
        with schema_transaction(self.connect()) as conn:
            cur = conn.cursor()

            self.ensure_rates_logs_table(cur)
            self.ensure_rates_table(cur)

            cur.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_rates_metal_purity
            ON rates(metal_name, purity)
            """)

    def ensure_rates_logs_table(self, cur):
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='rates_logs'")
        if not cur.fetchone():
            cur.execute("""
            CREATE TABLE rates_logs(
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                metal_name TEXT NOT NULL,
                purity TEXT NOT NULL,
                old_price REAL,
                new_price REAL NOT NULL,
                updated_at TEXT NOT NULL
            )
            """)
            return

        cur.execute("PRAGMA table_info(rates_logs)")
        columns = [column[1] for column in cur.fetchall()]
        required = {'metal_name', 'purity', 'old_price', 'new_price', 'updated_at'}
        if required.issubset(set(columns)):
            return

        aliases = {
            "purity": ("TEXT", ("new_purity", "old_purity")),
            "old_price": ("REAL", ("old_rate",)),
            "new_price": ("REAL", ("new_rate",)),
        }
        for name, (column_type, legacy_names) in aliases.items():
            if name in columns:
                continue
            cur.execute(f"ALTER TABLE rates_logs ADD COLUMN {name} {column_type}")
            source = next((column for column in legacy_names if column in columns), None)
            if source:
                cur.execute(f"UPDATE rates_logs SET {name} = {source}")

    def ensure_rates_table(self, cur):
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='rates'")
        if not cur.fetchone():
            cur.execute("""
            CREATE TABLE rates(
                rate_id INTEGER PRIMARY KEY AUTOINCREMENT,
                metal_name TEXT NOT NULL,
                purity TEXT NOT NULL,
                price_per_gram REAL NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(metal_name, purity)
            )
            """)
            return

        cur.execute("PRAGMA table_info(rates)")
        columns = {column[1] for column in cur.fetchall()}
        required = {"metal_name", "purity", "price_per_gram", "updated_at"}
        missing = required - columns
        if missing:
            raise sqlite3.OperationalError(f"Unsupported rates schema. Missing columns: {', '.join(sorted(missing))}")

    def get_rate(self, metal, purity):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT price_per_gram
        FROM rates
        WHERE metal_name=? AND purity=?
        """, (metal, purity))

        row = cur.fetchone()
        conn.close()

        if row:
            return row[0] if row[0] is not None else 0

        return 0

    def get_all_rates(self):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        SELECT metal_name,
               purity,
               price_per_gram,
               updated_at
        FROM rates
        ORDER BY metal_name, purity DESC
        """)

        rows = cur.fetchall()
        conn.close()

        return rows

    def add_or_update_rate(self, metal, purity, price_per_gram):
        with schema_transaction(self.connect()) as conn:
            cur = conn.cursor()

            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cur.execute("""
            SELECT price_per_gram
            FROM rates
            WHERE metal_name=? AND purity=?
            """, (metal, purity))

            existing = cur.fetchone()
            old_price = existing[0] if existing else None

            cur.execute("""
            INSERT INTO rates (metal_name, purity, price_per_gram, updated_at)
            VALUES (?,?,?,?)
            ON CONFLICT(metal_name, purity)
            DO UPDATE SET price_per_gram=excluded.price_per_gram,
                          updated_at=excluded.updated_at
            """, (metal, purity, price_per_gram, now))

            log_values = {
                "metal_name": metal, "purity": purity, "old_price": old_price,
                "new_price": price_per_gram, "updated_at": now,
            }
            legacy_values = {
                "old_purity": purity, "new_purity": purity,
                "old_rate": old_price, "new_rate": price_per_gram,
            }
            for _, name, _, required, _, _ in cur.execute("PRAGMA table_info(rates_logs)"):
                if name in legacy_values:
                    value = legacy_values[name]
                    log_values[name] = 0 if required and value is None else value
            placeholders = ", ".join("?" for _ in log_values)
            cur.execute(
                f"INSERT INTO rates_logs ({', '.join(log_values)}) VALUES ({placeholders})",
                tuple(log_values.values()),
            )

    def delete_rate(self, metal, purity):
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("""
        DELETE FROM rates
        WHERE metal_name=? AND purity=?
        """, (metal, purity))

        conn.commit()
        conn.close()
