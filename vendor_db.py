import math
from datetime import datetime

from db_connection import connect_database, get_database_path, schema_transaction


class VendorDB:

    def __init__(self):
        self.db_name = get_database_path()
        self.create_table()

    def connect(self):
        return connect_database(self.db_name)

    @staticmethod
    def validate_contact_number(contact):
        contact = str(contact).strip() if contact is not None else ""

        if not contact:
            return False, "Contact number is required."

        if not contact.isdigit():
            return False, "Contact number must contain only digits."

        if len(contact) != 10:
            return False, "Contact number must be exactly 10 digits."

        return True, ""

    def create_table(self):
        with schema_transaction(self.connect()) as conn:
            cursor = conn.cursor()

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS vendors(
                           vendor_id INTEGER PRIMARY KEY AUTOINCREMENT,
                           vendor_name TEXT NOT NULL,
                           contact TEXT UNIQUE,
                           address TEXT,
                           created_date TEXT
                           )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS vendor_gold_transactions(
                transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id INTEGER NOT NULL,
                gold_given REAL NOT NULL DEFAULT 0,
                gold_taken REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """)

    def add_vendor(self, name, contact, address):
        is_valid, message = self.validate_contact_number(contact)
        if not is_valid:
            raise ValueError(message)

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
                       INSERT INTO vendors
                       (vendor_name, contact, address, created_date)
                       VALUES (?, ?, ?, ?)
                       """, (
                           name,
                           contact,
                           address,
                           datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                           ))

        conn.commit()
        vendor_id = cursor.lastrowid
        conn.close()

        return vendor_id

    def get_vendors(self):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM vendors
        ORDER BY vendor_id DESC
        """)

        rows = cursor.fetchall()

        conn.close()

        return rows

    def get_vendor_summaries(self):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("PRAGMA table_info(vendors)")
        vendor_columns = {row[1] for row in cursor.fetchall()}
        gold_given_column = next(
            (
                column for column in (
                    "gold_given",
                    "gold_given_weight",
                    "gold_weight_given",
                )
                if column in vendor_columns
            ),
            None
        )
        gold_given_expression = f'COALESCE(v."{gold_given_column}", 0)' if gold_given_column else "0"

        cursor.execute("""
        SELECT 1
        FROM sqlite_master
        WHERE type='table' AND name='order_items'
        """)
        has_order_items = cursor.fetchone() is not None
        cursor.execute("""
        SELECT 1
        FROM sqlite_master
        WHERE type='table' AND name='barcode_items'
        """)
        has_barcode_items = cursor.fetchone() is not None
        cursor.execute("""
        SELECT 1
        FROM sqlite_master
        WHERE type='table' AND name='pre_orders'
        """)
        has_pre_orders = cursor.fetchone() is not None
        cursor.execute("""
        SELECT 1
        FROM sqlite_master
        WHERE type='table' AND name='inventory'
        """)
        has_inventory = cursor.fetchone() is not None

        order_exchange_expression = "0"
        if has_order_items:
            cursor.execute("PRAGMA table_info(order_items)")
            order_columns = {row[1] for row in cursor.fetchall()}
            if {"exchange_vendor_name", "exchange_gold_weight"}.issubset(order_columns):
                order_exchange_expression = """COALESCE((
                    SELECT SUM(oi.exchange_gold_weight)
                    FROM order_items oi
                    WHERE LOWER(TRIM(COALESCE(oi.exchange_vendor_name, ''))) =
                          LOWER(TRIM(v.vendor_name))
                ), 0)"""

        preorder_exchange_expression = "0"
        if has_pre_orders:
            cursor.execute("PRAGMA table_info(pre_orders)")
            preorder_columns = {row[1] for row in cursor.fetchall()}
            if {"exchange_vendor_name", "exchange_gold_weight"}.issubset(preorder_columns):
                preorder_exchange_expression = """COALESCE((
                    SELECT SUM(p.exchange_gold_weight)
                    FROM pre_orders p
                    WHERE LOWER(TRIM(COALESCE(p.exchange_vendor_name, ''))) =
                          LOWER(TRIM(v.vendor_name))
                ), 0)"""

        sold_quantity_expression = (
            """(
                SELECT COUNT(DISTINCT oi.barcode_id)
                FROM order_items oi
                JOIN barcode_items bi ON bi.barcode_id = oi.barcode_id
                WHERE bi.product_id = i.product_id
            )"""
            if has_order_items and has_barcode_items
            else "COALESCE(i.sold, 0)"
        )
        gold_inventory_expression = (
            f"""COALESCE((
                SELECT SUM(
                    COALESCE(i.net_weight, 0) *
                    (COALESCE(i.quantity, 0) + {sold_quantity_expression})
                )
                FROM inventory i
                WHERE LOWER(TRIM(COALESCE(i.vendor_name, ''))) =
                      LOWER(TRIM(v.vendor_name))
                  AND LOWER(TRIM(COALESCE(i.metal, ''))) = 'gold'
            ), 0)"""
            if has_inventory else "0"
        )
        cursor.execute(f"""
        SELECT
            v.vendor_id,
            v.vendor_name,
            v.contact,
            v.address,
            v.created_date,
            {gold_given_expression} + COALESCE((
                {order_exchange_expression}
            ), 0) + COALESCE((
                {preorder_exchange_expression}
            ), 0) + COALESCE((
                SELECT SUM(t.gold_given)
                FROM vendor_gold_transactions t
                WHERE t.vendor_id = v.vendor_id
            ), 0),
            {gold_inventory_expression} + COALESCE((
                SELECT SUM(t.gold_taken)
                FROM vendor_gold_transactions t
                WHERE t.vendor_id = v.vendor_id
            ), 0)
        FROM vendors v
        ORDER BY v.vendor_id DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return rows

    def add_gold_transaction(self, vendor_id, gold_given, gold_taken):
        gold_given = float(gold_given or 0)
        gold_taken = float(gold_taken or 0)
        if not math.isfinite(gold_given) or not math.isfinite(gold_taken):
            raise ValueError("Gold weights must be finite numbers.")
        if gold_given < 0 or gold_taken < 0:
            raise ValueError("Gold weights cannot be negative.")
        if gold_given == 0 and gold_taken == 0:
            raise ValueError("Enter Gold Given or Gold Taken.")

        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT vendor_id FROM vendors WHERE vendor_id=?",
            (vendor_id,)
        )
        if not cursor.fetchone():
            conn.close()
            raise ValueError("Selected vendor was not found.")

        cursor.execute("""
        INSERT INTO vendor_gold_transactions
            (vendor_id, gold_given, gold_taken, created_at)
        VALUES (?, ?, ?, ?)
        """, (
            vendor_id,
            gold_given,
            gold_taken,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ))
        conn.commit()
        conn.close()

    def get_vendor_inventory_details(self, vendor_name):
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT 1
        FROM sqlite_master
        WHERE type='table' AND name='order_items'
        """)
        has_order_items = cursor.fetchone() is not None
        cursor.execute("""
        SELECT 1
        FROM sqlite_master
        WHERE type='table' AND name='barcode_items'
        """)
        has_barcode_items = cursor.fetchone() is not None

        sold_quantity_expression = (
            """(
                SELECT COUNT(DISTINCT oi.barcode_id)
                FROM order_items oi
                JOIN barcode_items bi ON bi.barcode_id = oi.barcode_id
                WHERE bi.product_id = i.product_id
            )"""
            if has_order_items and has_barcode_items
            else "COALESCE(i.sold, 0)"
        )
        cursor.execute(f"""
        SELECT
            i.product_name,
            i.net_weight,
            COALESCE(i.net_weight, 0) *
                (COALESCE(i.quantity, 0) + {sold_quantity_expression}),
            i.quantity,
            {sold_quantity_expression},
            i.created_date
        FROM inventory i
        WHERE LOWER(TRIM(COALESCE(i.vendor_name, ''))) =
              LOWER(TRIM(?))
        ORDER BY i.inventory_id DESC
        """, (vendor_name,))
        rows = cursor.fetchall()
        conn.close()
        return rows
    
    def get_vendor(self, vendor_id):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM vendors
        WHERE vendor_id=?
        """, (vendor_id,))

        row = cursor.fetchone()

        conn.close()

        return row

    def update_vendor(self, vendor_id, name, contact, address):
        is_valid, message = self.validate_contact_number(contact)
        if not is_valid:
            raise ValueError(message)

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE vendors
        SET vendor_name=?, contact=?, address=?
        WHERE vendor_id=?
        """, (name, contact, address, vendor_id))

        conn.commit()
        conn.close()

    def delete_vendor(self, vendor_id):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
        DELETE FROM vendors
        WHERE vendor_id=?
        """, (vendor_id,))

        conn.commit()
        conn.close()
