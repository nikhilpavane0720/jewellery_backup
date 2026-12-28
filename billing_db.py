
from db_connection import connect_database, get_database_path, schema_transaction


class BillingDB:

    def __init__(self):
        self.db_name = get_database_path()
        self.create_table()

    def connect(self):
        return connect_database(self.db_name)

    def create_table(self):
        with schema_transaction(self.connect()) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS Billing_info (
                    ID INTEGER PRIMARY KEY AUTOINCREMENT,
                    "Shop Name" TEXT NOT NULL,
                    "Shop Address" TEXT,
                    "Contact No" TEXT,
                    "GST No" TEXT
                )
            """)

    def add_billing_info(self, shop_name, shop_address, contact_no, gst_no):
        conn = self.connect()
        try:
            cursor = conn.execute("""
                INSERT INTO Billing_info
                ("Shop Name", "Shop Address", "Contact No", "GST No")
                VALUES (?, ?, ?, ?)
            """, (shop_name, shop_address, contact_no, gst_no))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_billing_records(self):
        conn = self.connect()
        try:
            return conn.execute("""
                SELECT ID, "Shop Name", "Shop Address", "Contact No", "GST No"
                FROM Billing_info
                ORDER BY ID DESC
            """).fetchall()
        finally:
            conn.close()

    def get_billing_info(self):
        conn = self.connect()
        try:
            return conn.execute("""
                SELECT ID, "Shop Name", "Shop Address", "Contact No", "GST No"
                FROM Billing_info
                ORDER BY ID DESC
                LIMIT 1
            """).fetchone()
        finally:
            conn.close()

    def update_billing_info(self, billing_id, shop_name, shop_address, contact_no, gst_no):
        conn = self.connect()
        try:
            conn.execute("""
                UPDATE Billing_info
                SET "Shop Name" = ?, "Shop Address" = ?, "Contact No" = ?, "GST No" = ?
                WHERE ID = ?
            """, (shop_name, shop_address, contact_no, gst_no, billing_id))
            conn.commit()
        finally:
            conn.close()

    def delete_billing_info(self, billing_id):
        conn = self.connect()
        try:
            conn.execute("DELETE FROM Billing_info WHERE ID = ?", (billing_id,))
            conn.commit()
        finally:
            conn.close()
